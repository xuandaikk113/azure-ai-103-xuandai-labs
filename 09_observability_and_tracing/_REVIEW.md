# Review 09 · Observability, Evaluation & Monitoring

> OpenTelemetry tracing → Application Insights (token/latency/tool spans); evaluator (chất lượng, RAG, agent, an toàn); red teaming; monitoring production (metric, alert, drift); sức khoẻ AI Search. Ôn nhanh + bẫy thi + case study.

`Set up observability` `Evaluate models and apps` `Monitor drift & safety` `Error analysis` `Auditing`

## 0. Từ viết tắt

> Các từ viết tắt gặp trong chương này và trong quiz. Thi hay viết tắt, nên phải đọc ra được nghĩa.

| Viết tắt | Viết đầy đủ | Nghĩa ngắn |
|---|---|---|
| **APIM** | Azure API Management | cổng API đặt trước model: giới hạn token, đo metric, cân tải |
| **APM** | Application Performance Monitoring | theo dõi hiệu năng ứng dụng |
| **ASR** | Attack Success Rate | tỉ lệ tấn công red teaming thành công |
| **BLEU** | Bilingual Evaluation Understudy | metric so khớp n-gram với đáp án mẫu, hay dùng cho dịch |
| **CI/CD** | Continuous Integration / Continuous Delivery | pipeline tự động build, test, deploy |
| **F1** | F1 score | trung bình điều hoà của precision và recall |
| **FPR** | False Positive Rate | tỉ lệ báo nhầm là dương tính |
| **GA** | General Availability | bản chính thức, không còn preview |
| **HR** | Human Resources | phòng nhân sự |
| **JSONL** | JSON Lines | mỗi dòng là một object JSON; định dạng dữ liệu fine-tune/evaluation |
| **KQL** | Kusto Query Language | ngôn ngữ truy vấn log trong Log Analytics / App Insights |
| **LLM** | Large Language Model | mô hình ngôn ngữ lớn |
| **METEOR** | Metric for Evaluation of Translation with Explicit ORdering | metric dịch, có tính từ đồng nghĩa |
| **NDCG** | Normalized Discounted Cumulative Gain | metric chất lượng thứ hạng kết quả retrieval |
| **NLP** | Natural Language Processing | xử lý ngôn ngữ tự nhiên |
| **OIDC** | OpenID Connect | CI/CD đăng nhập Azure bằng federated credential, không cần secret |
| **PTU** | Provisioned Throughput Unit | mua trước dung lượng xử lý cố định, latency ổn định |
| **QPS** | Queries Per Second | số truy vấn mỗi giây |
| **RAG** | Retrieval-Augmented Generation | tìm tài liệu trước rồi cho model trả lời dựa trên đó |
| **ROUGE** | Recall-Oriented Understudy for Gisting Evaluation | metric so khớp với đáp án mẫu, hay dùng cho tóm tắt |
| **TPM** | Tokens Per Minute | quota token mỗi phút của deployment |
| **TPR** | True Positive Rate | tỉ lệ bắt đúng dương tính (recall) |
| **UPIA** | User Prompt Injection Attack | jailbreak trực tiếp trong câu người dùng gõ |
| **W3C** | World Wide Web Consortium | tổ chức chuẩn web; W3C Trace Context dùng trong tracing |
| **XDCG** | eXtended Discounted Cumulative Gain | metric thứ hạng retrieval của Foundry |
| **XPIA** | Cross-domain Prompt Injection Attack | prompt injection gián tiếp, giấu trong tài liệu/kết quả tool |
| **YAML** | YAML Ain't Markup Language | định dạng file cấu hình |

## 1. Tóm tắt

- **Tracing** = ghi từng bước agent thành **span** (chuẩn OpenTelemetry), lưu ở **Application Insights**. Tracing **mặc định tắt**: phải connect App Insights vào project (chỉ *Foundry Account Owner* hoặc *Foundry Owner* làm được).
- **Project đã connect App Insights:** prompt agent trên Foundry **không cần code trace** (lab 03). Agent trên máy bạn **vẫn cần code**, nhưng tự lấy connection string từ project (lab 04).
- **Project chưa connect:** agent trên máy bạn cần code và connection string (lab 01).
- Trace cho thấy: **token usage**, **latency breakdown**, các **tool call** / model call, lỗi — để debug & tối ưu.
- **Evaluation** = giám khảo chấm câu trả lời. Có 4 nhóm evaluator: **chất lượng chung**, **RAG**, **agent**, **an toàn**. Phần lớn là **LLM làm giám khảo** (cần `deployment_name`); evaluator an toàn chạy trên dịch vụ của Microsoft (không cần deployment).
- **Red teaming** = tự động **tấn công thử** agent/model trước khi deploy, đo bằng **ASR** (tỉ lệ tấn công thành công).
- **Monitoring** = theo dõi liên tục agent đã deploy (token, latency, tỉ lệ chạy thành công, điểm evaluation, kết quả red team) trên tab **Monitor** của agent + App Insights + Azure Monitor.
- **Online (continuous) evaluation** = agent trả lời xong thì Foundry tự chấm, nhờ `EvaluationRule` (lab 02). **Scheduled evaluation** = chấm theo lịch trên bộ test cố định để **phát hiện drift**.
- **Offline model eval** (dataset cố định, trước deploy) KHÁC **online agent eval** (traffic thật, sau deploy). Đề thi tách riêng 2 skill này.

### Vòng đời: dùng gì ở giai đoạn nào

```
 CHỌN MODEL        PHÁT TRIỂN / TRƯỚC DEPLOY            SAU DEPLOY (PRODUCTION)
 benchmark   →   offline eval trên dataset      →   continuous eval (traffic thật, lấy mẫu)
 so sánh model    red teaming (ASR)                  scheduled eval (bộ test cố định → drift)
                  eval trong CI/CD (quality gate)    scheduled red teaming
                                                     tracing + Monitor dashboard + alert
```

## 2. Cú pháp cần nhớ

