# Review 00 · Azure Foundations

> Nền tảng hạ tầng cho Foundry: resource hierarchy, RBAC, managed identity, keyless auth, tắt API key, Key Vault, networking (private endpoint, managed VNet, VNet injection), CMK & quyền riêng tư dữ liệu, Azure Policy & Defender, CI/CD, chi phí. Ôn nhanh + bẫy thi + case study.

`Plan & manage (25–30%)` `RBAC` `Managed Identity` `Keyless` `Networking` `CI/CD` `Cost`

## 0. Từ viết tắt

> Các từ viết tắt gặp trong chương này và trong quiz. Thi hay viết tắt, nên phải đọc ra được nghĩa.

| Viết tắt | Viết đầy đủ | Nghĩa ngắn |
|---|---|---|
| **AKS** | Azure Kubernetes Service | dịch vụ Kubernetes quản lý sẵn |
| **APIM** | Azure API Management | cổng API đặt trước model: giới hạn token, đo metric, cân tải |
| **BYO** | Bring Your Own | tự mang tài nguyên của mình (Key Vault, storage, search…) |
| **CI/CD** | Continuous Integration / Continuous Delivery | pipeline tự động build, test, deploy |
| **CMK** | Customer-Managed Key | khoá mã hoá do bạn tự giữ trong Key Vault (ngược với Microsoft-managed key) |
| **DNS** | Domain Name System | phân giải tên miền ra IP; private endpoint cần private DNS zone |
| **FQDN** | Fully Qualified Domain Name | tên miền đầy đủ, vd `x.openai.azure.com` |
| **GA** | General Availability | bản chính thức, không còn preview |
| **LLM** | Large Language Model | mô hình ngôn ngữ lớn |
| **MI** | Managed Identity | danh tính do Azure cấp cho tài nguyên, không cần secret |
| **ML** | Machine Learning | học máy |
| **NAT** | Network Address Translation | đổi IP nội bộ ra một IP public khi đi ra ngoài |
| **OIDC** | OpenID Connect | CI/CD đăng nhập Azure bằng federated credential, không cần secret |
| **PTU** | Provisioned Throughput Unit | mua trước dung lượng xử lý cố định, latency ổn định |
| **RAG** | Retrieval-Augmented Generation | tìm tài liệu trước rồi cho model trả lời dựa trên đó |
| **RBAC** | Role-Based Access Control | cấp quyền bằng role |
| **RG** | Resource Group | nhóm tài nguyên |
| **SAML** | Security Assertion Markup Language | chuẩn đăng nhập một lần (SSO) kiểu cũ |
| **SKU** | Stock Keeping Unit | gói/tier của dịch vụ, vd Basic, Standard |
| **SOC** | Security Operations Center | đội trực bảo mật |
| **XDR** | Extended Detection and Response | Defender XDR: gom cảnh báo bảo mật |

## 1. Tóm tắt

- **Resource hierarchy:** Management Group → Subscription → Resource Group → Resource. RBAC gán ở cấp nào thì **thừa kế xuống** dưới. Foundry = `Microsoft.CognitiveServices/accounts` (kind `AIServices`) với **project** là tài nguyên con; hub-based project giờ là **Foundry (classic)**.
- **RBAC = Principal + Role + Scope.** Principal (user / group / service principal / managed identity) được gán Role tại Scope.
- **Managed Identity (MI):** danh tính do Azure quản lý, **không có secret**, chỉ chạy trên Azure. Là cách keyless được khuyến nghị. Foundry resource và **mỗi project** đều có system-assigned identity riêng.
- **Service Principal (SP):** app registration + client secret/cert; chạy **mọi nơi** (CI/CD, on-prem) nhưng phải giữ secret. Với GitHub Actions nên dùng **OIDC (federated credential)** để khỏi lưu secret.
- **Keyless (Entra ID):** thay API key bằng `DefaultAzureCredential`; cần principal có đúng **data-plane role** nếu không → 401/403. Agent Service, Evaluations, Toolbox **chỉ** chạy bằng Entra ID (không nhận key).
- **Tắt API key:** `disableLocalAuth: true` (ép bằng Azure Policy). Gọi bằng key sau đó trả **401**.
- **Networking:** public access có 3 mức (All / Selected networks / **Disabled**). Chặn vào (inbound) bằng **private endpoint** + private DNS; kiểm soát đi ra (outbound) bằng **managed VNet** hoặc **VNet injection** (agent).
- **Dữ liệu:** prompt/response **không** được dùng để train model; dữ liệu lưu trong geography của resource; muốn tự giữ khoá mã hoá → **CMK**.

