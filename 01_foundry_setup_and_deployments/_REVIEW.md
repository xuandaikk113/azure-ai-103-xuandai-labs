# Review 01 · Foundry Setup & Deployments

> Xác thực (key và keyless), tạo deployment, chọn SKU/loại deployment, quota và rate limit, PTU, vòng đời model, chọn model (router, leaderboard), guardrail/content filter, fine-tune, project và connection. Ôn nhanh + bẫy thi + case study.

`Plan & manage (25–30%)` `Deployments & SKU` `Quota` `Guardrails` `Fine-tune` `Connections`

## 0. Từ viết tắt

> Các từ viết tắt gặp trong chương này và trong quiz. Thi hay viết tắt, nên phải đọc ra được nghĩa.

| Viết tắt | Viết đầy đủ | Nghĩa ngắn |
|---|---|---|
| **AML** | Azure Machine Learning | nền tảng ML cũ hơn Foundry, vẫn dùng cho custom model/compute |
| **APIM** | Azure API Management | cổng API đặt trước model: giới hạn token, đo metric, cân tải |
| **BYO** | Bring Your Own | tự mang tài nguyên của mình (Key Vault, storage, search…) |
| **CMK** | Customer-Managed Key | khoá mã hoá do bạn tự giữ trong Key Vault (ngược với Microsoft-managed key) |
| **CSP** | Cloud Solution Provider | kiểu subscription mua qua đối tác |
| **DPO** | Direct Preference Optimization | fine-tune bằng cặp câu trả lời tốt/xấu |
| **GA** | General Availability | bản chính thức, không còn preview |
| **IAM** | Identity and Access Management | quản lý danh tính và quyền (Access control trên portal) |
| **JSONL** | JSON Lines | mỗi dòng là một object JSON; định dạng dữ liệu fine-tune/evaluation |
| **LLM** | Large Language Model | mô hình ngôn ngữ lớn |
| **MI** | Managed Identity | danh tính do Azure cấp cho tài nguyên, không cần secret |
| **NER** | Named Entity Recognition | nhận diện tên người, nơi chốn, tổ chức… trong câu |
| **OCR** | Optical Character Recognition | đọc chữ trong ảnh/scan |
| **PII** | Personally Identifiable Information | thông tin nhận diện cá nhân: tên, SĐT, email… |
| **PTU** | Provisioned Throughput Unit | mua trước dung lượng xử lý cố định, latency ổn định |
| **RAG** | Retrieval-Augmented Generation | tìm tài liệu trước rồi cho model trả lời dựa trên đó |
| **RFT** | Reinforcement Fine-Tuning | fine-tune bằng grader chấm điểm |
| **RPD** | Requests Per Day | số request mỗi ngày |
| **RPM** | Requests Per Minute | số request mỗi phút |
| **SFT** | Supervised Fine-Tuning | fine-tune bằng cặp hỏi–đáp mẫu |
| **SKU** | Stock Keeping Unit | gói/tier của dịch vụ, vd Basic, Standard |
| **SLA** | Service Level Agreement | cam kết uptime của Microsoft; không SLA = không dùng production |
| **TPM** | Tokens Per Minute | quota token mỗi phút của deployment |
| **VM** | Virtual Machine | máy ảo |

## 1. Tóm tắt

```
Foundry resource (kind AIServices) ── model deployments (dùng chung), policy, network, connection cấp resource
   ├── project A ── agent, file, evaluation, connection cấp project, managed identity riêng
   └── project B
Gọi model:  https://<res>.openai.azure.com/openai/v1/   (OpenAI SDK, cho cả model OpenAI lẫn Llama/Mistral/DeepSeek…)
Gọi project: https://<res>.services.ai.azure.com/api/projects/<project>   (azure-ai-projects)
```