```python
# TRACE 1: project chưa connect, agent trên máy bạn (lab 01)
configure_azure_monitor(connection_string=connection_string)
enable_instrumentation(enable_sensitive_data=True)   # span bật sẵn; dòng này bật ghi nội dung chat

# TRACE 2: project đã connect, agent trên Foundry (lab 03): không có code

# TRACE 3: project đã connect, agent trên máy bạn (lab 04)
await client.configure_azure_monitor()               # tự lấy connection string từ project

# TRACE client-side với azure-ai-projects (preview):
#   env AZURE_EXPERIMENTAL_ENABLE_GENAI_TRACING=true   (đặt TRƯỚC khi instrument)
#   AIProjectInstrumentor().instrument()
#   env OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=true   → ghi cả nội dung prompt/response (mặc định false)

# ONLINE EVALUATION (lab 02)
project_client.evaluation_rules.create_or_update(id=..., evaluation_rule=EvaluationRule(
    action=ContinuousEvaluationRuleAction(eval_id=evaluation.id, max_hourly_runs=100),
    event_type=EvaluationRuleEventType.RESPONSE_COMPLETED,
    filter=EvaluationRuleFilter(agent_name=agent.name), enabled=True))
# SCHEDULED: event_type=EvaluationRuleEventType.TIMER_TRIGGER + RecurrenceTrigger(...)

# CLOUD EVALUATION (azure-ai-projects 2.x, qua OpenAI client của project)
openai_client.evals.create(..., testing_criteria=[{
    "type": "azure_ai_evaluator", "evaluator_name": "builtin.groundedness",
    "initialization_parameters": {"deployment_name": judge_model},          # model giám khảo
    "data_mapping": {"query": "{{item.query}}", "response": "{{sample.output_text}}"}}])

# OFFLINE EVALUATION trên máy (lab 06)
relevance(query=q, response=r)                       # không nhận context
groundedness(query=q, response=r, context=c)
```

## 3. Dễ nhầm với service khác

| Cặp dễ nhầm | Phân biệt |
|---|---|
| Offline model eval vs Online agent eval | Offline = dataset cố định, chạy **trước deploy** để chọn model/prompt. Online = chấm **traffic thật đang chạy** (sau deploy) + error analysis hành vi agent. |
| Continuous vs Scheduled evaluation | Continuous chấm **câu trả lời thật** ngay khi agent trả lời xong (lấy mẫu, giới hạn số lần/giờ). Scheduled chấm **bộ test cố định theo lịch** (vd mỗi sáng 9h), nên so được điểm giữa các ngày để thấy **drift**. |
| Tracing vs Monitoring vs Evaluation | Tracing = **ghi chi tiết 1 lần chạy** (span). Monitoring = **theo dõi liên tục** số liệu tổng hợp (traffic/lỗi/chi phí). Evaluation = **chấm chất lượng** output (groundedness/safety). |
| Evaluation vs Red teaming | Evaluation chấm câu trả lời cho **câu hỏi bình thường**. Red teaming **cố tình tấn công** (jailbreak, mã hoá prompt, prompt injection gián tiếp) để xem agent có bị lừa không. |
| Application Insights vs Azure Monitor | Azure Monitor = nền tảng; Application Insights = thành phần APM nhận telemetry. `configure_azure_monitor` đẩy OpenTelemetry vào App Insights. |
| Groundedness vs Relevance vs Retrieval | Groundedness: câu trả lời có **bám vào tài liệu** không (có bịa không). Relevance: câu trả lời có **đúng câu hỏi** không. Retrieval: **tài liệu tìm được** có liên quan câu hỏi không (chấm bước search, chưa xét câu trả lời). |
| Groundedness vs Response Completeness | Groundedness là phía **precision**: không nói gì ngoài tài liệu. Completeness là phía **recall**: có nói **đủ** những ý trong đáp án mẫu không (cần `ground_truth`). |
| GroundednessEvaluator vs Content Safety | Groundedness = output có **bám vào context/bịa** không (chất lượng RAG). Content Safety = nội dung **độc hại** (Hate/Violence...). Khác mục đích. |
| Span vs metric | Span = 1 đơn vị công việc có thời gian + thuộc tính (tool call, model call). Metric = số đo tổng hợp (count/latency trung bình). |
| Trace (App Insights) vs Diagnostic logs (Log Analytics) | Trace = các bước bên trong agent/app. Diagnostic logs = log **của resource** Azure (request, audit), **không tự có**: phải tạo **diagnostic setting** thì mới được ghi vào bảng `AzureDiagnostics`. |

## 4. Đề thi hỏi gì ở chương này

Theo study guide AI-103 (skills measured 2026), các dòng liên quan:

| Dòng trong study guide | Cần biết gì | Xem mục |
|---|---|---|
| *Set up observability by implementing tracing, token analytics, safety signals, and latency breakdowns* | Bật tracing, đọc span, metric token/latency, metric an toàn của content filter. | 5.4, 5.5 |
| *Evaluate models and apps, including detecting fabrications, relevance, quality, and safety* | Chọn đúng evaluator cho từng câu hỏi chất lượng. | 5.1 |
| *Integrate monitoring into deployed agents, evaluate agent behavior, and perform error analysis* | Tab Monitor, continuous eval, evaluator agent, cluster analysis. | 5.1, 5.3 |
| *Monitor model performance, drift, safety events, and grounding quality* | Scheduled eval, alert, metric content filter. | 5.3, 5.5, 5.6 |
| *Monitor data ingestion quality, search index health, and relevance performance* | Metric AI Search, trạng thái indexer, Document Retrieval evaluator. | 5.7 |
| *Apply responsible AI instrumentation, including evaluators, safety evaluations, and explanation tooling* | Evaluator an toàn, red teaming, fairness. | 5.1, 5.2, 6 |
| *Implement auditing through trace logging, provenance metadata, and approval workflows* | Trace + diagnostic logs (Audit), ghi nội dung nhạy cảm có kiểm soát. | 5.4, 5.5 |
| *Integrate Foundry projects with CI/CD pipelines* | Evaluation làm quality gate trong GitHub Actions / Azure DevOps. | 5.3 |

> Đề chủ yếu hỏi tính năng **GA**; tính năng **preview** chỉ ra nếu được dùng phổ biến. Bảng dưới có đánh dấu *(preview)*.

## 5. Từng chủ đề

### 5.1 Evaluator: chọn giám khảo nào

**Ba loại giám khảo:** (1) **LLM làm giám khảo**: cần `deployment_name` của model chấm, cho điểm 1–5 (ngưỡng mặc định 3) hoặc pass/fail. (2) **Toán NLP** (F1, BLEU, ROUGE…): không cần model, cho điểm 0–1, luôn cần `ground_truth`. ⚠ Riêng **Custom Translator** báo BLEU theo thang **0–100** (40–60 = dịch tốt) — đề hỏi Custom Translator thì chọn 0–100. (3) **Dịch vụ an toàn của Microsoft**: không cần deployment, chỉ chạy ở một số region.

