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

| Đợt | Ngày | Nguồn | Số câu | Sai |
|---|---|---|---|---|
| [01](#đợt-01) | 2026-12-04/05 | Practice 40 câu + practice 25 câu | 18 | 8 |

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

> `P2-…` = câu từ bộ đề thứ 2 (practice 25 câu), không chung số với bộ 40 câu.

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