- **Auth:** keyless (`DefaultAzureCredential` + token provider) là best practice; API key chỉ để thử nhanh.
- **Scope token:** Azure OpenAI **/v1** & Foundry Models → `https://ai.azure.com/.default`; AzureOpenAI classic (azure_endpoint + api_version) → `https://cognitiveservices.azure.com/.default`.
- **Deployment = model + loại deployment (SKU) + capacity.** Model "sold by Azure" (OpenAI, DeepSeek, Llama của Microsoft…) và model của đối tác (qua Marketplace) đều deploy vào Foundry resource, gọi qua cùng endpoint /v1.
- **Quota** tính theo **TPM** (token mỗi phút) và **RPM**, theo subscription + region + model + loại deployment. Vượt thì **429**.
- **Guardrail (content filter):** 4 nhóm Hate/Sexual/Violence/Self-harm, mặc định chặn **Medium trở lên**, cộng Prompt Shields; gắn vào **deployment** (hoặc agent).
- **Fine-tune:** đổi trọng số model bằng dữ liệu JSONL; dùng cho **văn phong / định dạng / hành vi**, không thay RAG. Có phí hosting theo giờ.

## 2. Cú pháp cần nhớ

```python
# Keyless cho /v1 (OpenAI SDK):
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
token_provider = get_bearer_token_provider(DefaultAzureCredential(), "https://ai.azure.com/.default")
client = OpenAI(base_url="https://<res>.openai.azure.com/openai/v1/", api_key=token_provider)

# Tạo deployment (control plane) với SKU + capacity:
from azure.mgmt.cognitiveservices import CognitiveServicesManagementClient
mgmt.deployments.begin_create_or_update(rg, account, deployment_name, {
    "sku": {"name": "GlobalStandard", "capacity": 50},        # Standard/GlobalStandard: 1 = 1.000 TPM
    "properties": {"model": {"format": "OpenAI", "name": "gpt-...", "version": "..."},
                   "versionUpgradeOption": "OnceNewDefaultVersionAvailable",
                   "raiPolicyName": "my-guardrail"}})

# Đọc rate limit còn lại và xử lý 429:
raw = client.chat.completions.with_raw_response.create(...)
raw.headers["x-ratelimit-remaining-tokens"]; raw.headers.get("retry-after-ms")
client = OpenAI(..., max_retries=5)   # SDK mặc định retry 2 lần, có backoff

# Content filter trả về:
#   prompt bị chặn  -> HTTP 400, error.code = "content_filter"
#   output bị chặn  -> choices[0].finish_reason == "content_filter"

# Content Safety (API riêng):
result = content_safety_client.analyze_text(AnalyzeTextOptions(text="..."))
for item in result.categories_analysis:  # severity 0/2/4/6 theo 4 category
    ...
```

```bash
# Fine-tune (tóm tắt): upload file JSONL -> tạo job -> deploy model kết quả
#   client.files.create(file=..., purpose="fine-tune")
#   client.fine_tuning.jobs.create(model="gpt-...", training_file=..., method={"type": "supervised"})
```

## 3. Dễ nhầm

