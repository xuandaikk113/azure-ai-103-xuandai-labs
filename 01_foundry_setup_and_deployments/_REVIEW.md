# Review 01 · Foundry Setup & Deployments

> Auth (key vs keyless), tạo deployment & các SKU/Deployment Type, content safety, fine-tune. Ôn nhanh + bẫy thi.

`Plan & manage` `Deployments & SKU` `Content Safety` `Fine-tune`

## 1. Tóm tắt

- **Auth:** keyless (`DefaultAzureCredential` + token provider) là best practice; API key chỉ để thử nhanh.
- **Scope token:** Azure OpenAI **/v1** & Foundry Models → `https://ai.azure.com/.default`; AzureOpenAI classic (azure_endpoint + api_version) → `https://cognitiveservices.azure.com/.default`.
- **Deployment:** chọn model + **SKU** (loại hạ tầng/billing) + **capacity**. OpenAI qua Azure OpenAI; non-OpenAI qua Serverless (MaaS).
- **Content Safety:** 4 category (Hate/SelfHarm/Sexual/Violence), severity 0/2/4/6; mặc định chặn Medium+High. RAI policy gắn vào deployment.
- **Fine-tune:** tùy biến model bằng JSONL; khác RAG, khác prompt. Có chi phí hosting riêng.

## 2. Bảng SKU / Deployment Types (Azure OpenAI)

| Loại | Billing | Khi nào chọn |
|---|---|---|
| **Standard** | per-token, regional | Dev/test, lưu lượng thấp, cần data ở 1 region cụ thể. |
| **Global Standard** | per-token, định tuyến toàn cầu | Mặc định cho production per-token: quota/throughput cao nhất, giá thấp nhất. Data có thể xử lý ở region bất kỳ. |
| **Data Zone Standard** | per-token, trong data zone (US/EU) | Cần **data residency** theo vùng (compliance) nhưng vẫn muốn linh hoạt hơn regional. |
| **Provisioned Managed (PTU)** | theo capacity (PTU reserved) | Lưu lượng cao, cần **latency ổn định** & throughput đảm bảo. Trả theo công suất, không theo token. Có bản Global/Data Zone Provisioned. |
| **Batch (Global Batch)** | per-token, ~50% rẻ hơn | Job **offline** khối lượng lớn, chấp nhận trả trong ~24h (không realtime). |
| **Serverless / MaaS** | per-token | Model **non-OpenAI** trong catalog (Llama/Mistral/DeepSeek/Cohere) qua endpoint OpenAI /v1 chung. |
| **Managed Compute** | theo giờ VM | Host model open từ catalog trên VM riêng (toàn quyền, không per-token). |

## 3. Cú pháp cần nhớ

```python
# Keyless cho /v1 (OpenAI SDK):
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
token_provider = get_bearer_token_provider(DefaultAzureCredential(), "https://ai.azure.com/.default")
client = OpenAI(base_url=".../openai/v1/", api_key=token_provider)

# Tạo deployment (control plane) với SKU + capacity:
from azure.mgmt.cognitiveservices import CognitiveServicesManagementClient
mgmt.deployments.begin_create_or_update(rg, account, deployment_name, {
    "sku": {"name": "GlobalStandard", "capacity": 50},
    "properties": {"model": {"format": "OpenAI", "name": "gpt-...", "version": "..."}}})

# Content Safety:
result = content_safety_client.analyze_text(AnalyzeTextOptions(text="..."))
for item in result.categories_analysis:  # severity 0/2/4/6 theo 4 category
    ...
```

## 4. Dễ nhầm với service khác