## 2. Cú pháp cần nhớ

```python
# Keyless — thứ tự thử của DefaultAzureCredential (Python):
#   Environment -> WorkloadIdentity -> ManagedIdentity -> SharedTokenCache -> VisualStudioCode
#   -> AzureCli -> AzurePowerShell -> AzureDeveloperCli -> (InteractiveBrowser: tắt mặc định)
from azure.identity import DefaultAzureCredential, ManagedIdentityCredential
credential = DefaultAzureCredential()                       # dev / thử nghiệm
credential = ManagedIdentityCredential(client_id="<id>")    # production trên Azure: chỉ định rõ
# Thu hẹp chuỗi bằng biến môi trường: AZURE_TOKEN_CREDENTIALS=prod | dev | ManagedIdentityCredential

# Gán RBAC bằng code (control plane):
from azure.mgmt.authorization import AuthorizationManagementClient
client.role_assignments.create(
    scope, role_assignment_name=<guid>,
    parameters={"role_definition_id": role_def_id,
                "principal_id": principal_id,
                "principal_type": "ServicePrincipal"})   # nên set để tránh PrincipalNotFound

# Service Principal (ngoài Azure):
from azure.identity import ClientSecretCredential
credential = ClientSecretCredential(tenant_id, client_id, client_secret)
```

```yaml
# GitHub Actions không secret (OIDC / federated credential)
permissions:
  id-token: write          # bắt buộc để xin token OIDC
steps:
  - uses: azure/login@v2
    with: { client-id: ${{ secrets.AZURE_CLIENT_ID }}, tenant-id: ..., subscription-id: ... }
```

```bicep
// Tắt API key + tắt public access ngay khi tạo Foundry resource
properties: { disableLocalAuth: true, publicNetworkAccess: 'Disabled', customSubDomainName: 'my-foundry' }
```

## 3. Bảng built-in roles hay dùng (khi nào dùng)

> Nhớ: **actions** = control plane (tạo/sửa tài nguyên, deployment); **dataActions** = data plane (gọi inference, đọc/ghi data). Keyless cần role có **dataActions** đúng. **Owner/Contributor chung KHÔNG có data-plane** cho Foundry; role built-in duy nhất có cả hai là **Foundry Owner**.

| Role | Mặt phẳng | Khi nào dùng |
|---|---|---|
| **Foundry User** (cũ: Azure AI User) | data | Dùng project: gọi model/inference, tạo/test agent. KHÔNG tạo được deployment. Role tối thiểu cho dev chạy app trên Foundry project. Cũng cấp cho **managed identity của project**. |
| **Foundry Project Manager** (cũ: Azure AI Project Manager) | control+data | Quản lý project, build/publish agent, gán Foundry User cho người khác. Chỉ xem được deployment, **KHÔNG** tạo/xoá. Tối thiểu để **publish agent**. |
| **Foundry Account Owner** (cũ: Azure AI Account Owner) | control | Tạo account/project, **tạo deployment**. KHÔNG gọi được model/agent. |
| **Foundry Owner** (cũ: Azure AI Owner) | control+data | Toàn quyền account + project. Admin. |
| **Foundry Agent Consumer** | data | Role **mới** (không phải đổi tên): chỉ gọi/consume agent đã tạo, không sửa project. |
| **Cognitive Services Usages Reader** | control | Xem **quota**; gán ở **subscription**. Role "Cognitive Services …" duy nhất nên dùng với Foundry. |
| **Cognitive Services OpenAI User** | data | Gọi inference trên **Azure OpenAI resource riêng** (không phải Foundry project). KHÔNG tạo được deployment. |
| **Cognitive Services OpenAI Contributor** | control+data | Azure OpenAI resource riêng: tạo/sửa deployment + gọi inference. |
| **Cognitive Services User** | data | Gọi data-plane + đọc key cho Foundry Tools (cũ: Azure AI services) ở dạng resource riêng (Vision/Language/Speech/Doc Intelligence/Content Safety). |
| **Cognitive Services Contributor** | control | Tạo/quản lý resource AI riêng lẻ (provider `Microsoft.CognitiveServices`; không phải để gọi inference). |
| **Search Service Contributor** | control | AI Search: quản lý index/indexer/skillset (object), **KHÔNG** đọc nội dung document. |
| **Search Index Data Reader** | data | AI Search: **query** documents trong index (RAG read). |
| **Search Index Data Contributor** | data | AI Search: **ghi/đẩy** documents vào index (ingest). |
| **Storage Blob Data Reader / Contributor** | data | Đọc / ghi blob keyless (nguồn ingest hoặc nơi xuất kết quả). |
| **Key Vault Secrets User / Secrets Officer** | data | Secrets User: app **đọc** secret. Secrets Officer: quản lý secret (tối thiểu để Foundry dùng **Key Vault của bạn** cho connection). |
| **Key Vault Crypto User** | data | Managed identity dùng khoá để mã hoá (**CMK**). |
| **Cost Management Reader** | control | Xem chi phí. Không role Foundry nào cho xem chi phí. |
| **User Access Administrator** / **Role Based Access Control Administrator** | control | Quyền **gán role** cho principal khác (không phải để dùng dịch vụ). |