| Cặp dễ nhầm | Phân biệt |
|---|---|
| Azure OpenAI endpoint vs Foundry Models endpoint | Cùng OpenAI /v1, cùng scope token `ai.azure.com`. Khác ở **model**: OpenAI hay model khác trong catalog. `azure-ai-inference` đã **retire 2026-08-26**. |
| Content Safety (API riêng) vs Content filter / guardrail | Content Safety = API phân tích text/ảnh độc lập, bạn tự gọi. Guardrail = bộ lọc gắn vào **deployment** hoặc agent, chặn tự động. Sửa bằng code: `mgmt.rai_policies.create_or_update(...)` với `RaiPolicyContentFilter(severity_threshold=..., source=Prompt/Completion)`, rồi gắn qua `raiPolicyName` (lab 01/05). |
| Fine-tune vs RAG vs Prompt engineering | Fine-tune: đổi trọng số (cần JSONL, tốn hosting). RAG: thêm tri thức lúc chạy. Prompt: chỉ đổi chỉ dẫn. Đề hỏi "kiến thức thay đổi thường xuyên" → RAG; "giữ đúng văn phong/định dạng, prompt quá dài" → fine-tune. |
| PTU vs Standard | PTU = capacity giữ riêng, latency ổn định, trả theo giờ. Standard = trả theo token, chia sẻ, có thể 429 khi đông. |
| Quota vs capacity | **Quota** = hạn mức được phép tạo. **Capacity** = phần cứng thật còn trống ở region. Có quota PTU vẫn có thể deploy **thất bại** vì region hết capacity. |
| Batch vs Priority vs Flex | **Batch**: không realtime, trả trong ~24 giờ, rẻ ~50%. **Priority processing**: trả thêm tiền để latency thấp, ổn định (theo `service_tier`). **Flex**: rẻ hơn, chậm hơn, cho việc không gấp. |
| "Low" vs "High" khi chặn nội dung | Có **2 cách gọi ngược nhau**. (1) **Severity threshold** (content filter Azure OpenAI): chọn **Low** = chặn từ mức low trở lên = **chặt nhất**. (2) **Blocking level** (guardrail ở Foundry portal mới): chọn **High** = chặn nhiều nhất, **Low** = chỉ chặn mức high. Mặc định cả hai = chặn **medium + high**. Mẹo: luôn tự hỏi "mức severity nào bị chặn?" rồi đếm. |
| Streaming Default vs Asynchronous Filter | **Default**: gom từng đoạn output, lọc xong mới gửi, chậm hơn một chút. **Asynchronous Filter**: token gửi ngay, lọc chạy nền; tín hiệu kiểm duyệt đến trong khoảng **1.000 ký tự đầu** (`content_filter_offsets`). Chọn bằng `mode` của guardrail. |
| Foundry resource vs Foundry project | **Resource**: ranh giới quản trị — model deployment, policy bảo mật, network, connection dùng chung. **Project**: tách phần phát triển; với **standard agent setup** mỗi project dùng storage riêng, nên file, hội thoại, log agent tách riêng. |
| Traffic split AML vs Foundry | Managed online endpoint của **Azure Machine Learning** có chia traffic theo %. Deployment của **Foundry** **không có**; muốn chia % thì đặt **APIM AI gateway** phía trước. |
| API "Deprecating" vs "Deprecated" | Bẫy tên! Trong API models, `deprecation.inference` = ngày **deprecated**; còn trạng thái "Deprecated" của API lại tương đương **retired** (gọi trả **410 Gone**). |

## 4. Đề thi hỏi gì ở chương này

| Dòng trong study guide AI-103 | Cần biết gì | Xem mục |
|---|---|---|
| *Select and deploy models (OpenAI and non-OpenAI)* | Loại deployment, model sold by Azure vs partner, model router, leaderboard. | 5.1, 5.5 |
| *Manage quotas, scaling, rate limits, and cost footprints* | TPM/RPM, 429, header rate limit, PTU, spillover. | 5.2, 5.3 |
| *Manage model versions and lifecycle* | Giai đoạn, ngày retire, `versionUpgradeOption`. | 5.4 |
| *Configure safety filters, guardrails, and responsible AI* | Category, ngưỡng, Prompt Shields, streaming mode, mã lỗi. | 5.6 |
| *Customize models (fine-tuning)* | SFT/DPO/RFT, loại training, hyperparameter, khi nào fine-tune. | 5.7 |
| *Set up Foundry projects and connections* | Resource vs project, connection, quyền. | 5.8, 9 |

> Đề chủ yếu hỏi tính năng **GA**; preview chỉ ra nếu được dùng phổ biến.

## 5. Từng chủ đề

### 5.1 Loại deployment (SKU)

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| **Global Standard** | Trả theo token, xử lý ở bất kỳ region nào | Mặc định cho production: chatbot, app thông thường. | Quota cao nhất, model mới ra trước ở đây. **Bắt đầu từ đây** nếu không có ràng buộc dữ liệu. |
| **Data Zone Standard** | Trả theo token, xử lý trong US hoặc EU | Công ty EU bắt buộc dữ liệu được xử lý trong EU. | Lưu dữ liệu vẫn ở geography của resource; Data Zone chỉ giới hạn **nơi xử lý**. |
| **Standard** (regional) | Trả theo token, 1 region | Bắt buộc xử lý trong đúng 1 region. | Quota thấp hơn, ít model hơn. |
| **Global / Data Zone / Regional Provisioned (PTU)** | Giữ capacity, trả theo giờ | Tổng đài AI chạy 24/7, cần latency ổn định. | Throughput bảo đảm; mua reservation để rẻ hơn (chương 00). |
| **Global Batch / Data Zone Batch** | Job bất đồng bộ | Phân loại 2 triệu email cũ qua đêm. | Rẻ ~50%, xong trong **24 giờ**, quota batch tách riêng khỏi online. |
| **Developer** | Test model fine-tuned | Thử nhanh model vừa fine-tune trước khi lên production. | Không SLA, tự xoá sau **24 giờ**, không phí hosting. |
| **Priority processing** *(preview)* | Global Standard / Data Zone Standard US + `service_tier="priority"` | Lúc cao điểm vẫn cần latency thấp mà không mua PTU. | Trả thêm theo token. Tăng tải quá **50% trong 15 phút** thì có thể bị hạ xuống mức thường. |
| **Model sold by Azure** vs **partner/community** | Cách mua | Dùng Llama, DeepSeek (sold by Azure) hay model của đối tác. | Partner đi qua **Azure Marketplace**: subscription CSP / free không mua được. Cả hai gọi qua endpoint /v1. |
| **Managed compute** | Host trên VM riêng (theo giờ) | Model open trong catalog không có bản serverless. | Tự lo scale, không trả theo token. |