| Cặp dễ nhầm | Phân biệt |
|---|---|
| Azure OpenAI endpoint vs Foundry Models endpoint | Cùng OpenAI /v1 nhưng: Azure OpenAI = model OpenAI; Foundry Models = catalog non-OpenAI (MaaS). Scope token giống nhau (`ai.azure.com`). |
| Content Safety (SDK riêng) vs Content Filter / RAI policy | Content Safety = API phân tích text/ảnh độc lập. RAI policy = bộ lọc gắn vào **deployment** Azure OpenAI (chặn tự động). Override bằng code: `mgmt.rai_policies.create_or_update(...)` với `RaiPolicyContentFilter(severity_threshold=Low/Medium/High, source=Prompt/Completion)`, rồi gắn qua `deployment.properties.rai_policy_name` (xem lab 01/05). |
| Fine-tune vs RAG vs Prompt engineering | Fine-tune: đổi trọng số (cần JSONL, tốn hosting). RAG: thêm tri thức lúc chạy. Prompt: chỉ đổi chỉ dẫn. Đề hỏi "thêm kiến thức mới thường xuyên" → RAG, không fine-tune. |
| PTU vs Standard | PTU = capacity reserved, latency ổn định. Standard = per-token, co giãn theo quota. |
| Streaming Default vs Asynchronous Filter | **Default**: gom (buffer) từng đoạn output, lọc an toàn xong mới gửi, nên chậm hơn một chút. **Asynchronous Filter**: token gửi ngay, không buffer, việc lọc chạy nền; tín hiệu kiểm duyệt đến trong khoảng **1.000 ký tự đầu**. Chọn bằng `mode` của RAI policy. |
| Foundry resource vs Foundry project | **Resource** là ranh giới quản trị cấp trên: giữ model deployment, policy bảo mật, network, connection **dùng chung**. **Project** là tài nguyên con để tách phần phát triển; với **standard agent setup** mỗi project mang storage riêng (BYO storage), nên file, hội thoại, log của agent tách riêng theo project. |
| Traffic split AML vs Foundry | Managed online endpoint của **Azure Machine Learning** có sẵn chia traffic theo % giữa các deployment. Model deployment của **Foundry** (kiểu Azure OpenAI) **không có** tính năng này; muốn chia % phải đặt **APIM AI gateway** phía trước. |

## 5. Exam tips & bẫy

- Đề nói **"latency ổn định, throughput đảm bảo, lưu lượng lớn"** → **Provisioned Managed (PTU)**.
- Đề nói **"xử lý hàng loạt offline, tiết kiệm chi phí"** → **Batch**.
- Đề nói **"data phải ở trong EU/US"** → **Data Zone** Standard/Provisioned.
- Đề nói **"deploy model Llama/Mistral"** → **Serverless MaaS**, gọi qua OpenAI /v1.
- Đề nói **"không hard-code secret"** → keyless `DefaultAzureCredential` + role data-plane.
- Content Safety: nội dung **severity 0 (safe) không bao giờ bị chặn**, chỉ được annotate. Prompt Shields chống jailbreak (khác 4 category).
- `azure-ai-inference` đã **retire 2026-08-26** → dùng OpenAI SDK /v1. Đề nhắc ChatCompletionsClient = dấu hiệu đáp án cũ.

### Bẫy từ đề practice (xem `review_questions/REVIEW_QUESTIONS.md`)

- **Streaming từng token mà vẫn cần Content Safety.** Đáp án sai hay gặp: chấm cả câu trả lời sau khi stream xong (mất ý nghĩa an toàn), hoặc chấm từng token trước khi gửi (lại chậm như không stream). Đáp án đúng là **Asynchronous Filter streaming mode**: token đi ngay, lọc chạy nền, tín hiệu kiểm duyệt có trong khoảng 1.000 ký tự đầu.
- **Ba project dùng chung một deployment PTU, project A chiếm hết.** Đề muốn mỗi project có mức tối thiểu được bảo đảm. Đáp án dễ nhầm là tăng PTU của deployment chung, nhưng Foundry không tự chia đều cho các project. Đáp án đúng là **mỗi project một deployment PTU riêng**, vì PTU gắn với **deployment**. Azure Policy hay lời dặn "tiết kiệm token" trong system prompt đều không giới hạn được throughput.
- **Canary: đưa model fine-tuned mới vào 5% traffic thật.** Đáp án dễ nhầm là "traffic split giữa 2 deployment trên cùng endpoint Foundry"; đó là tính năng của AML online endpoint, Foundry không có. Đáp án đúng là **APIM làm AI gateway với weighted backend pool** trỏ vào 2 deployment. Traffic Manager và Front Door dùng để chia theo vùng hoặc theo bản, không dành cho canary theo % trên cùng resource.
- **Hai dự án dùng chung tenant, model, yêu cầu tuân thủ, nhưng cần storage và log riêng.** Đáp án đúng là **một Foundry resource, hai project**, mỗi project dùng **standard agent setup** với storage riêng, log chẩn đoán đẩy riêng theo project. Tạo hai Foundry resource thì phải lặp lại deployment và cấu hình tuân thủ. Gom chung một project rồi đặt tên phân biệt thì không tách được storage và log.

