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

Chương: [◀ 08](../08_information_extraction/_REVIEW.md)

> Tài liệu ôn tập — không phải nguồn chính thức; luôn đối chiếu Microsoft Learn 2026 (API evaluation/monitoring còn đổi).