### 5.2 Quota & rate limit

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| TPM / RPM | Hạn mức mỗi deployment | Đặt capacity cho chatbot nội bộ. | `capacity: 1` = **1.000 TPM**. RPM tính theo TPM với tỉ lệ khác nhau theo model (model chat cũ: 6 RPM mỗi 1.000 TPM). RPM được kiểm tra trong cửa sổ **1–10 giây**, nên dồn request trong 1 giây vẫn có thể 429. |
| Quota tier | Hạng quota của subscription | Subscription dùng nhiều được nâng quota tự động. | Có các tier 0–6; tier cao hơn khi dùng nhiều hơn. Xem quota cần **Cognitive Services Usages Reader**. |
| Header rate limit | Đọc phần còn lại | App tự giảm tốc trước khi bị 429. | `x-ratelimit-remaining-tokens`, `x-ratelimit-remaining-requests`, `retry-after-ms`. SDK OpenAI mặc định **retry 2 lần** với backoff. |
| HTTP 429 | 3 loại | Debug lỗi 429. | (1) vượt TPM/RPM của deployment; (2) PTU đã dùng hết 100%; (3) hệ thống quá tải. Xử lý: retry + backoff, tăng quota, tách deployment, spillover. |
| Giới hạn cứng | Số lượng | Lên kế hoạch nhiều team. | Khoảng **30 resource / region / subscription**, **32 deployment / resource** (kiểm tra lại trang quotas & limits). |

### 5.3 PTU

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| PTU deployment | Capacity giữ riêng | Tải lớn, đều, cần latency ổn định. | **Quota PTU ≠ capacity**: có quota vẫn có thể deploy thất bại nếu region hết chỗ. Dùng capacity API / portal để tìm region còn trống. |
| Spillover | Tràn sang Standard | Cao điểm vượt PTU nhưng không muốn trả lỗi. | Khi PTU đầy (429), request tự chuyển sang 1 deployment Standard. Bật theo deployment hoặc theo request bằng header `x-ms-spillover-deployment`. |
| Deployment riêng cho mỗi project | Bảo đảm phần cho từng team | 3 team dùng chung 1 PTU, 1 team chiếm hết. | PTU gắn với **deployment**; muốn bảo đảm cho từng team thì tách deployment. |

### 5.4 Vòng đời model

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| Giai đoạn | Preview → GA → Deprecated → Retired | Biết khi nào phải đổi model. | Retired thì gọi trả **410 Gone**. GA được giữ ít nhất **18 tháng** (một số model đối tác như Anthropic, DeepSeek, Mistral: 12 tháng). Có thông báo trước khi retire. |
| `versionUpgradeOption` | `OnceNewDefaultVersionAvailable` / `OnceCurrentVersionExpired` / `NoAutoUpgrade` | Production không muốn model tự đổi phiên bản. | Mặc định (để trống) = `OnceCurrentVersionExpired`. `NoAutoUpgrade`: phiên bản hết hạn thì deployment **ngừng chạy**. Deployment **Provisioned không tự nâng cấp**. |
| Lên kế hoạch nâng cấp | Test bản mới trước | Đổi sang model mới không làm hỏng app. | Tạo deployment mới với bản mới, chạy evaluation (chương 09), rồi mới chuyển traffic. |