## 4. Dễ nhầm

| Cặp dễ nhầm | Phân biệt |
|---|---|
| Managed Identity vs Service Principal | Cả hai `principal_type='ServicePrincipal'`. MI: không secret, chỉ trên Azure. SP: có secret, chạy mọi nơi. |
| System-assigned vs User-assigned MI | System: gắn 1 tài nguyên, xoá theo tài nguyên. User: độc lập, chia sẻ nhiều tài nguyên (và tiện cho CMK: chỉ cần 1 lần deploy). |
| Client secret vs OIDC federated credential | Secret phải lưu và xoay vòng. OIDC: GitHub xin token ngắn hạn từ Entra dựa trên **federated credential** (issuer GitHub, audience `api://AzureADTokenExchange`, subject khớp repo/branch/environment), **không lưu secret**. |
| DefaultAzureCredential vs ManagedIdentityCredential | Default thử cả chuỗi: tiện cho dev nhưng chậm, khó debug. Production trên Azure: Microsoft khuyên dùng **credential cụ thể** (ManagedIdentityCredential) hoặc thu hẹp bằng `AZURE_TOKEN_CREDENTIALS`. |
| Control plane vs Data plane | Tạo deployment = control (actions). Gọi model = data (dataActions). Có quyền control chưa chắc gọi được inference. |
| 401 vs 403 | **401**: thiếu/hết hạn token, hoặc key sai (kể cả khi key đã bị tắt). **403**: đã xác thực nhưng **thiếu role**, hoặc bị chặn bởi mạng. |
| *Azure AI Developer* vs *Foundry User* | Với Foundry project mới dùng **Foundry User**; đừng chọn Azure AI Developer (chỉ cho Azure ML workspace / hub đời cũ). Cũng tránh role *Cognitive Services …* cho Foundry, trừ *Usages Reader*. |
| *Owner/Contributor* vs *Foundry Owner* | Owner và Contributor chung chung **có kèm quyền đọc Cost Management** (xem billing) ở scope được gán, nhưng **không** có data-plane Foundry. Foundry Owner cho build + deploy model trong Foundry mà **không** kèm quyền xem billing. |
| Private Endpoint vs Service Endpoint vs IP firewall vs RBAC | **Private Endpoint** cho dịch vụ một IP riêng trong VNet; kết hợp tắt public access thì chỉ VNet vào được. **Service Endpoint** là cách cũ, không có IP riêng, không phải cách được khuyên dùng cho Foundry. **IP firewall** chỉ lọc IP nhưng endpoint vẫn public. **RBAC** là phân quyền (ai được làm gì), hoàn toàn **không chặn mạng**. |
| Private endpoint (inbound) vs Managed VNet / VNet injection (outbound) | Private endpoint quyết định **ai đi vào** Foundry. Managed VNet (Foundry tự quản) hoặc VNet injection (subnet của bạn, cho agent) quyết định **Foundry/agent đi ra** đâu được. |
| Conditional Access vs APIM vs Entra External ID | **Entra ID Conditional Access** xét thiết bị, vị trí, rủi ro đăng nhập **trước khi cấp token**. APIM chỉ kiểm tra token đã có, không tự biết thiết bị. Entra External ID dành cho khách hàng/đối tác, không có tín hiệu thiết bị công ty. |
| Budget vs Foundry cost controls | **Budget** chỉ **cảnh báo**, không chặn. **Foundry cost controls** *(preview)* cảnh báo **hoặc chặn** request. Token limit của APIM cũng chặn được. |
| Azure Policy vs RBAC | RBAC: **ai** được làm gì. Policy: tài nguyên **được phép** có cấu hình gì (vd chỉ model đã duyệt, bắt buộc tắt key, bắt buộc private link), áp cho mọi người kể cả Owner. |

## 5. Đề thi hỏi gì ở chương này

