# Review 02 · GenAI Chat Alternatives

> Các cách gọi model: Chat Completions vs Responses API vs model không phải OpenAI, tất cả qua endpoint OpenAI /v1; streaming, structured output, function calling, model reasoning, multimodal, prompt engineering, prompt caching, embeddings. Ôn nhanh + bẫy thi + case study.

`Build gen-AI` `Responses API` `Structured output` `Reasoning` `Multimodal` `Prompt eng.`

## 0. Từ viết tắt

> Các từ viết tắt gặp trong chương này và trong quiz. Thi hay viết tắt, nên phải đọc ra được nghĩa.

| Viết tắt | Viết đầy đủ | Nghĩa ngắn |
|---|---|---|
| **C2PA** | Coalition for Content Provenance and Authenticity | chuẩn Content Credentials đánh dấu ảnh do AI tạo |
| **GA** | General Availability | bản chính thức, không còn preview |
| **GPT** | Generative Pre-trained Transformer | họ model của OpenAI |
| **MCP** | Model Context Protocol | giao thức chuẩn để agent gọi tool bên ngoài |
| **PTU** | Provisioned Throughput Unit | mua trước dung lượng xử lý cố định, latency ổn định |
| **RAG** | Retrieval-Augmented Generation | tìm tài liệu trước rồi cho model trả lời dựa trên đó |
| **REST** | Representational State Transfer | kiểu API gọi qua HTTP |

## 1. Tóm tắt

```
          OpenAI SDK:  OpenAI(base_url="https://<res>.openai.azure.com/openai/v1/", api_key=key | token_provider)
                 │
   ┌─────────────┼──────────────────────────┬────────────────────────┐
chat.completions      responses (khuyên dùng)        embeddings              images
messages[] → choices   instructions + input → output_text   vector               gpt-image-1
stateless              lưu state 30 ngày, tool, agent
   model = TÊN DEPLOYMENT (gpt-..., Llama, Mistral, DeepSeek... đều cùng cách gọi)
```

- **Endpoint /v1** (GA): `https://<res>.openai.azure.com/openai/v1/` (hoặc `<res>.services.ai.azure.com/openai/v1/`). **Không cần `api_version`**. Dùng client `OpenAI()`, không cần `AzureOpenAI()` nữa (client mới tự làm mới token).
- **Keyless:** `get_bearer_token_provider(DefaultAzureCredential(), "https://ai.azure.com/.default")` đưa vào `api_key`. Cần role data-plane (Foundry User, hoặc Cognitive Services OpenAI User trên resource Azure OpenAI riêng).
- **`model` = tên DEPLOYMENT**, không phải tên model gốc.
- **Responses API** là API Microsoft khuyên dùng: gộp Chat Completions + Assistants API (Assistants đã **retire 2026-08-26** → Foundry Agent Service). Có state phía server, tool dựng sẵn, background mode.
- **Structured output:** `json_schema` + `strict: true` ép output đúng schema. Chat dùng `response_format`, Responses dùng `text.format`.
- **Model reasoning** (o-series, gpt-5…): dùng `max_completion_tokens` / `max_output_tokens`, `reasoning_effort`; **không** nhận `temperature`/`top_p`.
- **Prompt engineering** (system message, few-shot, grounding, tham số) là cách tối ưu **rẻ nhất**, làm trước khi nghĩ tới fine-tune.

## 2. Cú pháp cần nhớ