### 5.5 Chọn model

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| **Model router** | Một deployment tự chọn model | Câu hỏi dễ thì dùng model rẻ, câu khó thì dùng model mạnh. | GA. Chế độ **Balanced** (mặc định) / Quality / Cost; có thể giới hạn danh sách model. Context window = **model nhỏ nhất** trong nhóm. |
| **Model leaderboard** *(preview)* | So sánh model | Chọn model trước khi deploy. | So theo quality, safety, throughput/latency, cost; có biểu đồ đánh đổi (trade-off). |
| Evaluation trên dữ liệu của mình | So sánh thực tế | Leaderboard chung không đủ, cần thử trên dữ liệu công ty. | Chạy evaluation (chương 09) trên 2 deployment rồi so điểm. |

### 5.6 Guardrail / content filter

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| 4 nhóm tác hại | Hate, Sexual, Violence, Self-harm | Chatbot khách hàng cần chặn nội dung độc hại. | Mặc định (**DefaultV2**) chặn **Medium** trở lên ở cả prompt và output. Severity text 0–7 (hiển thị 0/2/4/6). Severity 0 không bao giờ bị chặn. |
| Ngưỡng chặn | Low / Medium / High | App cho trẻ em cần chặn chặt. | Xem bẫy "Low vs High" ở mục 3: **severity threshold Low** = chặt nhất; **blocking level High** = chặt nhất. Tắt hẳn hoặc chỉ annotate cho output cần **xin phép** Microsoft. |
| Prompt Shields | User prompt attack (jailbreak) + Document attack (indirect) | Chống jailbreak; chống lệnh giấu trong tài liệu RAG. | Jailbreak bật mặc định. **Document attack** (lệnh ẩn trong email/tài liệu) **không bật mặc định**: phải bật. |
| Protected material | Text / code | Không trả nguyên văn lời bài hát, code có bản quyền. | Bật trên output. |
| Groundedness detection *(preview)* | Phát hiện bịa | Kiểm tra câu trả lời RAG có đúng nguồn. | Sẽ retire **2027-04-30**. |
| Mã lỗi | Prompt vs output | App phải báo lỗi đúng cho người dùng. | Prompt bị chặn → **HTTP 400** `content_filter`. Output bị chặn → **200** nhưng `finish_reason: "content_filter"`. |
| Blocklist | Danh sách từ tự định nghĩa | Chặn tên đối thủ, từ nội bộ. | Gắn vào guardrail cùng 4 nhóm. |

### 5.7 Fine-tuning

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| **SFT** (supervised) | Cặp hỏi–đáp mẫu | Bot trả lời đúng văn phong công ty, đúng định dạng JSON. | Phổ biến nhất. Dữ liệu JSONL dạng chat. |
| **DPO** | Cặp câu trả lời tốt/xấu | Dạy model thích câu trả lời ngắn, lịch sự hơn. | Học từ sở thích (preference). |
| **RFT** (reinforcement) | Có grader chấm điểm | Model lập luận (o-series) cho bài toán có đáp án kiểm được. | Chỉ cho model reasoning được hỗ trợ. |
| **Distillation** | Model lớn dạy model nhỏ | Dùng output của model lớn để train model nhỏ, rẻ hơn. | Dùng stored completions + evaluation. |
| Loại training | Standard / Data Zone / Global / Developer | Global rẻ hơn nhưng dữ liệu có thể xử lý ở region khác. | Chọn theo yêu cầu nơi xử lý dữ liệu. |
| Hyperparameter | `n_epochs`, `batch_size`, `learning_rate_multiplier` | Model học chưa đủ hoặc học vẹt. | Để mặc định trước; tăng epoch nếu chưa học đủ, giảm nếu overfit. |
| Giới hạn & phí | Job, file, hosting | Lên kế hoạch chi phí. | Tối đa **3 job** cùng lúc; file train tối đa **512 MB**. Deployment fine-tuned tính **phí hosting theo giờ** dù không gọi. *(Chưa chắc: quy tắc tự xoá deployment fine-tuned không dùng sau 15 ngày chưa thấy trong tài liệu mới.)* |

### 5.8 Project & connection

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| **Default project** | Project đầu tiên của resource | Cần Batch, fine-tuning, stored completions. | Chỉ **default project** hỗ trợ một số tính năng này. |
| `allowProjectManagement` | Cho phép tạo project | Resource tạo cũ không tạo project được. | Phải bật **lúc tạo** resource. Mỗi project có **managed identity riêng**. |
| Connection cấp resource vs project | Dùng chung hay riêng | AI Search dùng chung cho mọi project; storage riêng cho 1 project. | Tối đa khoảng **120 connection**. Tạo connection cấp resource cần Foundry Account Owner / Owner / Contributor. **Foundry User dùng được connection nhưng không tạo được.** |
| Connection key vs Entra ID | Cách xác thực tới đích | Storage cấm key. | Entra ID: MI của Foundry/project cần role trên **đích** (mục 9). |