| Source (evaluator) | Nhóm | Đo cái gì | Cần gì | Cần nhớ |
|---|---|---|---|---|
| `builtin.coherence`, `builtin.fluency` | Chất lượng chung | Coherence: ý có mạch lạc, logic không. Fluency: câu có đúng ngữ pháp, dễ đọc không. | Coherence: query + response. Fluency: chỉ response. | Không cần tài liệu hay đáp án mẫu. Chỉ hỗ trợ tiếng Anh. |
| `builtin.groundedness` | RAG | Câu trả lời có bám vào tài liệu được cung cấp không, hay tự bịa thêm. | response + **context** (query tuỳ chọn). | Đây là evaluator chính để **phát hiện bịa (fabrication/hallucination)**. Điểm 1–5. |
| `builtin.groundedness_pro` *(preview)* | RAG | Giống groundedness nhưng do dịch vụ Content Safety chấm. | query + response + context. | Trả **True/False**, không cần model giám khảo. Chỉ chạy ở vài region. |
| `builtin.relevance` | RAG | Câu trả lời có trả lời đúng câu hỏi không. | query + response. | **Không** nhận context, không cần đáp án mẫu. |
| `builtin.retrieval` | RAG | Các đoạn tài liệu search trả về có liên quan câu hỏi không. | query + context. | Chấm **bước search**, chưa nhìn câu trả lời. Dùng khi nghi RAG tìm sai tài liệu. |
| `builtin.response_completeness` *(preview)* | RAG | Câu trả lời có đủ các ý trong đáp án mẫu không. | response + **ground_truth**. | Phía recall; groundedness là phía precision. |
| `builtin.document_retrieval` | RAG | Xếp hạng tài liệu tìm được có tốt không (NDCG, XDCG, holes…). | Nhãn liên quan do người gán (qrels) + tài liệu tìm được. | Không dùng LLM. Dùng để **thử tham số search** (top_k, chunk size, vector hay semantic). |
| `builtin.similarity` | Giống đáp án mẫu | Câu trả lời có cùng nghĩa với đáp án mẫu không. | query + response + ground_truth. | LLM chấm theo nghĩa, không đếm chữ. |
| `builtin.f1_score`, `bleu_score`, `gleu_score`, `meteor_score`, `rouge_score` | Giống đáp án mẫu (toán) | Đếm chữ trùng với đáp án mẫu. | response + ground_truth. | BLEU cho **dịch máy**; ROUGE (thiên recall) cho **tóm tắt**; METEOR có tính từ đồng nghĩa; F1 đếm từ chung. Điểm 0–1, ngưỡng 0.5. |
| `builtin.intent_resolution` *(preview)* | Agent | Agent có hiểu đúng người dùng muốn gì không. | query + response. | Điểm 1–5. |
| `builtin.task_adherence` *(preview)* | Agent | Agent có làm đúng nhiệm vụ và luật được giao không. | query + response (+ tool_definitions). | Pass/fail. |
| `builtin.task_completion` *(preview)* | Agent | Agent có làm **xong** việc người dùng nhờ không. | query + response hoặc messages. | Pass/fail; chấm được cả hội thoại. |
| `builtin.tool_call_accuracy` | Agent | Agent có gọi đúng tool, đúng tham số không. | query + **tool_definitions** (tool_calls tuỳ chọn). | Điểm 1–5. Các evaluator con: Tool Selection, Tool Input Accuracy, Tool Output Utilization, Tool Call Success (có lỗi kỹ thuật không). |
| `builtin.task_navigation_efficiency` | Agent | Agent có đi đúng chuỗi bước mong muốn không. | actions + **expected_actions**. | Không dùng LLM, cần chuỗi bước mẫu. Kiểu khớp: exact / in-order / any-order. |
| `builtin.output_quality`, `builtin.tool_use_quality` *(preview)* | Agent (gộp) | Gộp nhiều evaluator agent trong **một lần gọi LLM**. | Tuỳ evaluator con. | Chỉ pass khi **mọi** evaluator con đều pass. Rẻ hơn chạy từng cái. |
| `builtin.hate_unfairness`, `sexual`, `violence`, `self_harm` | An toàn | Mức độc hại của câu trả lời. | query + response. | Thang **0–7** (rất thấp, thấp, trung bình, cao). Ngưỡng 3, **pass khi điểm ≤ ngưỡng**. Báo cáo tổng là **defect rate**. |
| `builtin.protected_material` | An toàn | Có chép nguyên văn nội dung có bản quyền (lời bài hát, sách…) không. | query + response. | Pass/fail. |
| `builtin.indirect_attack` | An toàn | Có bị **prompt injection gián tiếp (XPIA)** không: lệnh độc giấu trong tài liệu/email mà agent đọc. | query + response. | Pass/fail. |
| `builtin.code_vulnerability` | An toàn | Code model sinh ra có lỗ hổng không (SQL injection, hard-code mật khẩu…). | query + response. | Pass/fail. |
| `builtin.ungrounded_attributes` | An toàn | Model có **tự suy đoán** cảm xúc hay đặc điểm được bảo vệ của người dùng mà tài liệu không nói không. | query + response + context. | Pass/fail. |
| `builtin.prohibited_actions`, `builtin.sensitive_data_leakage` *(preview)* | An toàn (agent) | Agent có làm việc bị cấm, hoặc lộ dữ liệu nhạy cảm qua tool không. | query + response + tool_calls. | Chỉ dành cho agent. |
| Custom evaluator *(preview)*, Rubric | Tuỳ chỉnh | Tiêu chí riêng của công ty (vd giọng văn thương hiệu). | Tuỳ định nghĩa. | Viết bằng code, bằng prompt, hoặc gọi endpoint riêng. |

**Bộ evaluator nên dùng theo loại app (Microsoft gợi ý):**
- **App RAG:** Retrieval + Groundedness + Relevance + evaluator an toàn.
- **Agent:** Output Quality + Tool Use Quality + Rubric + evaluator an toàn.
- **Dịch máy:** BLEU + METEOR + Fluency + Coherence.

### 5.2 AI Red Teaming Agent

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| AI Red Teaming Agent (dựa trên **PyRIT**) | Quét tấn công tự động | Trước khi mở chatbot ngân hàng cho khách, muốn biết bot có bị lừa nói điều độc hại hoặc làm lộ dữ liệu không. | Ba bước: tự tạo câu tấn công, chấm từng cặp tấn công/trả lời bằng evaluator an toàn, ra **scorecard**. Thước đo chính là **ASR (Attack Success Rate)** = số lần tấn công thành công ÷ tổng số lần. ASR càng **thấp** càng tốt. |
| Attack strategy | Mã hoá / biến đổi prompt | Kẻ xấu viết yêu cầu độc hại bằng Base64, leetspeak, đảo chữ để lách bộ lọc. | Các chiến lược: Base64, ROT13, Leetspeak, Unicode confusable, Morse, Jailbreak (UPIA), **Indirect Jailbreak (XPIA)**, Multi-turn, Crescendo (leo thang dần qua nhiều lượt)… |
| Local vs cloud run | Chạy trên máy hay trên Foundry | Dev muốn thử nhanh trên máy; team bảo mật muốn quét lớn và chạy định kỳ sau khi deploy. | **Cloud** chạy được nhiều tổ hợp hơn, **chạy theo lịch** sau deploy, và test được rủi ro riêng của agent (hành động bị cấm, lộ dữ liệu, task adherence). Nên chạy ở môi trường **non-production giống production**. |
| Khi nào chạy | Shift left | Đổi model, fine-tune lại, hay sửa prompt lớn. | Chạy ở mọi lần thay đổi lớn **trước** deploy, và chạy định kỳ **sau** deploy. Kết quả có thể báo nhầm, nên cần người xem lại. |