| Dòng trong study guide AI-103 | Cần biết gì | Xem mục |
|---|---|---|
| *Configure security, including managed identity, private networking, keyless credentials, and role policies* | MI, keyless, role Foundry, private endpoint, managed VNet, tắt key. | 3, 6.1–6.3 |
| *Design Azure infrastructure for AI apps and agent-based solutions* | Hierarchy, resource vs project, mạng, CMK, Key Vault. | 1, 6.3, 6.4 |
| *Integrate Foundry projects with CI/CD pipelines* | OIDC, Bicep/Terraform, `azd`, môi trường dev/test/prod, evaluation gate. | 6.6 |
| *Manage quotas, scaling, rate limits, and cost footprints* | Tag, budget, cost controls, PTU reservation. | 6.7 |
| *Configure safety filters, guardrails…* / governance | Azure Policy cho model, Defender for Cloud. | 6.5 |

> Đề chủ yếu hỏi tính năng **GA**; preview chỉ ra nếu được dùng phổ biến.

## 6. Từng chủ đề

### 6.1 Identity & credential

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `DefaultAzureCredential` | Chuỗi credential | Cùng một code chạy được cả trên máy dev (az login) lẫn trên Azure (managed identity). | Thứ tự: Environment → **WorkloadIdentity** → **ManagedIdentity** → … → AzureCli → … Thu hẹp bằng `AZURE_TOKEN_CREDENTIALS=prod` (chỉ credential cho dịch vụ đã deploy) hoặc `dev`. |
| `ManagedIdentityCredential(client_id=...)` | Credential cụ thể | App Service gọi Foundry trong production. | Microsoft khuyên production dùng credential cụ thể thay cho Default (nhanh hơn, dễ đoán). User-assigned MI phải truyền `client_id`. |
| `WorkloadIdentityCredential` | Pod AKS | Agent chạy trên AKS cần gọi Foundry không dùng secret. | Dùng federated token của Kubernetes service account. |
| Federated credential (OIDC) | CI/CD không secret | GitHub Actions deploy Foundry mà công ty cấm lưu client secret. | Gắn federated credential vào **app registration hoặc user-assigned MI**. Workflow cần `id-token: write` + `azure/login`. Subject phải khớp đúng branch/environment. |
| Managed identity của Foundry resource & project | Danh tính của dịch vụ | Foundry cần đọc Storage, AI Search khi agent chạy. | Resource cần system-assigned identity; mỗi project có identity riêng. Cấp **Foundry User** cho người dùng và cho MI của project ở scope Foundry resource. Portal tự gán nếu người tạo có quyền gán role; SDK/CLI thì **không tự gán**. |
| Role ở scope agent | RBAC theo agent | Cho một nhóm chỉ được gọi một agent cụ thể. | Gán được ở `/projects/<p>/agents/<name>`, nhưng chỉ kiểm tra khi gọi agent endpoint; **không** tách file của project. Ranh giới tin cậy thật sự là **project riêng**. |

### 6.2 API key, Key Vault, connection

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `disableLocalAuth: true` / Azure Policy "key access disabled" | Tắt API key | Bộ phận bảo mật cấm dùng API key cho mọi resource AI. | Có thể mất vài phút tới vài giờ mới có hiệu lực. Sau đó gọi bằng key → **401**. Policy có hiệu ứng Audit / Deny, và bản DeployIfNotExists / Modify để tự sửa. |
| 2 key (KEY1, KEY2) | Xoay vòng key | Vẫn phải dùng key cho một hệ thống cũ, cần đổi key không gián đoạn. | Chuyển app sang key 2 → tạo lại key 1 → lần sau làm ngược lại. Key cho **toàn quyền**, không giới hạn theo role. |
| Connection secret | Nơi Foundry giữ secret | Connection tới API bên thứ ba bằng API key. | Mặc định secret nằm ở Key Vault **do Microsoft quản lý**, ngoài subscription của bạn. |
| Bring your own Key Vault | Key Vault của bạn | Tuân thủ yêu cầu mọi secret nằm trong Key Vault của công ty. | Chỉ **một** Key Vault connection mỗi Foundry resource, phải thêm **trước** mọi connection khác, **không** chuyển secret cũ sang. MI của Foundry cần **Key Vault Secrets Officer**. Xoá vault là hỏng resource. |