```python
# Client v1 (khuyến nghị) — một client cho cả chat lẫn responses:
from openai import OpenAI
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
token_provider = get_bearer_token_provider(DefaultAzureCredential(), "https://ai.azure.com/.default")
client = OpenAI(base_url="https://<res>.openai.azure.com/openai/v1/", api_key=token_provider)

# (1) Chat Completions — cổ điển, messages[]:
r = client.chat.completions.create(model=deployment,
        messages=[{"role": "system", "content": "..."}, {"role": "user", "content": "..."}])
print(r.choices[0].message.content)

# (2) Responses API — instructions + input, output_text, có id để nối lượt:
resp = client.responses.create(model=deployment, instructions="~ system message", input="câu hỏi")
follow = client.responses.create(model=deployment, input="hỏi tiếp", previous_response_id=resp.id)
client.responses.delete(resp.id)          # xoá dữ liệu đã lưu (mặc định giữ 30 ngày)
job = client.responses.create(model=deployment, input="...", background=True)   # chạy nền, poll sau

# (3) Streaming:
for chunk in client.chat.completions.create(model=deployment, messages=[...], stream=True,
                                            stream_options={"include_usage": True}):
    if chunk.choices and chunk.choices[0].delta.content:      # chunk có thể không có choices
        print(chunk.choices[0].delta.content, end="")
for event in client.responses.create(model=deployment, input="...", stream=True):
    if event.type == "response.output_text.delta": print(event.delta, end="")

# (4) Structured output — strict schema:
#   Chat:      response_format={"type": "json_schema", "json_schema": {"name": "x", "schema": schema, "strict": True}}
#   Responses: text={"format": {"type": "json_schema", "name": "x", "schema": schema, "strict": True}}
#   Gọn nhất:  client.responses.parse(model=..., input=..., text_format=PydanticModel).output_parsed

# (5) Model reasoning:
client.chat.completions.create(model=reasoning_deployment, messages=[...],
        max_completion_tokens=4000, reasoning_effort="low")   # KHÔNG max_tokens, KHÔNG temperature
client.responses.create(model=reasoning_deployment, input="...",
        reasoning={"effort": "medium", "summary": "auto"}, max_output_tokens=4000)

# (6) Model không phải OpenAI — CÙNG /v1, chỉ đổi model; embeddings:
client.chat.completions.create(model="<deployment Llama/Mistral/DeepSeek>", messages=[...])
client.embeddings.create(model=embed_deployment, input="text", dimensions=256)   # rút ngắn vector
```

## 3. Dễ nhầm

| Cặp dễ nhầm | Phân biệt |
|---|---|
| chat.completions vs responses | Completions: `messages[]` → `choices[0].message.content`, stateless, tự gửi lại lịch sử. Responses: `instructions` + `input` → `output_text`, lưu state (`previous_response_id`), có tool dựng sẵn (web search, file search, code interpreter, MCP, image generation), background mode. Đề nói "agentic / nối lượt không gửi lại lịch sử / tool dựng sẵn" → Responses. |
| `OpenAI` + /v1 vs `AzureOpenAI` + `api_version` | /v1 là cách mới, không cần `api_version`, dùng được cho cả model không phải OpenAI. `AzureOpenAI(azure_endpoint, api_version)` là cách classic (lab 02/01 để so sánh). |
| `azure-ai-inference` vs OpenAI SDK | `azure-ai-inference` (`ChatCompletionsClient`) đã **retire 2026-08-26**. Đề nhắc tới nó = đáp án cũ. |
| `json_object` vs `json_schema` strict | `json_object` chỉ bảo đảm "là JSON hợp lệ". `json_schema` + `strict: true` bảo đảm **đúng field, đúng kiểu**. |
| `response_format` vs `text.format` | Chat Completions dùng `response_format`. Responses dùng `text={"format": {...}}`, và `name`/`schema`/`strict` nằm **thẳng trong `format`**. |
| `max_tokens` vs `max_completion_tokens` | Model reasoning **không** nhận `max_tokens` (lỗi 400); dùng `max_completion_tokens` (Chat) hoặc `max_output_tokens` (Responses). Giới hạn này **tính cả token suy luận**. |
| system message vs developer message | Với model reasoning, `developer` = `system`. Không gửi cả hai trong 1 request. |
| `temperature` vs `top_p` | Cả hai chỉnh độ ngẫu nhiên. Microsoft khuyên **chỉ chỉnh 1 trong 2**. Model reasoning không nhận cả hai. |
| Prompt caching vs predicted outputs | **Prompt caching**: phần đầu prompt giống nhau ≥ **1.024 token** thì được giảm giá và nhanh hơn, tự bật. **Predicted outputs**: bạn đưa trước đoạn output gần giống (vd sửa nhẹ một file code) để model trả nhanh hơn; chỉ cho Chat Completions. |
| Prompt engineering vs Fine-tune vs RAG | Prompt: đổi chỉ dẫn, rẻ nhất. Fine-tune: đổi trọng số (văn phong, định dạng). RAG: thêm tri thức lúc chạy. "Kiến thức đổi thường xuyên" → RAG; "đổi giọng văn/định dạng cố định" → prompt trước, fine-tune sau. |
| Điểm tin cậy (confidence) vs điểm Content Safety | Điểm Content Safety đo **mức độc hại**, không đo **câu trả lời đúng hay sai**. Muốn có điểm tin cậy cho mọi câu trả lời → dùng **model/evaluator riêng chấm sau khi sinh**. |

## 4. Đề thi hỏi gì ở chương này