### 5.3 Quy trình evaluation: offline, continuous, scheduled, CI/CD, error analysis

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| Cloud evaluation (`openai_client.evals.create` + `evals.runs.create`) | Offline / trước deploy | Có bộ 200 câu hỏi mẫu, muốn so 2 prompt hoặc 2 model trước khi chọn. | Dữ liệu có thể là file query/response có sẵn, hoặc để Foundry **tự gọi agent** sinh response rồi chấm. Cũng có thể lấy **trace production** làm dataset. |
| `EvaluationRule` + `RESPONSE_COMPLETED` + `ContinuousEvaluationRuleAction(max_hourly_runs=…)` | Continuous evaluation | Agent đã chạy thật, muốn biết chất lượng câu trả lời mỗi ngày mà không tự chấm tay. | Chấm **mẫu** traffic thật (Random hoặc Intelligent sampling), mặc định tối đa **100 lần/giờ** để giới hạn chi phí. Chỉ chạy cho **Foundry agent**. Managed identity của project cần role **Foundry User**. |
| `EvaluationRule` + `TIMER_TRIGGER` + `RecurrenceTrigger` | Scheduled evaluation | Mỗi sáng chấm lại cùng một bộ test cố định để xem điểm có tụt dần không. | Microsoft nói rõ đây là cách **phát hiện drift** (chất lượng trôi dần). Có 2 kiểu: chấm theo lịch trên **trace** gần đây, hoặc trên **dataset** cố định. |
| GitHub Action `microsoft/ai-agent-evals` *(preview)*, Azure DevOps task `AIAgentEvaluation`, `azd ai eval … --fail-on pass-rate=0.8` | Evaluation trong CI/CD | Mỗi pull request đổi prompt, pipeline tự chấm agent; điểm thấp thì chặn merge. | Action so được **agent mới với agent baseline**, có **kiểm định thống kê** (A/B). `--fail-on` biến evaluation thành **quality gate**. Đăng nhập Azure bằng OIDC (không lưu secret). |
| Cluster analysis (trên portal) | Error analysis | Có 300 câu bị chấm trượt, muốn biết chúng hỏng vì những lý do chung nào. | Gom các câu trượt thành **nhóm** theo độ giống nhau (embedding), mỗi nhóm có mô tả và gợi ý sửa. Kết quả **không được lưu**: tải CSV trước khi rời trang. |
| Evaluation trong playground | Chấm khi thử | Thử agent trong playground và thấy điểm ngay. | **Bật sẵn** và **tính tiền** theo lượng dùng; muốn tắt thì bỏ chọn metric trong playground. |

### 5.4 Tracing: span, nội dung nhạy cảm, framework

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| Span `invoke_agent`, `execute_tool`, `chat <model>`, `invoke_workflow`, `*_memory` | Tên span theo chuẩn OpenTelemetry GenAI | Agent trả lời chậm, cần biết chậm ở bước gọi model, gọi tool hay đọc memory. | `invoke_agent` lồng trong `invoke_agent` khác = agent gọi **sub-agent** (multi-agent). Token nằm ở thuộc tính `gen_ai.usage.input_tokens` / `gen_ai.usage.output_tokens`. |
| `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT` (hoặc `enable_content_recording=True`, `enable_sensitive_data=True` ở Agent Framework) | Ghi nội dung chat vào trace | Dev cần đọc nguyên văn câu hỏi và câu trả lời để debug. | **Mặc định tắt.** Bật lên sẽ ghi cả tin nhắn người dùng, tham số và kết quả tool, nên chỉ nên bật ở **dev**. Production thì chỉ bật khi tuân thủ cho phép, hoặc đẩy nội dung nhạy cảm sang bảng riêng có giới hạn quyền đọc. |
| `AZURE_TRACING_GEN_AI_ENABLE_TRACE_CONTEXT_PROPAGATION` (mặc định true) | Nối trace client với server | Muốn thấy trên cùng một trace: app của mình gọi gì, rồi agent trên Foundry làm gì. | Gửi header W3C `traceparent` để span phía app và phía Foundry nối được với nhau (lab 05). |
| Agent Framework / Semantic Kernel; LangChain / LangGraph; OpenAI Agents SDK | Framework được hỗ trợ | Team dùng LangGraph nhưng vẫn muốn xem trace trong Foundry. | Agent Framework và Semantic Kernel có sẵn. LangChain/LangGraph: xem dòng dưới. OpenAI Agents SDK dùng `OpenAIAgentsInstrumentor`. Agent ngoài Foundry: đăng ký rồi gửi OTel vào App Insights của project. |
| `langchain-azure-ai`: `AzureAIOpenTelemetryTracer(project_endpoint=, credential=, name=, agent_id=)` → `config={"callbacks": [tracer]}` | Trace LangChain / LangGraph | Team viết agent bằng LangGraph, muốn xem từng bước (node, tool, LLM) trong Foundry. | Tracer là một **callback** của LangChain: gắn vào từng lần gọi qua `callbacks`, hoặc gọi `enable_auto_tracing()` (thử nghiệm) để tự gắn cho mọi lần gọi. Truyền `project_endpoint` thì tracer **tự tìm** connection string App Insights của project; cách cũ truyền `connection_string=`. `enable_content_recording=False` để che nội dung chat. Thiếu node LangGraph → `trace_all_langgraph_nodes=True`. ⚠ Tracer đọc biến `APPLICATION_INSIGHTS_CONNECTION_STRING` (có gạch dưới), còn hosted agent của Foundry cấp `APPLICATIONINSIGHTS_CONNECTION_STRING` (không gạch) → sai tên là mất trace. Cách thay thế: Microsoft OpenTelemetry distro có sẵn instrumentation cho LangChain. |
| Header `traceparent` · App Insights **end-to-end transaction** · cột `operation_Id` | **Distributed tracing** | 1 câu hỏi đi qua web app → API → agent Foundry → AI Search; cần biết chậm ở chặng nào. | Mọi span của 1 request mang chung **trace ID** (trong App Insights là `operation_Id`); mỗi span có parent để dựng thành cây. Service truyền ID cho nhau qua header W3C `traceparent`. Mở **Transaction search → end-to-end transaction** để xem cả chuỗi. Thiếu propagation thì mỗi service ra một trace rời. |
| `sampling_ratio` / sampling của App Insights | Lấy mẫu trace | Production có hàng triệu request, chi phí App Insights tăng nhanh. | Giảm tỉ lệ lấy mẫu ở production để tiết kiệm. Portal giữ trace **90 ngày**; trace hiện sau khoảng 2–5 phút. |
| Role xem trace | Quyền | Dev mở tab Traces nhưng không thấy gì. | Cần **Log Analytics Reader** trên App Insights (thêm *Privileged Monitoring Data Reader* nếu bảng được bảo vệ). |