### 6.3 Networking

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| Public network access | All / Selected networks (IP rules) / **Disabled** | Chỉ cho văn phòng công ty gọi vào; hoặc chỉ cho gọi từ VNet. | Selected networks vẫn là endpoint public (lọc IP). Disabled + private endpoint mới là riêng tư. Xoá private endpoint **không** tự mở lại public. |
| Private endpoint + Private DNS | Inbound riêng tư | App trong VNet gọi Foundry, mọi đường public bị chặn. | Foundry dùng 3 zone: `privatelink.cognitiveservices.azure.com`, `privatelink.openai.azure.com`, `privatelink.services.ai.azure.com`. Private endpoint phải được **Approved**. Storage, AI Search, Cosmos DB phụ thuộc **không tự có** private endpoint: phải tạo riêng. |
| Trusted services bypass | Cho dịch vụ Azure đi qua | Foundry tắt public nhưng AI Search vẫn phải gọi Foundry để embed. | Cho phép dịch vụ tin cậy (`Microsoft.Search`, `Microsoft.CognitiveServices`, `Microsoft.MachineLearningServices`) đi qua, xác thực bằng managed identity. |
| Managed VNet | Outbound do Foundry quản lý | Chống rò rỉ dữ liệu: agent chỉ được gọi ra các đích đã duyệt. | 3 chế độ: Allow internet outbound / **Allow only approved outbound** / Disabled. **Không quay ngược** được. Chế độ approved-only: thêm FQDN rule đầu tiên sẽ tạo **Azure Firewall có tính tiền**. |
| VNet injection (BYO VNet cho agent) | Agent chạy trong subnet của bạn | Agent phải gọi API nội bộ chỉ có trong mạng công ty. | Subnet giao cho `Microsoft.App/environments`, tối thiểu **/27**, cùng region, mỗi Foundry resource một subnet. Phải đặt **lúc tạo**, không sửa sau. Cần **standard setup** (chương 03). |
| CI/CD vào Foundry riêng tư | Self-hosted runner | Pipeline `azd up` báo 403 sau khi tắt public. | Runner phải nằm **trong VNet** (self-hosted), vì runner của GitHub đi từ internet. |

### 6.4 CMK & quyền riêng tư dữ liệu

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| Customer-managed key (CMK) | Mã hoá bằng khoá của bạn | Ngân hàng yêu cầu tự giữ và tự thu hồi khoá mã hoá dữ liệu. | Key Vault **cùng region**, bật **soft delete + purge protection**, khoá RSA ≥ 2048. MI cần **Key Vault Crypto User**, cấp **trước** khi bật CMK. Bỏ `keyVersion` để tự xoay khoá. Đã chuyển sang CMK thì **không quay lại** Microsoft-managed. |
| Phạm vi CMK | Cái gì được mã hoá | Kiểm tra dữ liệu nào đi theo khoá của bạn. | Có: dữ liệu Responses lưu trữ, fine-tuning, batch, evaluation. Prompt agent: chỉ qua **standard setup** (Cosmos DB, Storage, Search của bạn). |
| Data privacy | Dữ liệu có bị dùng để train không | Khách hàng hỏi Microsoft có dùng prompt để train model không. | **Không.** Prompt, completion, embedding, dữ liệu train không dùng để train model, không chia sẻ cho OpenAI hay khách khác. Dữ liệu lưu ở geography của resource; Global/Data Zone chỉ đổi **nơi xử lý**. |
| Abuse monitoring | Giám sát lạm dụng | Công ty y tế không muốn nhân viên Microsoft xem bất kỳ prompt nào. | Mặc định máy (LLM) xem; người chỉ xem phần bị gắn cờ. Khách đủ điều kiện **đăng ký** (Limited Access) để tắt bớt; kiểm tra `ContentLogging=false`. |

### 6.5 Azure Policy & Defender for Cloud

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| Policy "only use approved models" | Giới hạn model | Công ty chỉ cho dùng 3 model đã duyệt pháp lý. | Hiệu ứng Audit / Deny. Có policy riêng chặn model preview, bắt buộc private link, bắt buộc CMK, bắt buộc managed identity, bật diagnostic log. |
| Policy loại deployment | Giới hạn SKU | Chỉ cho dùng Data Zone để giữ dữ liệu trong EU. | Lọc theo field `Microsoft.CognitiveServices/accounts/deployments/sku.name`. |
| Policy cho agent *(preview)* | Giới hạn tool, loại agent, mức guardrail | Agent chỉ được dùng tool/MCP đã duyệt. | Có policy cho tool được phép, loại agent, mức content filter tối thiểu, image container của hosted agent. |
| Defender for Cloud — AI threat protection | Phát hiện tấn công | SOC muốn nhận cảnh báo khi có người jailbreak hay cố lấy dữ liệu qua chatbot. | Dùng tín hiệu Prompt Shields + threat intelligence; cảnh báo jailbreak, rò rỉ dữ liệu, đánh cắp credential…; đẩy sang Defender XDR. Bật cần **Owner** ở subscription. |

