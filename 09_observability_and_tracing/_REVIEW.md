# Review 09 · Observability & Tracing

> OpenTelemetry tracing → Application Insights (token/latency/tool spans); monitoring + online evaluation (groundedness/safety, error analysis). Ôn nhanh + bẫy thi.

`Set up observability` `OpenTelemetry` `Monitoring` `Online Evaluation`

## 1. Tóm tắt

- **Tracing** = ghi từng bước agent thành **span** (chuẩn OpenTelemetry), lưu ở **Application Insights**.
- **Project đã connect App Insights:** prompt agent trên Foundry **không cần code trace** (lab 03). Agent trên máy bạn **vẫn cần code**, nhưng tự lấy connection string từ project (lab 04).
- **Project chưa connect:** agent trên máy bạn cần code và connection string (lab 01).
- Trace cho thấy: **token usage**, **latency breakdown**, các **tool call** / model call, lỗi — để debug & tối ưu.
- **Monitoring** = theo dõi liên tục agent đã deploy (traffic, lỗi, chi phí) trên dashboard Foundry + App Insights.
- **Online (continuous) evaluation** = agent trả lời xong thì Foundry tự chấm, nhờ `EvaluationRule` (lab 02).
- **Offline model eval** (dataset cố định, trước deploy) KHÁC **online agent eval** (traffic thật, sau deploy). Đề thi tách riêng 2 skill này.

## 2. Cú pháp cần nhớ

```python
# TRACE 1: project chưa connect, agent trên máy bạn (lab 01)
configure_azure_monitor(connection_string=connection_string)
enable_instrumentation(enable_sensitive_data=True)   # span bật sẵn; dòng này bật ghi nội dung chat

# TRACE 2: project đã connect, agent trên Foundry (lab 03): không có code

# TRACE 3: project đã connect, agent trên máy bạn (lab 04)
await client.configure_azure_monitor()               # tự lấy connection string từ project

# ONLINE EVALUATION (lab 02)
project_client.evaluation_rules.create_or_update(id=..., evaluation_rule=EvaluationRule(
    action=ContinuousEvaluationRuleAction(eval_id=evaluation.id, max_hourly_runs=100),
    event_type=EvaluationRuleEventType.RESPONSE_COMPLETED,
    filter=EvaluationRuleFilter(agent_name=agent.name), enabled=True))

# OFFLINE EVALUATION (lab 06)
relevance(query=q, response=r)                       # không nhận context
groundedness(query=q, response=r, context=c)
```

## 3. Dễ nhầm với service khác

| Cặp dễ nhầm | Phân biệt |
|---|---|
| Offline model eval vs Online agent eval | Offline = dataset cố định, chạy **trước deploy** để chọn model/prompt. Online = chấm **traffic thật đang chạy** (sau deploy) + error analysis hành vi agent. |
| Tracing vs Monitoring vs Evaluation | Tracing = **ghi chi tiết 1 lần chạy** (span). Monitoring = **theo dõi liên tục** số liệu tổng hợp (traffic/lỗi/chi phí). Evaluation = **chấm chất lượng** output (groundedness/safety). |
| Application Insights vs Azure Monitor | Azure Monitor = nền tảng; Application Insights = thành phần APM nhận telemetry. `configure_azure_monitor` đẩy OpenTelemetry vào App Insights. |
| GroundednessEvaluator vs Content Safety | Groundedness = output có **bám vào context/bịa** không (chất lượng RAG). Content Safety = nội dung **độc hại** (Hate/Violence...). Khác mục đích. |
| Span vs metric | Span = 1 đơn vị công việc có thời gian + thuộc tính (tool call, model call). Metric = số đo tổng hợp (count/latency trung bình). |

## 4. Exam tips & bẫy