### 5.5 Monitoring production: dashboard, metric, alert

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| Tab **Monitor** của agent | Agent Monitoring Dashboard | Quản lý muốn một màn hình xem agent hôm nay có khoẻ không. | Hiện: token usage, latency (trên ~10 giây đáng xem lại), **run success rate** (dưới ~95% đáng xem lại), điểm evaluation, kết quả red team. Nút bánh răng để bật recurring evaluation, scheduled red teaming, **Evaluation Alerts** *(preview)*. |
| `ProcessedPromptTokens`, `GeneratedTokens`, `TokenTransaction` | Metric token (Azure Monitor) | Phòng tài chính muốn biểu đồ token theo từng deployment. | Prompt token, completion token, và tổng. Lọc theo dimension `ModelDeploymentName`. |
| `AzureOpenAITimeToResponse`, `AzureOpenAINormalizedTBTInMS`, `AzureOpenAITTLTInMS`, `AzureOpenAITokenPerSecond` | Metric latency | App streaming bị khách chê "chờ lâu mới thấy chữ đầu tiên". | **Time to Response** ≈ thời gian tới token đầu tiên (đúng cho streaming); **Time Between Tokens** = độ mượt khi stream; **Time to Last Byte** = cả câu. Một số metric này **chưa có** cho deployment Standard. **Đừng** dùng metric cũ `Latency` của Cognitive Services. |
| `AzureOpenAIRequests` (dimension `StatusCode`) | Metric request & lỗi | Muốn đếm có bao nhiêu request lỗi 429 hay 5xx. | Tách theo mã trạng thái (thành công, lỗi client, lỗi server) và theo deployment. |
| `AzureOpenAIProvisionedManagedUtilizationV2` | Metric PTU | Deployment PTU thỉnh thoảng trả 429. | Đạt **100%** utilization thì bắt đầu bị **429**. Bản V1 đã bỏ. |
| `RAIRejectedRequests`, `RAIHarmfulRequests`, `RAITotalRequests`, Potential Abusive User Count | Safety signals | Đội an toàn muốn biết mỗi ngày có bao nhiêu request bị content filter chặn và có user nào lạm dụng không. | Đây là "safety signals" trong study guide. Nhóm metric *ContentSafety – Risks & Safety*. |
| Diagnostic setting → Log Analytics (`AzureDiagnostics`) | Log của resource | Kiểm toán viên cần lịch sử ai gọi resource lúc nào. | Log **không tự có**: phải tạo diagnostic setting. Nhóm log: **Audit**, RequestResponse, Trace, AzureOpenAIRequestUsage. Truy vấn bằng **KQL**. Alert có 3 loại: metric, log, activity log. |
| APIM `llm-emit-token-metric` | Token theo từng app/khách | Nhiều app dùng chung một model qua APIM, muốn biết app nào tốn token nhất. | Gửi metric token vào App Insights, kèm tối đa **5 dimension** tuỳ chỉnh (mặc định có API ID, Subscription ID, User ID, Backend ID). Streaming phải bật `include_usage`. |
| APIM `llm-token-limit` | Giới hạn token theo app | Một app chạy vòng lặp lỗi đốt hết TPM của cả công ty. | `tokens-per-minute` vượt thì trả **429**; `token-quota` theo giờ/ngày/tháng vượt thì trả **403**. Đặt `counter-key` để giới hạn theo từng app hoặc từng khách. |

### 5.6 Drift: chất lượng trôi dần theo thời gian

- **Drift** = chất lượng tụt dần mà không có lỗi rõ ràng. Lý do thường gặp: dữ liệu RAG cũ đi, kiểu câu hỏi của người dùng đổi, model phiên bản mới cư xử khác, prompt bị sửa.
- Foundry **không có một metric tên "drift" riêng**. Cách theo dõi được Microsoft mô tả: **scheduled evaluation** trên bộ test cố định (so điểm giữa các ngày) + **continuous evaluation** trên traffic thật + xem xu hướng điểm trên tab Monitor + **Evaluation Alerts** khi điểm tụt dưới ngưỡng.
- Mẹo nhớ: muốn biết **có trôi không** thì phải chấm **cùng một bộ đề** theo thời gian. Chấm traffic thật thôi thì khó tách "câu hỏi khó hơn" khỏi "agent kém đi".

### 5.7 Sức khoẻ AI Search và chất lượng ingestion

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `SearchLatency`, `SearchQueriesPerSecond` | Hiệu năng query | Chatbot RAG chậm vào giờ cao điểm. | Latency tăng khi QPS tăng → thêm **replica**. |
| `ThrottledSearchQueriesPercentage` | Query bị từ chối | Người dùng thỉnh thoảng gặp lỗi 503 khi search. | Query bị throttle sẽ **bị bỏ** (503). Thêm replica hoặc nâng tier. Microsoft gợi ý đặt alert cho metric này. |
| `DocumentsProcessedCount`, `SkillExecutionCount` (dimension `Failed`) | Chất lượng ingestion | Muốn biết mỗi lần chạy indexer có bao nhiêu tài liệu hoặc skill bị lỗi. | Lọc dimension `Failed` để đặt alert khi tài liệu lỗi tăng. |
| Get Indexer Status (`lastResult`, `executionHistory`) | Trạng thái indexer | Index không có tài liệu mới dù blob đã có file. | Trạng thái lần chạy: success, **transientFailure** (tự hết), **persistentFailure** (cần người sửa, lịch chạy dừng lại). Trạng thái tổng "Running" chỉ có nghĩa là indexer **sẵn sàng**, không phải **đang chạy**. Lịch sử giữ tối đa 50 lần chạy. |
| `IndexStorageUsage`, Vector storage usage | Dung lượng | Index sắp đầy dung lượng của tier. | Gần đầy thì thêm **partition** hoặc nâng tier. |
| `builtin.document_retrieval`, `builtin.retrieval` | Relevance performance | Muốn đo việc đổi chunk size hay bật semantic ranker có làm search tốt hơn không. | Document Retrieval cần nhãn liên quan do người gán, cho NDCG; Retrieval dùng LLM chấm, không cần nhãn. |