## 6. ⚠️ Bẫy đề thi

### 6.1 Chọn cách làm

- Đề nói **"latency ổn định, throughput đảm bảo, lưu lượng lớn"** → **Provisioned (PTU)**.
- Đề nói **"xử lý hàng loạt offline, tiết kiệm chi phí"** → **Batch**.
- Đề nói **"data phải được xử lý trong EU/US"** → **Data Zone** Standard/Provisioned.
- Đề nói **"không có ràng buộc, muốn quota cao, model mới"** → **Global Standard**.
- Đề nói **"deploy model Llama/Mistral/DeepSeek"** → deploy vào Foundry (serverless), gọi qua OpenAI /v1. Không dùng `azure-ai-inference`.
- Đề nói **"không hard-code secret"** → keyless `DefaultAzureCredential` + role data-plane.
- Đề nói **"PTU đầy lúc cao điểm, không muốn trả lỗi"** → **spillover** sang deployment Standard.
- Đề nói **"câu dễ dùng model rẻ, câu khó dùng model mạnh, tự động"** → **model router**.
- Đề nói **"production không được tự đổi phiên bản model"** → `versionUpgradeOption = NoAutoUpgrade` (và tự lo nâng cấp trước ngày retire).
- Đề nói **"chặn lệnh độc giấu trong tài liệu/email đưa vào RAG"** → bật **Prompt Shields – document attack** (không bật sẵn).
- Đề nói **"kiến thức đổi hằng tuần"** → RAG, **không** fine-tune.

### 6.2 Chọn option

- **"Low" hay "High" là chặt nhất?** Đề viết **severity threshold** → **Low** chặt nhất (chặn low, medium, high). Đề viết **blocking level** → **High** chặt nhất. Đếm xem mức severity nào bị chặn là ra.
- **Severity 0 không bao giờ bị chặn**, chỉ annotate.
- **Prompt bị chặn = HTTP 400; output bị chặn = finish_reason `content_filter`.**
- **Quota không phải capacity**: có quota PTU vẫn có thể deploy lỗi.
- **Owner/Contributor vẫn 403 khi đọc data** → cần role data-plane.
- **Developer tier** tự xoá sau 24 giờ, không SLA → không dùng cho production.
- **Model router**: context window bằng model nhỏ nhất trong nhóm.

### 6.3 Bẫy từ đề practice (xem `review_questions/REVIEW_QUESTIONS.md`)

- **Streaming từng token mà vẫn cần Content Safety.** Đáp án sai hay gặp: chấm cả câu trả lời sau khi stream xong (mất ý nghĩa an toàn), hoặc chấm từng token trước khi gửi (lại chậm như không stream). Đáp án đúng là **Asynchronous Filter streaming mode**: token đi ngay, lọc chạy nền, tín hiệu kiểm duyệt có trong khoảng 1.000 ký tự đầu.
- **Ba project dùng chung một deployment PTU, project A chiếm hết.** Đề muốn mỗi project có mức tối thiểu được bảo đảm. Đáp án dễ nhầm là tăng PTU của deployment chung, nhưng Foundry không tự chia đều cho các project. Đáp án đúng là **mỗi project một deployment PTU riêng**, vì PTU gắn với **deployment**. Azure Policy hay lời dặn "tiết kiệm token" trong system prompt đều không giới hạn được throughput.
- **Canary: đưa model fine-tuned mới vào 5% traffic thật.** Đáp án dễ nhầm là "traffic split giữa 2 deployment trên cùng endpoint Foundry"; đó là tính năng của AML online endpoint, Foundry không có. Đáp án đúng là **APIM làm AI gateway với weighted backend pool** trỏ vào 2 deployment. Traffic Manager và Front Door dùng để chia theo vùng hoặc theo bản, không dành cho canary theo % trên cùng resource.
- **Hai dự án dùng chung tenant, model, yêu cầu tuân thủ, nhưng cần storage và log riêng.** Đáp án đúng là **một Foundry resource, hai project**, mỗi project dùng **standard agent setup** với storage riêng, log chẩn đoán đẩy riêng theo project. Tạo hai Foundry resource thì phải lặp lại deployment và cấu hình tuân thủ. Gom chung một project rồi đặt tên phân biệt thì không tách được storage và log.