### 6.6 CI/CD cho Foundry

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| Bicep / Terraform (azapi) | Hạ tầng dạng code | Dựng lại y hệt Foundry resource, project, deployment cho dev/test/prod. | Các thiết lập **chỉ đặt được lúc tạo**: `customSubDomainName`, `allowProjectManagement`, VNet injection. Mẫu có sẵn trong repo `microsoft-foundry/foundry-samples`. |
| `azd` (Foundry extension) | Deploy agent và hạ tầng | Một lệnh `azd up` dựng hạ tầng và deploy agent. | Mỗi môi trường (dev/test/prod) một **azd environment** riêng (subscription, region, resource riêng). `azd pipeline config` tạo pipeline; đăng nhập CI bằng federated credential. |
| Evaluation gate | Chặn deploy khi chất lượng giảm | Không cho bản prompt mới lên prod nếu điểm thấp hơn. | GitHub Action `ai-agent-evals` *(preview)* hoặc `azd ai eval … --fail-on pass-rate=0.8` (chương 09). Identity của pipeline: **Foundry User ở project** + Contributor trên RG riêng, **không** cấp cả subscription. |

### 6.7 Chi phí

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| Tag + Cost analysis | Chia chi phí | Finance muốn chi phí theo project/phòng ban. | Gắn **tag** rồi xem cost analysis theo tag. Dữ liệu chi phí có sau **8–24 giờ** (usage thì vài phút). Xem chi phí cần **Cost Management Reader**. |
| Budget | Ngân sách | Cảnh báo khi chi tiêu tháng vượt 80%. | Chỉ **cảnh báo**, không chặn. |
| Foundry cost controls *(preview)* | Cảnh báo hoặc chặn | Chặn request khi project vượt hạn mức. | Khác budget ở chỗ **chặn được**. |
| PTU reservation | Giảm giá PTU | Đã chạy PTU ổn định 24/7, muốn rẻ hơn giá theo giờ. | Kỳ hạn **1 tháng hoặc 1 năm**; Global / Data Zone / Regional mua riêng. Reservation **không bảo đảm capacity**: deploy trước rồi mới mua. Hết hạn thì deployment chạy tiếp theo giá giờ. |

## 7. ⚠️ Bẫy đề thi

### 7.1 Chọn cách làm

- Đề nói **"app chạy trên Azure, không muốn quản lý secret"** → **Managed Identity** (ưu tiên system-assigned nếu 1 tài nguyên, user-assigned nếu dùng chung).
- Đề nói **"app on-prem / pipeline CI-CD ngoài Azure cần truy cập Azure"** → **Service Principal**; nếu là **GitHub Actions** và không muốn lưu secret → **OIDC federated credential**.
- Đề nói **"least privilege để đọc tài liệu cho RAG"** → **Search Index Data Reader** (không phải Search Service Contributor — role đó không đọc được data).
- Đề nói **"cấm dùng API key"** → `disableLocalAuth=true` + Azure Policy ép. Bẫy: xoá key hay đổi key không cấm được, vì key mới vẫn dùng được.
- Đề nói **"agent chỉ được gọi ra các đích đã duyệt (chống rò rỉ dữ liệu)"** → **managed VNet, Allow only approved outbound**. Private endpoint chỉ lo chiều **vào**.
- Đề nói **"công ty tự giữ và có thể thu hồi khoá mã hoá"** → **CMK** (Key Vault có soft delete + purge protection, cùng region).
- Đề nói **"chỉ cho dùng model đã duyệt"** → **Azure Policy** (approved models), không phải RBAC.
- Đề nói **"tự động chặn khi project tiêu quá tiền"** → Foundry **cost controls** hoặc token limit ở APIM. Budget **không chặn**.
- Đề nói **"pipeline deploy vào Foundry đã tắt public access bị 403"** → **self-hosted runner trong VNet**.
- Gặp lỗi **401/403 khi keyless** → thiếu **data-plane role** đúng cho principal, không phải lỗi code. 401 = token/key; 403 = role hoặc mạng.
- Chọn **scope thấp nhất đủ dùng** (resource > resource group > subscription) — least privilege.
- `PrincipalNotFound` khi tạo role assignment trên principal mới → set `principal_type` (chờ nhân bản Entra).

### 7.2 Chọn option

