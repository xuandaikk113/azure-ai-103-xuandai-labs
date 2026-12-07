# Câu hỏi khó cần ôn — AI-103

> Gom các câu khó/sai trong các bài practice trước khi thi thật, chia theo **đợt** (batch).
> Câu hỏi + đáp án giữ nguyên tiếng Anh (như đề thi). Phần **Ghi nhớ** là tóm tắt tiếng Việt.
> ✅ = đáp án đúng · ❌ = mình đã chọn sai · 🟢 = mình đã chọn đúng.
> Chỗ ảnh bị cắt mất phần giải thích được đánh dấu *(bổ sung)*.

## Cách thêm một đợt mới

1. Chép ảnh vào `review_questions/batch_NN/`, đặt tên theo số câu (`q05.png`; câu của bộ đề khác thì thêm tiền tố, vd `p2-q13.png`).
2. Thêm mục `# Đợt NN` vào **trước** "Bảng mẹo nhanh": bảng tổng quan + từng câu (đề, đáp án, explanation, ghi nhớ, link ảnh).
3. Đưa bẫy mới vào mục **"Bẫy từ đề practice"** trong `_REVIEW.md` của chương liên quan, và cập nhật `COVERAGE.md`.
4. Thêm dòng mới vào **Bảng mẹo nhanh** ở cuối file (gom chung mọi đợt).
5. Cập nhật mục **Bài học rút ra** ngay bên dưới (thêm bài học mới, sửa mục "Chỗ yếu cần ôn").

