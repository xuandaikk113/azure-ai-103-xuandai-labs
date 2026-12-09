# Bảng mã lỗi hay gặp khi làm Azure AI / Foundry

> Tra nhanh: thấy mã lỗi → hiểu nghĩa → biết sửa ở đâu. Ưu tiên các lỗi hay ra đề AI-103.

## 1. Mã HTTP (gọi REST / SDK đều trả về)

| Mã | Tên | Nghĩa dễ hiểu | Nguyên nhân hay gặp | Cách xử lý |
|---|---|---|---|---|
| **400** | Bad Request | Bạn gửi request **sai format** | Thiếu tham số, JSON sai, `api-version` sai, vượt context window (`context_length_exceeded`), bị **content filter** chặn prompt (`content_filter`) | Đọc `error.code` trong body; rút ngắn prompt; sửa tham số; xem lại content filter |
| **401** | Unauthorized | **Chưa chứng minh được bạn là ai** | Sai/thiếu API key, token hết hạn, sai **token scope** (vd dùng `cognitiveservices` thay vì `https://ai.azure.com/.default`) | Kiểm tra key / `DefaultAzureCredential` / `az login`; đúng scope |
| **403** | Forbidden | Biết bạn là ai nhưng **không cho phép** | Thiếu **RBAC (Role-Based Access Control) role** (vd `Cognitive Services OpenAI User`, `Azure AI User`), bị chặn bởi **firewall / private endpoint**, tắt local auth (key) | Gán role đúng (chờ vài phút cho role lan ra); mở network / gọi từ VNet |
| **404** | Not Found | **Không tìm thấy** thứ bạn gọi | Sai **deployment name** (nhầm với model name), sai endpoint, sai `api-version`, agent/index/conversation đã xoá | So lại deployment name trong portal; kiểm tra URL endpoint |
| **408** | Request Timeout | Server **chờ lâu quá** rồi bỏ | Mạng chậm, request quá lớn | Retry; giảm kích thước request |
| **409** | Conflict | **Đụng độ trạng thái** | Tạo resource/index trùng tên, đang có thao tác khác chạy trên cùng resource | Đổi tên, đợi thao tác trước xong rồi thử lại |
| **413** | Payload Too Large | **Dữ liệu gửi lên quá to** | File/ảnh/audio vượt giới hạn dịch vụ | Nén / chia nhỏ file |
| **415** | Unsupported Media Type | **Sai loại file / Content-Type** | Gửi định dạng dịch vụ không hỗ trợ (vd audio sai codec) | Đổi định dạng, đặt đúng header `Content-Type` |
| **422** | Unprocessable Entity | Format đúng nhưng **nội dung không xử lý được** | Tham số hợp lệ về cú pháp nhưng sai logic (vd schema không hợp lệ) | Đọc chi tiết lỗi, sửa giá trị |
| **429** | Too Many Requests | **Rate limit** — gọi **quá nhanh / quá nhiều** | Vượt **TPM** (tokens per minute) hoặc **RPM** (requests per minute) của deployment; hết quota | Đọc header **`Retry-After`** rồi đợi; retry với **exponential backoff**; tăng TPM / quota; dùng **Provisioned — PTU (Provisioned Throughput Unit)** hoặc chia tải nhiều deployment/region |
| **500** | Internal Server Error | **Lỗi phía Azure** | Sự cố tạm thời ở service | Retry với backoff; nếu kéo dài → xem Azure Status |
| **502** | Bad Gateway | Cổng trung gian **nhận trả lời lỗi** từ backend | Backend tạm hỏng, proxy/APIM lỗi | Retry |
| **503** | Service Unavailable | Service **đang quá tải / bảo trì** | Model quá tải (hay gặp ở deployment Standard giờ cao điểm) | Retry với backoff; đổi region / deployment |
| **504** | Gateway Timeout | Backend **trả lời quá chậm** | Prompt dài, `max_tokens` lớn, model chậm | Dùng **streaming**; giảm `max_tokens`; tăng timeout client |

### Mẹo nhớ nhanh

- **4xx = lỗi của BẠN** (sửa code / quyền / dữ liệu). **5xx = lỗi của AZURE** (retry).
- **401 vs 403**: 401 = "bạn là ai?" (danh tính). 403 = "biết rồi, nhưng không cho" (quyền / RBAC / network).
- **Nên retry**: `408`, `429`, `500`, `502`, `503`, `504`. **Không nên retry mù**: `400`, `401`, `403`, `404` — retry bao nhiêu cũng vẫn lỗi.
- **404 trên Azure OpenAI** gần như luôn là **sai deployment name**.

## 2. Mã `error.code` trong body (Azure OpenAI / Foundry)