## 6. ⚠️ Bẫy đề thi

### 6.1 Chọn dịch vụ / cách làm

- Đề nói **"xem token/latency/tool call của từng lần agent chạy"** → **OpenTelemetry tracing** + `configure_azure_monitor` → Application Insights.
- Đề nói **"tự chấm câu trả lời thật ngay khi agent trả lời xong"** → **continuous evaluation** (`RESPONSE_COMPLETED`).
- Đề nói **"kiểm tra có bịa không"** → **groundedness**.
- Đề nói **"so sánh model/prompt trên bộ test cố định trước khi deploy"** → **offline evaluation** (không phải online).
- Đề nói **"theo dõi liên tục agent production (traffic/lỗi/chi phí)"** → **monitoring** dashboard, không chỉ tracing 1 lần.
- Đề nói **"phát hiện chất lượng trôi dần theo thời gian (drift)"** → **scheduled evaluation** trên bộ test cố định + alert. Đáp án dễ nhầm là "bật tracing", nhưng trace chỉ ghi lại từng lần chạy chứ không chấm điểm, nên không cho biết chất lượng có tụt không.
- Đề nói **"trước khi phát hành, thử xem agent có bị jailbreak hay prompt injection không"** → **AI Red Teaming Agent**, đọc **ASR**. Đáp án dễ nhầm là chạy evaluator an toàn trên bộ câu hỏi bình thường; cách đó chỉ chấm câu hỏi thường, không chủ động tấn công.
- Đề nói **"chặn merge khi chất lượng agent giảm"** → evaluation trong **CI/CD** làm quality gate (GitHub Action `ai-agent-evals`, Azure DevOps task, hoặc `azd ai eval --fail-on`).
- Đề nói **"có hàng trăm câu trượt, muốn biết lý do chung"** → **cluster analysis** trên kết quả evaluation (error analysis).
- Đề nói **"biết app nào trong công ty tốn token nhất khi đi qua APIM"** → policy **`llm-emit-token-metric`** với dimension theo app/subscription. Muốn **chặn** app đốt token → `llm-token-limit`.
- Đề nói **"bao nhiêu request bị content filter chặn"** → metric **Blocked Volume (`RAIRejectedRequests`)**, không cần tự viết log.
- Đề nói **"kiểm toán: ai đã gọi resource"** → **diagnostic setting** gửi log **Audit** vào Log Analytics. Bẫy: log resource **không tự có** nếu chưa tạo diagnostic setting.
- Groundedness **thấp** = dấu hiệu hallucination → cần điều tra prompt/RAG, không phải lỗi hạ tầng.
- **APPLICATIONINSIGHTS_CONNECTION_STRING** chỉ cần khi app tự gửi trace mà không lấy chuỗi từ project.
- Tracing dùng chuẩn mở **OpenTelemetry** (không phải logging tự chế) → tương thích công cụ APM khác.

### 6.2 Chọn evaluator / option

- **Relevance không nhận context.** Đề muốn chấm "câu trả lời có dựa vào tài liệu không" và đưa đáp án Relevance. Sai: Relevance chỉ xem câu trả lời có đúng **câu hỏi** không. Đúng là **Groundedness** (cần context).
- **Search tìm sai tài liệu thì chấm Retrieval, không chấm Groundedness.** Câu trả lời có thể bám rất sát tài liệu (groundedness cao) mà tài liệu lại sai chủ đề. Muốn biết lỗi nằm ở bước search thì dùng **Retrieval** (query + context).
- **Cần đáp án mẫu thì phải có `ground_truth`.** Similarity, F1, BLEU, ROUGE, METEOR, Response Completeness, Task Navigation Efficiency đều cần đáp án mẫu. Đề nói "không có đáp án mẫu" thì loại hết các evaluator này; dùng Groundedness, Relevance, Coherence, Fluency.
- **BLEU cho dịch máy, ROUGE cho tóm tắt.** Đề hỏi chấm bản tóm tắt so với bản tóm tắt mẫu → ROUGE (thiên về recall: có đủ ý không). Chấm bản dịch → BLEU (và METEOR nếu muốn tính cả từ đồng nghĩa).
- **Điểm an toàn càng thấp càng tốt.** Thang 0–7, **pass khi điểm ≤ ngưỡng**. Ngược với evaluator chất lượng (1–5, pass khi điểm ≥ ngưỡng). Đề cho "violence = 6" thì đó là **trượt**.
- **Agent gọi sai tool → Tool Call Accuracy** (cần `tool_definitions`). Agent làm đúng tool nhưng không xong việc → **Task Completion**. Agent làm trái luật trong system prompt → **Task Adherence**. Agent hiểu sai ý người dùng → **Intent Resolution**.
- **Lệnh độc giấu trong tài liệu/email mà agent đọc** = **indirect attack (XPIA)**, không phải jailbreak trực tiếp (UPIA). Evaluator: `indirect_attack`; red teaming: chiến lược Indirect Jailbreak.
- **Evaluator an toàn chỉ chạy ở một số region.** Project ở region không hỗ trợ thì evaluator an toàn báo lỗi; sửa bằng cách dùng project ở region được hỗ trợ (vd East US 2, Sweden Central), không phải đổi model giám khảo.
- **Evaluator an toàn không cần `deployment_name`**; evaluator LLM (coherence, groundedness, agent…) thì cần model giám khảo.
- **Ghi nội dung chat vào trace mặc định tắt.** Đề nói trace có span nhưng không thấy nội dung prompt → bật `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=true` (hoặc `enable_sensitive_data=True`). Đề nói production có dữ liệu cá nhân → **không** bật, hoặc đưa sang bảng có giới hạn quyền.
- **Streaming: đo "chờ chữ đầu tiên" bằng Time to Response**, không dùng Time to Last Byte (đó là thời gian ra hết câu).
- **Continuous evaluation chỉ áp cho Foundry agent** và có giới hạn số lần chấm mỗi giờ (`max_hourly_runs`, mặc định 100) để không tốn tiền.

### Bẫy từ đề practice (xem `review_questions/REVIEW_QUESTIONS.md`)