- Đề nói **"xem token/latency/tool call của từng lần agent chạy"** → **OpenTelemetry tracing** + `configure_azure_monitor` → Application Insights.
- Đề nói **"tự chấm câu trả lời thật ngay khi agent trả lời xong"** → **continuous evaluation** (`RESPONSE_COMPLETED`).
- Đề nói **"kiểm tra có bịa không"** → **groundedness**.
- Đề nói **"so sánh model/prompt trên bộ test cố định trước khi deploy"** → **offline evaluation** (không phải online).
- Đề nói **"theo dõi liên tục agent production (traffic/lỗi/chi phí)"** → **monitoring** dashboard, không chỉ tracing 1 lần.
- Groundedness **thấp** = dấu hiệu hallucination → cần điều tra prompt/RAG, không phải lỗi hạ tầng.
- **APPLICATIONINSIGHTS_CONNECTION_STRING** chỉ cần khi app tự gửi trace mà không lấy chuỗi từ project.
- Tracing dùng chuẩn mở **OpenTelemetry** (không phải logging tự chế) → tương thích công cụ APM khác.

### Bẫy từ đề practice (xem `review_questions/REVIEW_QUESTIONS.md`)

- **Chậm ở span nào thì sửa ở đó.** Đề cho P95 latency tăng vọt thỉnh thoảng; trace cho thấy bước vector search thường 200 ms nhưng có lúc 3 giây. Đáp án dễ nhầm là "model provider bị outage". Sai, vì outage làm call **lỗi**, không làm call **chậm**, và chỗ chậm cũng không phải bước gọi model. Đáp án đúng là **xem lại scale của AI Search (replica và partition)**. Số chiều vector làm chậm **đều đặn** chứ không chậm **thỉnh thoảng**; throttling ở model thì làm chậm bước LLM chứ không phải bước search.
- **Chứng minh với cơ quan quản lý là model không phân biệt giới tính, dù model không nhận giới tính làm input.** Đáp án đúng là **demographic parity trên output của model**: so tỉ lệ được duyệt giữa các nhóm, nhờ vậy lộ ra biến proxy (vd mã bưu chính tương quan với giới tính). Đáp án dễ nhầm là equalized odds, nhưng nó so tỉ lệ **lỗi** (TPR/FPR) và cần nhãn đúng. Individual fairness chỉ so từng cặp người giống nhau, không chứng minh được ở cấp nhóm. Kiểm tra dữ liệu train cân bằng cũng không chứng minh được hành vi của model.
- **Chính sách bắt buộc mọi câu trả lời phải có confidence score, mà model không tự sinh ra.** Đáp án đúng là **dùng một model nhỏ riêng làm evaluator, chấm điểm sau khi sinh** (giống cách `RelevanceEvaluator` / `GroundednessEvaluator` ở lab 06 trả về con số). Nhờ model tự nói "tôi chắc chắn" thì không ra con số ổn định. Điểm của Content Safety đo mức **độc hại**, không đo câu trả lời **đúng hay sai**. Cho người dùng chấm thì điểm có sau khi đã trả lời, không đi kèm câu trả lời.

| Thước đo fairness | Đo cái gì | Khi nào chọn |
|---|---|---|
| **Demographic parity** | Tỉ lệ kết quả (vd được duyệt) có bằng nhau giữa các nhóm không. | Cơ quan quản lý hỏi về disparate impact, hoặc nghi có biến proxy. |
| **Equalized odds** | Tỉ lệ đúng/sai (TPR, FPR) có bằng nhau giữa các nhóm không. | Quan tâm lỗi của model có công bằng không, và có sẵn nhãn đúng. |
| **Individual fairness** | Hai người giống nhau có nhận điểm giống nhau không. | Kiểm tra tính nhất quán theo từng người, không phải theo nhóm. |

Chương: [◀ 08](../08_information_extraction/_REVIEW.md)

> Tài liệu ôn tập — không phải nguồn chính thức; luôn đối chiếu Microsoft Learn 2026 (API evaluation/monitoring còn đổi).