| `error.code` | Đi kèm HTTP | Nghĩa dễ hiểu | Cách xử lý |
|---|---|---|---|
| `content_filter` | 400 (prompt) | **Prompt bị chặn** bởi bộ lọc nội dung (hate / sexual / violence / self-harm, jailbreak — Prompt Shields) | Sửa prompt; chỉnh content filter policy nếu hợp lệ |
| `finish_reason = "content_filter"` | 200 | **Câu trả lời bị cắt** vì output vi phạm filter | Kiểm tra `content_filter_results` trong response |
| `finish_reason = "length"` | 200 | Câu trả lời **bị cắt vì hết `max_tokens`** | Tăng `max_tokens` hoặc rút ngắn prompt |
| `context_length_exceeded` | 400 | Prompt + output **vượt context window** của model | Tóm tắt lịch sử chat, chunk nhỏ hơn, dùng model context lớn hơn |
| `DeploymentNotFound` | 404 | **Không có deployment** tên đó | Kiểm tra deployment name |
| `InvalidAuthenticationToken` / `PermissionDenied` | 401 / 403 | Token sai / thiếu role | Xem dòng 401, 403 ở bảng trên |
| `RateLimitReached` / `rate_limit_exceeded` | 429 | Vượt TPM / RPM | Như 429 ở bảng trên |
| `QuotaExceeded` / `InsufficientQuota` | 429 / 400 khi deploy | **Hết quota** của subscription/region | Xin tăng quota hoặc deploy region khác |

> Lưu ý: `finish_reason` **không phải lỗi HTTP** — request vẫn 200 OK, nhưng output không trọn vẹn. Đề thi hay hỏi chỗ này.

## 3. Trạng thái của response (Responses API + Conversations — Foundry Agent Service)

Các lab gọi agent/model qua `project_client.get_openai_client().responses.create(...)`.
Kết quả là **một response** có trường `status`; lỗi nằm ở `error`, lý do dừng sớm ở `incomplete_details.reason`.

| `status` / trường | Nghĩa dễ hiểu | Cách xử lý |
|---|---|---|
| `completed` | Xong, có output đầy đủ | Đọc `response.output_text` |
| `queued` / `in_progress` | **Đang chờ / đang chạy** — hay gặp khi bật `background=True` | Poll `responses.retrieve(id)` tới khi ra trạng thái cuối |
| `failed` + `error.code` / `error.message` | Lỗi khi chạy (vd model bị **429** giữa chừng, lỗi phía service) | Đọc `error.code`; 429 → tăng TPM / retry; lỗi service → retry |
| `incomplete` + `incomplete_details.reason = "max_output_tokens"` | Output **bị cắt vì hết token** (tính cả reasoning token) | Tăng `max_output_tokens` hoặc giảm reasoning effort |
| `incomplete` + `incomplete_details.reason = "content_filter"` | Output **bị cắt vì content filter** | Xem kết quả filter, sửa prompt / policy |
| `cancelled` | Bị huỷ bằng `responses.cancel(id)` (chỉ với background) | Gửi request mới nếu cần |
| Output có item `type="function_call"` | **Không phải lỗi** — model muốn bạn chạy function tool | Chạy hàm, gửi lại item `function_call_output` (cùng `call_id`) kèm `previous_response_id` hoặc cùng `conversation` |

> API classic (threads/runs, đã thay bằng Conversations + Responses): trạng thái run có `requires_action` (= chờ tool output), `expired` (chờ tool output quá lâu), lỗi ở `last_error`.

## 4. Mã lỗi theo dịch vụ khác (hay gặp trong lab)

| Dịch vụ | Mã / lỗi | Nghĩa dễ hiểu |
|---|---|---|
| Azure AI Search | **207** Multi-Status | Upload document: **một số thành công, một số lỗi** — phải kiểm tra từng item |
| Azure AI Search | **503** khi query | Search unit quá tải → thêm **replica** |
| Azure AI Search | Indexer `warning` / `error` | Skill lỗi (vd vượt giới hạn ký tự, file không đọc được) — xem execution history của indexer |
| Document Intelligence | **202** Accepted | **Không phải lỗi** — phân tích chạy **bất đồng bộ**; poll `Operation-Location` để lấy kết quả |
| Document Intelligence | `InvalidContent` / `InvalidImage` | File hỏng, sai định dạng, quá lớn / quá nhiều trang |
| Speech | `CancellationReason.Error` + `AuthenticationFailure` | Sai key / region của Speech |
| Speech | `ResultReason.NoMatch` | **Không nhận ra tiếng nói** (im lặng, sai ngôn ngữ, audio xấu) |
| Content Safety | **400** `InvalidRequestBody` | Text quá dài hoặc ảnh sai định dạng |

## 5. Retry mẫu (đúng chuẩn cho 429 / 5xx)

```python
# OpenAI SDK đã tự retry 429/5xx (mặc định 2 lần, có backoff) — chỉ cần tăng max_retries
from openai import OpenAI
client = OpenAI(base_url="https://<res>.openai.azure.com/openai/v1/", api_key="...", max_retries=5)
```

> Ý chính khi thi: **429 → đọc `Retry-After` + exponential backoff**; muốn hết 429 lâu dài → **tăng TPM / quota** hoặc chuyển sang **Provisioned Throughput (PTU)**.