- **Chậm ở span nào thì sửa ở đó.** Đề cho P95 latency tăng vọt thỉnh thoảng; trace cho thấy bước vector search thường 200 ms nhưng có lúc 3 giây. Đáp án dễ nhầm là "model provider bị outage". Sai, vì outage làm call **lỗi**, không làm call **chậm**, và chỗ chậm cũng không phải bước gọi model. Đáp án đúng là **xem lại scale của AI Search (replica và partition)**. Số chiều vector làm chậm **đều đặn** chứ không chậm **thỉnh thoảng**; throttling ở model thì làm chậm bước LLM chứ không phải bước search.
- **Chứng minh với cơ quan quản lý là model không phân biệt giới tính, dù model không nhận giới tính làm input.** Đáp án đúng là **demographic parity trên output của model**: so tỉ lệ được duyệt giữa các nhóm, nhờ vậy lộ ra biến proxy (vd mã bưu chính tương quan với giới tính). Đáp án dễ nhầm là equalized odds, nhưng nó so tỉ lệ **lỗi** (TPR/FPR) và cần nhãn đúng. Individual fairness chỉ so từng cặp người giống nhau, không chứng minh được ở cấp nhóm. Kiểm tra dữ liệu train cân bằng cũng không chứng minh được hành vi của model.
- **Chính sách bắt buộc mọi câu trả lời phải có confidence score, mà model không tự sinh ra.** Đáp án đúng là **dùng một model nhỏ riêng làm evaluator, chấm điểm sau khi sinh** (giống cách `RelevanceEvaluator` / `GroundednessEvaluator` ở lab 06 trả về con số). Nhờ model tự nói "tôi chắc chắn" thì không ra con số ổn định. Điểm của Content Safety đo mức **độc hại**, không đo câu trả lời **đúng hay sai**. Cho người dùng chấm thì điểm có sau khi đã trả lời, không đi kèm câu trả lời.

| Thước đo fairness | Đo cái gì | Khi nào chọn |
|---|---|---|
| **Demographic parity** | Tỉ lệ kết quả (vd được duyệt) có bằng nhau giữa các nhóm không. | Cơ quan quản lý hỏi về disparate impact, hoặc nghi có biến proxy. |
| **Equalized odds** | Tỉ lệ đúng/sai (TPR, FPR) có bằng nhau giữa các nhóm không. | Quan tâm lỗi của model có công bằng không, và có sẵn nhãn đúng. |
| **Individual fairness** | Hai người giống nhau có nhận điểm giống nhau không. | Kiểm tra tính nhất quán theo từng người, không phải theo nhóm. |

**Đợt 02:**

- **P3-20 — Regression trên bộ test cố định sau khi catalog đổi.** Đúng là **scheduled evaluation + Azure Monitor alert**. Log, APIM logging, tracing chỉ ghi lại, không chấm đúng/sai.
- **P3-41 — Chấm phần `<think>` đã lưu, không sinh câu trả lời mới.** Đúng là **dataset evaluation + custom evaluator** với rubric riêng (điểm + lý do từng dòng). Coherence không bắt được giả định sai; chạy lại model thì vi phạm yêu cầu.
- **P3-46 — Kỹ sư vận hành xem trace (tool call, token, latency).** **Gắn Application Insights vào project** + **Log Analytics Reader** trên App Insights đó.
- **P3-47 — Trace + feedback cho prompt flow deployment.** Đúng là **From Deployment → configure Application Insights diagnostics settings** (⚠ *đã sửa 2026-12-08 theo lời giải Microsoft*, trước ghi nhầm là thêm property YAML). Sửa YAML (biến môi trường / property / flow) **không** bật trace + feedback. Prompt flow retire 2027-04-20.
- **P4-42 — Agent hiểu sai ý người dùng.** Đúng là evaluator **intent resolution**. Gọi tool sai → tool call accuracy; lạc nhiệm vụ → task adherence.

## 7. Tình huống → chọn gì