| Dòng trong study guide AI-103 | Cần biết gì | Xem mục |
|---|---|---|
| *Build generative AI apps using Foundry models / Responses API* | Chat vs Responses, /v1, keyless, state, background. | 5.1, 5.2 |
| *Generate structured output and use function calling* | `json_schema` strict, giới hạn schema, `strict` cho tool, `parallel_tool_calls`. | 5.3 |
| *Optimize prompts and model parameters* | System message, few-shot, grounding, temperature, reasoning effort, caching. | 5.4, 5.5 |
| *Work with multimodal input and output* | Ảnh (URL, base64, `detail`), PDF, audio, image generation. | 5.6 |
| *Implement responsible AI* (một phần) | Content filter khi streaming, điểm tin cậy bằng evaluator. | 5.2, 6.3 |

> Đề chủ yếu hỏi tính năng **GA**; preview chỉ ra nếu được dùng phổ biến.

## 5. Từng chủ đề

### 5.1 Chọn API và client

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `OpenAI(base_url=".../openai/v1/")` | Client /v1 | Mọi app mới gọi model trên Foundry. | Không `api_version`. Biến môi trường `OPENAI_BASE_URL` + `OPENAI_API_KEY` cho phép gọi `OpenAI()` không tham số. Tính năng preview bật bằng header hoặc đường dẫn có `alpha`. |
| `AzureOpenAI(azure_endpoint, api_version)` | Classic | Code cũ đang chạy. | Vẫn chạy được. Scope token classic: `https://cognitiveservices.azure.com/.default`. |
| `chat.completions` | Stateless | Chatbot đơn giản, model không phải OpenAI, predicted outputs. | Tự giữ và gửi lại lịch sử. |
| `responses` | Có state + tool | Trợ lý nhiều lượt, cần web search, code interpreter, MCP. | Microsoft khuyên dùng. Là nền của Foundry Agent Service (chương 03). |

### 5.2 Responses API chi tiết

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `previous_response_id` | Nối lượt phía server | Chat nhiều lượt không gửi lại lịch sử. | Dữ liệu lưu **30 ngày** mặc định; `responses.delete(id)` để xoá. |
| `store=False` | Không lưu phía server | Yêu cầu không lưu dữ liệu trên dịch vụ. | Tự giữ lịch sử. Model reasoning: thêm `include=["reasoning.encrypted_content"]` để mang suy luận sang lượt sau. Không dùng `previous_response_id` với response không lưu. |
| `background=True` | Chạy nền | Việc chạy lâu (o3-pro, báo cáo dài), tránh timeout HTTP. | Trả về `queued`, rồi poll. **Bắt buộc `store=True`**. Huỷ được. |
| Tool `web_search` | Tìm web | Trả lời tin tức mới, có trích dẫn URL. | Trả về chú thích `url_citation`. Lọc domain cho phép/chặn. Tính tiền theo lượt tìm Bing; dữ liệu có thể ra ngoài ranh giới tuân thủ Azure; admin chặn được theo subscription. |
| Tool `mcp` | Gọi MCP server | Gọi hệ thống nội bộ qua MCP. | Mặc định **cần duyệt**: model trả `mcp_approval_request`, bạn gửi `mcp_approval_response`. `require_approval: "never"` để bỏ. |
| Tool `code_interpreter` | Chạy Python | Tính toán, vẽ biểu đồ từ file. | Tính tiền theo phút (tối thiểu 5 phút), container hết hạn sau 20 phút không dùng. |
| Tool `image_generation` | Tạo ảnh trong hội thoại | Tạo ảnh minh hoạ trong chat. | Không hỗ trợ sửa ảnh nhiều lượt và streaming. |
| Streaming + content filter | Lọc khi stream | Chat stream từng chữ mà vẫn an toàn. | Mặc định: gom từng đoạn, lọc xong mới gửi. **Asynchronous Filter** (GA): gửi ngay, lọc chạy nền, tín hiệu đến trong ~1.000 ký tự. Bị chặn → `finish_reason: "content_filter"`; token đã sinh trước đó vẫn tính tiền. Lỗi giữa stream Responses: vẫn HTTP 200 nhưng có event `error`. |