| Đợt | Ngày | Nguồn | Số câu | Sai |
|---|---|---|---|---|
| [01](#đợt-01) | 2026-12-04/05 | Practice 40 câu + practice 25 câu | 18 | 8 |
| [02](#đợt-02) | 2026-12-06 | Bộ đề 3 (50 câu) + bộ đề 4 (exam mode 50 câu); ảnh không có lời giải | 30 | 8 (+2 bỏ trống) |

---

# Bài học rút ra (mọi đợt)

> Tổng hợp từ **48 câu** (đợt 01: 18 · đợt 02: 30). Sai 16, bỏ trống 2. Chi tiết từng câu ở các đợt bên dưới.

## 1. Cách đọc đề (hay mất điểm nhất)

- **Chữ trong đề quyết định đáp án.** "Prevent … from reaching the model" → chặn **trước** khi gọi model. "Retain for human decision" → **quarantine**, không xoá. "Must **NOT** support…" → đề hỏi ngược.
- **"Ensure / bảo đảm" → chọn cơ chế ép**, không chọn "dặn trong prompt" (structured input/output — P3-36; evaluator chấm điểm tin cậy — Q36).
- **Câu hỏi về mạng thì đáp án là control mạng.** Gán role không tạo hay chặn đường mạng (Q6).
- **Đáp án "nghe mạnh" thường là mồi**: train model mới (P3-24), Contributor (Q21), "dùng tất cả model" (P3-48).
- **Chọn cách nhẹ nhất mà vẫn đủ**: tag thay vì tách subscription (Q31); 1 project CLU + thêm utterance thay vì tách project (P3-34).

## 2. Bảo mật & quản trị (chương 00)

- Chỉ truy cập từ VNet → **Private Endpoint + Private DNS + tắt public** (Q6).
- Chặn theo thiết bị / vị trí → **Entra ID Conditional Access** (Q25).
- Deploy model nhưng không xem billing → **Foundry Owner**; Owner/Contributor đều xem được chi phí (Q21).
- Xác thực tới dịch vụ AI → **key** hoặc **Entra ID**; không SAML, không Kerberos (P3-28).
- Chia chi phí theo project → **cost allocation tag** (Q31).

## 3. Deployment, model, quota (chương 01)

- PTU gắn với **deployment** → bảo đảm cho từng project = **mỗi project 1 deployment** (Q10).
- Canary x% → **APIM + weighted backend**; Foundry không chia traffic (Q32).
- 2 dự án chung model, tách dữ liệu → **1 resource, 2 project** (Q37).
- Model router chỉ model đã duyệt + failover → **custom subset ≥ 2 model** (P3-48).
- On-prem, mạng chập chờn → **Foundry Local**; chọn model theo việc và bộ nhớ GPU (P3-21).
- Chọn model theo 3 cột của model card: **context window, modality đầu vào, tool calling** (P3-45).
- TPM cần = **(token vào + token ra) × request/phút** (P4-48).
- Dùng tài nguyên đã nối vào project → **`project.connections.get()`**, không hard-code (P4-12).

## 4. An toàn nội dung (chương 01)

| Cần gì | Chọn |
|---|---|
| Stream nhanh mà vẫn lọc | **Asynchronous Filter** (Q3) |
| Chống lệnh độc giấu trong tài liệu / ảnh | **Prompt Shields — document attack** + chặn & quarantine (P3-9) |
| Chấm ảnh + text + chữ trong ảnh | **Multimodal moderation** (P3-15) |
| Tránh nội dung không phù hợp | **Content Safety**, không train model (P3-24) |
| Chặn từ cụ thể / mẫu riêng | **Blocklist** / **custom categories** (P3-27) |
| Chứng minh ảnh do AI tạo | **C2PA Content Credentials** (P4-26) |
| Điểm tin cậy cho mọi câu trả lời | **Evaluator riêng chấm sau khi sinh** (Q36) |

## 5. Agent (chương 03, 04)

- Agent cần tìm trong AI Search → **tool AI Search có sẵn** (Q14).
- Memory dài hạn, mở rộng được → **vector index + top-K**; bản tóm tắt cứ dài dần (Q16).
- Sở thích theo user qua nhiều phiên → **Agent Service memory**; tài liệu có quản trị → **Foundry IQ**; gọi API ngoài → **tool** (P3-19).
- Bắt buộc tham số + đúng JSON → **structured input gắn vào tool + structured output** (P3-36).

## 6. AI Search (chương 06)

- **Replica = nhiều người hỏi (QPS)**, **partition = nhiều dữ liệu** (Q11, P4-44 — gặp 2 lần).
- Re-index, skill chậm → **enrichment cache** (Q34).
- API ngoài giới hạn RPS → `batchSize` + `degreeOfParallelism` + token bucket (Q9).
- Lỗi tạm thời trong skill → trả null + continue on partial failure + chạy lại phần thiếu (Q5).
- Lấy nội dung **file** trong skillset → **DocumentExtractionSkill** (P3-2). Danh sách skill: `06/_REVIEW.md` mục 5.7b.
- Lưu enrichment ra bảng → **knowledge store + table projection** (P4-10).
- P95 chậm ở bước vector search → xem trace, sửa đúng bước chậm (replica/partition) (Q23).

## 7. Vision, ngôn ngữ, giọng nói (chương 07, 08)

- Đọc chữ, kể cả viết tay → **OCR (Read)**, không chọn "Image Analysis" chung chung (P3-14).
- Video nhiều ngôn ngữ → **multi-language detection** (`multi`); 1 ngôn ngữ chưa biết → `auto` (P3-10).
- Sentiment: tích cực + trung lập → **positive**; **mixed** chỉ khi có cả tích cực và tiêu cực (P2-13).
- CLU train = **standard** hoặc **advanced** (P3-33); khớp đúng nguyên văn → **pattern matching** (P3-35).
- Translator: detect, dictionary lookup, transliterate; không entity, không intent (P3-32).
- Content Understanding cần tính lại / đối chiếu → **agentic mode** (P4-20).
- Ảnh có thông tin → alt ngắn + mô tả dài có số liệu, không decorative (P3-12).

## 8. Đánh giá & giám sát (chương 09)

- Bộ test cố định, bắt regression → **scheduled evaluation + alert** (P3-20).
- Chấm dữ liệu có sẵn, tiêu chí riêng → **dataset evaluation + custom evaluator** (P3-41).
- Agent hiểu sai ý → **intent resolution** (P4-42).
- Cho người khác xem trace → **App Insights gắn project + Log Analytics Reader** (P3-46).
- Chứng minh không phân biệt giới tính → **demographic parity** trên output (Q13).

## 9. Chỗ yếu cần ôn thêm

1. **Bảo mật & phân quyền**: mạng, role, chi phí (Q6, Q21, Q31).
2. **Chọn model**: model card, router, TPM (P3-45, P3-48, P4-48).
3. **Chọn đúng tính năng dịch vụ AI**: OCR, Video Indexer, CLU vs pattern matching (P3-10, P3-14, P3-35).
4. **Memory & tool của agent** (Q14, Q16).

---

# Đợt 01

## Tổng quan đợt 01

| # | Chủ đề (skill measured) | Độ khó | Kết quả |
|---|---|---|---|
| 3 | Content Safety + streaming | Medium | 🟢 |
| 5 | Custom skill — lỗi tạm thời | Hard | 🟢 |
| 6 | Private networking cho Foundry | Medium | ❌ |
| 9 | Custom skill — rate limit API ngoài | Hard | 🟢 |
| 10 | PTU chia cho nhiều Project | Hard | 🟢 |
| 11 | AI Search — replica vs partition | Hard | 🟢 |
| 13 | Fairness — demographic parity | Medium | ❌ |
| 14 | Agent gọi AI Search lúc runtime | Easy | ❌ |
| 16 | Long-term memory cho agent | Hard | ❌ |
| 21 | RBAC — Foundry Owner | Medium | ❌ |
| 23 | Latency spike ở vector search | Hard | ❌ |
| 25 | Conditional Access theo thiết bị | Medium | 🟢 |
| 31 | Chia chi phí theo project | Medium | ❌ |
| 32 | Canary 5% cho model fine-tuned | Hard | 🟢 |
| 34 | Skillset execution caching | Medium | 🟢 |
| 36 | Confidence score cho câu trả lời | Hard | 🟢 |
| 37 | Cấu trúc Foundry resource/project | Medium | 🟢 |
| P2-13 | Sentiment cấp document (Azure AI Language) | — | ❌ |

> `P2-…` = câu từ bộ đề thứ 2 (practice 25 câu), không chung số với bộ 40 câu. `P3-…` = bộ đề thứ 3 (practice 50 câu, đợt 02). `P4-…` = bộ đề thứ 4 (exam mode 50 câu, đợt 02).

**Sai 8/18** — tập trung ôn: networking (Q6), RBAC (Q21), fairness (Q13), agent tools (Q14), memory (Q16), AI Search scaling (Q23), cost tags (Q31), sentiment label (P2-13).

---

## Q3 — Content Safety khi streaming
*Configure safety filters, guardrails, risk detection, and content moderation · Medium*

📷 [Ảnh gốc](batch_01/q03.png)

An application streams LLM responses token-by-token for low latency. How should Azure AI Content Safety be integrated?

- A. Evaluate the complete response after streaming finishes, then retroactively notify users of any harmful content detected
- B. Evaluate each individual token for safety in real-time before streaming it to the client application
- C. Disable streaming entirely and switch to synchronous request-response mode purely for safety evaluation purposes
- **D. ✅🟢 Use Azure OpenAI's Asynchronous Filter streaming mode: tokens stream immediately with no buffering while safety filtering runs in the background, guaranteeing a moderation signal within roughly the first 1,000 characters**

**Explanation:** Azure OpenAI content streaming offers two named modes: Default (buffered, safety-checked before delivery, adds some latency) and Asynchronous Filter (zero-buffering, tokens stream immediately for low latency, with content-safety filtering running asynchronously and a moderation signal guaranteed within roughly the first 1,000 characters of output). Evaluating only after the full response completes (A) defeats the purpose of streaming for low latency. Per-token synchronous safety checks before each token (B) reintroduces the buffering delay streaming is meant to avoid. *(bổ sung)* Turning off streaming (C) gives up low latency entirely.

**Ghi nhớ:** Streaming có 2 mode: **Default** (buffer, chậm hơn chút) và **Asynchronous Filter** (không buffer, lọc chạy nền, có tín hiệu kiểm duyệt trong ~1.000 ký tự đầu). Cần low latency → Async Filter.

---

## Q5 — Custom skill gọi API ngoài bị timeout
*Implement enrichment by using custom or built-in skills for text, images, and layout · Hard*

📷 [Ảnh gốc](batch_01/q05.png)

Your AI enrichment pipeline runs a custom skill that calls an external API to classify document categories. The external API occasionally times out. How should you handle transient failures to prevent the entire indexer run from failing?

- **A. ✅🟢 Return a null enrichment on timeout, set the indexer to continue on partial failures, and re-run incrementally on failed docs**
- B. Add retry-with-exponential-backoff in the skill and propagate failure to the indexer after retries, failing the run
- C. Remove the custom skill from the pipeline to eliminate the failure point
- D. Disable the indexer and process documents manually offline

**Explanation:** Returning null enrichment on transient timeouts and configuring the indexer to continue on partial failures means only the affected documents are impacted; an incremental re-run reprocesses just those documents without reindexing the entire corpus. Skill-internal retry can hide transient errors but propagates persistent failures and stops the indexer. *(bổ sung)* Removing the skill abandons the enrichment; manual offline processing abandons the pipeline.

**Ghi nhớ:** Lỗi tạm thời → trả **null**, cho indexer **chịu lỗi một phần** (`maxFailedItems` / `maxFailedItemsPerBatch`), rồi **chạy lại incremental** cho doc lỗi. Đừng để 1 doc làm hỏng cả lần chạy.

---

## Q6 — Foundry chỉ truy cập được từ 1 VNet ❌
*Configure security, including managed identity, private networking, keyless credentials, and role policies · Medium*

📷 [Ảnh gốc](batch_01/q06.png)

Your Foundry resource must be reachable only from a specific VNet for compliance, with all public network access blocked. Internal applications still need to call the chat completions endpoint. Which configuration achieves this?

- A. Restrict public network access using IP firewall rules that list the corporate egress IP range
- B. ❌ Disable public network access and grant the calling application's managed identity the Cognitive Services OpenAI User role
- C. Configure a service endpoint on the VNet subnet pointing to Microsoft.CognitiveServices
- **D. ✅ Disable public network access and create a private endpoint in the VNet resolving the Foundry private DNS zone**

**Explanation:** A private endpoint exposes the Foundry resource via a private IP inside the VNet and, combined with disabling public network access, restricts ingress to that VNet exclusively. IP firewall rules permit listed corporate IPs but still leave a public surface exposed. Role assignment is an authorization control, not a network control. Service endpoints predate private endpoints, do not provide a private IP, and are not the recommended pattern for Foundry/Cognitive Services private connectivity.

**Ghi nhớ:** Câu hỏi về **mạng** → đáp án phải là control **mạng**. Role (RBAC) là **phân quyền**, không chặn mạng. Chỉ-từ-VNet = **Private Endpoint + Private DNS zone + tắt public access**.

---

## Q9 — Custom skill gọi API giới hạn 100 RPS
*Implement enrichment by using custom or built-in skills for text, images, and layout · Hard*

📷 [Ảnh gốc](batch_01/q09.png)

Your custom skill calls a third-party API with a rate limit of 100 requests per second. The indexer can generate 1000 documents per second during peak processing. How do you prevent throttling?

- **A. ✅🟢 Set batch_size and degreeOfParallelism to cap concurrency, plus a token-bucket rate limiter in the skill function**
- B. Increase the indexer batch size to reduce the number of API calls per indexer run
- C. Add retry logic to the custom skill that re-submits 429 responses immediately on receipt
- D. Remove the custom skill and apply the API in a separate post-indexing batch job

**Explanation:** Limiting concurrency via batch_size and degreeOfParallelism caps in-flight calls but does not align them to a per-second rate; a token-bucket inside the skill function enforces the 100 RPS ceiling exactly. Larger indexer batches reduce indexer→skill invocations but each batch still fans out to many third-party API calls. Immediate retry on 429 amplifies throttling — exponential backoff is required. Post-indexing application breaks the enrichment pipeline by moving the work outside the indexer.

**Ghi nhớ:** `batchSize` + `degreeOfParallelism` = giới hạn **số call cùng lúc**. **Token bucket** = giới hạn **số call mỗi giây**. Cần cả hai. Gặp 429 → backoff, không retry ngay.

---

## Q10 — 1 deployment PTU chia cho 3 Project
*Manage quotas, scaling, rate limits, and cost footprints · Hard*

📷 [Ảnh gốc](batch_01/q10.png)

Your Hub has a single provisioned-throughput Azure OpenAI deployment capped at 50 000 tokens per minute (TPM). Three Projects share this deployment. During peak load, Project A consumes the majority of capacity, starving Projects B and C. What change guarantees each Project a minimum TPM allocation without reducing Project A's peak capacity when the other Projects are idle?

- A. Increase the deployment's PTU count, expecting Foundry to distribute tokens evenly across the Projects
- B. Apply an Azure Policy that caps Project A's token consumption at the subscription scope
- **C. ✅🟢 Create a separate provisioned-throughput deployment per Project and point each Project's connection to its own**
- D. Add a token-budget instruction to the system prompt of each Project's base agent to limit per-session consumption

**Explanation:** Provisioned Throughput Units (PTU) are scoped to a deployment. Creating separate deployments per Project gives each an independent, guaranteed TPM allocation. Increasing PTUs on a shared deployment (A) does not enforce per-project minimums. Azure Policy (B) applies subscription-level governance, not per-deployment allocation. System-prompt token budgets (D) are logical instructions that do not affect infrastructure-level throughput limits.

**Ghi nhớ:** PTU gắn với **deployment**. Muốn bảo đảm tối thiểu cho từng project → **mỗi project 1 deployment riêng**.

---

## Q11 — AI Search chậm khi 500 user cùng truy vấn
*Configure semantic search, hybrid search, and vector search for grounding · Hard*

📷 [Ảnh gốc](batch_01/q11.png)

Your Azure AI Search service is experiencing high query latency as the number of concurrent users grows to 500. The index is already optimized. Which configuration change improves query throughput?

- A. Add partitions to increase index storage capacity for the existing dataset
- **B. ✅🟢 Add replicas so each query is served by an independent index copy, distributing concurrent load**
- C. Increase the indexer schedule frequency to keep the index fresher between queries
- D. Reduce the number of retrievable fields in the index schema to simplify query parsing

**Explanation:** Replicas are the query-scaling unit in Azure AI Search: each replica is a full independent copy of the index that serves queries in parallel, directly raising queries-per-second under concurrency. Partitions scale storage and indexing throughput rather than query throughput. Indexer schedule controls freshness, not query capacity. Removing fields gives only a marginal parse-time gain and does not address concurrency.

**Ghi nhớ:** **Replica = nhiều người hỏi (QPS)**. **Partition = nhiều dữ liệu (storage + indexing)**.

---

## Q13 — Chứng minh không phân biệt giới tính ❌
*Apply responsible AI instrumentation, including evaluators, safety evaluations, and explanation tools · Medium*

📷 [Ảnh gốc](batch_01/q13.png)

You need to prove to a regulator that your loan approval AI does not discriminate based on gender. The model does not take gender as an input, but proxy variables (e.g., historical zip code) might correlate. Which evaluation approach is required?

- A. Individual fairness evaluation that verifies similar applicants receive similar scores regardless of protected characteristics
- B. ❌ Equalized odds evaluation that measures true positive and false positive rate parity across gender groups
- **C. ✅ Demographic parity on model outputs across sensitive-attribute groups, surfacing proxy effects**
- D. A demographic parity test run on training data distributions before model training to verify balanced representation

**Explanation:** Demographic parity on model outputs is the disparate-impact test regulators expect: it measures whether outcome rates differ across groups regardless of whether the sensitive attribute is a direct input, which is exactly how proxy effects (like zip code → gender) surface. Individual fairness checks score consistency for similar applicants but does not certify group-level non-discrimination. Equalized odds applies to error parity and requires ground-truth labels. Training-data balance does not certify model behavior — a model can still discriminate on balanced training data.

**Ghi nhớ:**
- **Demographic parity (trên output)** = tỉ lệ kết quả có bằng nhau giữa các nhóm không → lộ ra proxy. Đây là cái regulator cần.
- **Equalized odds** = so tỉ lệ **lỗi** (TPR/FPR), cần nhãn thật.
- **Individual fairness** = người giống nhau → điểm giống nhau (không phải cấp nhóm).
- Kiểm tra **training data** ≠ kiểm tra **hành vi model**.

---

## Q14 — Agent tra cứu AI Search lúc runtime ❌
*Connect retrieval pipelines directly to workflows and agent tools · Easy*

📷 [Ảnh gốc](batch_01/q14.png)

Your agent answers customer questions about product specifications stored in an Azure AI Search index. During a conversation a user asks about a specific model number. How should the agent retrieve the answer at runtime?

- A. Call the Azure AI Search REST API directly from the agent's system prompt using embedded credentials
- B. Use the built-in file search tool pointed at a storage container where index snapshots are exported nightly
- **C. ✅ Register the Azure AI Search index as a knowledge / search tool on the agent so the agent calls it during the conversation**
- D. ❌ Register the search index as an Azure Function tool that wraps the Search SDK and returns ranked results

**Explanation:** Foundry agents natively integrate Azure AI Search as a knowledge or search tool — the agent invokes the search at runtime through the standard tool interface without custom code. A system prompt cannot execute API calls. Nightly snapshots in storage break runtime freshness. Wrapping the SDK in an Azure Function works but is unnecessary boilerplate when the built-in integration exists.

**Ghi nhớ:** Có **built-in tool** thì dùng built-in (Azure AI Search tool). Azure Function wrapper "chạy được" nhưng thừa → đề thi luôn chọn cách native, ít code nhất.

---

## Q16 — Long-term memory vượt context window ❌
*Design workflows, tool-augmented flows, and multistep reasoning pipelines · Hard*

📷 [Ảnh gốc](batch_01/q16.png)

Your agent requires long-term memory persisting across many sessions, but injecting full thread history would exceed the context window. How do you implement scalable semantic long-term memory?

- **A. ✅ Maintain a vector index of summarized past interactions; retrieve the top-K most relevant memories per session**
- B. ❌ Periodically summarize threads into a running plain-text summary prepended to each new session's prompt
- C. Store the raw history in a SQL database and retrieve it on each session
- D. Increase the model's context window to fit the historical threads at once

**Explanation:** Vector-indexed semantic memory keeps the injected context bounded regardless of total history size — only relevant prior interactions are retrieved per query. A growing plain-text summary still expands linearly with history and eventually exceeds the context window. Retrieving the full raw history wastes tokens and degrades attention quality. Larger context windows shift but do not eliminate the problem and raise per-call costs without addressing relevance.

**Ghi nhớ:** Từ khoá **"scalable" + "semantic"** → **vector index + top-K**. Summary chạy dài vẫn lớn dần theo thời gian → không scalable.

---

## Q21 — Role để deploy model mà không xem billing ❌
*Configure security, including managed identity, private networking, keyless credentials, and role policies · Medium*

📷 [Ảnh gốc](batch_01/q21.png)

What Azure RBAC role should you assign to a developer who needs to deploy models but not view billing data?

- A. Owner
- B. ❌ Contributor
- **C. ✅ Foundry Owner**
- D. Reader

**Explanation:** Microsoft explicitly advises against using the Azure AI Developer role for Foundry work — despite its name, it's scoped to Azure Machine Learning workspaces and Foundry hubs, not Foundry projects. Foundry Owner grants both 'build and develop in a project' and 'manage models' permissions, letting a developer deploy models directly, without the default Cost Management read access that the generic Owner and Contributor roles carry at their assigned scope. Reader cannot deploy models at all.

**Ghi nhớ:** Owner/Contributor chung chung **có quyền đọc Cost Management**. **Foundry Owner** = build + deploy model, **không** kèm billing. Azure AI Developer chỉ cho hub/AML, không dùng cho Foundry project.

---

## Q23 — P95 latency tăng vọt ở bước vector search ❌
*Set up observability by implementing tracing, token analytics, safety signals, and latency breakdown · Hard*

📷 [Ảnh gốc](batch_01/q23.png)

The 95th percentile latency of your agent spikes intermittently. Tracing shows that the vector search takes 200 ms normally but occasionally 3 seconds. What should you investigate?

- A. ❌ Model provider outage
- B. Vector index size and the number of vector dimensions configured per document
- C. Azure OpenAI deployment quota throttling at the model layer
- **D. ✅ Search service scaling and partition configuration**

**Explanation:** Intermittent latency on the vector search step — not the model call — points to AI Search infrastructure. Replica count handles concurrent query load and partition count handles index size; both are the documented scaling levers for AI Search. A model provider outage would fail the call rather than slow it. Vector dimensions affect baseline latency uniformly, not intermittent spikes. Model-layer quota throttling would slow the LLM call, not the vector search step shown in the trace.

**Ghi nhớ:** Đọc kỹ trace: chậm ở **bước nào** thì sửa **ở đó**. Chậm ở vector search → xem **AI Search replica/partition**. Outage = **lỗi**, không phải **chậm**. Số chiều vector = chậm **đều**, không phải **thỉnh thoảng**.

---

## Q25 — Giới hạn loại thiết bị gọi AI endpoint
*Configure security, including managed identity, private networking, keyless credentials, and role policies · Medium*

📷 [Ảnh gốc](batch_01/q25.png)

You want to restrict which device types can call your AI endpoint. Which Azure service can you integrate to enforce conditional access?

- A. Microsoft Entra External ID for customer identity flows
- B. Azure API Management with OAuth 2.0 token validation policies
- **C. ✅🟢 Microsoft Entra ID Conditional Access**
- D. Microsoft Defender for Cloud Apps for SaaS session policies

**Explanation:** Microsoft Entra ID Conditional Access evaluates device-state, location, sign-in risk, and other contextual signals before issuing tokens that grant access to the AI endpoint, which is exactly what device-type restrictions require. Entra External ID handles customer or partner identity but lacks corporate device-compliance signals. API Management can validate tokens but cannot itself evaluate device state — it relies on Conditional Access for that decision. Defender for Cloud Apps focuses on SaaS session monitoring, not pre-token device restrictions.

**Ghi nhớ:** Thiết bị / vị trí / rủi ro đăng nhập **trước khi cấp token** → **Entra ID Conditional Access**.

---

## Q31 — Chia chi phí theo từng Foundry project ❌
*Manage quotas, scaling, rate limits, and cost footprints · Medium*

📷 [Ảnh gốc](batch_01/q31.png)

An organization has 10 Foundry projects sharing one hub. Finance needs per-project cost breakdowns in Azure Cost Management without custom billing exports. What is the recommended mechanism?

- A. Apply Azure Policy tag enforcement at the subscription level
- B. Assign each project a dedicated Azure subscription
- C. ❌ Use separate resource groups with unique billing accounts per project
- **D. ✅ Apply cost allocation tags at the Foundry project level and use tag-based Cost Management views**

**Explanation:** Cost allocation tags applied at the Foundry project level propagate to child resource charges, enabling tag-based cost views in Cost Management to break down spending per project without separate subscriptions or billing accounts. Dedicated subscriptions per project would work but are heavy-handed. Resource groups can be tagged, but billing accounts are subscription-level constructs — they cannot be assigned per resource group. Subscription-level policy enforcement applies tags but does not by itself produce per-project breakdowns.

**Ghi nhớ:** Chia chi phí → **tag** + xem theo tag trong Cost Management. Billing account ở cấp **subscription**, không gắn được cho resource group.

---

## Q32 — Canary 5% traffic cho model fine-tuned
*Integrate Foundry projects with CI/CD pipelines · Hard*

📷 [Ảnh gốc](batch_01/q32.png)

A team wants to roll out a fine-tuned model version to 5% of production traffic before full cutover. Which Azure AI Foundry feature enables this?

- **A. ✅🟢 Azure API Management configured as an AI gateway with a weighted backend pool across the two model deployments**
- B. Blue-green deployment with two separate Foundry hubs and Azure Front Door routing
- C. Azure Traffic Manager geographic routing between two regional deployments
- D. Native traffic-split settings between two named deployments on the same Foundry endpoint (an Azure Machine Learning online-endpoint capability, not available in Foundry)

**Explanation:** Azure AI Foundry model deployments (Azure OpenAI-style) don't have built-in percentage-based traffic splitting between named deployments the way Azure Machine Learning managed online endpoints do. To canary a new fine-tuned deployment, put Azure API Management in front of both deployments as an AI gateway and use a weighted backend pool to route a specific percentage (e.g. 5%) of traffic to the new version while the rest stays on the current one. Traffic Manager and Front Door aren't designed for this same-resource, percentage-based canary pattern, and direct named-deployment traffic splitting is an Azure Machine Learning online-endpoint feature, not a Foundry one.

**Ghi nhớ:** Foundry **không có** traffic split native (đó là của **AML online endpoint**). Canary % → **APIM AI gateway + weighted backend pool**.

---

## Q34 — Custom skill chậm khi re-index
*Implement enrichment by using custom or built-in skills for text, images, and layout · Medium*

📷 [Ảnh gốc](batch_01/q34.png)

Your skillset includes a slow custom Web API skill that limits overall indexer throughput. How do you prevent the custom skill from blocking the rest of the skillset on re-indexing runs?

- A. Enable parallel skill execution so the custom skill runs concurrently with other skills rather than blocking the pipeline
- B. Increase the indexer timeout to allow more processing time per document
- C. Deploy the custom skill in a faster Azure region with lower network latency to the indexer
- **D. ✅🟢 Enable skillset execution caching so the indexer reuses stored skill outputs for documents whose inputs have not changed**

**Explanation:** Skillset execution caching stores skill outputs in Azure Storage and reuses them on re-indexing runs when inputs are unchanged, eliminating the slow skill's cost for unchanged documents. Parallel execution does not help re-runs because the slow skill still executes for each document. Increasing timeout permits longer execution but does not avoid the cost. Region selection affects only network latency, not the underlying skill compute.

**Ghi nhớ:** Từ khoá **"re-indexing"** → **enrichment cache** (incremental enrichment, lưu trong Azure Storage). Doc không đổi → không chạy lại skill.

---

## Q36 — Mỗi câu trả lời phải có confidence score
*Implement responsible AI across generative AI and agentic systems · Hard*

📷 [Ảnh gốc](batch_01/q36.png)

Your company policy requires that every AI-generated response include a confidence score. The model does not natively produce confidence scores. How can you implement this compliantly?

- A. Prompt the model to express its own uncertainty using phrases such as 'I am confident' or 'I am not certain'
- **B. ✅🟢 Use a separate small model to evaluate the response and assign a confidence score post-generation**
- C. Ask the user to rate each response and calculate an average
- D. Use Azure AI Content Safety's harm-category confidence thresholds as the response confidence score

**Explanation:** A post-generation evaluator emits a numeric confidence consistently for every response, satisfying the policy without requiring model changes. Model-prompted uncertainty produces inconsistent natural-language hedges, not a programmatic score. User ratings happen after delivery rather than alongside the response. Content Safety confidence scores measure harm-category likelihood, not answer correctness, and cannot substitute for response confidence.

**Ghi nhớ:** Cần **con số** cho **mọi** câu trả lời → **evaluator riêng chấm sau khi sinh**. Điểm Content Safety đo **độc hại**, không đo **đúng sai**.

---

## Q37 — Cấu trúc Foundry cho 2 dự án dùng chung tenant/model
*Choose the appropriate Foundry services for generative AI and agents · Medium*

📷 [Ảnh gốc](batch_01/q37.png)

Your organization runs two AI initiatives — a customer support chatbot and a document intelligence pipeline — that share the same Microsoft Entra ID tenant, Azure OpenAI deployment, and compliance requirements, but need independent storage accounts and deployment logs. What is the optimal Azure AI Foundry structure?

- A. Two separate Foundry resources in different Azure subscriptions to achieve full isolation
- B. One Foundry project with resources labeled by initiative name to logically separate them
- **C. ✅🟢 One Foundry resource with two Foundry projects, each using the standard agent setup with its own bring-your-own storage account and project-scoped diagnostic log routing**
- D. Two Foundry resources — one per initiative — each with its own independently configured connected resources and network settings

**Explanation:** In the current Foundry resource model, the Foundry resource is the top-level governance boundary that holds shared model deployments, security policy, and connections — this is where the shared Microsoft Entra ID tenant, Azure OpenAI deployment, and compliance requirements live. Foundry projects are subresources under that same Foundry resource that isolate development work. With the standard agent setup, each project can bring its own Azure Storage account, so agent data — including files, conversations, and logs — is isolated per project even though both projects sit under one Foundry resource. Diagnostic settings can likewise be routed per project via Azure Monitor. Deploying two separate Foundry resources (A, D) would force you to duplicate the Azure OpenAI model deployment and compliance/network configuration the initiatives are meant to *(bổ sung)* share. One project with labels (B) gives no real storage/log isolation.

**Ghi nhớ:** **Dùng chung** (model, policy, network) → đặt ở **Foundry resource**. **Tách riêng** (storage, log) → **mỗi project** + standard agent setup (BYO storage).

---

## P2-13 — Nhãn sentiment của cả document ❌
*Azure AI Language — Sentiment Analysis · bộ đề practice 25 câu*

📷 [Ảnh gốc](batch_01/p2-q13.png)

You are building a customer support analysis app using Azure AI Language's Sentiment Analysis feature. The app processes product reviews to determine the overall sentiment of the feedback.

You test the app with a document containing one strongly positive review sentence and several neutral sentences describing product specifications without emotional tone.

Which sentiment label will the app return for the document?

- ❌ Mixed
- **✅ Positive**
- Neutral
- Negative *(bổ sung — ảnh bị cắt, đoán là đáp án còn lại)*

**Explanation:**
- *Mixed:* The "Mixed" label is assigned when a document contains both positive and negative sentences. Since the test document contains only positive and neutral sentences, "Mixed" is not appropriate.
- *Positive:* Azure AI Language assigns the "Positive" label because even a single clearly positive sentence can influence the overall sentiment when all other sentences are neutral. The service interprets the document as having a positive sentiment due to the presence of positive feedback.

**Ghi nhớ:** Luật gộp nhãn từ các câu thành nhãn cả document:

| Các câu trong document | Nhãn document |
|---|---|
| Positive + Neutral | **Positive** |
| Negative + Neutral | **Negative** |
| Positive + Negative | **Mixed** |
| Toàn Neutral | **Neutral** |

Neutral **không** làm thành Mixed. Mixed chỉ khi có **cả tích cực lẫn tiêu cực**.

---

# Đợt 02

## Tổng quan đợt 02

> Bộ đề thứ 3 (practice 50 câu), số câu ghi tiền tố `P3-`; bổ sung 7 câu bộ đề thứ 4 (exam mode 50 câu), tiền tố `P4-`. Ảnh **không có lời giải** (chưa bấm *Show Solution*), nên đáp án ✅ là **mình tự xác định** theo Microsoft Learn; câu nào chưa chắc thì đánh dấu ⚠.
> Câu dạng *dropdown*: ảnh chỉ thấy lựa chọn đã chọn, không thấy hết các lựa chọn khác.

| # | Chủ đề (skill measured) | Kết quả |
|---|---|---|
| P3-2 | AI Search — skill trích nội dung file | 🟢 |
| P3-9 | Prompt injection giấu trong ảnh OCR | 🟢 / ❌ (ý 2) |
| P3-10 | Video Indexer — nhận diện nhiều ngôn ngữ | ❌ |
| P3-12 | Metadata accessibility cho biểu đồ | 🟢 |
| P3-14 | Azure Vision — đọc chữ viết tay | ❌ |
| P3-15 | Content Safety — prompt + ảnh + chữ trong ảnh | 🟢 |
| P3-19 | Agent: memory + Foundry IQ + tools | 🟢 |
| P3-20 | Phát hiện regression của agent | 🟢 |
| P3-21 | Model chạy on-prem trên GPU 8 GB | 🟢 |
| P3-24 | Nội dung giáo dục không phù hợp | ❌ |
| P3-27 | Content Safety — custom categories + blocklist | 🟢 |
| P3-28 | Cách xác thực Azure AI Services | 🟢 |
| P3-32 | Tính năng của Translator | 🟢 |
| P3-33 | Cách train CLU | 🟢 |
| P3-34 | CLU đa ngôn ngữ | 🟢 |
| P3-35 | Pattern matching vs CLU | ❌ |
| P3-36 | Agent: structured input + structured output | 🟢 |
| P3-41 | Chấm phần suy luận `<think>` trong dataset | ⬜ bỏ trống |
| P3-42 | gpt-image-1 — base64 nằm ở đâu | 🟢 |
| P3-45 | Chọn model KHÔNG hỗ trợ tool calling | ❌ |
| P3-46 | Quyền xem trace agent | 🟢 |
| P3-47 | Trace + feedback cho prompt flow deployment | ❌ (đã xác minh B) |
| P3-48 | Model router chỉ dùng model đã duyệt | ❌ |
| P4-10 | Knowledge store table projection | 🟢 |
| P4-12 | Lấy connection của project qua SDK | 🟢 |
| P4-20 | Content Understanding agentic mode | 🟢 |
| P4-26 | Content Credentials (C2PA) | 🟢 |
| P4-42 | Evaluator intent resolution | 🟢 |
| P4-44 | AI Search replica khi QPS tăng | 🟢 |
| P4-48 | Tính TPM cho Standard deployment | ⬜ bỏ trống |

**Sai 8/30, bỏ trống 2** — tập trung ôn: prompt flow trace (P3-47), Video Indexer (P3-10), OCR (P3-14), Content Safety vs train model (P3-24), pattern matching (P3-35), chọn model theo khả năng (P3-45), model router subset (P3-48), xử lý prompt injection (P3-9), custom evaluator (P3-41), tính TPM (P4-48).

---

## P3-2 — Skill trích nội dung từ file trong AI Search
*Implement knowledge mining · Easy*

📷 [Ảnh gốc](batch_02/p3-q02.png)

You are building a knowledge mining solution that uses Azure AI Search. You need to extract content from a file within the enrichment pipeline by using AI enrichment. Which built-in skill should you use?

- A. Microsoft.Skills.Text.KeyPhraseExtractionSkill
- B. Microsoft.Skills.Text.SplitSkill
- C. Microsoft.Skills.Text.V3.EntityRecognitionSkill
- **D. ✅🟢 Microsoft.Skills.Util.DocumentExtractionSkill**

**Giải thích** *(tự soạn)*: DocumentExtractionSkill (vẫn là skill hiện hành, nhóm *Utility*, không cần key Foundry Tools) lấy nội dung (text, ảnh) từ một file **bên trong** skillset. Bình thường indexer **tự** tách nội dung file (document cracking) nên labs không cần skill này; chỉ dùng khi muốn **tự điều khiển** bước đó: chọn tham số parse, đặt tên nội dung trong enrichment tree, tạo ảnh chuẩn hoá, hoặc ghép với Text Split để tự chia chunk. Nhận file qua `file_data` (indexer bật `allowSkillsetToReadFileData`). KeyPhrase, Split, EntityRecognition đều chạy trên **text đã có**, không đọc file.

**Ghi nhớ:** "Trích nội dung **từ file** trong pipeline" → **DocumentExtractionSkill** (namespace `Util`, không phải `Text`).

---

## P3-9 — Prompt injection giấu trong ảnh chụp màn hình
*Configure safety filters, guardrails, risk detection · Hard · dropdown*

📷 [Ảnh gốc](batch_02/p3-q09.png)

A Foundry agent drafts support ticket updates from uploaded screenshots; OCR text is added to the prompt. Some screenshots include webpage text that attempts to change the agent's instructions. You need to screen the OCR text before the model is invoked, prevent detected high-risk uploads from reaching the model, and retain original uploads that require a human decision.

- Detection control: **✅🟢 Prompt Shields** (loại *document attack* — truyền OCR text vào `documents`, không phải vào user prompt)
- Handling action: mình chọn *Allow and validate output* ❌ → **✅ Block (không gửi cho model) + giữ lại / quarantine bản gốc cho người duyệt**

**Giải thích** *(tự soạn)*: Chữ trong ảnh là **tấn công gián tiếp** (indirect prompt injection), Prompt Shields phát hiện được. Đề đòi "không cho tới model" nên phải **chặn trước**; "Allow and validate output" vẫn để payload đi vào model. Đề cũng đòi "giữ bản gốc cho người quyết định" nên **không xoá**, mà cất vào chỗ chờ duyệt.

**Ghi nhớ:** Đề có "prevent … from reaching the model" → chọn hành động **chặn trước khi gọi model**. "Retain for human decision" → **quarantine / human review**, không xoá.

---

## P3-10 — Video Indexer nhận diện nhiều ngôn ngữ
*Implement computer vision solutions (video) · Medium*

📷 [Ảnh gốc](batch_02/p3-q10.png)

You are building a video processing app that will use Azure AI Video Indexer to extract insights from videos that contain multi-language content. You need to configure the API calls to enable multilingual identification. Which value should you set for the sourceLanguage parameter?

- A. language detection
- B. multi detection
- **C. ✅ multi-language detection**
- D. multi-lingual detection ❌ *(mình chọn)*

**Giải thích** *(tự soạn)*: Tài liệu Video Indexer: khi index bằng API, chọn tuỳ chọn **multi-language detection** ở `sourceLanguage` (giá trị API là `multi`). Video chỉ có **một** ngôn ngữ nhưng không biết trước → *language detection* (giá trị `auto`). "multi-lingual detection" là tên bịa.

**Ghi nhớ:** Video Indexer: **1 ngôn ngữ chưa biết → `auto` (language detection)**; **nhiều ngôn ngữ trong cùng video → `multi` (multi-language detection)**.

---

## P3-12 — Metadata accessibility cho biểu đồ
*Implement responsible AI / image description · Medium*

📷 [Ảnh gốc](batch_02/p3-q12.png)

A Foundry workflow generates accessibility metadata for images. A CMS uses `altText` (alt attribute), `isDecorative` (true → `alt=""` and suppresses `extendedDescription`), `extendedDescription` (rendered after the image). A bar chart supports the sentence "Q3 revenue increased in all regions" and shows North America $4.2M, Europe $3.1M, Asia-Pacific $2.4M. Which output should you use?

- A. altText chứa toàn bộ số liệu + "vertical blue", extendedDescription rỗng
- B. altText rỗng, isDecorative true, extendedDescription có số liệu
- C. altText "Chart of Q3 results.", extendedDescription "Revenue increased in all regions."
- **D. ✅🟢 altText "Bar chart showing Q3 revenue by region.", isDecorative false, extendedDescription có đủ số liệu 3 vùng**

**Giải thích** *(tự soạn)*: Biểu đồ mang thông tin nên **không phải decorative** (loại B; mà B còn bị ẩn luôn extendedDescription). Hướng dẫn accessibility: **alt text ngắn** cho biết đây là gì, **dữ liệu chi tiết** đặt ở mô tả dài. A nhồi hết vào alt và thêm chi tiết màu sắc vô ích. C không có số liệu, chỉ lặp lại câu đã có trên trang.

**Ghi nhớ:** Ảnh có thông tin → alt **ngắn** + mô tả dài **có dữ liệu**. Decorative chỉ cho ảnh trang trí.

---

## P3-14 — Đọc chữ viết tay bằng Azure Vision
*Implement computer vision solutions · Easy*

📷 [Ảnh gốc](batch_02/p3-q14.png)

You are building an app that will use Azure Vision in Foundry Tools to extract text from scanned images of handwritten text. Which feature should you use?

- A. Azure AI Custom Vision
- B. handwriting analysis
- C. Image Analysis ❌ *(mình chọn)*
- **D. ✅ optical character recognition (OCR)**
- E. Spatial Analysis

**Giải thích** *(tự soạn)*: Đọc chữ in **và chữ viết tay** là tính năng **OCR (Read)**. Image Analysis là tên nhóm tính năng chung (caption, tag, object…); trong SDK Image Analysis 4.0, OCR được gọi bằng `VisualFeatures.READ` — nhưng đề hỏi **tên tính năng** thì chọn **OCR**. "Handwriting analysis" không phải tên tính năng. Custom Vision để train phân loại/phát hiện vật thể; Spatial Analysis để theo dõi người trong video.

**Ghi nhớ:** "Extract text / handwritten" → **OCR (Read)**. Tài liệu nhiều trang, có cấu trúc → Document Intelligence.

---

## P3-15 — Kiểm duyệt prompt + ảnh + chữ trong ảnh
*Configure safety filters and content moderation · Medium*

📷 [Ảnh gốc](batch_02/p3-q15.png)

An app sends user prompts and uploaded reference images to an Azure OpenAI image-generation deployment. It moderates only the prompt text; screenshots can contain visible text and unsafe visual content. You need to classify the prompt, the image, and text extracted from the image before the request reaches the model. Which Content Safety feature should you use?

- A. Protected material detection for text
- **B. ✅🟢 Moderate multimodal content**
- C. Prompt Shields
- D. Groundedness detection

**Giải thích** *(tự soạn)*: API **multimodal** của Content Safety chấm **ảnh + text cùng lúc**, kể cả chữ OCR trong ảnh, theo 4 nhóm tác hại. Prompt Shields tìm **tấn công** (jailbreak), không chấm độc hại. Protected material tìm nội dung có bản quyền. Groundedness kiểm tra câu trả lời có bám nguồn.

**Ghi nhớ:** "Ảnh + text + chữ trong ảnh, chấm độc hại" → **multimodal moderation**.

---

## P3-19 — Memory + knowledge + action cho agent hỗ trợ
*Build agents: memory, knowledge, tools · Medium · dropdown*

📷 [Ảnh gốc](batch_02/p3-q19.png)

A Foundry project hosts a customer support agent. Requirements: persist user preferences across sessions and devices, isolated by authenticated user; use governed product documentation for grounded answers, and invoke an external ITSM API only through approved agent integration endpoints.

- User context integration: **✅🟢 Foundry Agent Service memory**
- Knowledge and action integration: **✅🟢 Foundry IQ knowledge bases and Foundry Agent Service tools**

**Giải thích** *(tự soạn)*: Memory của Agent Service lưu lâu dài, **scope theo user** đã xác thực (`{{$userId}}`), dùng được ở nhiều phiên, nhiều thiết bị. Tài liệu "governed" → **Foundry IQ knowledge base**; gọi API ngoài qua tool đã duyệt (OpenAPI/MCP tool của Agent Service). *(Ảnh không thấy các lựa chọn khác.)*

**Ghi nhớ:** Nhớ lâu theo user → **memory store**. Tài liệu có quản trị → **Foundry IQ**. Gọi API ngoài → **tool** của Agent Service.

---

## P3-20 — Phát hiện regression của agent và báo động
*Monitor and evaluate agents · Medium*

📷 [Ảnh gốc](batch_02/p3-q20.png)

A Foundry support agent uses an AI Search index for grounding and is evaluated before each release with a fixed test dataset (expected answers + task-completion checks). After product catalog updates, it regresses on previously validated questions. You need to detect these regressions and alert operations while minimizing manual review of production conversations.

- A. Diagnostic settings that send Foundry logs and metrics to Log Analytics
- **B. ✅🟢 Scheduled Foundry evaluations with Azure Monitor alert rules**
- C. API Management request and response logging
- D. Distributed tracing for LLM calls, tool calls, and agent decisions

**Giải thích** *(tự soạn)*: Có **bộ test cố định** + muốn **tự động phát hiện** khi dữ liệu nguồn đổi → chạy **evaluation theo lịch** trên bộ test đó và đặt **alert** khi điểm giảm. Log, APIM logging, tracing chỉ ghi lại, không chấm đúng/sai, vẫn phải người đọc.

**Ghi nhớ:** "Regression trên bộ test cố định + cảnh báo" → **scheduled evaluation + alert**. Chấm traffic thật → continuous evaluation.

---

## P3-21 — Model sinh văn bản chạy on-prem, GPU 8 GB
*Select and deploy models · Hard*

📷 [Ảnh gốc](batch_02/p3-q21.png)

An Azure Local environment at a manufacturing site has one Ampere GPU with 8 GB of memory. Maintenance notes must be processed on-premises; internet is intermittent. You need a generative model that can summarize maintenance notes and answer technician questions via chat completions.

- A. Phi-4-mini-reasoning by using Foundry Local
- **B. ✅🟢 Mistral-7B-Instruct-v0.2 by using Foundry Local**
- C. Meta-Llama-3.1-405B-Instruct by using Microsoft Foundry Models
- D. gpt-5.5 by using Azure OpenAI in Microsoft Foundry
- E. text-embedding-3-large by using Azure OpenAI in Microsoft Foundry

**Giải thích** *(tự soạn)*: On-prem + mạng chập chờn → **Foundry Local** (loại C, D, E vì là dịch vụ cloud; E còn là model embedding). Mistral-7B-Instruct là model **chat đa dụng**, bản GPU khoảng 4 GB, vừa 8 GB. Phi-4-mini-reasoning chuyên **toán/lập luận**, không hợp tóm tắt và hỏi đáp chung.

**Ghi nhớ:** On-prem/offline → **Foundry Local**. Chọn model theo **việc** (chat chung vs reasoning) và **bộ nhớ GPU**.

---

## P3-24 — Nội dung giáo dục không phù hợp
*Implement responsible AI · Easy*

📷 [Ảnh gốc](batch_02/p3-q24.png)

An AI-powered e-learning platform generates personalized educational content from user inputs and reference documents. You need to ensure generated content complies with academic standards and avoids inappropriate material.

- A. Enable Azure Translator.
- **B. ✅ Implement Microsoft Foundry Content Safety.**
- C. Train a custom model with additional datasets. ❌ *(mình chọn)*
- D. Use Azure Language in Foundry Tools.

**Giải thích** *(tự soạn)*: "Tránh nội dung không phù hợp" → **Content Safety** (lọc tác hại, có thể thêm custom categories/blocklist cho chuẩn riêng). Train model mới tốn kém và **không bảo đảm** chặn được nội dung xấu. Translator và Language không làm kiểm duyệt.

**Ghi nhớ:** Đề hỏi "avoid inappropriate / harmful" → **Content Safety** trước tiên, không phải train lại model.

---

## P3-27 — Chặn tục tĩu, hate speech + mẫu riêng
*Configure content moderation · Medium · chọn 2*

📷 [Ảnh gốc](batch_02/p3-q27.png)

A social messaging platform uses Foundry Content Safety. You need to identify and restrict harmful text including profanities and hate speech, while allowing customization for specific patterns. Which two actions?

- **A. ✅🟢 Configure harmful patterns using the Custom Categories API.**
- **B. ✅🟢 Enable built-in blocklists in Content Safety Studio.**
- C. Enable encryption at rest with customer-managed keys.
- D. Use the Analyze Image API for text analysis.

**Giải thích** *(tự soạn)*: Blocklist có sẵn (vd profanity) bắt từ tục; **custom categories** dạy Content Safety nhận diện **mẫu riêng** của bạn. CMK là mã hoá dữ liệu, không lọc nội dung. Analyze Image dành cho ảnh.

**Ghi nhớ:** Từ cụ thể → **blocklist**. Khái niệm/mẫu riêng → **custom categories**.

---

## P3-28 — Cách xác thực tới Azure AI Services
*Plan and manage: security · Easy · chọn 2*

📷 [Ảnh gốc](batch_02/p3-q28.png)

You plan to build an app that will use Microsoft Foundry. Which two methods can you use to authenticate to Azure AI Services?

- A. a SAML token
- **B. ✅🟢 a subscription key**
- **C. ✅🟢 Microsoft Entra ID**
- D. Kerberos

**Giải thích** *(tự soạn)*: Hai cách: **key** (header `api-key` / `Ocp-Apim-Subscription-Key`) và **token Entra ID** (keyless, khuyên dùng). SAML và Kerberos không dùng để gọi API này.

**Ghi nhớ:** Key hoặc Entra ID. Production → Entra ID + managed identity.

---

## P3-32 — Tính năng của Translator
*Implement natural language solutions · Easy · chọn 3*

📷 [Ảnh gốc](batch_02/p3-q32.png)

Which three features are available in the Azure Translator in Foundry Tools service?

- **A. ✅🟢 Detect language**
- **B. ✅🟢 Dictionary lookup**
- C. Entity extraction
- D. Intent recognition
- **E. ✅🟢 Transliterate**

**Giải thích** *(tự soạn)*: Translator có: translate, **detect**, **transliterate** (đổi chữ viết, vd Kanji → Latin), **dictionary lookup / examples**, document translation. Entity extraction thuộc Azure Language; intent recognition thuộc CLU.

**Ghi nhớ:** Translator = dịch + nhận diện ngôn ngữ + đổi chữ viết + từ điển. Entity/intent → **Language/CLU**.

---

## P3-33 — Cách train model CLU
*Implement natural language solutions · Easy*

📷 [Ảnh gốc](batch_02/p3-q33.png)

You are building a model that uses Conversational Language Understanding (CLU). Which training methods can you use?

- A. advanced, deterministic, and standard
- B. advanced only
- C. deterministic only
- **D. ✅🟢 standard and advanced only**
- E. standard only

**Giải thích** *(tự soạn)*: CLU có 2 chế độ train: **standard** (nhanh, miễn phí, chỉ tiếng Anh) và **advanced** (lâu hơn, chính xác hơn, đa ngôn ngữ). "Deterministic" không phải chế độ train.

**Ghi nhớ:** CLU training = **standard** hoặc **advanced**. Cần đa ngôn ngữ → advanced.

---

## P3-34 — Tối ưu CLU đa ngôn ngữ, ít công sức
*Implement natural language solutions · Medium*

📷 [Ảnh gốc](batch_02/p3-q34.png)

You create a CLU model that will serve multiple languages. You need to optimize performance with minimal development effort.

- **A. ✅🟢 Add utterances for languages that are performing poorly in the model.**
- B. Configure the app to only query utterances in the language that was used to train the model.
- C. Create separate projects for each language.
- D. Train the model by using utterances in multiple languages and only query the model by using the project language.

**Giải thích** *(tự soạn)*: Project CLU đa ngôn ngữ: train bằng 1 ngôn ngữ vẫn hiểu các ngôn ngữ khác; ngôn ngữ nào kém thì **thêm utterance của ngôn ngữ đó**. Tách project theo ngôn ngữ thì tốn công gấp nhiều lần. B và D bỏ mất lợi ích đa ngôn ngữ.

**Ghi nhớ:** CLU multilingual: **1 project**, ngôn ngữ nào yếu thì **bổ sung utterance** cho ngôn ngữ đó.

---

## P3-35 — Khi nào dùng pattern matching thay CLU
*Implement speech / language solutions · Medium*

📷 [Ảnh gốc](batch_02/p3-q35.png)

An app recognizes intent and entities of user utterances in real time. You are evaluating intent recognition with Azure Speech and Azure Language, or simple pattern matching. When should you use pattern matching?

- **A. ✅ You are only interested in matching strictly what the user said.**
- B. You must manage the model by using a web app.
- C. You must use a machine learned entity.
- D. You must use a prebuilt entity. ❌ *(mình chọn)*

**Giải thích** *(tự soạn)*: Tài liệu Speech: dùng **pattern matching** khi chỉ cần khớp **đúng nguyên văn** câu người dùng nói, không cần hiểu câu nói khác ý. Cần model học từ dữ liệu, entity machine-learned, prebuilt entity, quản lý trên web (Language Studio) → **CLU**.

**Ghi nhớ:** "Strictly what the user said" → **pattern matching**. Cần hiểu biến thể câu nói → **CLU**.

---

## P3-36 — Agent bắt buộc có mã khách hàng + trả đúng JSON
*Build agents: tools, structured I/O · Hard · chọn 2*

📷 [Ảnh gốc](batch_02/p3-q36.png)

Agent1 (Foundry Agent Service) uses an OpenAPI tool to call an order management API. Several tenants share the same agent version; the customer identifier varies by tenant and is known at invocation time. Agent1 sometimes calls the tool without the identifier and sometimes returns prose instead of the required JSON. The solution must ensure the identifier is required for each invocation, passed to the OpenAPI tool at run time, and the response matches the JSON schema.

- A. An OpenAPI tool authentication definition that uses a project connection
- B. A tool-choice setting that requires Agent1 to call the OpenAPI tool
- C. An agent instruction that tells the model to ask for the customer identifier and respond in JSON
- **D. ✅🟢 A structured output that specifies the required response JSON schema**
- **E. ✅🟢 A required structured input for the customer identifier that is bound to the OpenAPI tool argument**

**Giải thích** *(tự soạn)*: **Structured input** (bắt buộc, gắn vào tham số tool) bảo đảm mỗi lần gọi đều có mã khách hàng, truyền lúc chạy. **Structured output** ép câu trả lời đúng schema. Dặn trong instructions (C) chỉ là "nhờ", không bảo đảm. Tool choice ép gọi tool nhưng không bảo đảm có tham số. Auth không liên quan.

**Ghi nhớ:** "Bảo đảm" (ensure) → dùng **cơ chế ép** (structured input/output), không dùng lời dặn trong prompt.

---

## P3-41 — Chấm phần suy luận đã lưu trong dataset
*Evaluate models and agents · Hard*

📷 [Ảnh gốc](batch_02/p3-q41.png)

A Foundry project has DeepSeek-R1. A JSONL dataset stores prompts, planning constraints, and assistant messages with reasoning inside `<think>` tags before the final answer. Task-completion evaluation passes rows whose reasoning contains false routing assumptions. You need to evaluate the stored reasoning for false routing assumptions **without generating new responses**, returning a per-row score and explanation.

- A. Dataset evaluation with the Coherence evaluator on the final answer
- **B. ✅ Dataset evaluation with a custom evaluator that extracts the reasoning segment and applies a routing-assumption rubric** ⬜ *(mình bỏ trống)*
- C. Model evaluation that reruns the prompts and compares task-completion scores
- D. Agent trace evaluation that aggregates rows by low coherence score

**Giải thích** *(tự soạn)*: Không sinh câu trả lời mới → **dataset evaluation** (chấm dữ liệu có sẵn, loại C). Cần soi **phần `<think>`** theo một tiêu chí riêng → **custom evaluator** (LLM-judge với rubric riêng), trả điểm + lý do từng dòng. Coherence chỉ đo câu trả lời có mạch lạc, không bắt được giả định sai.

**Ghi nhớ:** Không chạy lại model → **dataset evaluation**. Tiêu chí riêng không có sẵn → **custom evaluator**.

---

## P3-42 — gpt-image-1: ảnh base64 nằm ở đâu
*Build generative AI apps: image generation · Easy*

📷 [Ảnh gốc](batch_02/p3-q42.png)

An app calls the Azure OpenAI REST API for gpt-image-1 and displays thumbnails of the generated images. You need to find the base64-encoded image data in the JSON response.

- A. the ids array element
- B. the images array element
- C. the imageURL array element
- **D. ✅🟢 the data array element**

**Giải thích** *(tự soạn)*: Response có mảng `data`, mỗi phần tử chứa `b64_json` (gpt-image-1 luôn trả base64; DALL-E có thể trả `url`).

**Ghi nhớ:** Ảnh sinh ra → `data[i].b64_json`.

---

## P3-45 — Chọn model KHÔNG hỗ trợ tool calling
*Select and deploy models · Hard · kéo thả*

📷 [Ảnh gốc](batch_02/p3-q45.png)

Pipelines: (1) bug-fix suggestion, text input up to 250,000 tokens, returns text; (2) field report summarization, text + image + audio input, returns text. The selected models must **not** support tool calling. Models: AI21-Jamba-1.5-Large, Codestral-2501, gpt-4o, Mistral-Large-2411, Phi-3.5-vision-instruct, Phi-4-multimodal-instruct.

- Bug-fix suggestion: mình chọn gpt-4o ❌ → **✅ Codestral-2501**
- Field report summarization: mình chọn gpt-4o ❌ → **✅ Phi-4-multimodal-instruct**

**Giải thích** *(tự soạn)*: gpt-4o **có** tool calling nên loại ngay (đề đòi không hỗ trợ). Codestral-2501: model code, context ~262K (> 250K), **không** tool calling. Mistral-Large-2411 có tool calling, context chỉ 128K. Jamba-1.5-Large context 256K nhưng **có** tool calling. Phi-4-multimodal-instruct nhận **text + ảnh + audio**, không tool calling; Phi-3.5-vision không nhận audio.

**Ghi nhớ:** Đọc kỹ điều kiện **phủ định** ("must NOT support"). Chọn model theo 3 cột: **context window**, **modality đầu vào**, **tool calling** (xem model card trong catalog).

---

## P3-46 — Cho kỹ sư vận hành xem trace của agent
*Monitor agents · Medium · dropdown*

📷 [Ảnh gốc](batch_02/p3-q46.png)

A Foundry agent's project has no connected telemetry resource. An operations engineer has Foundry User on the project but no access to monitoring resources. You need to let the engineer inspect recent agent executions (tool calls, token usage, latency) without changing agent code.

- Observability setup: **✅🟢 Connect Application Insights to the project**
- Required role assignment: **✅🟢 Assign Log Analytics Reader on the connected Application Insights resource**

**Giải thích** *(tự soạn)*: Trace của agent được lưu ở **Application Insights** gắn với project; xem trace trong portal cần quyền **đọc dữ liệu log** trên resource đó (Log Analytics Reader). Reader trên deployment hay Storage Blob Data Reader không cho xem trace.

**Ghi nhớ:** Xem trace = **App Insights gắn vào project** + **Log Analytics Reader** trên App Insights.

---

## P3-47 — Bật trace + thu feedback cho prompt flow deployment ❌
*Monitor generative AI apps · Medium*

📷 [Ảnh gốc](batch_02/p3-q47.png)

A generative AI app deployed with Microsoft Foundry uses a flow (prompt flow). You plan to collect trace data per request, aggregate metrics, and user feedback. You need to enable tracing and collect feedback for the deployment with minimal administrative effort.

- A. Add environment variables to the YAML file of the deployment.
- **B. ✅ Add properties to the YAML file of the deployment.**
- C. ❌ From Deployment, configure the Application Insights diagnostics settings. *(mình chọn)*
- D. Modify the YAML file of the flow deployment

**Giải thích** *(đã đối chiếu Microsoft Learn 2026-12-06)*: Tài liệu "Enable trace and collect feedback for a flow deployment": deploy bằng UI thì bật **Application Insights diagnostics** trong *Advanced settings* của wizard; deploy bằng SDK/CLI thì **thêm property `app_insights_enabled: true`** vào YAML deployment. Biến môi trường (A) chỉ cần khi gửi tới **App Insights khác**. Feedback có sẵn endpoint `/feedback`. Đáp án là **B**: app **đã deploy rồi**, chỉ cần 1 dòng property, tự gửi về App Insights đã liên kết → ít công nhất. C chỉ có trong wizard lúc **tạo** deployment trên portal. Trang Learn này chỉ áp dụng cho hub-based project (classic). Ghi chú: **prompt flow sẽ retire 2027-04-20** → chuyển sang Agent Framework.

**Ghi nhớ:** Flow deployment: trace = `app_insights_enabled: true` (property) hoặc bật trong wizard. Biến môi trường chỉ khi dùng App Insights khác.

---

## P3-48 — Model router chỉ dùng model đã duyệt
*Select and deploy models · Medium*

📷 [Ảnh gốc](batch_02/p3-q48.png)

A Foundry Agent Service support agent: only gpt-4.1, gpt-4.1-mini, gpt-5, and o4-mini are approved. You plan to use a model router deployment. You need to prevent routing to unapproved models while preserving automatic failover.

- A. Create a direct deployment of gpt-4.1-mini.
- B. Create a model router deployment that uses all supported models. ❌ *(mình chọn)*
- **C. ✅ Create a model router deployment that uses a custom subset containing gpt-4.1-mini and gpt-4.1.**
- D. Create a model router deployment that uses only gpt-4.1-mini.

**Giải thích** *(tự soạn)*: Model router cho chọn **custom subset** (danh sách model được phép). "All supported models" có thể định tuyến sang model chưa duyệt. Subset chỉ 1 model (D) hoặc deploy trực tiếp (A) thì **không còn model dự phòng** để failover. Subset ≥ 2 model đã duyệt thì đạt cả hai yêu cầu.

**Ghi nhớ:** Model router: giới hạn model bằng **custom subset**; giữ failover → subset **ít nhất 2 model**.

---

## Bổ sung: bộ đề 4 (exam mode 50 câu)

> Câu `P4-…` lấy từ bộ đề thứ 4, gửi thêm cùng ngày. Ảnh cũng không có lời giải.

## P4-10 — Lưu enrichment ra bảng trong Storage
*Implement knowledge mining · Easy*

📷 [Ảnh gốc](batch_02/p4-q10.png)

Your skillset enriches documents and you want to keep the enriched output (entities, key phrases, OCR text) as tables in Azure Storage for analytics. What should you configure?

- **A. ✅🟢 A knowledge store with table projections**
- B. A synonym map that stores enriched terms
- C. A suggester that saves enriched fields
- D. A scoring profile that exports enrichments

**Giải thích** *(tự soạn)*: **Knowledge store** lưu kết quả của skillset ra Azure Storage: **table projection** → Azure Table (dùng cho Power BI/phân tích), **object projection** → blob JSON, **file projection** → ảnh. Synonym map, suggester, scoring profile đều là tính năng **truy vấn** của index.

**Ghi nhớ:** Giữ enrichment ra Storage để phân tích → **knowledge store**; dạng bảng → **table projection**.

---

## P4-12 — Dùng connection của project, không hard-code
*Set up Foundry projects and connections · Easy*

📷 [Ảnh gốc](batch_02/p4-q12.png)

Your app must use a connection that's defined in the Foundry project (for example to Azure AI Search) without hard-coding the target's details. What should the app do?

- A. Create a new search service at startup
- B. Copy the AI Search admin key into the source code
- C. Read the connection from the model card
- **D. ✅🟢 Retrieve the connection from the project through the SDK**

**Giải thích** *(tự soạn)*: `project_client.connections.get(name)` (hoặc `get_default(type)`) trả endpoint và cách xác thực đã cấu hình trong project, nên code không chứa địa chỉ hay key. Model card chỉ mô tả model.

**Ghi nhớ:** Dùng tài nguyên đã nối vào project → **`project.connections.get(...)`** qua SDK.

---

## P4-20 — Content Understanding: tính lại tổng, đối chiếu dòng chi tiết
*Implement information extraction · Medium*

📷 [Ảnh gốc](batch_02/p4-q20.png)

A finance team needs Content Understanding to reason over evidence in a complex statement, such as recalculating totals and validating them against the line items, not just extract fields. Which analyzer option is designed for this?

- A. A synonym map in Azure AI Search
- B. Batch transcription of the statement
- **C. ✅🟢 Agentic mode (workflow set to agentic)**
- D. prebuilt-read with layout disabled

**Giải thích** *(tự soạn)*: Chế độ trích xuất thường chỉ **lấy** giá trị field. Chế độ **agentic** (`config.workflow="agentic"`, API `2026-06-01-preview`; đã kiểm chứng trên Microsoft Learn; tiền thân gần giống là *pro mode* của `2025-05-01-preview`, đã retire) cho analyzer **lập luận nhiều bước**: tính lại, đối chiếu chéo, kiểm tra nhất quán. Các lựa chọn khác không thuộc Content Understanding hoặc làm giảm khả năng.

**Ghi nhớ:** Cần **suy luận / kiểm tra chéo** chứ không chỉ trích field → Content Understanding **agentic mode**.

---

## P4-26 — Chứng minh ảnh do AI tạo
*Implement responsible AI · Easy*

📷 [Ảnh gốc](batch_02/p4-q26.png)

A publisher must be able to prove that an image was generated by AI in your Foundry app. Which platform feature helps?

- A. Saving each image as a JPEG file
- **B. ✅🟢 Content Credentials (C2PA) metadata**
- C. A lower Top P for the image model
- D. A larger image size for each output

**Giải thích** *(tự soạn)*: Ảnh do model của Azure OpenAI/Foundry tạo được gắn **Content Credentials** theo chuẩn **C2PA**: metadata có ký số cho biết nguồn gốc AI, kiểm tra được bằng công cụ xác minh.

**Ghi nhớ:** Chứng minh nguồn gốc AI → **Content Credentials (C2PA)**.

---

## P4-42 — Agent hiểu sai ý người dùng
*Evaluate agents · Easy*

📷 [Ảnh gốc](batch_02/p4-q42.png)

An agent often misunderstands what users want and solves the wrong problem. Which agent evaluator targets this?

- **A. ✅🟢 Intent resolution**
- B. Similarity
- C. Tool call accuracy
- D. Fluency

**Giải thích** *(tự soạn)*: Bộ evaluator cho agent: **Intent resolution** (hiểu đúng ý người dùng), **Tool call accuracy** (gọi đúng tool, đúng tham số), **Task adherence** (làm đúng nhiệm vụ/chỉ dẫn). Similarity so với đáp án mẫu; Fluency đo văn có trôi chảy.

**Ghi nhớ:** Hiểu sai ý → **intent resolution**; gọi tool sai → **tool call accuracy**; lạc nhiệm vụ → **task adherence**.

---

## P4-44 — Query tăng gấp đôi, bị throttle
*Implement knowledge mining · Easy*

📷 [Ảnh gốc](batch_02/p4-q44.png)

The number of queries per second sent to your Azure AI Search service has doubled, and some queries are now throttled. The index size and document count haven't changed. What should you add?

- A. A new index
- **B. ✅🟢 Replicas**
- C. A synonym map
- D. Partitions

**Giải thích** *(tự soạn)*: **Replica** = bản sao để chia tải truy vấn (QPS) và tăng sẵn sàng. **Partition** = thêm dung lượng lưu trữ và tốc độ indexing. Dữ liệu không đổi, chỉ QPS tăng → thêm replica. (Trùng ý với Q11 đợt 01.)

**Ghi nhớ:** QPS tăng → **replica**. Dữ liệu tăng → **partition**.

---

## P4-48 — Tính TPM cần cho Standard deployment
*Manage quotas and rate limits · Medium*

📷 [Ảnh gốc](batch_02/p4-q48.png)

You're planning capacity for a Standard deployment. Each request uses about 2,000 input tokens and 500 output tokens, and you expect 60 requests per minute at peak. Which quota setting must cover this?

- A. A temperature of at least 0.7
- B. Requests per day of at least 60
- **C. ✅ Tokens per minute (TPM) of at least about 150,000** ⬜ *(mình bỏ trống)*
- D. A context window of at least 150,000 tokens

**Giải thích** *(tự soạn)*: TPM tính **cả input lẫn output**: (2.000 + 500) × 60 = **150.000 TPM**. Context window là giới hạn **mỗi request** (2.500 token, nhỏ). Quota Azure OpenAI tính theo phút, không theo ngày; temperature không liên quan.

**Ghi nhớ:** TPM cần = (input + output token mỗi request) × số request mỗi phút. Với `capacity`, 1 đơn vị = 1.000 TPM → cần khoảng 150.

---

# Bảng mẹo nhanh (mọi đợt)

| Thấy từ khoá… | Chọn… |
|---|---|
| Chỉ truy cập từ VNet | Private Endpoint + Private DNS + tắt public |
| Thiết bị / vị trí / rủi ro sign-in | Entra ID Conditional Access |
| Deploy model, không xem billing | Foundry Owner |
| Nhiều user cùng query (QPS) | AI Search **replica** |
| Dữ liệu lớn / indexing | AI Search **partition** |
| Re-index, skill chậm | Enrichment (execution) cache |
| API ngoài giới hạn RPS | batchSize + degreeOfParallelism + token bucket |
| Lỗi tạm thời trong skill | Null + continue on partial failure + incremental re-run |
| Đảm bảo TPM cho từng project | Mỗi project 1 PTU deployment |
| Chia chi phí theo project | Cost allocation tags |
| Canary x% | APIM AI gateway + weighted backend |
| Streaming + safety, latency thấp | Asynchronous Filter mode |
| Memory dài hạn, scalable | Vector index + top-K |
| Agent cần tìm trong AI Search | Built-in Azure AI Search tool |
| Regulator, proxy variable | Demographic parity trên output |
| Confidence score cho mọi câu | Evaluator riêng sau khi sinh |
| Sentiment: positive + neutral | Positive (Mixed chỉ khi có positive + negative) |
| Trích nội dung file trong skillset | DocumentExtractionSkill |
| Chữ trong ảnh/tài liệu cố đổi lệnh agent | Prompt Shields (document attack) + chặn & quarantine cho người duyệt |
| Video nhiều ngôn ngữ | Video Indexer `sourceLanguage` = multi-language detection (`multi`) |
| Đọc chữ viết tay | OCR (Read) |
| Ảnh + text + chữ trong ảnh, chấm độc hại | Content Safety multimodal |
| Tránh nội dung không phù hợp | Content Safety (không train model mới) |
| Từ cụ thể / mẫu riêng | Blocklist / custom categories |
| Regression trên bộ test cố định + cảnh báo | Scheduled evaluation + Azure Monitor alert |
| On-prem, mạng chập chờn | Foundry Local + model chat vừa GPU |
| CLU training | Standard hoặc Advanced |
| CLU đa ngôn ngữ, ngôn ngữ nào yếu | Thêm utterance cho ngôn ngữ đó |
| Khớp đúng nguyên văn câu nói | Pattern matching (không cần CLU) |
| Agent phải có tham số + trả đúng JSON | Structured input (gắn vào tool) + structured output |
| Chấm dữ liệu có sẵn, tiêu chí riêng | Dataset evaluation + custom evaluator |
| Ảnh gpt-image-1 trong response | `data[].b64_json` |
| Model "must NOT support tool calling" | Xem model card: context, modality, tool calling |
| Xem trace agent | App Insights gắn project + Log Analytics Reader |
| Model router chỉ model đã duyệt + failover | Custom subset ≥ 2 model |
| Lưu enrichment ra bảng để phân tích | Knowledge store + table projection |
| Dùng tài nguyên đã nối vào project | `project.connections.get(...)` qua SDK |
| Content Understanding cần tính lại / đối chiếu | Agentic mode |
| Chứng minh ảnh do AI tạo | Content Credentials (C2PA) |
| Agent hiểu sai ý người dùng | Intent resolution evaluator |
| Tính TPM cần | (input + output token) × request/phút |