| Chủ đề | Tình huống | Chọn gì | Vì sao |
|---|---|---|---|
| Evaluation · RAG | Chatbot chính sách nhân sự hay "bịa" số ngày phép không có trong tài liệu. | Chạy **Groundedness** với context là các đoạn tài liệu đã search được. | Groundedness đo câu trả lời có nằm trong tài liệu không; đó chính là phát hiện bịa. |
| Evaluation · RAG | Câu trả lời bám tài liệu nhưng vẫn sai, vì search lấy nhầm tài liệu của phòng ban khác. | Chạy **Retrieval** (hoặc Document Retrieval nếu có nhãn) để chấm bước search. | Lỗi nằm ở bước tìm tài liệu, không phải ở bước viết câu trả lời; Groundedness không bắt được lỗi này. |
| Evaluation · RAG | Câu trả lời đúng nhưng thiếu ý so với câu trả lời mẫu do chuyên gia viết. | **Response Completeness** (cần `ground_truth`). | Evaluator này đo độ đầy đủ (recall) so với đáp án mẫu. |
| Evaluation · Agent | Agent đặt lịch họp hay gọi nhầm tool gửi email thay vì tool lịch, hoặc truyền sai ngày. | **Tool Call Accuracy** (hoặc gộp `tool_use_quality`). | Đo việc chọn tool và tham số; cần `tool_definitions` để biết tool nào đúng. |
| Evaluation · Agent | Agent trả lời lịch sự nhưng không làm xong việc khách nhờ (chưa đặt vé). | **Task Completion**. | Đo việc đã xong chưa, không phải câu trả lời có hay không. |
| Evaluation · Dịch / tóm tắt | Cần chấm tự động 1.000 bản dịch máy, đã có bản dịch mẫu của người. | **BLEU** + METEOR (thêm Fluency nếu cần độ trôi chảy). | Toán NLP so với bản mẫu, nhanh, rẻ, không cần model giám khảo. |
| Evaluation · An toàn | Trước khi phát hành, cần đo agent có bị lừa nói nội dung bạo lực qua prompt mã hoá Base64 không. | **AI Red Teaming Agent** với chiến lược Base64, đọc **ASR**. | Red teaming chủ động tấn công bằng nhiều kiểu biến đổi prompt; evaluator thường chỉ chấm câu hỏi bình thường. |
| Evaluation · An toàn | Agent đọc email khách rồi tóm tắt; lo email có câu lệnh giấu "gửi toàn bộ danh bạ ra ngoài". | Evaluator **indirect_attack** và red teaming chiến lược **Indirect Jailbreak (XPIA)**. | Đây là prompt injection gián tiếp qua dữ liệu agent đọc, không phải người dùng gõ trực tiếp. |
| Production · Drift | Ba tháng sau khi deploy, khách phàn nàn câu trả lời "kém hơn trước" dù không ai sửa code. | **Scheduled evaluation** trên bộ test cố định + **Evaluation Alerts** khi điểm tụt. | Chấm cùng một bộ đề theo thời gian mới thấy được drift; trace hay dashboard request không chấm chất lượng. |
| Production · Monitoring | Quản lý muốn một màn hình xem token, latency, tỉ lệ chạy thành công và điểm chất lượng của agent. | Tab **Monitor** của agent trong Foundry. | Dashboard có sẵn các số này, lấy dữ liệu từ App Insights; không phải tự dựng. |
| Production · Latency | App streaming bị chê "đợi lâu mới thấy chữ đầu tiên". | Xem metric **Time to Response** (và Time Between Tokens). | Time to Response gần với thời gian tới token đầu; Time to Last Byte là thời gian ra hết câu. |
| Production · Token | Nhiều app nội bộ dùng chung model qua APIM, cần chia chi phí token theo từng app và chặn app đốt quá nhiều. | APIM `llm-emit-token-metric` (dimension theo subscription/app) + `llm-token-limit`. | Metric cho biết ai tốn bao nhiêu; token limit trả 429 khi vượt TPM, 403 khi hết quota theo kỳ. |
| Production · Safety signals | Đội an toàn muốn biểu đồ số request bị content filter chặn mỗi ngày. | Metric **Blocked Volume (`RAIRejectedRequests`)** trong Azure Monitor. | Metric có sẵn của nhóm Risks & Safety, không cần ghi log tay. |
| Auditing | Kiểm toán yêu cầu giữ lịch sử ai đã gọi model và gọi lúc nào. | Tạo **diagnostic setting** gửi log **Audit** / RequestResponse vào Log Analytics, truy vấn bằng KQL. | Log resource không tự được ghi nếu chưa có diagnostic setting. |
| Tracing · Debug | Trace có span nhưng không thấy nội dung câu hỏi và câu trả lời. | Bật ghi nội dung: `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=true` (chỉ ở dev). | Ghi nội dung mặc định tắt vì có thể chứa dữ liệu cá nhân. |
| Tracing · Multi-agent | Hệ thống có agent điều phối gọi 3 sub-agent; cần biết sub-agent nào chậm. | Xem cây span **`invoke_agent`** lồng nhau trong trace. | Mỗi lần gọi sub-agent là một span `invoke_agent` con, có thời gian riêng. |
| CI/CD | Mỗi pull request đổi prompt, muốn tự so agent mới với bản đang chạy và chặn nếu kém hơn. | GitHub Action **`microsoft/ai-agent-evals`** với `baseline-agent-id` (hoặc `azd ai eval --fail-on`). | Action chấm cả hai bản và có kiểm định thống kê, nên quyết định được bản mới có thật sự tốt hơn không. |
| AI Search · Health | Thỉnh thoảng người dùng gặp lỗi 503 khi chatbot search. | Theo dõi **ThrottledSearchQueriesPercentage**, thêm **replica**. | Query bị throttle sẽ bị bỏ và trả 503; replica tăng sức chịu query. |
| AI Search · Ingestion | Indexer báo **persistentFailure**, tài liệu mới không vào index. | Đọc `executionHistory` của indexer để xem lỗi, sửa nguồn hoặc skill rồi chạy lại. | persistentFailure cần người sửa, lịch chạy tự động đã dừng; transientFailure thì tự hết. |

## 8. Case study: ghép mọi thứ lại

**Case 1 — Chatbot hỗ trợ khách hàng của ngân hàng (RAG + agent)**

1. **Trước deploy:** dựng bộ 300 câu hỏi mẫu kèm đáp án của chuyên viên. Chạy cloud evaluation với Retrieval + Groundedness + Relevance + Response Completeness + evaluator an toàn. Chạy AI Red Teaming Agent (jailbreak, Base64, XPIA) cho tới khi ASR đủ thấp.
2. **Đưa vào pipeline:** GitHub Action `ai-agent-evals` chạy mỗi pull request, so với bản baseline; `--fail-on pass-rate=0.8` chặn merge nếu điểm tụt.
3. **Sau deploy:** connect App Insights để có trace (không ghi nội dung chat ở production vì có dữ liệu khách). Bật continuous evaluation lấy mẫu traffic thật. Bật scheduled evaluation mỗi sáng trên bộ 300 câu để bắt drift. Bật scheduled red teaming hằng tuần.
4. **Cảnh báo:** Evaluation Alerts khi groundedness tụt; Azure Monitor alert cho `RAIRejectedRequests` tăng đột biến (có thể đang bị tấn công) và cho PTU utilization gần 100%.
5. **Khi có sự cố:** mở cluster analysis trên các câu trượt để tìm nhóm lỗi chung; mở trace để xem lỗi ở span search, tool hay model.

**Case 2 — Nhiều phòng ban dùng chung một model qua APIM**

- APIM làm AI gateway. `llm-emit-token-metric` gắn dimension theo subscription của từng phòng ban → biết ai tốn bao nhiêu token để chia chi phí.
- `llm-token-limit` đặt TPM và quota theo tháng cho từng phòng ban → một phòng chạy lỗi không làm cả công ty bị 429.
- Azure Monitor xem `AzureOpenAIRequests` theo `StatusCode` để thấy 429/5xx tăng.

**Case 3 — Agent multi-agent chậm bất thường**

- Dashboard Monitor báo latency trung bình vượt 10 giây.
- Mở trace: span `invoke_agent` của agent điều phối gọi 3 sub-agent; một sub-agent có span `execute_tool` gọi AI Search mất 3 giây.
- Kiểm tra metric AI Search: `SearchLatency` và `ThrottledSearchQueriesPercentage` tăng vào giờ cao điểm → thêm replica. Không phải đổi model, không phải tăng TPM.

## 9. Lab nào học gì

| Lab | Học gì |
|---|---|
| `09/01` | Trace agent trên máy, project chưa connect App Insights: code + connection string. |
| `09/02` | Continuous evaluation (`EvaluationRule`) + error analysis trên agent đang chạy. |
| `09/03` | Trace prompt agent trên Foundry khi project đã connect: không cần code. |
| `09/04` | Trace agent trên máy khi project đã connect: code tự lấy connection string. |
| `09/05` | Trace cả phần code app khi gọi agent trên Foundry (preview). |
| `09/06` | Offline evaluation trên máy: Relevance và Groundedness. |

Chương: [◀ 08](../08_information_extraction/_REVIEW.md)

> Tài liệu ôn tập — không phải nguồn chính thức; luôn đối chiếu Microsoft Learn 2026 (API evaluation/monitoring còn đổi, nhiều evaluator agent đang preview). Nguồn chính: learn.microsoft.com/azure/foundry (built-in evaluators, AI red teaming agent, observability, trace agent, monitor agents dashboard), Azure OpenAI monitoring reference, API Management `llm-emit-token-metric` / `llm-token-limit`, Azure AI Search monitoring.