**Đợt 02:**

- **P3-9 — Chữ trong ảnh OCR cố đổi lệnh agent.** Phát hiện bằng **Prompt Shields (document attack)**. Đề đòi "không cho tới model" và "giữ bản gốc cho người quyết định" nên chọn **chặn trước khi gọi model + quarantine cho người duyệt**. "Allow and validate output" là mồi, vì vẫn để payload đi vào model.
- **P3-15 — Chấm cả prompt, ảnh và chữ trong ảnh.** Đúng là **Content Safety multimodal**. Prompt Shields chỉ tìm tấn công; groundedness và protected material không chấm độc hại.
- **P3-24 — Tránh nội dung giáo dục không phù hợp.** Đúng là **Content Safety**. "Train a custom model" là mồi: tốn kém mà không bảo đảm chặn được.
- **P3-27 — Tục tĩu, hate speech + mẫu riêng.** Đúng là **blocklist** (từ cụ thể) + **custom categories** (mẫu riêng). CMK là mã hoá, không lọc nội dung.
- **P3-21 — On-prem, GPU 8 GB, mạng chập chờn.** Đúng là **Foundry Local + Phi-4-mini-reasoning** (chat completions được, vừa 8 GB). ⚠ *Đã sửa 2026-12-08 theo lời giải Microsoft:* Mistral-7B-Instruct **vượt quá** bộ nhớ GPU. Model trên cloud vi phạm yêu cầu on-prem.
- **P3-45 — Model KHÔNG hỗ trợ tool calling.** Mình chọn gpt-4o cho cả hai (sai: gpt-4o **có** tool calling). Đúng: text 250K token → **Codestral-2501** (context ~262K, không tool calling); text + ảnh + audio → **Phi-4-multimodal-instruct**. Đọc model card theo 3 cột: context, modality, tool calling.
- **P3-48 — Model router chỉ dùng model đã duyệt mà vẫn failover.** Mình chọn "all supported models" (sai: có thể định tuyến sang model chưa duyệt). Đúng là **custom subset ≥ 2 model đã duyệt**; subset 1 model thì mất failover.
- **P4-12 — Dùng connection của project mà không hard-code.** Đúng là **lấy connection qua SDK** (`project.connections.get(...)`). Chép admin key vào code là mồi.
- **P4-48 — Tính TPM.** (2.000 input + 500 output) × 60 request/phút = **150.000 TPM** (≈ capacity 150). TPM tính **cả input và output**; context window là giới hạn từng request, không phải quota.

## 7. Tình huống → chọn gì

