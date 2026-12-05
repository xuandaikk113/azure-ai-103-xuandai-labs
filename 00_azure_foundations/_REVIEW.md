# Review 00 · Azure Foundations

> Nền tảng hạ tầng: Resource hierarchy, RBAC, Managed Identity, keyless auth, networking. Ôn nhanh + bẫy thi.

`Plan & manage (25–30%)` `RBAC` `Managed Identity` `Keyless`

## 1. Tóm tắt

- **Resource hierarchy:** Management Group → Subscription → Resource Group → Resource. RBAC gán ở cấp nào thì **thừa kế xuống** dưới.
- **RBAC = Principal + Role + Scope.** Principal (user / group / service principal / managed identity) được gán Role tại Scope.
- **Managed Identity (MI):** danh tính do Azure quản lý, **không có secret**, chỉ chạy trên Azure. Là cách keyless được khuyến nghị.
- **Service Principal (SP):** app registration + client secret/cert; chạy **mọi nơi** (CI/CD, on-prem) nhưng phải giữ secret.
- **Keyless (Entra ID):** thay API key bằng `DefaultAzureCredential`; cần principal có đúng **data-plane role** nếu không → 401/403.

## 2. Cú pháp cần nhớ

```python
# Keyless — thứ tự thử của DefaultAzureCredential:
#   EnvironmentCredential -> ManagedIdentity -> AzureCli -> ...
from azure.identity import DefaultAzureCredential
credential = DefaultAzureCredential()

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

## 3. Bảng built-in roles hay dùng (khi nào dùng)

> Nhớ: **actions** = control plane (tạo/sửa tài nguyên, deployment); **dataActions** = data plane (gọi inference, đọc/ghi data). Keyless cần role có **dataActions** đúng.

| Role | Mặt phẳng | Khi nào dùng |
|---|---|---|
| **Foundry User** (cũ: Azure AI User) | data | Dùng project: gọi model/inference, tạo/test agent. KHÔNG tạo được deployment. Role tối thiểu cho dev chạy app trên Foundry project. |
| **Foundry Project Manager** (cũ: Azure AI Project Manager) | control+data | Quản lý project, build/publish agent, gán Foundry User cho người khác. Chỉ xem được deployment, **KHÔNG** tạo/xoá. |
| **Foundry Account Owner** (cũ: Azure AI Account Owner) | control | Tạo account/project, **tạo deployment**. KHÔNG gọi được model/agent. |
| **Foundry Owner** (cũ: Azure AI Owner) | control+data | Toàn quyền account + project. Admin. |
| **Foundry Agent Consumer** | data | Chỉ gọi/consume agent đã tạo, không sửa project. |
| **Cognitive Services OpenAI User** | data | Gọi inference trên **Azure OpenAI resource riêng** (không phải Foundry project). KHÔNG tạo được deployment. |
| **Cognitive Services OpenAI Contributor** | control+data | Azure OpenAI resource riêng: tạo/sửa deployment + gọi inference. |
| **Cognitive Services User** | data | Gọi data-plane + đọc key cho Foundry Tools (cũ: Azure AI services) ở dạng resource riêng (Vision/Language/Speech/Doc Intelligence/Content Safety). |
| **Cognitive Services Contributor** | control | Tạo/quản lý resource AI riêng lẻ (provider `Microsoft.CognitiveServices`; không phải để gọi inference). |
| **Search Service Contributor** | control | AI Search: quản lý index/indexer/skillset (object), **KHÔNG** đọc nội dung document. |
| **Search Index Data Reader** | data | AI Search: **query** documents trong index (RAG read). |
| **Search Index Data Contributor** | data | AI Search: **ghi/đẩy** documents vào index (ingest). |
| **Storage Blob Data Reader / Contributor** | data | Đọc / ghi blob keyless (nguồn ingest hoặc nơi xuất kết quả). |
| **User Access Administrator** / **Role Based Access Control Administrator** | control | Quyền **gán role** cho principal khác (không phải để dùng dịch vụ). |

## 4. Dễ nhầm

| Cặp dễ nhầm | Phân biệt |
|---|---|
| Managed Identity vs Service Principal | Cả hai `principal_type='ServicePrincipal'`. MI: không secret, chỉ trên Azure. SP: có secret, chạy mọi nơi. |
| System-assigned vs User-assigned MI | System: gắn 1 tài nguyên, xoá theo tài nguyên. User: độc lập, chia sẻ nhiều tài nguyên. |
| Control plane vs Data plane | Tạo deployment = control (actions). Gọi model = data (dataActions). Có quyền control chưa chắc gọi được inference. |
| *Azure AI Developer* vs *Foundry User* | Với Foundry project mới dùng **Foundry User**; đừng chọn Azure AI Developer (chỉ cho Azure ML workspace / hub đời cũ). Cũng tránh role *Cognitive Services …* cho Foundry, trừ *Usages Reader*. |
| *Owner/Contributor* vs *Foundry Owner* | Owner và Contributor chung chung **có kèm quyền đọc Cost Management** (xem billing) ở scope được gán. Foundry Owner cho build + deploy model trong Foundry mà **không** kèm quyền xem billing. |
| Private Endpoint vs Service Endpoint vs IP firewall vs RBAC | **Private Endpoint** cho dịch vụ một IP riêng trong VNet; kết hợp tắt public access thì chỉ VNet vào được. **Service Endpoint** là cách cũ, không có IP riêng, không phải cách được khuyên dùng cho Foundry. **IP firewall** chỉ lọc IP nhưng endpoint vẫn public. **RBAC** là phân quyền (ai được làm gì), hoàn toàn **không chặn mạng**. |
| Conditional Access vs APIM vs Entra External ID | **Entra ID Conditional Access** xét thiết bị, vị trí, rủi ro đăng nhập **trước khi cấp token**. APIM chỉ kiểm tra token đã có, không tự biết thiết bị. Entra External ID dành cho khách hàng/đối tác, không có tín hiệu thiết bị công ty. |

## 5. Exam tips & bẫy

- Đề nói **"app chạy trên Azure, không muốn quản lý secret"** → **Managed Identity** (ưu tiên system-assigned nếu 1 tài nguyên, user-assigned nếu dùng chung).
- Đề nói **"app on-prem / pipeline CI-CD ngoài Azure cần truy cập Azure"** → **Service Principal** (client secret/cert).
- Đề nói **"least privilege để đọc tài liệu cho RAG"** → **Search Index Data Reader** (không phải Search Service Contributor — role đó không đọc được data).
- Gặp lỗi **401/403 khi keyless** → thiếu **data-plane role** đúng cho principal, không phải lỗi code.
- Chọn **scope thấp nhất đủ dùng** (resource > resource group > subscription) — least privilege.
- `PrincipalNotFound` khi tạo role assignment trên principal mới → set `principal_type` (chờ nhân bản Entra).

### Bẫy từ đề practice (xem `review_questions/REVIEW_QUESTIONS.md`)

- **Câu hỏi về mạng thì đáp án phải là control mạng.** Đề yêu cầu Foundry chỉ truy cập được từ một VNet, tắt hết public. Đáp án dễ nhầm là "tắt public access + gán role Cognitive Services OpenAI User cho managed identity", vì nghe rất an toàn. Đáp án đúng là **tắt public access + tạo Private Endpoint trong VNet + Private DNS zone của Foundry**. Lý do: role chỉ quyết định ai được làm gì, không tạo đường mạng nào cho app trong VNet đi vào.
- **Dev cần deploy model nhưng không được xem billing.** Đáp án dễ nhầm là Contributor, vì Contributor tạo được tài nguyên. Đáp án đúng là **Foundry Owner**. Lý do: Owner và Contributor chung chung có kèm quyền đọc Cost Management; Foundry Owner có quyền build và quản lý model mà không kèm quyền đó. Reader thì không deploy được gì.
- **Chặn theo loại thiết bị gọi AI endpoint.** Đáp án đúng là **Microsoft Entra ID Conditional Access**, vì nó xét trạng thái thiết bị trước khi cấp token. APIM có thể kiểm tra token nhưng phải dựa vào Conditional Access mới biết thiết bị; Defender for Cloud Apps chỉ giám sát phiên SaaS.
- **Finance muốn xem chi phí theo từng Foundry project, không làm export riêng.** Đáp án dễ nhầm là "mỗi project một resource group với billing account riêng". Sai, vì billing account ở cấp subscription, không gắn được vào resource group. Đáp án đúng là **gắn cost allocation tag ở cấp Foundry project** rồi xem theo tag trong Cost Management. Tách mỗi project một subscription thì chạy được nhưng quá nặng tay.

Chương: [01 ▶](../01_foundry_setup_and_deployments/_REVIEW.md)

> Tài liệu ôn tập — không phải nguồn chính thức; luôn đối chiếu Microsoft Learn 2026 (tên role/SKU đổi thường xuyên).