## 6. Connections & quyền: "địa chỉ nhà + chìa khoá"

**Foundry resource là trung tâm.** Model deployment nằm sẵn bên trong, nên không cần connection. Mọi resource ngoài (Storage, AI Search, Cosmos DB, App Insights) thì nối bằng **connection tạo ở phía Foundry** (cấp resource thì mọi project dùng chung, cấp project thì chỉ project đó dùng).

```
  Foundry resource / project ──connection (địa chỉ)──► Storage / Search / Cosmos…
                │                                            ▲
                └──── managed identity ──── cần ROLE (chìa) ─┘  ← cấp ở IAM của resource ĐÍCH
```

**Mẹo nhớ:** connection = **địa chỉ nhà**, role = **chìa khoá cửa**. Có địa chỉ mà thiếu chìa thì đứng ngoài cửa (**403**). Có chìa mà thiếu địa chỉ thì không biết đi đâu. **Cần cả hai.**

| | Tạo connection (ở Foundry) | Cấp quyền (ở resource đích → IAM) |
|---|---|---|
| Câu hỏi | "Đi **tới đâu**?" | "**Ai** được vào?" |
| Dropdown liệt kê | Resource đích đúng loại, trong subscription **bạn** xem được. Tenant/sub khác thì nhập tay. | Các **identity** đã bật managed identity (Foundry, VM, Function…), lọc theo loại. **Không** phải "resource cha". |
| Có kiểm tra không? | **Không** kiểm tra quyền: chọn được ≠ dùng được. | **Không** kiểm tra hợp lý: role nào gán cho ai cũng được. |
| Key vs keyless | Key: portal tự lấy hoặc bạn paste vào form. Keyless (Entra ID): chỉ cần endpoint. | Chỉ cần khi keyless. Dùng key thì bỏ qua bước này. |

**Cấp role keyless (portal):** mở resource **đích** → *Access control (IAM)* → *+ Add* → *Add role assignment* → tab Role chọn role data-plane (vd *Storage Blob Data Contributor*) → tab Members chọn *Managed identity* → *Select members* → chọn Foundry project/resource → *Review + assign* → **chờ 5–10 phút** rồi mới test.

**Ai gọi, người đó cần role:** code → Foundry → đích thì **MI của Foundry** cần role trên đích. Code gọi thẳng đích bằng `DefaultAzureCredential()` thì **tài khoản của bạn** cần role (lỗi 403 hay gặp khi chạy local).

⚠ Bẫy: (1) không thấy Foundry trong dropdown IAM → chưa bật **managed identity** (Foundry → *Identity* → System assigned = On). (2) Gán *Owner*/*Contributor* vẫn 403 khi đọc data → đó là role **control plane**; phải dùng role **data-plane** (`... Data Reader/Contributor`).

Chương: [◀ 00](../00_azure_foundations/_REVIEW.md) [02 ▶](../02_genai_chat_alternatives/_REVIEW.md)

> Tài liệu ôn tập — không phải nguồn chính thức; luôn đối chiếu Microsoft Learn 2026 (SKU/giá đổi thường xuyên).