### 5.3 Structured output & function calling

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `json_schema` + `strict: true` | Ép đúng schema | Trích thông tin hoá đơn ra JSON cho code xử lý. | **Mọi field phải nằm trong `required`** (field tuỳ chọn dùng kiểu `["string", "null"]`). `additionalProperties: false` ở **mọi object**. Tối đa 100 property, 5 tầng lồng. Root không được là `anyOf`. |
| Từ khoá schema không hỗ trợ | Giới hạn | Muốn ép độ dài chuỗi, khoảng số. | **Không** hỗ trợ `minLength`/`maxLength`/`pattern`/`format`, `minimum`/`maximum`, `minItems`/`maxItems`… → tự kiểm tra trong code. |
| `responses.parse(text_format=Model)` | Pydantic | Python muốn nhận object có kiểu luôn. | Kết quả ở `output_parsed`. Chat: `client.beta.chat.completions.parse(response_format=Model)`. Kiểm tra `refusal` (model từ chối). |
| Function calling `strict: true` | Ép tham số tool đúng schema | Agent gọi API đặt hàng, tham số phải chuẩn. | Structured output **không chạy với parallel function calls** → đặt `parallel_tool_calls=False`. Model o-series không hỗ trợ gọi tool song song. |

### 5.4 Model reasoning

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `reasoning_effort` | none / minimal / low / medium / high… | Bài toán khó cần nghĩ kỹ; câu dễ thì giảm để rẻ, nhanh. | Giá trị hỗ trợ khác nhau theo model. Responses viết `reasoning={"effort": ...}`. |
| Tham số không hỗ trợ | Giới hạn | Code cũ đổi sang model reasoning bị lỗi 400. | Không nhận `temperature`, `top_p`, `presence_penalty`, `frequency_penalty`, `logprobs`, `logit_bias`, **`max_tokens`**. |
| Reasoning summary | Xem tóm tắt suy luận | Cần giải thích vì sao model ra đáp án. | Chỉ có ở Responses: `reasoning={"summary": "auto"}`. Không lấy được chuỗi suy luận gốc. |
| Prompt cho model reasoning | Viết ngắn | Chuyển prompt cũ sang o-series. | Kỹ thuật "chain of thought", few-shot dài **không khuyên dùng** cho model reasoning: nói rõ mục tiêu là đủ. |

### 5.5 Prompt engineering & tối ưu chi phí

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| System message | Vai trò, phạm vi, định dạng | Bot chỉ trả lời về sản phẩm công ty. | Chỉ dẫn rõ đặt **đầu**, nhắc lại ở **cuối** (model ưu tiên phần gần nhất). Cho model "lối thoát": "nếu không có trong tài liệu, trả lời 'không tìm thấy'". |
| Few-shot | Ví dụ mẫu | Ép định dạng câu trả lời. | Đặt ví dụ thành cặp user/assistant sau system message. |
| Grounding | Đưa dữ liệu vào prompt | Giảm bịa. | Yêu cầu trích dẫn nguồn; kết hợp temperature thấp. |
| `temperature` / `top_p` | Độ sáng tạo | Trích thông tin → thấp; viết quảng cáo → cao hơn. | Temperature 0–2. Chỉ chỉnh **một** trong hai. |
| Prompt caching | Giảm giá phần lặp lại | System prompt dài 3.000 token dùng cho mọi request. | Tự bật. Cần ≥ **1.024 token đầu giống hệt nhau** → đặt phần cố định **ở đầu**, phần thay đổi ở cuối. Xem `usage.prompt_tokens_details.cached_tokens`. Cache hết sau 5–10 phút không dùng. Trên PTU, token cache không tốn capacity. |
| Predicted outputs | Trả nhanh khi output gần giống input | Sửa vài dòng trong file code dài. | Chỉ Chat Completions, model gpt-4o/4.1; không dùng chung với tool. Token dự đoán bị bỏ vẫn tính tiền. |

### 5.6 Multimodal & embeddings

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| Ảnh đầu vào | URL hoặc base64 data URL | Hỏi về ảnh hoá đơn, sơ đồ. | `detail`: `low` (rẻ, 512×512), `high` (chi tiết, cắt ô), `auto` (mặc định). Chat: tối đa 10 ảnh / request, 20 MB / ảnh. Cẩn thận **prompt injection giấu trong ảnh**. |
| PDF đầu vào (Responses) | `input_file` | Hỏi đáp trên file PDF mà không dựng RAG. | Gửi base64, `file_id` hoặc URL; tối đa 50 MB; model phải nhận cả text và ảnh. |
| Audio | Model gpt-4o audio / realtime | Hỏi bằng giọng nói. | Chỉ model hỗ trợ audio mới nhận. Hội thoại giọng nói thời gian thực xem chương 07. |
| Tạo ảnh | gpt-image-1 *(limited access)*, DALL-E 3 | Tạo ảnh minh hoạ sản phẩm. | `client.images.generate(...)`. |
| Embeddings | text-embedding-3-small / large | Vector cho RAG (chương 06). | Mặc định 1.536 / 3.072 chiều. `dimensions` để rút ngắn vector (tiết kiệm dung lượng index). Tối đa 8.192 token / input. |