- **Owner hay Contributor vẫn 403 khi gọi model** → hai role này không có data-plane Foundry; cần **Foundry User** (hoặc Foundry Owner).
- **Tạo project bằng SDK/CLI xong, project không đọc được Storage** → SDK/CLI không tự gán role cho MI của project; portal mới tự gán.
- **Key Vault của bạn cho connection phải thêm đầu tiên.** Đã có connection rồi thì không thêm được.
- **Managed VNet không quay ngược.** Đã chọn approved-only thì không về internet-outbound được.
- **VNet injection, `customSubDomainName`, `allowProjectManagement` chỉ đặt lúc tạo.** Muốn đổi phải tạo lại resource.
- **Token Entra cần custom subdomain** trên resource; resource không có subdomain thì chỉ dùng key.
- **PTU reservation không giữ chỗ capacity.**

### 7.3 Bẫy từ đề practice (xem `review_questions/REVIEW_QUESTIONS.md`)

- **Câu hỏi về mạng thì đáp án phải là control mạng.** Đề yêu cầu Foundry chỉ truy cập được từ một VNet, tắt hết public. Đáp án dễ nhầm là "tắt public access + gán role Cognitive Services OpenAI User cho managed identity", vì nghe rất an toàn. Đáp án đúng là **tắt public access + tạo Private Endpoint trong VNet + Private DNS zone của Foundry**. Lý do: role chỉ quyết định ai được làm gì, không tạo đường mạng nào cho app trong VNet đi vào.
- **Dev cần deploy model nhưng không được xem billing.** Đáp án dễ nhầm là Contributor, vì Contributor tạo được tài nguyên. Đáp án đúng là **Foundry Owner**. Lý do: Owner và Contributor chung chung có kèm quyền đọc Cost Management; Foundry Owner có quyền build và quản lý model mà không kèm quyền đó. Reader thì không deploy được gì.
- **Chặn theo loại thiết bị gọi AI endpoint.** Đáp án đúng là **Microsoft Entra ID Conditional Access**, vì nó xét trạng thái thiết bị trước khi cấp token. APIM có thể kiểm tra token nhưng phải dựa vào Conditional Access mới biết thiết bị; Defender for Cloud Apps chỉ giám sát phiên SaaS.
- **Finance muốn xem chi phí theo từng Foundry project, không làm export riêng.** Đáp án dễ nhầm là "mỗi project một resource group với billing account riêng". Sai, vì billing account ở cấp subscription, không gắn được vào resource group. Đáp án đúng là **gắn cost allocation tag ở cấp Foundry project** rồi xem theo tag trong Cost Management. Tách mỗi project một subscription thì chạy được nhưng quá nặng tay.

**Đợt 02:**

- **P3-28 — Hai cách xác thực tới Azure AI Services.** Đúng là **key** và **Microsoft Entra ID**. SAML token và Kerberos là mồi: nghe giống "xác thực doanh nghiệp" nhưng API không nhận.

## 8. Tình huống → chọn gì