| Chủ đề | Tình huống | Chọn gì | Vì sao |
|---|---|---|---|
| Deployment | Chatbot mới, không có ràng buộc nơi xử lý dữ liệu. | **Global Standard**. | Quota cao nhất, giá tốt, model mới có trước. |
| Deployment | Bệnh viện ở Đức, dữ liệu phải xử lý trong EU. | **Data Zone Standard (EU)**, hoặc Data Zone Provisioned nếu tải lớn. | Giới hạn nơi xử lý trong EU mà vẫn có quota cao hơn regional. |
| Deployment | Tổng đài AI chạy 24/7, latency phải ổn định. | **Provisioned (PTU)** + reservation 1 năm, spillover sang Standard lúc cao điểm. | Capacity giữ riêng; spillover tránh lỗi khi vượt. |
| Deployment | Phân loại 2 triệu tài liệu cũ, không gấp. | **Global Batch**. | Rẻ ~50%, xong trong 24 giờ, không ăn quota online. |
| Quota | App hay bị 429 vào đầu giờ sáng. | Đọc `retry-after-ms` + retry có backoff; tăng TPM; dàn đều request; hoặc tách deployment. | RPM kiểm tra theo cửa sổ vài giây nên dồn tải là bị chặn. |
| Lifecycle | Model đang dùng sẽ retire sau 3 tháng. | Tạo deployment bản mới, chạy evaluation, chuyển traffic trước ngày retire. | Sau ngày retire gọi sẽ trả 410. |
| Lifecycle | Production phải giữ cố định phiên bản model. | `versionUpgradeOption = NoAutoUpgrade` và lịch nâng cấp tay. | Tránh model tự đổi hành vi. |
| Chọn model | Muốn giảm chi phí mà không tự viết logic chọn model. | **Model router**, chế độ **Cost** hoặc Balanced. | Router tự gửi câu dễ tới model rẻ. |
| Safety | Chatbot cho học sinh cần chặn chặt nhất. | Chặn từ mức **low** trở lên cho cả prompt và output (severity threshold **Low** = blocking level **High**), bật Prompt Shields. | Chặn mọi mức trừ an toàn (0). |
| Safety | Agent đọc email khách hàng, sợ lệnh độc giấu trong email. | Bật **Prompt Shields – document attack** (indirect). | Không bật mặc định. |
| Safety | Stream token nhưng vẫn phải lọc. | **Asynchronous Filter** streaming mode. | Không buffer, lọc chạy nền. |
| Fine-tune | Bot phải trả lời đúng giọng thương hiệu, prompt hiện quá dài. | **SFT fine-tune**, test bằng **Developer** deployment, rồi deploy chính. | Đưa văn phong vào trọng số, prompt ngắn hơn. |
| Fine-tune | Muốn model nhỏ, rẻ, làm được như model lớn cho 1 việc hẹp. | **Distillation** từ model lớn. | Dùng output model lớn làm dữ liệu train. |
| Project | 2 team chung model nhưng phải tách dữ liệu, log. | 1 Foundry resource, **2 project**, standard agent setup. | Deployment dùng chung, storage tách riêng. |

## 8. Case study: ghép mọi thứ lại

**Case 1 — Công ty bảo hiểm ở EU dựng nền tảng AI cho 3 team**

1. Một Foundry resource, `allowProjectManagement` bật lúc tạo, 3 project (mỗi team 1), standard agent setup để tách storage.
2. Deployment chung: **Data Zone Standard (EU)** cho chat; **Data Zone Batch** cho xử lý hồ sơ cũ; embedding riêng.
3. Team tổng đài cần latency ổn định → deployment **PTU riêng** cho team đó, spillover sang Data Zone Standard.
4. Guardrail riêng: mặc định Medium; team trẻ em/khách hàng dùng ngưỡng chặt hơn, bật document attack.
5. `versionUpgradeOption = NoAutoUpgrade` cho production; mỗi quý test bản mới bằng evaluation.
6. App dùng keyless, MI của project có role trên Storage/Search đích.

**Case 2 — Startup giảm chi phí**

- Thay 1 model lớn bằng **model router** (Cost mode).
- Việc lặp lại, định dạng cố định → fine-tune model nhỏ (SFT hoặc distillation), thử bằng Developer tier.
- Job báo cáo hằng đêm → Batch.

## 9. Connections & quyền: "địa chỉ nhà + chìa khoá"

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

## 10. Lab nào học gì

| Lab | Học gì |
|---|---|
| `01/01` | API key vs keyless (`DefaultAzureCredential` + token provider, scope đúng). |
| `01/02` | Tạo deployment Standard / Global Standard / PTU bằng code; quyền cần có. |
| `01/03` | Model không phải OpenAI (Llama/Mistral…) gọi qua OpenAI /v1. |
| `01/04` | Xem project, connection, deployment bằng `azure-ai-projects`. |
| `01/05` | Content Safety API + guardrail (RAI policy) gắn vào deployment. |
| `01/06` | Fine-tune: chuẩn bị JSONL, tạo job, deploy model kết quả. |
| `01/07` | Service principal + client secret (khi chạy ngoài Azure). |

Chương: [◀ 00](../00_azure_foundations/_REVIEW.md) [02 ▶](../02_genai_chat_alternatives/_REVIEW.md)

> Tài liệu ôn tập — không phải nguồn chính thức; luôn đối chiếu Microsoft Learn 2026 (SKU/giá/quota đổi thường xuyên). Nguồn chính: learn.microsoft.com/azure/foundry (deployment types, quotas & limits, provisioned throughput, spillover, model retirements, model router, model leaderboards, guardrails/content filtering, fine-tuning, create projects, connections), priority processing.