## 6. ⚠️ Bẫy đề thi

### 6.1 Chọn cách làm

- Đề nói **"multi-turn, agentic, không gửi lại lịch sử"** → **Responses API** (`previous_response_id`).
- Đề nói **"in dần từng chữ"** → **streaming** (`stream=True`); thêm "vẫn phải lọc nội dung, không chậm" → **Asynchronous Filter**.
- Đề nói **"output phải đúng schema để code xử lý"** → **`json_schema` strict** (hoặc `responses.parse` + Pydantic). Không phải "dặn model trả JSON" trong prompt, không phải `json_object`.
- Đề nói **"tham số tool phải đúng schema"** → function calling **`strict: true`** + `parallel_tool_calls=False`.
- Đề nói **"gọi Llama/Mistral/DeepSeek"** → OpenAI SDK /v1, chỉ đổi `model`.
- Đề nói **"việc chạy rất lâu, tránh timeout"** → Responses **`background=True`** (cần `store=True`).
- Đề nói **"system prompt dài lặp lại, muốn rẻ hơn"** → **prompt caching**: phần cố định ở đầu, ≥ 1.024 token.
- Đề nói **"giảm bịa"** → grounding + temperature thấp + cho phép trả "không tìm thấy". Không cần fine-tune.
- Đề nói **"mọi câu trả lời phải có điểm tin cậy"** → **evaluator/model riêng chấm sau khi sinh**.

### 6.2 Chọn option

- `model` là tên **deployment**; sai tên hoặc thiếu `/openai/v1/` trong URL → **404**.
- **401** = token sai hoặc sai scope; **403** = thiếu role; **400** = tham số không hỗ trợ hoặc quá dài; **429** = vượt TPM/RPM (đọc `retry-after-ms`).
- Endpoint /v1 scope `https://ai.azure.com/.default`; classic scope `https://cognitiveservices.azure.com/.default`.
- Model reasoning + `max_tokens` hoặc `temperature` → **lỗi 400**.
- Structured output **không** chạy với gọi tool song song.
- `strict: true` bắt mọi field nằm trong `required`; `maxLength`, `pattern` **không** được hỗ trợ.
- Assistants API **đã retire** (2026-08-26) → đáp án có Assistants/threads/runs là cách cũ; chọn Responses hoặc Foundry Agent Service.

### 6.3 Bẫy từ đề practice (xem `review_questions/REVIEW_QUESTIONS.md`)

- **Q36 — Mọi câu trả lời phải kèm điểm tin cậy (confidence score), model không tự có.** Đáp án dễ nhầm: dặn model tự nói "tôi chắc chắn / không chắc" (chỉ là chữ, không phải con số, lúc có lúc không), hoặc lấy điểm của Content Safety (đo độc hại, không đo đúng sai). Hỏi người dùng chấm điểm thì có sau khi đã trả lời. Đáp án đúng là **dùng một model nhỏ riêng chấm câu trả lời sau khi sinh** và gắn điểm số vào mọi câu trả lời.
- **Q3 — Streaming mà vẫn cần Content Safety** (chi tiết ở chương 01): chọn **Asynchronous Filter**.

**Đợt 02:**

- **P3-42 — gpt-image-1: ảnh base64 nằm ở `data[].b64_json`.** Không có mảng `images` hay `imageURL`.

## 7. Tình huống → chọn gì