| Chủ đề | Tình huống | Chọn gì | Vì sao |
|---|---|---|---|
| Identity | Web app trên App Service gọi Foundry, công ty cấm lưu secret. | System-assigned **managed identity** + role **Foundry User** trên Foundry resource; code dùng `ManagedIdentityCredential`. | MI không có secret; credential cụ thể nhanh và dễ đoán hơn chuỗi Default. |
| Identity | GitHub Actions deploy Bicep và agent, không được lưu client secret trong repo. | **Federated credential (OIDC)** trên app registration hoặc user-assigned MI, workflow có `id-token: write`. | GitHub xin token ngắn hạn từ Entra; không còn secret để lộ. |
| Identity | Pod trên AKS cần gọi Foundry. | **Workload identity** (`WorkloadIdentityCredential`). | Dùng federated token của service account, không secret. |
| Bảo mật | Bộ phận bảo mật yêu cầu mọi resource AI không được dùng API key. | `disableLocalAuth=true` + Azure Policy "key access disabled" (Deny). | Tắt hẳn đường xác thực bằng key; policy chặn resource mới tạo sai. |
| Bảo mật | Connection tới API bên thứ ba cần lưu API key trong Key Vault của công ty. | **Bring your own Key Vault** cho Foundry resource, thêm trước mọi connection. | Mặc định secret nằm ở Key Vault do Microsoft quản lý. |
| Mạng | Chỉ app trong VNet công ty được gọi Foundry. | Public access **Disabled** + **private endpoint** + 3 private DNS zone của Foundry. | Đường vào duy nhất là IP riêng trong VNet. |
| Mạng | Agent không được gửi dữ liệu ra internet, chỉ tới vài API đã duyệt. | **Managed VNet**, chế độ **Allow only approved outbound** + FQDN rule. | Chặn chiều ra; mọi đích phải được duyệt (có tính tiền firewall). |
| Mạng | Agent phải gọi API nội bộ chỉ có trong mạng công ty. | **VNet injection** (subnet giao cho `Microsoft.App/environments`, /27+) + standard setup, đặt **lúc tạo** resource. | Agent chạy trong subnet của bạn nên thấy được tài nguyên nội bộ. |
| Dữ liệu | Ngân hàng muốn tự giữ khoá và thu hồi được khi cần. | **CMK** trong Key Vault cùng region (soft delete + purge protection), MI có Key Vault Crypto User. | Thu hồi khoá thì dữ liệu không đọc được nữa. |
| Governance | Chỉ cho phép 3 model đã được pháp chế duyệt, áp cho mọi team. | **Azure Policy** "only use approved models" hiệu ứng **Deny**. | Policy áp lên cấu hình tài nguyên cho mọi người, kể cả Owner. |
| Governance | SOC muốn cảnh báo khi có người jailbreak chatbot nội bộ. | **Defender for Cloud — AI threat protection**. | Cảnh báo dựa trên Prompt Shields, đẩy vào Defender XDR. |
| Chi phí | Mỗi phòng ban một project, cần chia chi phí và chặn khi vượt hạn mức. | **Tag** + cost analysis để chia; **Foundry cost controls** hoặc APIM token limit để chặn. | Budget chỉ cảnh báo, không chặn. |
| Chi phí | Deployment PTU chạy ổn định cả năm. | Mua **PTU reservation 1 năm** sau khi đã deploy. | Rẻ hơn giá giờ; reservation không giữ capacity nên deploy trước. |

## 9. Case study: ghép mọi thứ lại

**Case 1 — Ngân hàng đưa chatbot nội bộ lên Foundry**

1. Bicep tạo Foundry resource với `disableLocalAuth=true`, `publicNetworkAccess=Disabled`, `customSubDomainName`, VNet injection cho agent (đặt ngay lúc tạo).
2. Private endpoint cho Foundry (3 DNS zone), Storage, AI Search, Cosmos DB (tự tạo từng cái). Managed VNet hoặc firewall công ty kiểm soát chiều ra.
3. CMK trong Key Vault cùng region; Key Vault của ngân hàng giữ secret connection.
4. Azure Policy: chỉ model đã duyệt, bắt buộc private link, bắt buộc CMK. Defender for Cloud bật AI threat protection.
5. App chạy trên App Service dùng managed identity + Foundry User; nhân viên dùng Conditional Access.
6. Pipeline GitHub Actions dùng OIDC, chạy trên **self-hosted runner trong VNet**, có evaluation gate.

**Case 2 — Startup SaaS nhiều khách hàng**

- Mỗi khách hàng lớn một **project** (ranh giới tin cậy), gắn tag `customer` để chia chi phí.
- Foundry cost controls chặn khi khách vượt hạn mức; APIM token limit theo từng khách.
- Môi trường dev/test/prod là 3 azd environment với resource riêng.

## 10. Lab nào học gì

| Lab | Học gì |
|---|---|
| `00/01` | Tạo storage account + container bằng code. |
| `00/02` | Gán role cho principal bằng code (`role_assignments.create`). |
| `00/03` | Scope RBAC và các role AI built-in, least privilege. |
| `00/04` | Gán role cho managed identity để gọi dịch vụ keyless. |
| `00/05` | Custom role definition khi built-in role không vừa. |
| `00/06` | Liệt kê / kiểm tra / gỡ role assignment (audit). |
| `azure_foundations.html` | Sơ đồ hierarchy, keyless, RBAC, networking, storage, CI/CD. |

Chương: [01 ▶](../01_foundry_setup_and_deployments/_REVIEW.md)

> Tài liệu ôn tập — không phải nguồn chính thức; luôn đối chiếu Microsoft Learn 2026 (tên role/SKU đổi thường xuyên). Nguồn chính: learn.microsoft.com/azure/foundry (rbac-foundry, authentication, configure-private-link, managed-virtual-network, agents virtual networks, encryption keys, data privacy, manage costs, set up Key Vault connection), azure/ai-services (disable local auth, policy reference), azure/developer/python credential chains, GitHub OIDC, Defender for Cloud AI threat protection, PTU reservations.
