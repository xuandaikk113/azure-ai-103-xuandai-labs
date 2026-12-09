# Câu hỏi khó cần ôn — AI-103

> Các câu khó / sai trong các bài practice, **xếp theo chương** (00 → 09) cho khớp với lab và `_REVIEW.md`.
> Câu hỏi + đáp án giữ nguyên tiếng Anh (như đề thi). Phần **Ghi nhớ** là tóm tắt tiếng Việt.
> ✅ = đáp án đúng · ❌ = mình đã chọn sai · 🟢 = mình đã chọn đúng · ⬜ = bỏ trống. Chỗ ảnh bị cắt mất giải thích đánh dấu *(bổ sung)*.
> Kiến thức + bẫy rút ra từ các câu này đã gom vào `_REVIEW.md` của từng chương (mục **Bẫy từ đề practice**). Quiz: [`quiz.html`](quiz.html).

## Mục lục theo chương

| Chương | Chủ đề | Số câu | Sai / bỏ trống |
|---|---|---|---|
| [00](#00--nền-tảng-azure-mạng-rbac-chi-phí) | Nền tảng Azure: mạng, RBAC, chi phí | 6 | 4 |
| [01](#01--foundry-setup-deployment-model-content-safety) | Foundry setup, deployment, model, Content Safety | 14 | 7 |
| [02](#02--genai-chat-prompt-ảnh-sinh-ra) | GenAI chat, prompt, ảnh sinh ra | 3 | 1 |
| [03](#03--build--deploy-agent-tool-guardrail) | Build & deploy agent, tool, guardrail | 6 | 3 |
| [04](#04--hội-thoại--memory-của-agent) | Hội thoại & memory của agent | 3 | 2 |
| [05](#05--multi-agent) | Multi-agent | 1 | 0 |
| [06](#06--rag-ai-search-foundry-iq) | RAG, AI Search, Foundry IQ | 11 | 4 |
| [07](#07--vision-language-speech) | Vision, Language, Speech | 16 | 9 |
| [08](#08--trích-xuất-thông-tin-di-cu) | Trích xuất thông tin (DI, CU) | 7 | 5 |
| [09](#09--evaluation-tracing-monitoring) | Evaluation, tracing, monitoring | 8 | 3 |

Tổng **75 câu** (đã gộp 2 câu lặp lại: P5-47 = P3-21, P5-36 = P3-47).

## Nguồn câu hỏi (đợt)

Đợt chỉ còn là **nhãn** ở dòng in nghiêng dưới tên mỗi câu. Ảnh gốc giữ nguyên theo thư mục đợt.

| Đợt | Ngày | Nguồn | Tiền tố | Ảnh |
|---|---|---|---|---|
| 01 | 2026-12-04/05 | Practice 40 câu + practice 25 câu | `Q…`, `P2-…` | `batch_01/` |
| 02 | 2026-12-06 | Bộ đề 3 (50 câu) + bộ đề 4 (exam mode 50 câu); ảnh không có lời giải, đáp án tự xác định theo Microsoft Learn | `P3-…`, `P4-…` | `batch_02/` |
| 03-04 | 2026-12-08 | Bộ đề 5 + bộ đề 6 (50 câu mỗi bộ); **có lời giải Microsoft** | `P5-…`, `P6-…` | `batch_03_04/` |

**Đáp án ✅ là đáp án chuẩn của Microsoft** (lời giải *Show Solution*); câu nào ảnh không có lời giải thì đã đối chiếu Microsoft Learn.

## Cách thêm câu mới

1. Chép ảnh vào `review_questions/batch_NN/`, tên theo số câu (`q05.png`; bộ đề khác thêm tiền tố, vd `p7-q13.png`).
2. Thêm block `### <id> — <tiêu đề> <kết quả>` vào **đúng chương** bên dưới; dòng in nghiêng ghi `*Đợt NN · skill · độ khó*`. Thêm 1 dòng vào bảng tổng quan + bảng mẹo của chương.
3. Câu trùng câu cũ → **không** tạo block mới, chỉ thêm ảnh vào dòng 📷 của câu cũ.
4. Bẫy rút ra → thêm vào mục **Bẫy từ đề practice** trong `_REVIEW.md` của chương. Thêm câu vào `quiz.html`.

## Cách đọc đề (áp dụng mọi chương)

- **Chữ trong đề quyết định đáp án.** "Prevent … from reaching the model" → chặn **trước** khi gọi model. "Retain for human decision" → **quarantine**, không xoá. "Must **NOT** support…" → đề hỏi ngược.
- **"Ensure / bảo đảm" → chọn cơ chế ép**, không chọn "dặn trong prompt" (P3-36, Q36).
- **Câu hỏi về mạng thì đáp án là control mạng.** Gán role không tạo hay chặn đường mạng (Q6).
- **Đáp án "nghe mạnh" thường là mồi**: train model mới (P3-24), Contributor (Q21), "dùng tất cả model" (P3-48).
- **Chọn cách nhẹ nhất mà vẫn đủ**: tag thay vì tách subscription (Q31); 1 project CLU + thêm utterance (P3-34); Foundry portal để tạo agent (P6-28).
- **Đề hỏi 2 triệu chứng → đáp án phải xử lý cả hai** (P5-20: multilingual VAD **và** echo cancellation).

---

# 00 · Nền tảng Azure: mạng, RBAC, chi phí

Kiến thức đầy đủ: [`00/_REVIEW.md`](../00_azure_foundations/_REVIEW.md).

| Câu | Chủ đề | Đợt | Kết quả |
|---|---|---|---|
| [Q6](#q6--foundry-chỉ-truy-cập-được-từ-1-vnet-) | Private networking cho Foundry | 01 | ❌ |
| [Q21](#q21--role-để-deploy-model-mà-không-xem-billing-) | RBAC — Foundry Owner | 01 | ❌ |
| [Q25](#q25--giới-hạn-loại-thiết-bị-gọi-ai-endpoint) | Conditional Access theo thiết bị | 01 | 🟢 |
| [Q31](#q31--chia-chi-phí-theo-từng-foundry-project-) | Chia chi phí theo project | 01 | ❌ |
| [P3-28](#p3-28--cách-xác-thực-tới-azure-ai-services) | Cách xác thực Azure AI Services | 02 | 🟢 |
| [P6-25](#p6-25--chỉ-app-trong-subscription-gọi-được-azure-openai-) | Disabled + private endpoint | 03-04 | ❌ |

**Mẹo nhanh**

| Thấy từ khoá… | Chọn… | Câu |
|---|---|---|
| Chỉ truy cập từ VNet | Private Endpoint + Private DNS + tắt public | Q6 |
| Chỉ app trong Azure subscription gọi được | Public network access = **Disabled** + private endpoint (*Selected networks* vẫn là public) | P6-25 |
| Chặn theo thiết bị / vị trí / rủi ro sign-in | Entra ID **Conditional Access** | Q25 |
| Deploy model nhưng không xem billing | **Foundry Owner** | Q21 |
| Chia chi phí theo project | **Cost allocation tags** | Q31 |
| Cách xác thực tới Azure AI Services | **Key** hoặc **Entra ID** (không SAML, không Kerberos) | P3-28 |

### Q6 — Foundry chỉ truy cập được từ 1 VNet ❌
*Đợt 01 · Configure security, including managed identity, private networking, keyless credentials, and role policies · Medium*

📷 [Ảnh gốc](batch_01/q06.png)

Your Foundry resource must be reachable only from a specific VNet for compliance, with all public network access blocked. Internal applications still need to call the chat completions endpoint. Which configuration achieves this?

- A. Restrict public network access using IP firewall rules that list the corporate egress IP range
- B. ❌ Disable public network access and grant the calling application's managed identity the Cognitive Services OpenAI User role
- C. Configure a service endpoint on the VNet subnet pointing to Microsoft.CognitiveServices
- **D. ✅ Disable public network access and create a private endpoint in the VNet resolving the Foundry private DNS zone**

**Explanation:** A private endpoint exposes the Foundry resource via a private IP inside the VNet and, combined with disabling public network access, restricts ingress to that VNet exclusively. IP firewall rules permit listed corporate IPs but still leave a public surface exposed. Role assignment is an authorization control, not a network control. Service endpoints predate private endpoints, do not provide a private IP, and are not the recommended pattern for Foundry/Cognitive Services private connectivity.

**Ghi nhớ:** Câu hỏi về **mạng** → đáp án phải là control **mạng**. Role (RBAC) là **phân quyền**, không chặn mạng. Chỉ-từ-VNet = **Private Endpoint + Private DNS zone + tắt public access**.

---

### Q21 — Role để deploy model mà không xem billing ❌
*Đợt 01 · Configure security, including managed identity, private networking, keyless credentials, and role policies · Medium*

📷 [Ảnh gốc](batch_01/q21.png)

What Azure RBAC role should you assign to a developer who needs to deploy models but not view billing data?

- A. Owner
- B. ❌ Contributor
- **C. ✅ Foundry Owner**
- D. Reader

**Explanation:** Microsoft explicitly advises against using the Azure AI Developer role for Foundry work — despite its name, it's scoped to Azure Machine Learning workspaces and Foundry hubs, not Foundry projects. Foundry Owner grants both 'build and develop in a project' and 'manage models' permissions, letting a developer deploy models directly, without the default Cost Management read access that the generic Owner and Contributor roles carry at their assigned scope. Reader cannot deploy models at all.

**Ghi nhớ:** Owner/Contributor chung chung **có quyền đọc Cost Management**. **Foundry Owner** = build + deploy model, **không** kèm billing. Azure AI Developer chỉ cho hub/AML, không dùng cho Foundry project.

---

### Q25 — Giới hạn loại thiết bị gọi AI endpoint
*Đợt 01 · Configure security, including managed identity, private networking, keyless credentials, and role policies · Medium*

📷 [Ảnh gốc](batch_01/q25.png)

You want to restrict which device types can call your AI endpoint. Which Azure service can you integrate to enforce conditional access?

- A. Microsoft Entra External ID for customer identity flows
- B. Azure API Management with OAuth 2.0 token validation policies
- **C. ✅🟢 Microsoft Entra ID Conditional Access**
- D. Microsoft Defender for Cloud Apps for SaaS session policies

**Explanation:** Microsoft Entra ID Conditional Access evaluates device-state, location, sign-in risk, and other contextual signals before issuing tokens that grant access to the AI endpoint, which is exactly what device-type restrictions require. Entra External ID handles customer or partner identity but lacks corporate device-compliance signals. API Management can validate tokens but cannot itself evaluate device state — it relies on Conditional Access for that decision. Defender for Cloud Apps focuses on SaaS session monitoring, not pre-token device restrictions.

**Ghi nhớ:** Thiết bị / vị trí / rủi ro đăng nhập **trước khi cấp token** → **Entra ID Conditional Access**.

---

### Q31 — Chia chi phí theo từng Foundry project ❌
*Đợt 01 · Manage quotas, scaling, rate limits, and cost footprints · Medium*

📷 [Ảnh gốc](batch_01/q31.png)

An organization has 10 Foundry projects sharing one hub. Finance needs per-project cost breakdowns in Azure Cost Management without custom billing exports. What is the recommended mechanism?

- A. Apply Azure Policy tag enforcement at the subscription level
- B. Assign each project a dedicated Azure subscription
- C. ❌ Use separate resource groups with unique billing accounts per project
- **D. ✅ Apply cost allocation tags at the Foundry project level and use tag-based Cost Management views**

**Explanation:** Cost allocation tags applied at the Foundry project level propagate to child resource charges, enabling tag-based cost views in Cost Management to break down spending per project without separate subscriptions or billing accounts. Dedicated subscriptions per project would work but are heavy-handed. Resource groups can be tagged, but billing accounts are subscription-level constructs — they cannot be assigned per resource group. Subscription-level policy enforcement applies tags but does not by itself produce per-project breakdowns.

**Ghi nhớ:** Chia chi phí → **tag** + xem theo tag trong Cost Management. Billing account ở cấp **subscription**, không gắn được cho resource group.

---

### P3-28 — Cách xác thực tới Azure AI Services
*Đợt 02 · Plan and manage: security · Easy · chọn 2*

📷 [Ảnh gốc](batch_02/p3-q28.png)

You plan to build an app that will use Microsoft Foundry. Which two methods can you use to authenticate to Azure AI Services?

- A. a SAML token
- **B. ✅🟢 a subscription key**
- **C. ✅🟢 Microsoft Entra ID**
- D. Kerberos

**Giải thích** *(tự soạn)*: Hai cách: **key** (header `api-key` / `Ocp-Apim-Subscription-Key`) và **token Entra ID** (keyless, khuyên dùng). SAML và Kerberos không dùng để gọi API này.

**Ghi nhớ:** Key hoặc Entra ID. Production → Entra ID + managed identity.

---

### P6-25 — Chỉ app trong subscription gọi được Azure OpenAI ❌
*Đợt 03-04 · Bảo mật mạng · Medium*

📷 [Ảnh gốc](batch_03_04/p6-q25.png)

Provision Azure OpenAI resource. Only available to applications hosted in your Azure subscription. Which network setting?

- A. All networks
- B. All networks, and a network security group to control traffic
- **C. ✅ Disabled, and allow a private endpoint connection to establish access**
- D. ❌ Selected networks *(mình chọn)*

**Lời giải Microsoft:** Disabled + private endpoint đáp ứng "chỉ app trong Azure subscription". All networks mở cho mọi mạng, kể cả internet. Selected networks vẫn cho mạng **ngoài Azure** nếu cấu hình vậy.

**Ghi nhớ:** Lần 2 gặp (Q6 đợt 01). "Chỉ nội bộ" → **Disabled + private endpoint**.

---

# 01 · Foundry setup, deployment, model, Content Safety

Kiến thức đầy đủ: [`01/_REVIEW.md`](../01_foundry_setup_and_deployments/_REVIEW.md).

| Câu | Chủ đề | Đợt | Kết quả |
|---|---|---|---|
| [Q3](#q3--content-safety-khi-streaming) | Content Safety + streaming | 01 | 🟢 |
| [Q10](#q10--1-deployment-ptu-chia-cho-3-project) | PTU chia cho nhiều Project | 01 | 🟢 |
| [Q32](#q32--canary-5-traffic-cho-model-fine-tuned) | Canary 5% cho model fine-tuned | 01 | 🟢 |
| [Q37](#q37--cấu-trúc-foundry-cho-2-dự-án-dùng-chung-tenantmodel) | Cấu trúc Foundry resource/project | 01 | 🟢 |
| [P3-9](#p3-9--prompt-injection-giấu-trong-ảnh-chụp-màn-hình) | Prompt injection giấu trong ảnh OCR | 02 | 🟢 / ❌ (ý 2) |
| [P3-15](#p3-15--kiểm-duyệt-prompt--ảnh--chữ-trong-ảnh) | Content Safety — prompt + ảnh + chữ trong ảnh | 02 | 🟢 |
| [P3-21](#p3-21--model-sinh-văn-bản-chạy-on-prem-gpu-8-gb-) | Model chạy on-prem trên GPU 8 GB | 02 | ❌ |
| [P3-24](#p3-24--nội-dung-giáo-dục-không-phù-hợp) | Nội dung giáo dục không phù hợp | 02 | ❌ |
| [P3-27](#p3-27--chặn-tục-tĩu-hate-speech--mẫu-riêng) | Content Safety — custom categories + blocklist | 02 | 🟢 |
| [P3-45](#p3-45--chọn-model-không-hỗ-trợ-tool-calling) | Chọn model KHÔNG hỗ trợ tool calling | 02 | ❌ |
| [P3-48](#p3-48--model-router-chỉ-dùng-model-đã-duyệt) | Model router chỉ dùng model đã duyệt | 02 | ❌ |
| [P4-12](#p4-12--dùng-connection-của-project-không-hard-code) | Lấy connection của project qua SDK | 02 | 🟢 |
| [P4-48](#p4-48--tính-tpm-cần-cho-standard-deployment) | Tính TPM cho Standard deployment | 02 | ⬜ bỏ trống |
| [P6-44](#p6-44--chính-sách-hình-ảnh-riêng-không-train-model-) | Custom categories (rapid) | 03-04 | ❌ |

**Mẹo nhanh**

| Thấy từ khoá… | Chọn… | Câu |
|---|---|---|
| Bảo đảm TPM (Tokens Per Minute) cho từng project | Mỗi project **1 PTU deployment** riêng | Q10 |
| Canary x% traffic | **APIM** (API Management) AI gateway + weighted backend | Q32 |
| 2 dự án chung tenant/model, tách storage + log | **1 Foundry resource, 2 project** (standard agent setup) | Q37 |
| Streaming + safety, latency thấp | **Asynchronous Filter** mode | Q3 |
| Chữ trong ảnh/tài liệu cố đổi lệnh agent | **Prompt Shields (document attack)** + chặn & quarantine cho người duyệt | P3-9 |
| Chấm độc hại cho ảnh + text + chữ trong ảnh | Content Safety **multimodal** | P3-15 |
| Tránh nội dung không phù hợp | **Content Safety** (không train model mới) | P3-24 |
| Chặn từ cụ thể / mẫu nội dung riêng | **Blocklist** / **custom categories** | P3-27 |
| Category riêng, chỉ text, dùng lâu dài | Custom categories **(standard)** | P6-44 |
| Chính sách **hình ảnh** riêng, từ vài ví dụ, không train model | Custom categories **(rapid)** | P6-44 |
| On-prem, mạng chập chờn, GPU 8 GB | **Foundry Local + Phi-4-mini-reasoning** (Mistral-7B quá lớn) | P3-21 |
| Model "must NOT support tool calling" | Đọc model card: context window, modality, tool calling | P3-45 |
| Model router chỉ dùng model đã duyệt + vẫn failover | **Custom subset ≥ 2 model** | P3-48 |
| Dùng tài nguyên đã nối vào project | `project.connections.get(...)` qua SDK | P4-12 |
| Tính TPM cần | (input + output token) × request/phút | P4-48 |

### Q3 — Content Safety khi streaming
*Đợt 01 · Configure safety filters, guardrails, risk detection, and content moderation · Medium*

📷 [Ảnh gốc](batch_01/q03.png)

An application streams LLM responses token-by-token for low latency. How should Azure AI Content Safety be integrated?

- A. Evaluate the complete response after streaming finishes, then retroactively notify users of any harmful content detected
- B. Evaluate each individual token for safety in real-time before streaming it to the client application
- C. Disable streaming entirely and switch to synchronous request-response mode purely for safety evaluation purposes
- **D. ✅🟢 Use Azure OpenAI's Asynchronous Filter streaming mode: tokens stream immediately with no buffering while safety filtering runs in the background, guaranteeing a moderation signal within roughly the first 1,000 characters**

**Explanation:** Azure OpenAI content streaming offers two named modes: Default (buffered, safety-checked before delivery, adds some latency) and Asynchronous Filter (zero-buffering, tokens stream immediately for low latency, with content-safety filtering running asynchronously and a moderation signal guaranteed within roughly the first 1,000 characters of output). Evaluating only after the full response completes (A) defeats the purpose of streaming for low latency. Per-token synchronous safety checks before each token (B) reintroduces the buffering delay streaming is meant to avoid. *(bổ sung)* Turning off streaming (C) gives up low latency entirely.

**Ghi nhớ:** Streaming có 2 mode: **Default** (buffer, chậm hơn chút) và **Asynchronous Filter** (không buffer, lọc chạy nền, có tín hiệu kiểm duyệt trong ~1.000 ký tự đầu). Cần low latency → Async Filter.

---

### Q10 — 1 deployment PTU chia cho 3 Project
*Đợt 01 · Manage quotas, scaling, rate limits, and cost footprints · Hard*

📷 [Ảnh gốc](batch_01/q10.png)

Your Hub has a single provisioned-throughput Azure OpenAI deployment capped at 50 000 tokens per minute (TPM). Three Projects share this deployment. During peak load, Project A consumes the majority of capacity, starving Projects B and C. What change guarantees each Project a minimum TPM allocation without reducing Project A's peak capacity when the other Projects are idle?

- A. Increase the deployment's PTU count, expecting Foundry to distribute tokens evenly across the Projects
- B. Apply an Azure Policy that caps Project A's token consumption at the subscription scope
- **C. ✅🟢 Create a separate provisioned-throughput deployment per Project and point each Project's connection to its own**
- D. Add a token-budget instruction to the system prompt of each Project's base agent to limit per-session consumption

**Explanation:** Provisioned Throughput Units (PTU) are scoped to a deployment. Creating separate deployments per Project gives each an independent, guaranteed TPM allocation. Increasing PTUs on a shared deployment (A) does not enforce per-project minimums. Azure Policy (B) applies subscription-level governance, not per-deployment allocation. System-prompt token budgets (D) are logical instructions that do not affect infrastructure-level throughput limits.

**Ghi nhớ:** PTU gắn với **deployment**. Muốn bảo đảm tối thiểu cho từng project → **mỗi project 1 deployment riêng**.

---

### Q32 — Canary 5% traffic cho model fine-tuned
*Đợt 01 · Integrate Foundry projects with CI/CD pipelines · Hard*

📷 [Ảnh gốc](batch_01/q32.png)

A team wants to roll out a fine-tuned model version to 5% of production traffic before full cutover. Which Azure AI Foundry feature enables this?

- **A. ✅🟢 Azure API Management configured as an AI gateway with a weighted backend pool across the two model deployments**
- B. Blue-green deployment with two separate Foundry hubs and Azure Front Door routing
- C. Azure Traffic Manager geographic routing between two regional deployments
- D. Native traffic-split settings between two named deployments on the same Foundry endpoint (an Azure Machine Learning online-endpoint capability, not available in Foundry)

**Explanation:** Azure AI Foundry model deployments (Azure OpenAI-style) don't have built-in percentage-based traffic splitting between named deployments the way Azure Machine Learning managed online endpoints do. To canary a new fine-tuned deployment, put Azure API Management in front of both deployments as an AI gateway and use a weighted backend pool to route a specific percentage (e.g. 5%) of traffic to the new version while the rest stays on the current one. Traffic Manager and Front Door aren't designed for this same-resource, percentage-based canary pattern, and direct named-deployment traffic splitting is an Azure Machine Learning online-endpoint feature, not a Foundry one.

**Ghi nhớ:** Foundry **không có** traffic split native (đó là của **AML online endpoint**). Canary % → **APIM AI gateway + weighted backend pool**.

---

### Q37 — Cấu trúc Foundry cho 2 dự án dùng chung tenant/model
*Đợt 01 · Choose the appropriate Foundry services for generative AI and agents · Medium*

📷 [Ảnh gốc](batch_01/q37.png)

Your organization runs two AI initiatives — a customer support chatbot and a document intelligence pipeline — that share the same Microsoft Entra ID tenant, Azure OpenAI deployment, and compliance requirements, but need independent storage accounts and deployment logs. What is the optimal Azure AI Foundry structure?

- A. Two separate Foundry resources in different Azure subscriptions to achieve full isolation
- B. One Foundry project with resources labeled by initiative name to logically separate them
- **C. ✅🟢 One Foundry resource with two Foundry projects, each using the standard agent setup with its own bring-your-own storage account and project-scoped diagnostic log routing**
- D. Two Foundry resources — one per initiative — each with its own independently configured connected resources and network settings

**Explanation:** In the current Foundry resource model, the Foundry resource is the top-level governance boundary that holds shared model deployments, security policy, and connections — this is where the shared Microsoft Entra ID tenant, Azure OpenAI deployment, and compliance requirements live. Foundry projects are subresources under that same Foundry resource that isolate development work. With the standard agent setup, each project can bring its own Azure Storage account, so agent data — including files, conversations, and logs — is isolated per project even though both projects sit under one Foundry resource. Diagnostic settings can likewise be routed per project via Azure Monitor. Deploying two separate Foundry resources (A, D) would force you to duplicate the Azure OpenAI model deployment and compliance/network configuration the initiatives are meant to *(bổ sung)* share. One project with labels (B) gives no real storage/log isolation.

**Ghi nhớ:** **Dùng chung** (model, policy, network) → đặt ở **Foundry resource**. **Tách riêng** (storage, log) → **mỗi project** + standard agent setup (BYO storage).

---

### P3-9 — Prompt injection giấu trong ảnh chụp màn hình
*Đợt 02 · Configure safety filters, guardrails, risk detection · Hard · dropdown*

📷 [Ảnh gốc](batch_02/p3-q09.png)

A Foundry agent drafts support ticket updates from uploaded screenshots; OCR text is added to the prompt. Some screenshots include webpage text that attempts to change the agent's instructions. You need to screen the OCR text before the model is invoked, prevent detected high-risk uploads from reaching the model, and retain original uploads that require a human decision.

- Detection control: **✅🟢 Prompt Shields** (loại *document attack* — truyền OCR text vào `documents`, không phải vào user prompt)
- Handling action: mình chọn *Allow and validate output* ❌ → **✅ Block (không gửi cho model) + giữ lại / quarantine bản gốc cho người duyệt**

**Giải thích** *(tự soạn)*: Chữ trong ảnh là **tấn công gián tiếp** (indirect prompt injection), Prompt Shields phát hiện được. Đề đòi "không cho tới model" nên phải **chặn trước**; "Allow and validate output" vẫn để payload đi vào model. Đề cũng đòi "giữ bản gốc cho người quyết định" nên **không xoá**, mà cất vào chỗ chờ duyệt.

**Ghi nhớ:** Đề có "prevent … from reaching the model" → chọn hành động **chặn trước khi gọi model**. "Retain for human decision" → **quarantine / human review**, không xoá.

---

### P3-15 — Kiểm duyệt prompt + ảnh + chữ trong ảnh
*Đợt 02 · Configure safety filters and content moderation · Medium*

📷 [Ảnh gốc](batch_02/p3-q15.png)

An app sends user prompts and uploaded reference images to an Azure OpenAI image-generation deployment. It moderates only the prompt text; screenshots can contain visible text and unsafe visual content. You need to classify the prompt, the image, and text extracted from the image before the request reaches the model. Which Content Safety feature should you use?

- A. Protected material detection for text
- **B. ✅🟢 Moderate multimodal content**
- C. Prompt Shields
- D. Groundedness detection

**Giải thích** *(tự soạn)*: API **multimodal** của Content Safety chấm **ảnh + text cùng lúc**, kể cả chữ OCR trong ảnh, theo 4 nhóm tác hại. Prompt Shields tìm **tấn công** (jailbreak), không chấm độc hại. Protected material tìm nội dung có bản quyền. Groundedness kiểm tra câu trả lời có bám nguồn.

**Ghi nhớ:** "Ảnh + text + chữ trong ảnh, chấm độc hại" → **multimodal moderation**.

---

### P3-21 — Model sinh văn bản chạy on-prem, GPU 8 GB ❌
*Đợt 02 · Select and deploy models · Hard*

📷 [Ảnh gốc](batch_02/p3-q21.png) · gặp lại ở **P5-47** (đợt 03-04, có lời giải Microsoft): [ảnh](batch_03_04/p5-q47.png)

An Azure Local environment at a manufacturing site has one Ampere GPU with 8 GB of memory. Maintenance notes must be processed on-premises; internet is intermittent. You need a generative model that can summarize maintenance notes and answer technician questions via chat completions.

- **A. ✅ Phi-4-mini-reasoning by using Foundry Local**
- B. ❌ Mistral-7B-Instruct-v0.2 by using Foundry Local *(mình chọn)*
- C. Meta-Llama-3.1-405B-Instruct by using Microsoft Foundry Models
- D. gpt-5.5 by using Azure OpenAI in Microsoft Foundry
- E. text-embedding-3-large by using Azure OpenAI in Microsoft Foundry


**Giải thích** *(lời giải Microsoft)*: On-prem + mạng chập chờn → **Foundry Local** (loại C, D, E vì chạy trên cloud; E còn là model embedding). **Phi-4-mini-reasoning** hỗ trợ chat completions và **vừa** 8 GB GPU. **Mistral-7B-Instruct-v0.2** cũng chạy được trên Foundry Local, nhưng **vượt quá** bộ nhớ GPU có sẵn.

**Ghi nhớ:** On-prem/offline → **Foundry Local**. GPU nhỏ (8 GB) → chọn **SLM nhỏ nhất** (Phi-4-mini). Model 7B là bẫy "quá lớn".

---

### P3-24 — Nội dung giáo dục không phù hợp
*Đợt 02 · Implement responsible AI · Easy*

📷 [Ảnh gốc](batch_02/p3-q24.png)

An AI-powered e-learning platform generates personalized educational content from user inputs and reference documents. You need to ensure generated content complies with academic standards and avoids inappropriate material.

- A. Enable Azure Translator.
- **B. ✅ Implement Microsoft Foundry Content Safety.**
- C. Train a custom model with additional datasets. ❌ *(mình chọn)*
- D. Use Azure Language in Foundry Tools.

**Giải thích** *(tự soạn)*: "Tránh nội dung không phù hợp" → **Content Safety** (lọc tác hại, có thể thêm custom categories/blocklist cho chuẩn riêng). Train model mới tốn kém và **không bảo đảm** chặn được nội dung xấu. Translator và Language không làm kiểm duyệt.

**Ghi nhớ:** Đề hỏi "avoid inappropriate / harmful" → **Content Safety** trước tiên, không phải train lại model.

---

### P3-27 — Chặn tục tĩu, hate speech + mẫu riêng
*Đợt 02 · Configure content moderation · Medium · chọn 2*

📷 [Ảnh gốc](batch_02/p3-q27.png)

A social messaging platform uses Foundry Content Safety. You need to identify and restrict harmful text including profanities and hate speech, while allowing customization for specific patterns. Which two actions?

- **A. ✅🟢 Configure harmful patterns using the Custom Categories API.**
- **B. ✅🟢 Enable built-in blocklists in Content Safety Studio.**
- C. Enable encryption at rest with customer-managed keys.
- D. Use the Analyze Image API for text analysis.

**Giải thích** *(tự soạn)*: Blocklist có sẵn (vd profanity) bắt từ tục; **custom categories** dạy Content Safety nhận diện **mẫu riêng** của bạn. CMK là mã hoá dữ liệu, không lọc nội dung. Analyze Image dành cho ảnh.

**Ghi nhớ:** Từ cụ thể → **blocklist**. Khái niệm/mẫu riêng → **custom categories**.

---

### P3-45 — Chọn model KHÔNG hỗ trợ tool calling
*Đợt 02 · Select and deploy models · Hard · kéo thả*

📷 [Ảnh gốc](batch_02/p3-q45.png)

Pipelines: (1) bug-fix suggestion, text input up to 250,000 tokens, returns text; (2) field report summarization, text + image + audio input, returns text. The selected models must **not** support tool calling. Models: AI21-Jamba-1.5-Large, Codestral-2501, gpt-4o, Mistral-Large-2411, Phi-3.5-vision-instruct, Phi-4-multimodal-instruct.

- Bug-fix suggestion: mình chọn gpt-4o ❌ → **✅ Codestral-2501**
- Field report summarization: mình chọn gpt-4o ❌ → **✅ Phi-4-multimodal-instruct**

**Giải thích** *(tự soạn)*: gpt-4o **có** tool calling nên loại ngay (đề đòi không hỗ trợ). Codestral-2501: model code, context ~262K (> 250K), **không** tool calling. Mistral-Large-2411 có tool calling, context chỉ 128K. Jamba-1.5-Large context 256K nhưng **có** tool calling. Phi-4-multimodal-instruct nhận **text + ảnh + audio**, không tool calling; Phi-3.5-vision không nhận audio.

**Ghi nhớ:** Đọc kỹ điều kiện **phủ định** ("must NOT support"). Chọn model theo 3 cột: **context window**, **modality đầu vào**, **tool calling** (xem model card trong catalog).

---

### P3-48 — Model router chỉ dùng model đã duyệt
*Đợt 02 · Select and deploy models · Medium*

📷 [Ảnh gốc](batch_02/p3-q48.png)

A Foundry Agent Service support agent: only gpt-4.1, gpt-4.1-mini, gpt-5, and o4-mini are approved. You plan to use a model router deployment. You need to prevent routing to unapproved models while preserving automatic failover.

- A. Create a direct deployment of gpt-4.1-mini.
- B. Create a model router deployment that uses all supported models. ❌ *(mình chọn)*
- **C. ✅ Create a model router deployment that uses a custom subset containing gpt-4.1-mini and gpt-4.1.**
- D. Create a model router deployment that uses only gpt-4.1-mini.

**Giải thích** *(tự soạn)*: Model router cho chọn **custom subset** (danh sách model được phép). "All supported models" có thể định tuyến sang model chưa duyệt. Subset chỉ 1 model (D) hoặc deploy trực tiếp (A) thì **không còn model dự phòng** để failover. Subset ≥ 2 model đã duyệt thì đạt cả hai yêu cầu.

**Ghi nhớ:** Model router: giới hạn model bằng **custom subset**; giữ failover → subset **ít nhất 2 model**.

---

### P4-12 — Dùng connection của project, không hard-code
*Đợt 02 · Set up Foundry projects and connections · Easy*

📷 [Ảnh gốc](batch_02/p4-q12.png)

Your app must use a connection that's defined in the Foundry project (for example to Azure AI Search) without hard-coding the target's details. What should the app do?

- A. Create a new search service at startup
- B. Copy the AI Search admin key into the source code
- C. Read the connection from the model card
- **D. ✅🟢 Retrieve the connection from the project through the SDK**

**Giải thích** *(tự soạn)*: `project_client.connections.get(name)` (hoặc `get_default(type)`) trả endpoint và cách xác thực đã cấu hình trong project, nên code không chứa địa chỉ hay key. Model card chỉ mô tả model.

**Ghi nhớ:** Dùng tài nguyên đã nối vào project → **`project.connections.get(...)`** qua SDK.

---

### P4-48 — Tính TPM cần cho Standard deployment
*Đợt 02 · Manage quotas and rate limits · Medium*

📷 [Ảnh gốc](batch_02/p4-q48.png)

You're planning capacity for a Standard deployment. Each request uses about 2,000 input tokens and 500 output tokens, and you expect 60 requests per minute at peak. Which quota setting must cover this?

- A. A temperature of at least 0.7
- B. Requests per day of at least 60
- **C. ✅ Tokens per minute (TPM) of at least about 150,000** ⬜ *(mình bỏ trống)*
- D. A context window of at least 150,000 tokens

**Giải thích** *(tự soạn)*: TPM tính **cả input lẫn output**: (2.000 + 500) × 60 = **150.000 TPM**. Context window là giới hạn **mỗi request** (2.500 token, nhỏ). Quota Azure OpenAI tính theo phút, không theo ngày; temperature không liên quan.

**Ghi nhớ:** TPM cần = (input + output token mỗi request) × số request mỗi phút. Với `capacity`, 1 đơn vị = 1.000 TPM → cần khoảng 150.

---

### P6-44 — Chính sách hình ảnh riêng, không train model ❌
*Đợt 03-04 · Content Safety · Hard*

📷 [Ảnh gốc](batch_03_04/p6-q44.png)

Content Safety reviews facility images before publishing. Built-in image moderation already meets the general harm policy. You have reviewer-approved examples of compliant and noncompliant images. Enforce a new company-specific visual policy (incorrect logo placement, restricted facility areas). Must not require building or hosting a custom vision model.

- A. ❌ Custom categories (standard) *(mình chọn)*
- B. Prompt Shields
- **C. ✅ Custom categories (rapid)**
- D. Image moderation

**Lời giải Microsoft:** Rapid hỗ trợ **custom category dựa trên ảnh**, định nghĩa từ ví dụ, không cần model vision riêng. **Standard chỉ cho text.** Image moderation dùng các category tác hại có sẵn. Prompt Shields phát hiện tấn công prompt.

**Ghi nhớ:** Ảnh + chính sách riêng + từ ví dụ → **rapid**. Text → standard. Chi tiết: [`01/_REVIEW.md`](../01_foundry_setup_and_deployments/_REVIEW.md).

---

# 02 · GenAI chat, prompt, ảnh sinh ra

Kiến thức đầy đủ: [`02/_REVIEW.md`](../02_genai_chat_alternatives/_REVIEW.md).

| Câu | Chủ đề | Đợt | Kết quả |
|---|---|---|---|
| [P3-42](#p3-42--gpt-image-1-ảnh-base64-nằm-ở-đâu) | gpt-image-1 — base64 nằm ở đâu | 02 | 🟢 |
| [P4-26](#p4-26--chứng-minh-ảnh-do-ai-tạo) | Content Credentials (C2PA) | 02 | 🟢 |
| [P6-07](#p6-07--tóm-tắt-đúng-yêu-cầu-tổ-chức-) | Refine prompt cho tóm tắt | 03-04 | ❌ |

**Mẹo nhanh**

| Thấy từ khoá… | Chọn… | Câu |
|---|---|---|
| Ảnh gpt-image-1 nằm ở đâu trong response | `data[].b64_json` | P3-42 |
| Chứng minh ảnh do AI tạo | **Content Credentials (C2PA)** | P4-26 |
| Tóm tắt đúng yêu cầu tổ chức | **Refine prompt**, nêu rõ chi tiết cần có | P6-07 |

### P3-42 — gpt-image-1: ảnh base64 nằm ở đâu
*Đợt 02 · Build generative AI apps: image generation · Easy*

📷 [Ảnh gốc](batch_02/p3-q42.png)

An app calls the Azure OpenAI REST API for gpt-image-1 and displays thumbnails of the generated images. You need to find the base64-encoded image data in the JSON response.

- A. the ids array element
- B. the images array element
- C. the imageURL array element
- **D. ✅🟢 the data array element**

**Giải thích** *(tự soạn)*: Response có mảng `data`, mỗi phần tử chứa `b64_json` (gpt-image-1 luôn trả base64; DALL-E có thể trả `url`).

**Ghi nhớ:** Ảnh sinh ra → `data[i].b64_json`.

---

### P4-26 — Chứng minh ảnh do AI tạo
*Đợt 02 · Implement responsible AI · Easy*

📷 [Ảnh gốc](batch_02/p4-q26.png)

A publisher must be able to prove that an image was generated by AI in your Foundry app. Which platform feature helps?

- A. Saving each image as a JPEG file
- **B. ✅🟢 Content Credentials (C2PA) metadata**
- C. A lower Top P for the image model
- D. A larger image size for each output

**Giải thích** *(tự soạn)*: Ảnh do model của Azure OpenAI/Foundry tạo được gắn **Content Credentials** theo chuẩn **C2PA**: metadata có ký số cho biết nguồn gốc AI, kiểm tra được bằng công cụ xác minh.

**Ghi nhớ:** Chứng minh nguồn gốc AI → **Content Credentials (C2PA)**.

---

### P6-07 — Tóm tắt đúng yêu cầu tổ chức ❌
*Đợt 03-04 · Prompt engineering · Easy*

📷 [Ảnh gốc](batch_03_04/p6-q07.png)

Azure OpenAI summarizes many document types. Ensure summaries meet organizational requirements.

- A. ❌ Enable diagnostic logging. *(mình chọn)*
- B. Increase the token limit.
- **C. ✅ Refine prompts to specify key details.**
- D. Switch to a higher-cost model.

**Lời giải Microsoft:** Prompt nêu rõ chi tiết cần có → tóm tắt ngắn gọn, đúng yêu cầu. Diagnostic logging chỉ xem hiệu năng. Tăng token chỉ cho trả lời dài hơn. Model đắt hơn không bảo đảm tốt hơn nếu prompt chưa tốt.

**Ghi nhớ:** "Đúng yêu cầu / chất lượng output" → **sửa prompt** trước.

---

# 03 · Build & deploy agent, tool, guardrail

Kiến thức đầy đủ: [`03/_REVIEW.md`](../03_build_and_deploy_agents/_REVIEW.md).

| Câu | Chủ đề | Đợt | Kết quả |
|---|---|---|---|
| [Q14](#q14--agent-tra-cứu-ai-search-lúc-runtime-) | Agent gọi AI Search lúc runtime | 01 | ❌ |
| [P3-36](#p3-36--agent-bắt-buộc-có-mã-khách-hàng--trả-đúng-json) | Agent: structured input + structured output | 02 | 🟢 |
| [P5-49](#p5-49--quản-trị-agent-mua-hàng-) | Human-in-the-loop + task-scoped API | 03-04 | 🟢 |
| [P6-08](#p6-08--cấu-hình-tối-thiểu-khi-tạo-agent-) | Cấu hình tối thiểu của agent | 03-04 | ❌ |
| [P6-27](#p6-27--guardrail-chặn-bạo-lực-ở-bước-tool-) | Guardrail: Violence ở Tool call/response | 03-04 | 🟢 |
| [P6-28](#p6-28--tạo-agent-ít-công-nhất-) | Foundry portal, ít công nhất | 03-04 | ❌ |

**Mẹo nhanh**

| Thấy từ khoá… | Chọn… | Câu |
|---|---|---|
| Agent cần tìm trong AI Search lúc runtime | Tool **Azure AI Search** có sẵn | Q14 |
| Agent bắt buộc có tham số + trả đúng JSON | **Structured input** (gắn vào tool) + **structured output** | P3-36 |
| Việc rủi ro cao cần người duyệt | **Human-in-the-loop execution** | P5-49 |
| Least privilege tới hệ thống production | **Task-scoped API access** | P5-49 |
| Nội dung xấu lọt ở bước agent ↔ tool | Guardrail control cho **Tool call + Tool response** | P6-27 |
| Cấu hình tối thiểu khi tạo agent | **Name + model deployment + instructions** (tools tuỳ chọn) | P6-08 |
| Tạo agent ít công nhất | **Foundry portal** | P6-28 |

### Q14 — Agent tra cứu AI Search lúc runtime ❌
*Đợt 01 · Connect retrieval pipelines directly to workflows and agent tools · Easy*

📷 [Ảnh gốc](batch_01/q14.png)

Your agent answers customer questions about product specifications stored in an Azure AI Search index. During a conversation a user asks about a specific model number. How should the agent retrieve the answer at runtime?

- A. Call the Azure AI Search REST API directly from the agent's system prompt using embedded credentials
- B. Use the built-in file search tool pointed at a storage container where index snapshots are exported nightly
- **C. ✅ Register the Azure AI Search index as a knowledge / search tool on the agent so the agent calls it during the conversation**
- D. ❌ Register the search index as an Azure Function tool that wraps the Search SDK and returns ranked results

**Explanation:** Foundry agents natively integrate Azure AI Search as a knowledge or search tool — the agent invokes the search at runtime through the standard tool interface without custom code. A system prompt cannot execute API calls. Nightly snapshots in storage break runtime freshness. Wrapping the SDK in an Azure Function works but is unnecessary boilerplate when the built-in integration exists.

**Ghi nhớ:** Có **built-in tool** thì dùng built-in (Azure AI Search tool). Azure Function wrapper "chạy được" nhưng thừa → đề thi luôn chọn cách native, ít code nhất.

---

### P3-36 — Agent bắt buộc có mã khách hàng + trả đúng JSON
*Đợt 02 · Build agents: tools, structured I/O · Hard · chọn 2*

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

### P5-49 — Quản trị agent mua hàng 🟢
*Đợt 03-04 · Responsible AI cho agent · Hard · dropdown*

📷 [Ảnh gốc](batch_03_04/p5-q49.png)

Procurement agent uses OpenAPI tool to look up vendors and create purchase orders. Agent's managed identity has direct read/write DB access. Vendor lookups and POs ≤ $10,000 run without approval; POs > $10,000 need manager approval; production writes must use least privilege through the purchasing API.

- Purchase orders above $10,000: **✅🟢 Require human-in-the-loop execution**
- Production system access: **✅🟢 Use task-scoped API access**

**Lời giải Microsoft:** Human-in-the-loop vì đơn lớn cần duyệt trước khi chạy. Task-scoped API access vì ghi production phải least privilege qua purchasing API thay vì quyền DB rộng. Autonomous chỉ cho việc rủi ro thấp; suggestion-only không giữ được quy trình tạo đơn; chặn tạo đơn thì chặn cả đơn hợp lệ. Direct DB, Contributor, shared account key → quyền quá rộng.

**Ghi nhớ:** Việc rủi ro cao → **Human-in-the-loop execution**. Quyền tới production → **task-scoped API access** (không DB trực tiếp, không Contributor, không account key).

---

### P6-08 — Cấu hình tối thiểu khi tạo agent ❌
*Đợt 03-04 · Agent · Easy · chọn 3*

📷 [Ảnh gốc](batch_03_04/p6-q08.png)

Create an agent with Foundry Agent Service; it uses grounded prompts with contextual data and documents sources. Which three elements in the agent configuration?

- **A. ✅🟢 instructions**
- **B. ✅🟢 model deployment**
- **C. ✅ name** *(mình bỏ sót)*
- D. ❌ tools *(mình chọn)*
- E. YAML file

**Lời giải Microsoft:** Bắt buộc **name, model deployment, instructions** (danh tính, model nền, cách hành xử). **Tools tuỳ chọn**, chỉ cần khi gọi khả năng bên ngoài. YAML chỉ là 1 định dạng.

**Ghi nhớ:** Agent tối thiểu = **name + model + instructions**.

---

### P6-27 — Guardrail chặn bạo lực ở bước tool 🟢
*Đợt 03-04 · Responsible AI cho agent · Hard*

📷 [Ảnh gốc](batch_03_04/p6-q27.png)

Agent1 uses gpt-4o mini (assigned Guardrail1) and an AI Search tool. Violent content is blocked in user prompts and final responses, but **not** when Agent1 sends data to the tool or receives data from it. Assign a custom guardrail to Agent1 covering the missing points, without changing the model deployment's guardrail.

- A. Protected material controls for Tool call and Tool response with Annotate and block
- B. Protected material controls for User input and Output with Annotate and block
- **C. ✅🟢 Violence controls for Tool call and Tool response with Annotate and block**
- D. Violence controls for User input and Output with Annotate and block

**Lời giải Microsoft:** Bạo lực đã bị chặn ở prompt và output, chỉ thiếu ở tool. Protected material không xử lý bạo lực. User input + Output là trùng chỗ đã có.

**Ghi nhớ:** Guardrail có 4 điểm: user input, tool call, tool response, output. Lọt ở bước tool → thêm control cho **Tool call + Tool response**. Chi tiết: [`03/_REVIEW.md`](../03_build_and_deploy_agents/_REVIEW.md).

---

### P6-28 — Tạo agent ít công nhất ❌
*Đợt 03-04 · Agent · Easy*

📷 [Ảnh gốc](batch_03_04/p6-q28.png)

Create an agent that automates sending expense report emails; the solution uses multiple types of agents. Minimize administrative effort.

- A. ❌ the Azure AI Agent Service SDK *(mình chọn)*
- **B. ✅ the Microsoft Foundry portal**
- C. the Microsoft Foundry REST API
- D. the Microsoft Foundry SDK

**Lời giải Microsoft:** Portal là giao diện no-code để tạo, cấu hình, test nhiều loại agent → ít công nhất. SDK dành cho dev cần kiểm soát bằng code; REST cần script và quản lý endpoint.

**Ghi nhớ:** "Minimize administrative effort" + không yêu cầu code → **portal**.

---

# 04 · Hội thoại & memory của agent

Kiến thức đầy đủ: [`04/_REVIEW.md`](../04_agent_conversation_management/_REVIEW.md).

| Câu | Chủ đề | Đợt | Kết quả |
|---|---|---|---|
| [Q16](#q16--long-term-memory-vượt-context-window-) | Long-term memory cho agent | 01 | ❌ |
| [P3-19](#p3-19--memory--knowledge--action-cho-agent-hỗ-trợ) | Agent: memory + Foundry IQ + tools | 02 | 🟢 |
| [P6-05](#p6-05--sửa-bản-tóm-tắt-1-lần-giữ-bản-đầu-làm-ngữ-cảnh-) | Reflection: critique cùng conversation | 03-04 | ❌ |

**Mẹo nhanh**

| Thấy từ khoá… | Chọn… | Câu |
|---|---|---|
| Memory dài hạn, mở rộng được | **Vector index + top-K** | Q16 |
| Nhớ sở thích theo user qua nhiều phiên | **Agent Service memory**; tài liệu có quản trị → Foundry IQ; API ngoài → tool | P3-19 |
| Sửa câu trả lời, giữ bản đầu làm ngữ cảnh | Critique prompt trong **cùng** conversation | P6-05 |

### Q16 — Long-term memory vượt context window ❌
*Đợt 01 · Design workflows, tool-augmented flows, and multistep reasoning pipelines · Hard*

📷 [Ảnh gốc](batch_01/q16.png)

Your agent requires long-term memory persisting across many sessions, but injecting full thread history would exceed the context window. How do you implement scalable semantic long-term memory?

- **A. ✅ Maintain a vector index of summarized past interactions; retrieve the top-K most relevant memories per session**
- B. ❌ Periodically summarize threads into a running plain-text summary prepended to each new session's prompt
- C. Store the raw history in a SQL database and retrieve it on each session
- D. Increase the model's context window to fit the historical threads at once

**Explanation:** Vector-indexed semantic memory keeps the injected context bounded regardless of total history size — only relevant prior interactions are retrieved per query. A growing plain-text summary still expands linearly with history and eventually exceeds the context window. Retrieving the full raw history wastes tokens and degrades attention quality. Larger context windows shift but do not eliminate the problem and raise per-call costs without addressing relevance.

**Ghi nhớ:** Từ khoá **"scalable" + "semantic"** → **vector index + top-K**. Summary chạy dài vẫn lớn dần theo thời gian → không scalable.

---

### P3-19 — Memory + knowledge + action cho agent hỗ trợ
*Đợt 02 · Build agents: memory, knowledge, tools · Medium · dropdown*

📷 [Ảnh gốc](batch_02/p3-q19.png)

A Foundry project hosts a customer support agent. Requirements: persist user preferences across sessions and devices, isolated by authenticated user; use governed product documentation for grounded answers, and invoke an external ITSM API only through approved agent integration endpoints.

- User context integration: **✅🟢 Foundry Agent Service memory**
- Knowledge and action integration: **✅🟢 Foundry IQ knowledge bases and Foundry Agent Service tools**

**Giải thích** *(tự soạn)*: Memory của Agent Service lưu lâu dài, **scope theo user** đã xác thực (`{{$userId}}`), dùng được ở nhiều phiên, nhiều thiết bị. Tài liệu "governed" → **Foundry IQ knowledge base**; gọi API ngoài qua tool đã duyệt (OpenAPI/MCP tool của Agent Service). *(Ảnh không thấy các lựa chọn khác.)*

**Ghi nhớ:** Nhớ lâu theo user → **memory store**. Tài liệu có quản trị → **Foundry IQ**. Gọi API ngoài → **tool** của Agent Service.

---

### P6-05 — Sửa bản tóm tắt 1 lần, giữ bản đầu làm ngữ cảnh ❌
*Đợt 03-04 · Tối ưu GenAI · Medium*

📷 [Ảnh gốc](batch_03_04/p6-q05.png)

Python app uses an Agent Service agent to summarize incidents: create conversation → send details → one response → return. Some summaries miss alternative root causes and include unsupported assumptions. Revise each summary once before returning, preserving the initial summary as context.

- A. ❌ Request a JSON plan in the first response and execute the plan in a second response. *(mình chọn)*
- **B. ✅ Add a critique prompt to the same conversation and generate one more response.**
- C. Add retry handling and resubmit the initial prompt for retryable errors.
- D. Start a new conversation and submit a critique prompt with the incident details.

**Lời giải Microsoft:** Critique prompt trong **cùng** conversation → bản đầu vẫn là ngữ cảnh, response thứ 2 rà lại và sửa. Retry là cho lỗi tạm thời, không phải chất lượng. Planning đổi luồng việc chứ không phê bình bản đã có. Conversation mới làm mất bản đầu.

**Ghi nhớ:** Reflection = **critique trong cùng conversation**.

---

# 05 · Multi-agent

Kiến thức đầy đủ: [`05/_REVIEW.md`](../05_multi_agent_orchestration_patterns/_REVIEW.md).

| Câu | Chủ đề | Đợt | Kết quả |
|---|---|---|---|
| [P6-31](#p6-31--báo-cáo-findings-nhiều-agent-minh-bạch-) | Báo cáo multi-agent minh bạch | 03-04 | 🟢 |

**Mẹo nhanh**

| Thấy từ khoá… | Chọn… | Câu |
|---|---|---|
| Tổng hợp findings nhiều agent, minh bạch | Nhóm theo vị trí code + attribution + chỉ ra đồng ý / mâu thuẫn | P6-31 |

### P6-31 — Báo cáo findings nhiều agent, minh bạch 🟢
*Đợt 03-04 · Responsible AI · Medium*

📷 [Ảnh gốc](batch_03_04/p6-q31.png)

Multi-agent code review: security agent + code quality agent. Each returns code location, confidence, evidence, reference, recommendation. Combined report lists findings in submission order and sometimes merges findings without attribution. Support transparent Responsible AI review.

- A. Group by code location, preserve agent attribution, and order findings by timestamp.
- **B. ✅🟢 Group by code location, preserve agent attribution, and identify agreements and conflicts.**
- C. Group by severity and remediation effort, and preserve agent attribution.
- D. Group by code location, replace related findings with the highest-confidence summary.

**Lời giải Microsoft:** Nhóm theo vị trí + giữ attribution + chỉ ra đồng ý/mâu thuẫn → người duyệt so sánh được và biết agent nào kết luận gì. Theo timestamp không cho thấy đồng ý hay không. Gộp thành 1 bản tóm tắt làm mất nguồn gốc. Theo severity không gom finding cùng đoạn code.

**Ghi nhớ:** Minh bạch = **giữ ai nói gì + chỉ ra đồng ý/mâu thuẫn**.

---

# 06 · RAG, AI Search, Foundry IQ

Kiến thức đầy đủ: [`06/_REVIEW.md`](../06_rag_and_foundry_iq_grounding/_REVIEW.md).

| Câu | Chủ đề | Đợt | Kết quả |
|---|---|---|---|
| [Q5](#q5--custom-skill-gọi-api-ngoài-bị-timeout) | Custom skill — lỗi tạm thời | 01 | 🟢 |
| [Q9](#q9--custom-skill-gọi-api-giới-hạn-100-rps) | Custom skill — rate limit API ngoài | 01 | 🟢 |
| [Q11](#q11--ai-search-chậm-khi-500-user-cùng-truy-vấn) | AI Search — replica vs partition | 01 | 🟢 |
| [Q34](#q34--custom-skill-chậm-khi-re-index) | Skillset execution caching | 01 | 🟢 |
| [P3-2](#p3-2--skill-trích-nội-dung-từ-file-trong-ai-search) | AI Search — skill trích nội dung file | 02 | 🟢 |
| [P4-10](#p4-10--lưu-enrichment-ra-bảng-trong-storage) | Knowledge store table projection | 02 | 🟢 |
| [P4-44](#p4-44--query-tăng-gấp-đôi-bị-throttle) | AI Search replica khi QPS tăng | 02 | 🟢 |
| [P5-23](#p5-23--tóm-tắt-khiếu-nại-chính-xác-mà-giảm-chi-phí-) | RAG để tóm tắt chính xác, rẻ | 03-04 | ❌ |
| [P5-40](#p5-40--agent-nhận-ảnh--index-tìm-bằng-ảnh--bỏ-trống) | Vision chat model + multimodal embeddings | 03-04 | ⬜ bỏ trống |
| [P6-02](#p6-02--on-your-data-lọc-tài-liệu-ít-liên-quan-) | On Your Data: Strictness | 03-04 | ❌ |
| [P6-14](#p6-14--ưu-tiên-tài-liệu-liên-quan-nhất-) | Strictness cao hơn | 03-04 | ❌ |

**Mẹo nhanh**

| Thấy từ khoá… | Chọn… | Câu |
|---|---|---|
| Nhiều user cùng query (QPS) | AI Search **replica** | Q11 · P4-44 |
| Dữ liệu lớn / indexing nặng | AI Search **partition** | Q11 |
| Re-index lâu vì skill chậm | **Enrichment (execution) cache** | Q34 |
| API ngoài giới hạn RPS | `batchSize` + `degreeOfParallelism` + token bucket | Q9 |
| Lỗi tạm thời trong custom skill | Trả null + continue on partial failure + chạy lại phần thiếu | Q5 |
| Trích nội dung **file** trong skillset | **DocumentExtractionSkill** | P3-2 |
| Lưu enrichment ra bảng để phân tích | **Knowledge store + table projection** | P4-10 |
| On Your Data: lọc / ưu tiên tài liệu liên quan | **Tăng Strictness** | P6-02 · P6-14 |
| Tóm tắt chính xác + giảm chi phí | **RAG với AI Search** | P5-23 |
| Agent nhận ảnh + câu hỏi | **Vision-enabled chat model** | P5-40 |
| Tìm bằng ảnh hoặc text, giữ trang/vị trí ảnh | **Document Layout skill + multimodal embeddings** | P5-40 |

### Q5 — Custom skill gọi API ngoài bị timeout
*Đợt 01 · Implement enrichment by using custom or built-in skills for text, images, and layout · Hard*

📷 [Ảnh gốc](batch_01/q05.png)

Your AI enrichment pipeline runs a custom skill that calls an external API to classify document categories. The external API occasionally times out. How should you handle transient failures to prevent the entire indexer run from failing?

- **A. ✅🟢 Return a null enrichment on timeout, set the indexer to continue on partial failures, and re-run incrementally on failed docs**
- B. Add retry-with-exponential-backoff in the skill and propagate failure to the indexer after retries, failing the run
- C. Remove the custom skill from the pipeline to eliminate the failure point
- D. Disable the indexer and process documents manually offline

**Explanation:** Returning null enrichment on transient timeouts and configuring the indexer to continue on partial failures means only the affected documents are impacted; an incremental re-run reprocesses just those documents without reindexing the entire corpus. Skill-internal retry can hide transient errors but propagates persistent failures and stops the indexer. *(bổ sung)* Removing the skill abandons the enrichment; manual offline processing abandons the pipeline.

**Ghi nhớ:** Lỗi tạm thời → trả **null**, cho indexer **chịu lỗi một phần** (`maxFailedItems` / `maxFailedItemsPerBatch`), rồi **chạy lại incremental** cho doc lỗi. Đừng để 1 doc làm hỏng cả lần chạy.

---

### Q9 — Custom skill gọi API giới hạn 100 RPS
*Đợt 01 · Implement enrichment by using custom or built-in skills for text, images, and layout · Hard*

📷 [Ảnh gốc](batch_01/q09.png)

Your custom skill calls a third-party API with a rate limit of 100 requests per second. The indexer can generate 1000 documents per second during peak processing. How do you prevent throttling?

- **A. ✅🟢 Set batch_size and degreeOfParallelism to cap concurrency, plus a token-bucket rate limiter in the skill function**
- B. Increase the indexer batch size to reduce the number of API calls per indexer run
- C. Add retry logic to the custom skill that re-submits 429 responses immediately on receipt
- D. Remove the custom skill and apply the API in a separate post-indexing batch job

**Explanation:** Limiting concurrency via batch_size and degreeOfParallelism caps in-flight calls but does not align them to a per-second rate; a token-bucket inside the skill function enforces the 100 RPS ceiling exactly. Larger indexer batches reduce indexer→skill invocations but each batch still fans out to many third-party API calls. Immediate retry on 429 amplifies throttling — exponential backoff is required. Post-indexing application breaks the enrichment pipeline by moving the work outside the indexer.

**Ghi nhớ:** `batchSize` + `degreeOfParallelism` = giới hạn **số call cùng lúc**. **Token bucket** = giới hạn **số call mỗi giây**. Cần cả hai. Gặp 429 → backoff, không retry ngay.

---

### Q11 — AI Search chậm khi 500 user cùng truy vấn
*Đợt 01 · Configure semantic search, hybrid search, and vector search for grounding · Hard*

📷 [Ảnh gốc](batch_01/q11.png)

Your Azure AI Search service is experiencing high query latency as the number of concurrent users grows to 500. The index is already optimized. Which configuration change improves query throughput?

- A. Add partitions to increase index storage capacity for the existing dataset
- **B. ✅🟢 Add replicas so each query is served by an independent index copy, distributing concurrent load**
- C. Increase the indexer schedule frequency to keep the index fresher between queries
- D. Reduce the number of retrievable fields in the index schema to simplify query parsing

**Explanation:** Replicas are the query-scaling unit in Azure AI Search: each replica is a full independent copy of the index that serves queries in parallel, directly raising queries-per-second under concurrency. Partitions scale storage and indexing throughput rather than query throughput. Indexer schedule controls freshness, not query capacity. Removing fields gives only a marginal parse-time gain and does not address concurrency.

**Ghi nhớ:** **Replica = nhiều người hỏi (QPS)**. **Partition = nhiều dữ liệu (storage + indexing)**.

---

### Q34 — Custom skill chậm khi re-index
*Đợt 01 · Implement enrichment by using custom or built-in skills for text, images, and layout · Medium*

📷 [Ảnh gốc](batch_01/q34.png)

Your skillset includes a slow custom Web API skill that limits overall indexer throughput. How do you prevent the custom skill from blocking the rest of the skillset on re-indexing runs?

- A. Enable parallel skill execution so the custom skill runs concurrently with other skills rather than blocking the pipeline
- B. Increase the indexer timeout to allow more processing time per document
- C. Deploy the custom skill in a faster Azure region with lower network latency to the indexer
- **D. ✅🟢 Enable skillset execution caching so the indexer reuses stored skill outputs for documents whose inputs have not changed**

**Explanation:** Skillset execution caching stores skill outputs in Azure Storage and reuses them on re-indexing runs when inputs are unchanged, eliminating the slow skill's cost for unchanged documents. Parallel execution does not help re-runs because the slow skill still executes for each document. Increasing timeout permits longer execution but does not avoid the cost. Region selection affects only network latency, not the underlying skill compute.

**Ghi nhớ:** Từ khoá **"re-indexing"** → **enrichment cache** (incremental enrichment, lưu trong Azure Storage). Doc không đổi → không chạy lại skill.

---

### P3-2 — Skill trích nội dung từ file trong AI Search
*Đợt 02 · Implement knowledge mining · Easy*

📷 [Ảnh gốc](batch_02/p3-q02.png)

You are building a knowledge mining solution that uses Azure AI Search. You need to extract content from a file within the enrichment pipeline by using AI enrichment. Which built-in skill should you use?

- A. Microsoft.Skills.Text.KeyPhraseExtractionSkill
- B. Microsoft.Skills.Text.SplitSkill
- C. Microsoft.Skills.Text.V3.EntityRecognitionSkill
- **D. ✅🟢 Microsoft.Skills.Util.DocumentExtractionSkill**

**Giải thích** *(tự soạn)*: DocumentExtractionSkill (vẫn là skill hiện hành, nhóm *Utility*, không cần key Foundry Tools) lấy nội dung (text, ảnh) từ một file **bên trong** skillset. Bình thường indexer **tự** tách nội dung file (document cracking) nên labs không cần skill này; chỉ dùng khi muốn **tự điều khiển** bước đó: chọn tham số parse, đặt tên nội dung trong enrichment tree, tạo ảnh chuẩn hoá, hoặc ghép với Text Split để tự chia chunk. Nhận file qua `file_data` (indexer bật `allowSkillsetToReadFileData`). KeyPhrase, Split, EntityRecognition đều chạy trên **text đã có**, không đọc file.

**Ghi nhớ:** "Trích nội dung **từ file** trong pipeline" → **DocumentExtractionSkill** (namespace `Util`, không phải `Text`).

---

### P4-10 — Lưu enrichment ra bảng trong Storage
*Đợt 02 · Implement knowledge mining · Easy*

📷 [Ảnh gốc](batch_02/p4-q10.png)

Your skillset enriches documents and you want to keep the enriched output (entities, key phrases, OCR text) as tables in Azure Storage for analytics. What should you configure?

- **A. ✅🟢 A knowledge store with table projections**
- B. A synonym map that stores enriched terms
- C. A suggester that saves enriched fields
- D. A scoring profile that exports enrichments

**Giải thích** *(tự soạn)*: **Knowledge store** lưu kết quả của skillset ra Azure Storage: **table projection** → Azure Table (dùng cho Power BI/phân tích), **object projection** → blob JSON, **file projection** → ảnh. Synonym map, suggester, scoring profile đều là tính năng **truy vấn** của index.

**Ghi nhớ:** Giữ enrichment ra Storage để phân tích → **knowledge store**; dạng bảng → **table projection**.

---

### P4-44 — Query tăng gấp đôi, bị throttle
*Đợt 02 · Implement knowledge mining · Easy*

📷 [Ảnh gốc](batch_02/p4-q44.png)

The number of queries per second sent to your Azure AI Search service has doubled, and some queries are now throttled. The index size and document count haven't changed. What should you add?

- A. A new index
- **B. ✅🟢 Replicas**
- C. A synonym map
- D. Partitions

**Giải thích** *(tự soạn)*: **Replica** = bản sao để chia tải truy vấn (QPS) và tăng sẵn sàng. **Partition** = thêm dung lượng lưu trữ và tốc độ indexing. Dữ liệu không đổi, chỉ QPS tăng → thêm replica. (Trùng ý với Q11 đợt 01.)

**Ghi nhớ:** QPS tăng → **replica**. Dữ liệu tăng → **partition**.

---

### P5-23 — Tóm tắt khiếu nại chính xác mà giảm chi phí ❌
*Đợt 03-04 · RAG · Easy*

📷 [Ảnh gốc](batch_03_04/p5-q23.png)

Generative AI summarizes customer complaints and questions. Ensure accurate summaries while reducing costs.

- A. ❌ Apply prompt engineering without external data sources. *(mình chọn)*
- B. Deploy a model without grounding data and rely on pre-trained capabilities.
- C. Fine-tune a model using customer query data without an orchestration layer.
- **D. ✅ Use RAG with Azure AI Search for grounding data.**

**Lời giải Microsoft:** RAG với AI Search đưa dữ liệu của tổ chức vào → tóm tắt chính xác, đúng ngữ cảnh. Không grounding → kém chính xác. Fine-tune đắt hơn nhiều và không lấy dữ liệu realtime. Prompt engineering cải thiện chất lượng nhưng **không** giải quyết nhu cầu dữ liệu riêng.

**Ghi nhớ:** "Accurate + domain data + giảm chi phí" → **RAG**, không fine-tune.

---

### P5-40 — Agent nhận ảnh + index tìm bằng ảnh ⬜ bỏ trống
*Đợt 03-04 · Chọn dịch vụ Foundry · Hard · dropdown*

📷 [Ảnh gốc](batch_03_04/p5-q40.png)

Field-service app. Manuals in Blob (PDF, Word, PowerPoint) with text, screenshots, diagrams, photos. Agent + AI Search index. Requirements: respond to prompts with an **uploaded photo + text**; preserve **page + bounding-region** metadata for images; retrieval starts from **text or image**.

- Agent input capability: **✅ Vision-enabled chat model deployment**
- Indexing pipeline: **✅ Document Layout skill and multimodal embeddings**

**Lời giải Microsoft:** Vision chat model vì prompt có ảnh + text. Document Layout skill + multimodal embeddings vì phải giữ vị trí ảnh (trang, bounding region) và cho tìm bằng text hoặc ảnh. Embedding model chỉ vector hoá; speech synthesis ra giọng; text-only chat không đọc ảnh. Document Extraction + text embeddings không đủ; image verbalization biến ảnh thành chữ; Text Split + image embeddings không có layout.

**Ghi nhớ:** Agent nhận ảnh + text → **vision-enabled chat model**. Tìm bằng text hoặc ảnh, giữ trang + vị trí ảnh → **Document Layout skill + multimodal embeddings**.

---

### P6-02 — On Your Data: lọc tài liệu ít liên quan ❌
*Đợt 03-04 · RAG · Medium*

📷 [Ảnh gốc](batch_03_04/p6-q02.png)

GPT chat app uses "Using your data" in Azure OpenAI. Some responses are not accurate enough. Configure the resource to filter out less-relevant documents.

- A. Content data
- B. File name
- C. ❌ Retrieved documents *(mình chọn)*
- **D. ✅ Strictness**

**Lời giải Microsoft:** Strictness đặt ngưỡng để coi tài liệu là liên quan. **Tăng** Strictness = ngưỡng cao hơn, lọc bớt tài liệu ít liên quan. Retrieved documents = số tài liệu điểm cao nhất dùng để trả lời. Content data = field chứa nội dung chính. File name = field chứa tên file.

**Ghi nhớ:** "Filter less-relevant" → **Strictness**. Chi tiết: [`06/_REVIEW.md`](../06_rag_and_foundry_iq_grounding/_REVIEW.md).

---

### P6-14 — Ưu tiên tài liệu liên quan nhất ❌
*Đợt 03-04 · RAG · Easy*

📷 [Ảnh gốc](batch_03_04/p6-q14.png)

Azure OpenAI in a knowledge base system. Ensure the most relevant documents are prioritized during retrieval.

- A. ❌ Enable hybrid search mode. *(mình chọn)*
- B. Increase retrieved document count.
- C. Reduce chunk size.
- **D. ✅ Set strictness to a higher value.**

**Lời giải Microsoft:** Strictness cao → chỉ lấy tài liệu liên quan nhất. Hybrid search kết hợp cách tìm nhưng không nhắm vào độ liên quan. Tăng số tài liệu → thêm dữ liệu ít liên quan. Giảm chunk size đổi độ mịn, không ưu tiên độ liên quan.

**Ghi nhớ:** Ưu tiên tài liệu liên quan nhất → **tăng Strictness**. Chi tiết: [`06/_REVIEW.md`](../06_rag_and_foundry_iq_grounding/_REVIEW.md).

---

# 07 · Vision, Language, Speech

Kiến thức đầy đủ: [`07/_REVIEW.md`](../07_vision_language_and_speech/_REVIEW.md).

| Câu | Chủ đề | Đợt | Kết quả |
|---|---|---|---|
| [P2-13](#p2-13--nhãn-sentiment-của-cả-document-) | Sentiment cấp document (Azure AI Language) | 01 | ❌ |
| [P3-10](#p3-10--video-indexer-nhận-diện-nhiều-ngôn-ngữ) | Video Indexer — nhận diện nhiều ngôn ngữ | 02 | ❌ |
| [P3-12](#p3-12--metadata-accessibility-cho-biểu-đồ) | Metadata accessibility cho biểu đồ | 02 | 🟢 |
| [P3-14](#p3-14--đọc-chữ-viết-tay-bằng-azure-vision) | Azure Vision — đọc chữ viết tay | 02 | ❌ |
| [P3-32](#p3-32--tính-năng-của-translator) | Tính năng của Translator | 02 | 🟢 |
| [P3-33](#p3-33--cách-train-model-clu) | Cách train CLU | 02 | 🟢 |
| [P3-34](#p3-34--tối-ưu-clu-đa-ngôn-ngữ-ít-công-sức) | CLU đa ngôn ngữ | 02 | 🟢 |
| [P3-35](#p3-35--khi-nào-dùng-pattern-matching-thay-clu) | Pattern matching vs CLU | 02 | ❌ |
| [P5-08](#p5-08--phát-hiện-người-trong-video-feed-) | Spatial Analysis | 03-04 | ❌ |
| [P5-17](#p5-17--metric-tp--tất-cả-cái-đoán-là-positive-) | CLU: precision | 03-04 | 🟢 |
| [P5-19](#p5-19--thang-điểm-bleu-của-custom-translator-) | BLEU: thang 0–100 | 03-04 | 🟢 |
| [P5-20](#p5-20--voice-live-session-cho-nói-chuyện-đa-ngôn-ngữ--ý-1) | Voice Live: modalities + audio | 03-04 | ❌ (ý 1) |
| [P5-22](#p5-22--speech-mcp-server-xác-thực--quyền-blob--ý-1) | Speech MCP Server: auth + SAS | 03-04 | ❌ (ý 1) |
| [P6-40](#p6-40--lưu-audio-cho-batch-transcription-) | Batch transcription → Azure Storage | 03-04 | 🟢 |
| [P6-42](#p6-42--speech-mcp-dịch-audio-chỉ-cho-quyền-container1--ý-1) | Speech MCP: Foundry resource + container SAS | 03-04 | ❌ (ý 1) |
| [P6-43](#p6-43--video-indexer-dữ-liệu-train-custom-language-model-) | Video Indexer custom language model | 03-04 | ❌ |

**Mẹo nhanh**

| Thấy từ khoá… | Chọn… | Câu |
|---|---|---|
| Người trong video feed (camera) | **Spatial Analysis** | P5-08 |
| Đọc chữ, kể cả viết tay | **OCR (Read)** | P3-14 |
| Video nhiều ngôn ngữ | Video Indexer `sourceLanguage` = **multi** | P3-10 |
| Custom language model cho Video Indexer | 1 câu/dòng, câu nói thật; tránh lặp câu và ký tự `~ # @ % &` | P6-43 |
| Sentiment: positive + neutral | **Positive** (mixed chỉ khi có cả positive và negative) | P2-13 |
| Ảnh có thông tin (biểu đồ) | Alt text ngắn + mô tả dài có số liệu (không decorative) | P3-12 |
| Translator có gì | Detect language, dictionary lookup, transliterate | P3-32 |
| BLEU của Custom Translator | Thang **0–100** (40–60 là tốt) | P5-19 |
| CLU train | **Standard** hoặc **Advanced** | P3-33 |
| CLU đa ngôn ngữ, 1 ngôn ngữ yếu | 1 project, **thêm utterance** cho ngôn ngữ đó | P3-34 |
| Khớp đúng nguyên văn câu nói | **Pattern matching** (không cần CLU) | P3-35 |
| TP / tất cả cái model đoán là positive | **Precision** | P5-17 |
| Voice Live nói chuyện bằng giọng | Modalities = **text + audio** | P5-20 |
| Nhiều ngôn ngữ + loa bị micro thu lại | **Multilingual semantic VAD** + **echo cancellation** | P5-20 |
| Azure Speech MCP Server | Foundry resource key + container SAS read/write + file SAS read | P5-22 · P6-42 |
| Batch transcription lưu audio ở đâu | **Azure (Blob) Storage** | P6-40 |

### P2-13 — Nhãn sentiment của cả document ❌
*Đợt 01 · Azure AI Language — Sentiment Analysis · bộ đề practice 25 câu*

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

### P3-10 — Video Indexer nhận diện nhiều ngôn ngữ
*Đợt 02 · Implement computer vision solutions (video) · Medium*

📷 [Ảnh gốc](batch_02/p3-q10.png)

You are building a video processing app that will use Azure AI Video Indexer to extract insights from videos that contain multi-language content. You need to configure the API calls to enable multilingual identification. Which value should you set for the sourceLanguage parameter?

- A. language detection
- B. multi detection
- **C. ✅ multi-language detection**
- D. multi-lingual detection ❌ *(mình chọn)*

**Giải thích** *(tự soạn)*: Tài liệu Video Indexer: khi index bằng API, chọn tuỳ chọn **multi-language detection** ở `sourceLanguage` (giá trị API là `multi`). Video chỉ có **một** ngôn ngữ nhưng không biết trước → *language detection* (giá trị `auto`). "multi-lingual detection" là tên bịa.

**Ghi nhớ:** Video Indexer: **1 ngôn ngữ chưa biết → `auto` (language detection)**; **nhiều ngôn ngữ trong cùng video → `multi` (multi-language detection)**.

---

### P3-12 — Metadata accessibility cho biểu đồ
*Đợt 02 · Implement responsible AI / image description · Medium*

📷 [Ảnh gốc](batch_02/p3-q12.png)

A Foundry workflow generates accessibility metadata for images. A CMS uses `altText` (alt attribute), `isDecorative` (true → `alt=""` and suppresses `extendedDescription`), `extendedDescription` (rendered after the image). A bar chart supports the sentence "Q3 revenue increased in all regions" and shows North America $4.2M, Europe $3.1M, Asia-Pacific $2.4M. Which output should you use?

- A. altText chứa toàn bộ số liệu + "vertical blue", extendedDescription rỗng
- B. altText rỗng, isDecorative true, extendedDescription có số liệu
- C. altText "Chart of Q3 results.", extendedDescription "Revenue increased in all regions."
- **D. ✅🟢 altText "Bar chart showing Q3 revenue by region.", isDecorative false, extendedDescription có đủ số liệu 3 vùng**

**Giải thích** *(tự soạn)*: Biểu đồ mang thông tin nên **không phải decorative** (loại B; mà B còn bị ẩn luôn extendedDescription). Hướng dẫn accessibility: **alt text ngắn** cho biết đây là gì, **dữ liệu chi tiết** đặt ở mô tả dài. A nhồi hết vào alt và thêm chi tiết màu sắc vô ích. C không có số liệu, chỉ lặp lại câu đã có trên trang.

**Ghi nhớ:** Ảnh có thông tin → alt **ngắn** + mô tả dài **có dữ liệu**. Decorative chỉ cho ảnh trang trí.

---

### P3-14 — Đọc chữ viết tay bằng Azure Vision
*Đợt 02 · Implement computer vision solutions · Easy*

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

### P3-32 — Tính năng của Translator
*Đợt 02 · Implement natural language solutions · Easy · chọn 3*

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

### P3-33 — Cách train model CLU
*Đợt 02 · Implement natural language solutions · Easy*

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

### P3-34 — Tối ưu CLU đa ngôn ngữ, ít công sức
*Đợt 02 · Implement natural language solutions · Medium*

📷 [Ảnh gốc](batch_02/p3-q34.png)

You create a CLU model that will serve multiple languages. You need to optimize performance with minimal development effort.

- **A. ✅🟢 Add utterances for languages that are performing poorly in the model.**
- B. Configure the app to only query utterances in the language that was used to train the model.
- C. Create separate projects for each language.
- D. Train the model by using utterances in multiple languages and only query the model by using the project language.

**Giải thích** *(tự soạn)*: Project CLU đa ngôn ngữ: train bằng 1 ngôn ngữ vẫn hiểu các ngôn ngữ khác; ngôn ngữ nào kém thì **thêm utterance của ngôn ngữ đó**. Tách project theo ngôn ngữ thì tốn công gấp nhiều lần. B và D bỏ mất lợi ích đa ngôn ngữ.

**Ghi nhớ:** CLU multilingual: **1 project**, ngôn ngữ nào yếu thì **bổ sung utterance** cho ngôn ngữ đó.

---

### P3-35 — Khi nào dùng pattern matching thay CLU
*Đợt 02 · Implement speech / language solutions · Medium*

📷 [Ảnh gốc](batch_02/p3-q35.png)

An app recognizes intent and entities of user utterances in real time. You are evaluating intent recognition with Azure Speech and Azure Language, or simple pattern matching. When should you use pattern matching?

- **A. ✅ You are only interested in matching strictly what the user said.**
- B. You must manage the model by using a web app.
- C. You must use a machine learned entity.
- D. You must use a prebuilt entity. ❌ *(mình chọn)*

**Giải thích** *(tự soạn)*: Tài liệu Speech: dùng **pattern matching** khi chỉ cần khớp **đúng nguyên văn** câu người dùng nói, không cần hiểu câu nói khác ý. Cần model học từ dữ liệu, entity machine-learned, prebuilt entity, quản lý trên web (Language Studio) → **CLU**.

**Ghi nhớ:** "Strictly what the user said" → **pattern matching**. Cần hiểu biến thể câu nói → **CLU**.

---

### P5-08 — Phát hiện người trong video feed ❌
*Đợt 03-04 · Azure Vision · Easy*

📷 [Ảnh gốc](batch_03_04/p5-q08.png)

You are building an app that will use Azure Vision in Foundry Tools to detect the presence of people in a video feed. Which feature should you use?

- A. face detection
- B. ❌ Image Analysis *(mình chọn)*
- C. optical character recognition (OCR)
- **D. ✅ Spatial Analysis**

**Lời giải Microsoft:** Chỉ Spatial Analysis phân tích sự hiện diện của người trong video feed. OCR, Image Analysis, face detection không dành cho việc này.

**Ghi nhớ:** "People" + "video feed" → **Spatial Analysis**. Chi tiết: [`07/_REVIEW.md`](../07_vision_language_and_speech/_REVIEW.md).

---

### P5-17 — Metric "TP / tất cả cái đoán là positive" 🟢
*Đợt 03-04 · CLU · Easy*

📷 [Ảnh gốc](batch_03_04/p5-q17.png)

CLU model. Measure accuracy using the ratio between true positives and all identified positives. Which metric?

- A. BLEU
- B. F1 score
- **C. ✅🟢 precision**
- D. recall

**Lời giải Microsoft:** Precision = TP / tất cả cái model đoán là positive. Recall = khả năng bắt được các positive thật. F1 = kết hợp precision và recall. BLEU thuộc Translator.

**Ghi nhớ:** "Identified / predicted positives" → **precision**. "Actual positives" → **recall**.

---

### P5-19 — Thang điểm BLEU của Custom Translator 🟢
*Đợt 03-04 · Translator · Easy*

📷 [Ảnh gốc](batch_03_04/p5-q19.png)

Custom translation model. Evaluate with BLEU. Which scale?

- A. between 0 and 1
- **B. ✅🟢 between 0 and 100**
- C. low, medium, and high

**Lời giải Microsoft:** BLEU từ 0 đến 100. 0 = không khớp gì với bản tham chiếu; 100 = giống hệt. **40–60 = bản dịch chất lượng cao.** Không cần đạt 100.

**Ghi nhớ:** Custom Translator: BLEU **0–100**, 40–60 là tốt. (Evaluator BLEU trong Foundry SDK lại trả 0–1 — đề nói Custom Translator thì chọn 0–100.)

---

### P5-20 — Voice Live: session cho nói chuyện đa ngôn ngữ ❌ (ý 1)
*Đợt 03-04 · Speech · Medium · dropdown*

📷 [Ảnh gốc](batch_03_04/p5-q20.png)

Python client uses Voice Live API for a Foundry agent: streams microphone input, plays audio responses locally, handles conversation events. Session must support **multilingual** conversations and **reduce speaker feedback** from local playback.

- Session modalities: **✅ Text and audio** — ❌ mình chọn *Audio only*
- Audio handling: **✅🟢 Multilingual VAD and echo cancellation**

**Lời giải Microsoft:** Text + audio vì session cần nói chuyện bằng giọng **kèm conversation events**. Multilingual VAD để biết lượt nói trong nhiều ngôn ngữ; echo cancellation để không thu lại tiếng loa. Audio only / text only, hoặc thiếu 1 trong 2 xử lý audio → không đủ.

**Ghi nhớ:** Giọng nói → modalities **text + audio** (không phải audio only). Chi tiết: [`07/_REVIEW.md`](../07_vision_language_and_speech/_REVIEW.md).

---

### P5-22 — Speech MCP Server: xác thực + quyền Blob ❌ (ý 1)
*Đợt 03-04 · Speech · Hard · dropdown*

📷 [Ảnh gốc](batch_03_04/p5-q22.png)

Foundry resource supports MCP tools. Private Blob container stores user audio. Add Azure Speech MCP Server so the agent can transcribe audio submitted as links. Use **minimum documented SAS permissions**.

- Tool authentication: **✅ Foundry resource key** — ❌ mình chọn *Storage connection string*
- Blob access: **✅🟢 Container read/write; file read**

**Lời giải Microsoft:** Speech MCP Server dùng **key của Foundry resource** để xác thực tool, **SAS container read/write** để Speech truy cập storage, **SAS file read-only** cho file audio gửi vào. Azure CLI token, credential của storage account, connection string, container chỉ read, file có write → không đúng cấu hình hoặc thừa quyền.

**Ghi nhớ:** Speech MCP = **Foundry key** + **container SAS rw** + **file SAS r**. Chi tiết: [`07/_REVIEW.md`](../07_vision_language_and_speech/_REVIEW.md).

---

### P6-40 — Lưu audio cho batch transcription 🟢
*Đợt 03-04 · Speech · Easy*

📷 [Ảnh gốc](batch_03_04/p6-q40.png)

Transcribe large quantities of audio with Speech batch transcription. Recommend a storage solution, minimize development effort.

- A. Azure Cosmos DB
- B. Azure Data Lake Storage
- C. Azure SQL Database
- **D. ✅🟢 Azure Storage**

**Lời giải Microsoft:** Azure Storage là nơi lưu duy nhất dùng được mặc định cho batch transcription.

**Ghi nhớ:** Batch transcription → **Azure (Blob) Storage**.

---

### P6-42 — Speech MCP: dịch audio, chỉ cho quyền Container1 ❌ (ý 1)
*Đợt 03-04 · Speech · Hard · dropdown*

📷 [Ảnh gốc](batch_03_04/p6-q42.png)

Configure the MCP server so the agent can translate uploaded meeting audio and write translated audio to Container1. Grant storage access only to Container1.

- Foundry resource: **✅ Foundry1** — ❌ mình chọn *Container1*
- Container URL: **✅🟢 Container SAS URL (read/write)**

**Lời giải Microsoft:** Speech MCP Server cần **giá trị Foundry resource** (Foundry1) và quyền **theo container** (đọc audio, ghi audio đã dịch). Tên agent, tên deployment, tên container trơn, file SAS read-only, endpoint URL, connection string → không đúng cấu hình MCP hoặc vi phạm least privilege.

**Ghi nhớ:** Ô "Foundry resource" → **tên Foundry resource**, đừng điền container. Chi tiết: [`07/_REVIEW.md`](../07_vision_language_and_speech/_REVIEW.md).

---

### P6-43 — Video Indexer: dữ liệu train custom language model ❌
*Đợt 03-04 · Video Indexer · Medium · chọn 3*

📷 [Ảnh gốc](batch_03_04/p6-q43.png)

Video Indexer, custom Language model trained on the probability of word combinations. Which three practices for training data?

- A. ❌ Include at least 500,000 sentences. *(mình chọn)*
- **B. ✅🟢 Include multiple examples of spoken sentences.**
- C. Include special characters such as ~, #, @, %, &.
- **D. ✅🟢 Provide multiple adaptation options.**
- **E. ✅ Put only one sentence per line.** *(mình bỏ sót)*
- F. Repeat the identical sentence multiple times.

**Lời giải Microsoft:** Không lặp 1 câu nhiều lần (gây lệch). Không dùng ký tự lạ `~ # @ % &` (bị bỏ, cả câu chứa nó cũng bị bỏ). Không đưa dữ liệu quá lớn (hàng trăm nghìn câu) vì làm loãng hiệu quả boosting.

**Ghi nhớ:** **1 câu/dòng · nhiều câu nói thật · nhiều lựa chọn adaptation**. Tránh: lặp, ký tự lạ, quá nhiều.

---

# 08 · Trích xuất thông tin (DI, CU)

Kiến thức đầy đủ: [`08/_REVIEW.md`](../08_information_extraction/_REVIEW.md).

| Câu | Chủ đề | Đợt | Kết quả |
|---|---|---|---|
| [P4-20](#p4-20--content-understanding-tính-lại-tổng-đối-chiếu-dòng-chi-tiết) | Content Understanding agentic mode | 02 | 🟢 |
| [P5-09](#p5-09--trích-dữ-liệu-từ-invoice-receipt-form-riêng-) | DI: invoice + form lạ | 03-04 | ❌ |
| [P5-13](#p5-13--trích-số-hoá-đơn-ngày-đến-hạn-tổng-tiền-) | DI: prebuilt invoice | 03-04 | ❌ |
| [P5-15](#p5-15--định-dạng-mà-prebuilt-read-hỗ-trợ-) | prebuilt-read: định dạng file | 03-04 | 🟢 |
| [P6-18](#p6-18--phân-tích-ảnh-kệ-hàng-) | Content Understanding cho ảnh kệ hàng | 03-04 | ❌ |
| [P6-20](#p6-20--cách-gọi-layout-model-không-train-) | Cách gọi Layout model | 03-04 | ❌ |
| [P6-21](#p6-21--tài-liệu-nhạy-cảm-trích-dữ-liệu-có-cấu-trúc-) | Blob Storage + Layout (General Document deprecated) | 03-04 | ❌ |

**Mẹo nhanh**

| Thấy từ khoá… | Chọn… | Câu |
|---|---|---|
| Hoá đơn: số, ngày đến hạn, tổng tiền | Document Intelligence + **prebuilt invoice** | P5-13 · P5-09 |
| Form riêng không theo mẫu | **Custom model** train bằng dữ liệu có nhãn | P5-09 |
| General Document model | **Deprecated** → dùng **Layout** | P6-21 |
| prebuilt-read nhận file gì | PDF, Word, Excel, PowerPoint, HTML, ảnh (**không** TXT/JSON/XML) | P5-15 |
| Cách gọi Layout model | SDK · REST API · Document Intelligence Studio | P6-20 |
| Ảnh kệ hàng: vị trí + tồn kho | **Content Understanding** | P6-18 |
| Content Understanding phải tính lại / đối chiếu | **Agentic mode** | P4-20 |

### P4-20 — Content Understanding: tính lại tổng, đối chiếu dòng chi tiết
*Đợt 02 · Implement information extraction · Medium*

📷 [Ảnh gốc](batch_02/p4-q20.png)

A finance team needs Content Understanding to reason over evidence in a complex statement, such as recalculating totals and validating them against the line items, not just extract fields. Which analyzer option is designed for this?

- A. A synonym map in Azure AI Search
- B. Batch transcription of the statement
- **C. ✅🟢 Agentic mode (workflow set to agentic)**
- D. prebuilt-read with layout disabled

**Giải thích** *(tự soạn)*: Chế độ trích xuất thường chỉ **lấy** giá trị field. Chế độ **agentic** (`config.workflow="agentic"`, API `2026-06-01-preview`; đã kiểm chứng trên Microsoft Learn; tiền thân gần giống là *pro mode* của `2025-05-01-preview`, đã retire) cho analyzer **lập luận nhiều bước**: tính lại, đối chiếu chéo, kiểm tra nhất quán. Các lựa chọn khác không thuộc Content Understanding hoặc làm giảm khả năng.

**Ghi nhớ:** Cần **suy luận / kiểm tra chéo** chứ không chỉ trích field → Content Understanding **agentic mode**.

---

### P5-09 — Trích dữ liệu từ invoice, receipt, form riêng ❌
*Đợt 03-04 · Document Intelligence · Medium · chọn 2*

📷 [Ảnh gốc](batch_03_04/p5-q09.png)

Your organization scans invoices, receipts, and custom forms (PDF). You need to extract structured information. Which two actions?

- A. Convert the documents into plain text.
- **B. ✅ Train a custom model using labeled datasets in Azure Document Intelligence.** *(mình bỏ sót)*
- C. Use the General Document model.
- D. ❌ Use the Layout model. *(mình chọn)*
- **E. ✅🟢 Use the prebuilt Invoice model.**

**Lời giải Microsoft:** Đổi sang plain text làm mất cấu trúc. Custom model train bằng dữ liệu có nhãn → trích chính xác từ **form riêng không theo mẫu chuẩn**. General Document **đã deprecated**. Layout trích text + cấu trúc nhưng **không tối ưu** cho invoice/receipt. Prebuilt Invoice làm đúng việc với hoá đơn.

**Ghi nhớ:** Hoá đơn → **prebuilt invoice**. Form riêng → **custom model** (có nhãn). Layout chỉ là cấu trúc chung.

---

### P5-13 — Trích số hoá đơn, ngày đến hạn, tổng tiền ❌
*Đợt 03-04 · Document Intelligence · Easy · chọn 2*

📷 [Ảnh gốc](batch_03_04/p5-q13.png)

Invoices from vendors in various formats (scanned PDFs, images). You need Document Intelligence to extract invoice number, due date, total amount. Which two actions?

- A. ❌ Create a custom model for invoice processing. *(mình chọn)*
- B. Install the solution on a local server.
- C. Label all invoice documents manually.
- **D. ✅ Provision an Azure Document Intelligence resource.** *(mình bỏ sót)*
- E. Edit the invoices to ensure consistency.
- **F. ✅🟢 Use the prebuilt invoice model to extract key fields.**

**Lời giải Microsoft:** Bước đầu là **tạo resource Document Intelligence**. Prebuilt invoice đã làm sẵn đúng việc này → không cần custom model, không cần gán nhãn tay. Dịch vụ chạy cloud, không cần cài server.

**Ghi nhớ:** Câu "2 bước" kiểu này: **tạo resource** + **dùng prebuilt**. Prebuilt đã đủ thì custom là thừa.

---

### P5-15 — Định dạng mà prebuilt-read hỗ trợ 🟢
*Đợt 03-04 · Document Intelligence · Easy · chọn 3*

📷 [Ảnh gốc](batch_03_04/p5-q15.png)

Which three document formats does the prebuilt-read model support?

- A. JSON
- **B. ✅🟢 Microsoft Excel**
- **C. ✅🟢 Microsoft Word**
- **D. ✅🟢 PDF**
- E. TXT
- F. XML

**Lời giải Microsoft:** prebuilt-read nhận PDF, Excel, Word. TXT, JSON, XML không hỗ trợ.

**Ghi nhớ:** prebuilt-read = PDF + ảnh + **Office** (Word, Excel, PowerPoint) + HTML. **Không** TXT/JSON/XML.

---

### P6-18 — Phân tích ảnh kệ hàng ❌
*Đợt 03-04 · Vision · Medium*

📷 [Ảnh gốc](batch_03_04/p6-q18.png)

Analyze images of retail shelves to identify product placement and stock levels.

- A. ❌ Train an Azure AI Custom Vision model. *(mình chọn)*
- **B. ✅ Use Azure Content Understanding in Foundry Tools.**
- C. Use an Azure Vision prebuilt model.
- D. Use a Microsoft Foundry GPT model.

**Lời giải Microsoft:** Content Understanding được thiết kế để phân tích ảnh và **trích dữ liệu có cấu trúc** (vd số lượng sản phẩm). Custom Vision tốn công train mà không hơn gì. Vision prebuilt chỉ ra bounding box, không đếm / trích dữ liệu sản phẩm. GPT tự nó không làm được.

**Ghi nhớ:** Ảnh → **dữ liệu có cấu trúc** (đếm, tồn kho) → **Content Understanding**.

---

### P6-20 — Cách gọi Layout model, không train ❌
*Đợt 03-04 · Document Intelligence · Easy · chọn 3*

📷 [Ảnh gốc](batch_03_04/p6-q20.png)

JPEG, PNG, TIFF photos of documents with tables. Use layout model to extract tables, **no training**. Which three methods?

- **A. ✅🟢 a client library SDK**
- B. ❌ a prebuilt model *(mình chọn)*
- **C. ✅ a REST API** *(mình bỏ sót)*
- **D. ✅🟢 the Document Intelligence Studio**

**Lời giải Microsoft:** Gọi layout model (`prebuilt-layout`) qua **SDK, REST API, hoặc Studio** (no-code). "Prebuilt model" là **loại model** đang dùng, không phải **cách** gọi.

**Ghi nhớ:** Hỏi "method" → **SDK / REST / Studio**.

---

### P6-21 — Tài liệu nhạy cảm: trích dữ liệu có cấu trúc ❌
*Đợt 03-04 · Document Intelligence · Medium · chọn 2*

📷 [Ảnh gốc](batch_03_04/p6-q21.png)

Sensitive documents (contracts, invoices), privacy regulations. Use Document Intelligence to automate structured extraction. Which two actions?

- A. Configure an Azure AI Search resource.
- B. Manually preprocess documents to remove sensitive information.
- **C. ✅ Upload documents to Azure Blob Storage.** *(mình bỏ sót)*
- D. ❌ Use the General Document model. *(mình chọn)*
- **E. ✅🟢 Use the Layout model.**

**Lời giải Microsoft:** Blob Storage giữ tài liệu an toàn và sẵn sàng để xử lý. Layout trích key-value và thực thể từ tài liệu có cấu trúc / bán cấu trúc. Không cần xử lý tay. **General Document đã deprecated, không dùng nữa.** AI Search không cần cho việc này.

**Ghi nhớ:** Thấy "General Document" → **Layout**.

---

# 09 · Evaluation, tracing, monitoring

Kiến thức đầy đủ: [`09/_REVIEW.md`](../09_observability_and_tracing/_REVIEW.md).

| Câu | Chủ đề | Đợt | Kết quả |
|---|---|---|---|
| [Q13](#q13--chứng-minh-không-phân-biệt-giới-tính-) | Fairness — demographic parity | 01 | ❌ |
| [Q23](#q23--p95-latency-tăng-vọt-ở-bước-vector-search-) | Latency spike ở vector search | 01 | ❌ |
| [Q36](#q36--mỗi-câu-trả-lời-phải-có-confidence-score) | Confidence score cho câu trả lời | 01 | 🟢 |
| [P3-20](#p3-20--phát-hiện-regression-của-agent-và-báo-động) | Phát hiện regression của agent | 02 | 🟢 |
| [P3-41](#p3-41--chấm-phần-suy-luận-đã-lưu-trong-dataset) | Chấm phần suy luận `<think>` trong dataset | 02 | ⬜ bỏ trống |
| [P3-46](#p3-46--cho-kỹ-sư-vận-hành-xem-trace-của-agent) | Quyền xem trace agent | 02 | 🟢 |
| [P3-47](#p3-47--bật-trace--thu-feedback-cho-prompt-flow-deployment-) | Trace + feedback cho prompt flow deployment | 02 | 🟢 |
| [P4-42](#p4-42--agent-hiểu-sai-ý-người-dùng) | Evaluator intent resolution | 02 | 🟢 |

**Mẹo nhanh**

| Thấy từ khoá… | Chọn… | Câu |
|---|---|---|
| Regulator, proxy variable, chứng minh không phân biệt | **Demographic parity** trên output | Q13 |
| Confidence score cho mọi câu trả lời | **Evaluator riêng** chấm sau khi sinh | Q36 |
| P95 latency tăng ở bước vector search | Xem trace, sửa đúng bước chậm | Q23 |
| Regression trên bộ test cố định + cảnh báo | **Scheduled evaluation + Azure Monitor alert** | P3-20 |
| Chấm dữ liệu có sẵn, tiêu chí riêng | **Dataset evaluation + custom evaluator** | P3-41 |
| Cho kỹ sư vận hành xem trace | App Insights gắn project + **Log Analytics Reader** | P3-46 |
| Trace + feedback cho flow deployment | **Deployment → Application Insights diagnostics** | P3-47 |
| Agent hiểu sai ý người dùng | Evaluator **intent resolution** | P4-42 |

### Q13 — Chứng minh không phân biệt giới tính ❌
*Đợt 01 · Apply responsible AI instrumentation, including evaluators, safety evaluations, and explanation tools · Medium*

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

### Q23 — P95 latency tăng vọt ở bước vector search ❌
*Đợt 01 · Set up observability by implementing tracing, token analytics, safety signals, and latency breakdown · Hard*

📷 [Ảnh gốc](batch_01/q23.png)

The 95th percentile latency of your agent spikes intermittently. Tracing shows that the vector search takes 200 ms normally but occasionally 3 seconds. What should you investigate?

- A. ❌ Model provider outage
- B. Vector index size and the number of vector dimensions configured per document
- C. Azure OpenAI deployment quota throttling at the model layer
- **D. ✅ Search service scaling and partition configuration**

**Explanation:** Intermittent latency on the vector search step — not the model call — points to AI Search infrastructure. Replica count handles concurrent query load and partition count handles index size; both are the documented scaling levers for AI Search. A model provider outage would fail the call rather than slow it. Vector dimensions affect baseline latency uniformly, not intermittent spikes. Model-layer quota throttling would slow the LLM call, not the vector search step shown in the trace.

**Ghi nhớ:** Đọc kỹ trace: chậm ở **bước nào** thì sửa **ở đó**. Chậm ở vector search → xem **AI Search replica/partition**. Outage = **lỗi**, không phải **chậm**. Số chiều vector = chậm **đều**, không phải **thỉnh thoảng**.

---

### Q36 — Mỗi câu trả lời phải có confidence score
*Đợt 01 · Implement responsible AI across generative AI and agentic systems · Hard*

📷 [Ảnh gốc](batch_01/q36.png)

Your company policy requires that every AI-generated response include a confidence score. The model does not natively produce confidence scores. How can you implement this compliantly?

- A. Prompt the model to express its own uncertainty using phrases such as 'I am confident' or 'I am not certain'
- **B. ✅🟢 Use a separate small model to evaluate the response and assign a confidence score post-generation**
- C. Ask the user to rate each response and calculate an average
- D. Use Azure AI Content Safety's harm-category confidence thresholds as the response confidence score

**Explanation:** A post-generation evaluator emits a numeric confidence consistently for every response, satisfying the policy without requiring model changes. Model-prompted uncertainty produces inconsistent natural-language hedges, not a programmatic score. User ratings happen after delivery rather than alongside the response. Content Safety confidence scores measure harm-category likelihood, not answer correctness, and cannot substitute for response confidence.

**Ghi nhớ:** Cần **con số** cho **mọi** câu trả lời → **evaluator riêng chấm sau khi sinh**. Điểm Content Safety đo **độc hại**, không đo **đúng sai**.

---

### P3-20 — Phát hiện regression của agent và báo động
*Đợt 02 · Monitor and evaluate agents · Medium*

📷 [Ảnh gốc](batch_02/p3-q20.png)

A Foundry support agent uses an AI Search index for grounding and is evaluated before each release with a fixed test dataset (expected answers + task-completion checks). After product catalog updates, it regresses on previously validated questions. You need to detect these regressions and alert operations while minimizing manual review of production conversations.

- A. Diagnostic settings that send Foundry logs and metrics to Log Analytics
- **B. ✅🟢 Scheduled Foundry evaluations with Azure Monitor alert rules**
- C. API Management request and response logging
- D. Distributed tracing for LLM calls, tool calls, and agent decisions

**Giải thích** *(tự soạn)*: Có **bộ test cố định** + muốn **tự động phát hiện** khi dữ liệu nguồn đổi → chạy **evaluation theo lịch** trên bộ test đó và đặt **alert** khi điểm giảm. Log, APIM logging, tracing chỉ ghi lại, không chấm đúng/sai, vẫn phải người đọc.

**Ghi nhớ:** "Regression trên bộ test cố định + cảnh báo" → **scheduled evaluation + alert**. Chấm traffic thật → continuous evaluation.

---

### P3-41 — Chấm phần suy luận đã lưu trong dataset
*Đợt 02 · Evaluate models and agents · Hard*

📷 [Ảnh gốc](batch_02/p3-q41.png)

A Foundry project has DeepSeek-R1. A JSONL dataset stores prompts, planning constraints, and assistant messages with reasoning inside `<think>` tags before the final answer. Task-completion evaluation passes rows whose reasoning contains false routing assumptions. You need to evaluate the stored reasoning for false routing assumptions **without generating new responses**, returning a per-row score and explanation.

- A. Dataset evaluation with the Coherence evaluator on the final answer
- **B. ✅ Dataset evaluation with a custom evaluator that extracts the reasoning segment and applies a routing-assumption rubric** ⬜ *(mình bỏ trống)*
- C. Model evaluation that reruns the prompts and compares task-completion scores
- D. Agent trace evaluation that aggregates rows by low coherence score

**Giải thích** *(tự soạn)*: Không sinh câu trả lời mới → **dataset evaluation** (chấm dữ liệu có sẵn, loại C). Cần soi **phần `<think>`** theo một tiêu chí riêng → **custom evaluator** (LLM-judge với rubric riêng), trả điểm + lý do từng dòng. Coherence chỉ đo câu trả lời có mạch lạc, không bắt được giả định sai.

**Ghi nhớ:** Không chạy lại model → **dataset evaluation**. Tiêu chí riêng không có sẵn → **custom evaluator**.

---

### P3-46 — Cho kỹ sư vận hành xem trace của agent
*Đợt 02 · Monitor agents · Medium · dropdown*

📷 [Ảnh gốc](batch_02/p3-q46.png)

A Foundry agent's project has no connected telemetry resource. An operations engineer has Foundry User on the project but no access to monitoring resources. You need to let the engineer inspect recent agent executions (tool calls, token usage, latency) without changing agent code.

- Observability setup: **✅🟢 Connect Application Insights to the project**
- Required role assignment: **✅🟢 Assign Log Analytics Reader on the connected Application Insights resource**

**Giải thích** *(tự soạn)*: Trace của agent được lưu ở **Application Insights** gắn với project; xem trace trong portal cần quyền **đọc dữ liệu log** trên resource đó (Log Analytics Reader). Reader trên deployment hay Storage Blob Data Reader không cho xem trace.

**Ghi nhớ:** Xem trace = **App Insights gắn vào project** + **Log Analytics Reader** trên App Insights.

---

### P3-47 — Bật trace + thu feedback cho prompt flow deployment 🟢
*Đợt 02 · Monitor generative AI apps · Medium*

📷 [Ảnh gốc](batch_02/p3-q47.png) · gặp lại ở **P5-36** (đợt 03-04, có lời giải Microsoft): [ảnh](batch_03_04/p5-q36.png)

A generative AI app deployed with Microsoft Foundry uses a flow (prompt flow). You plan to collect trace data per request, aggregate metrics, and user feedback. You need to enable tracing and collect feedback for the deployment with minimal administrative effort.

- A. Add environment variables to the YAML file of the deployment.
- B. Add properties to the YAML file of the deployment.
- **C. ✅🟢 From Deployment, configure the Application Insights diagnostics settings.** *(mình chọn — đúng)*
- D. Modify the YAML file of the flow deployment


**Giải thích** *(lời giải Microsoft)*: Cấu hình **Application Insights diagnostics từ trang Deployment** trong Foundry. Cách này bật sẵn trace từng request, metric tổng hợp và thu feedback, **không phải sửa YAML** → ít công quản trị nhất. Thêm biến môi trường hay property vào YAML deployment **không bật** trace/feedback; sửa YAML của flow chỉ đổi logic orchestration. Ghi chú: prompt flow sẽ retire 2027-04-20.

**Ghi nhớ:** "Trace + feedback cho flow deployment, ít công nhất" → **Deployment → Application Insights diagnostics**. Không sửa YAML.

---

### P4-42 — Agent hiểu sai ý người dùng
*Đợt 02 · Evaluate agents · Easy*

📷 [Ảnh gốc](batch_02/p4-q42.png)

An agent often misunderstands what users want and solves the wrong problem. Which agent evaluator targets this?

- **A. ✅🟢 Intent resolution**
- B. Similarity
- C. Tool call accuracy
- D. Fluency

**Giải thích** *(tự soạn)*: Bộ evaluator cho agent: **Intent resolution** (hiểu đúng ý người dùng), **Tool call accuracy** (gọi đúng tool, đúng tham số), **Task adherence** (làm đúng nhiệm vụ/chỉ dẫn). Similarity so với đáp án mẫu; Fluency đo văn có trôi chảy.

**Ghi nhớ:** Hiểu sai ý → **intent resolution**; gọi tool sai → **tool call accuracy**; lạc nhiệm vụ → **task adherence**.