| Chủ đề | Tình huống | Chọn gì | Vì sao |
|---|---|---|---|
| API | Trợ lý nội bộ nhiều lượt, cần tìm web và chạy Python. | **Responses API** + tool `web_search`, `code_interpreter`. | Có state và tool dựng sẵn; Chat Completions không có. |
| API | App mới phải gọi cả GPT lẫn Llama. | Một client `OpenAI` /v1, đổi `model` theo deployment. | Cùng endpoint, cùng SDK. |
| API | Công ty cấm lưu dữ liệu hội thoại trên dịch vụ. | Responses với `store=False`, tự giữ lịch sử (kèm encrypted reasoning nếu là model reasoning). | Không có gì được lưu 30 ngày phía server. |
| Output | Trích dữ liệu hoá đơn vào database, không được sai field. | `json_schema` strict hoặc `responses.parse` + Pydantic; tự kiểm tra độ dài/khoảng số trong code. | Strict bảo đảm cấu trúc; một số ràng buộc schema không được hỗ trợ. |
| Output | Agent gọi API đặt hàng, tham số hay sai. | Function calling `strict: true`, `parallel_tool_calls=False`. | Ép tham số đúng schema. |
| Reasoning | Chuyển app sang model o-series bị lỗi 400. | Đổi `max_tokens` → `max_completion_tokens`, bỏ `temperature`/`top_p`. | Model reasoning không nhận các tham số cũ. |
| Reasoning | Câu hỏi dễ mà model reasoning trả chậm, đắt. | Giảm `reasoning_effort` (low/minimal), hoặc dùng model router (chương 01). | Ít token suy luận hơn. |
| Chi phí | System prompt 4.000 token gửi kèm mọi request. | Giữ phần cố định ở đầu để hưởng **prompt caching**. | Giảm giá phần token được cache, trả nhanh hơn. |
| Chi phí | Câu trả lời dài, sửa nhẹ từ văn bản có sẵn. | **Predicted outputs** (Chat Completions). | Trả nhanh hơn khi output gần giống. |
| Chất lượng | Bot hay bịa khi không có thông tin. | Grounding + "trả lời 'không tìm thấy' nếu không có" + temperature thấp. | Rẻ hơn fine-tune, sửa tận gốc. |
| Multimodal | Hỏi đáp trên vài file PDF nhỏ, không muốn dựng RAG. | Responses + `input_file`. | Model đọc trực tiếp PDF; nhiều tài liệu lớn thì mới cần RAG. |
| Embeddings | Index vector quá lớn, tốn tiền. | `text-embedding-3-*` với `dimensions` nhỏ hơn. | Vector ngắn hơn, chất lượng giảm ít. |

## 8. Case study: ghép mọi thứ lại

**Case 1 — Trợ lý xử lý hồ sơ bảo hiểm**

1. Client `OpenAI` /v1 keyless, managed identity có role Foundry User.
2. Ảnh/PDF hồ sơ gửi qua Responses (`input_image` / `input_file`), `detail="high"` cho chữ nhỏ.
3. Trích dữ liệu bằng `responses.parse` + Pydantic; code tự kiểm tra số tiền, ngày.
4. Model nhỏ thứ hai chấm độ tin cậy cho từng hồ sơ (Q36); điểm thấp thì chuyển người duyệt.
5. System prompt dài cố định đặt đầu để được cache; temperature thấp.

**Case 2 — Chatbot hỗ trợ khách hàng stream từng chữ**

- Responses + `previous_response_id`, xoá dữ liệu khi khách yêu cầu (`responses.delete`).
- Streaming với **Asynchronous Filter**, app xử lý `finish_reason: "content_filter"` để báo lịch sự.
- Xử lý 429 bằng retry theo `retry-after-ms`.

## 9. Lab nào học gì

| Lab | Học gì |
|---|---|
| `02/01` | Chat Completions kiểu classic (`AzureOpenAI` + `api_version`) để so sánh. |
| `02/02` | Responses API: `instructions`, `input`, `output_text`, nối lượt. |
| `02/03` | Model không phải OpenAI + embeddings qua cùng endpoint /v1. |
| `02/04` | Streaming và structured output `json_schema` strict. |
| `02/05` | Multimodal: ảnh và audio đầu vào. |
| `02/06` | Prompt engineering: system message, few-shot, grounding, tham số. |

Chương: [◀ 01](../01_foundry_setup_and_deployments/_REVIEW.md) [03 ▶](../03_build_and_deploy_agents/_REVIEW.md)

> Tài liệu ôn tập — không phải nguồn chính thức; luôn đối chiếu Microsoft Learn 2026 (API/SDK đổi thường xuyên). Nguồn chính: learn.microsoft.com/azure/foundry/openai (api-version-lifecycle, how-to/responses, structured-outputs, reasoning, gpt-with-vision, prompt-engineering, prompt-caching, predicted-outputs, web-search, embeddings, concepts/content-streaming), agents migrate. Chưa chắc: Conversations API (`conversation=`) trên Azure — có trong API reference nhưng nhiều người báo lỗi, nên dùng `previous_response_id`.
