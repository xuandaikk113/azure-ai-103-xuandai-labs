# MSLEARN_SEARCH.md — Cách tra Microsoft Learn khi thi AI-103

> **Đọc 1 phút:** gõ tên tính năng thật ngắn → bỏ qua kết quả Q&A và `classic` → mở trang → bấm `Ctrl+F`.
> Chỉ tra thứ **khó nhớ chính xác**: tên role, giá trị option, con số giới hạn.
>
> Bảng ở mục 4 đã được thử trên Microsoft Learn ngày **04/12/2026** (cách thử: mục 7).
> Thứ hạng kết quả có thể đổi, nên hãy tự gõ thử lại trước ngày thi.

## 1. Luật phòng thi

| Câu hỏi | Trả lời |
|---|---|
| AI-103 có được mở Microsoft Learn không? | Có. Các kỳ thi cấp associate và expert đều được mở. |
| Mở ở đâu? | Bấm biểu tượng Microsoft Learn ở thanh bên trái. Trang mở cạnh câu hỏi. Bạn có thể phóng to toàn màn hình. |
| Đồng hồ có dừng không? | **Không.** Thời gian tra trừ thẳng vào giờ làm bài. Không được cộng thêm giờ. |
| Có bao nhiêu thời gian? | Trang chứng chỉ ghi **100 phút**. Cần **700** điểm để đậu. |
| Vào được trang nào? | Chỉ `learn.microsoft.com`. **Bị chặn:** Q&A, Practice Assessment, trang cá nhân và mọi web khác như GitHub. |
| Mở nhiều tab được không? | Được. Nhưng đóng cửa sổ Learn thì mất lịch sử tìm kiếm. |
| `Ctrl+F` dùng được không? | Được trong trang Learn. Không dùng được trong phần câu hỏi. |
| Có được dùng Copilot / Ask Learn không? | Các trang đã đọc **không nói**. Cứ coi như không có. |
| Nghỉ giữa giờ thì sao? | Đồng hồ vẫn chạy. Bạn **không quay lại được** các câu đã xem trước khi nghỉ. |

Nguồn: [luật phòng thi](https://learn.microsoft.com/en-us/credentials/support/exam-duration-exam-experience) ·
[study guide AI-103](https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/ai-103) ·
[trang chứng chỉ](https://learn.microsoft.com/en-us/credentials/certifications/azure-ai-apps-and-agents-developer-associate/).

**Sandbox** (`https://aka.ms/examdemo`): chỉ để quen giao diện (Review later, Take a Break, các dạng câu hỏi).
Ở bản sandbox xem ngày 04/12/2026, thanh bên trái **không có** nút Microsoft Learn, nên không tập tra ở đó được.
Muốn tập tra, mở cửa sổ ẩn danh (không đăng nhập) tại <https://learn.microsoft.com/en-us/search/> và đặt đồng hồ.

## 2. Tra một câu trong 90 giây

Các mốc giây là gợi ý của tài liệu này, không phải luật của Microsoft.

1. **Làm hết một lượt trước.** Câu không chắc thì chọn tạm, đánh dấu, rồi đi tiếp. Làm xong mới quay lại tra.
   *Ngoại lệ:* nếu đề báo một câu hoặc nhóm câu không cho quay lại, hãy tra ngay lúc đó.
2. **Chọn từ khóa (10 giây).** Lấy tên tính năng làm các đáp án khác nhau. Đừng chép cả câu hỏi.
3. **Chọn kết quả (15 giây).** Nhìn tiêu đề và đường dẫn, so với bảng ở mục 3.2.
4. **Bấm `Ctrl+F` (30 giây).** Gõ đúng chữ trong đáp án, ví dụ `preFilter`. Đừng đọc cả trang.
5. **Quá 90 giây thì dừng.** Chọn đáp án tốt nhất rồi đi tiếp.

**Nên tra:** role ít quyền nhất, giá trị option, con số giới hạn, tên tham số, bảng so sánh dịch vụ.
**Không nên tra:** câu tình huống dài, câu chỉ cần hiểu khái niệm, câu mà bạn chưa biết tên tính năng.

## 3. Mẹo gõ và mẹo chọn kết quả

### 3.1 Gõ từ khóa

| Mẹo | Gõ kém | Gõ tốt |
|---|---|---|
| Gõ giống **tiêu đề trang**. | `Azure AI Language PII detection Python` → đầu tiên là Q&A | `detect PII in text redaction policy` → đúng trang che PII |
| Tìm trang hướng dẫn thì **bỏ chữ "Python"**. Mở trang rồi mới chọn tab Python. | `Microsoft Foundry Agent Service Python SDK` → ra hosted agent | `prompt agent Foundry quickstart` → đúng trang tạo agent |
| Tìm class thì gõ **tên đầy đủ + `class` hoặc `enum`**. | `VisualFeatures python` → đầu tiên là code mẫu | `azure.ai.documentintelligence.models.DocumentAnalysisFeature enum` → đúng trang Python |
| Không ra class thì tìm **trang chính của gói**, rồi đi bằng menu trái. | `azure.ai.projects.AIProjectClient class` → ra .NET và Java | `Azure AI Projects client library for Python` → đúng trang Python |
| Dùng **tên mới**. | `Form Recognizer`, `LUIS` → ra video, API cũ | Xem mục 5 |
| Từ khóa quá chung thì **thêm tên dịch vụ**. | `knowledge source types` → ra Copilot Studio | `agentic retrieval overview` → đúng Azure AI Search |

### 3.2 Chọn kết quả

| Nhìn thấy | Nghĩa là | Làm gì |
|---|---|---|
| `/answers/` hoặc "Microsoft Q&A" | Hỏi đáp cộng đồng, **bị chặn khi thi** | Bỏ qua |
| `/azure/foundry-classic/` hoặc "(classic)" | Bản cũ | Bỏ qua, trừ khi đề nói rõ bản classic |
| `/semantic-kernel/` | Framework đời trước | Tìm trang cùng tên trong `/agent-framework/` |
| `/dotnet/`, `/java/`, `/javascript/` | API của ngôn ngữ khác | Tìm bản `/python/api/` |
| `/previous-versions/` | Tài liệu lưu trữ | Bỏ qua |
| `/shows/` | Video | Bỏ qua |
| `/microsoft-copilot-studio/` | Sản phẩm khác | Bỏ qua |
| `/azure/foundry/`, `/azure/search/`, `/azure/ai-services/`, `/agent-framework/` | Tài liệu đúng chỗ | **Mở** |
| "(preview)" | Bản thử nghiệm | Vẫn có thể thi. Đề chủ yếu hỏi bản chính thức (GA), đôi khi hỏi preview phổ biến. |

**Bộ lọc:** nếu trang kết quả có bộ lọc, chọn **Documentation** để bỏ Q&A. Tìm class thì chọn **Reference**.

### 3.3 Search không ra thì đi bằng mục lục

Mở một trang gốc bên dưới, rồi tìm trong menu bên trái.

| Chủ đề | Trang gốc |
|---|---|
| Foundry, model, agent, evaluation | [/azure/foundry/](https://learn.microsoft.com/en-us/azure/foundry/) |
| Search, RAG, Foundry IQ | [/azure/search/](https://learn.microsoft.com/en-us/azure/search/) |
| Vision, Language, Speech, Translator, Document Intelligence (DI), Content Understanding (CU) | [/azure/ai-services/](https://learn.microsoft.com/en-us/azure/ai-services/) |
| Điều phối nhiều agent | [/agent-framework/](https://learn.microsoft.com/en-us/agent-framework/) |

## 4. Bảng tra theo lab

- **Từ khóa:** chữ để gõ vào ô search.
- **Mở trang:** trang cần bấm. Trang này nằm trong 4 kết quả đầu khi thử.
- **Ctrl+F:** chữ có thật trên trang đó.
- **Lab:** `03/01` là file `03_*/01_*.py`. `adv 06/05` là file `06_*/advanced_labs/05_*.py`.

<!-- BANG -->
### 4.1 Plan & manage — 25–30%

| Khi đề hỏi | Từ khóa | Mở trang | Ctrl+F | Lab |
|---|---|---|---|---|
| Role nào đủ để tạo agent mà ít quyền nhất? | `role-based access control for Microsoft Foundry` | [RBAC Foundry](https://learn.microsoft.com/en-us/azure/foundry/concepts/rbac-foundry) | `Foundry User`, `Foundry Agent Consumer` | `00/03` |
| Role nào chỉ đọc dữ liệu trong index? | `azure ai search RBAC roles Search Index Data Reader` | [RBAC Search](https://learn.microsoft.com/en-us/azure/search/search-security-enable-roles) | `Search Index Data Reader` | `00/03` |
| Đăng nhập không dùng key thì cấu hình sao? | `configure keyless Entra ID Azure OpenAI Foundry` | [Keyless](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/how-to/configure-entra-id) | `DefaultAzureCredential` | `01/01` |
| Global, Data Zone, Standard hay Provisioned? | `deployment types Foundry Models global standard data zone` | [Deployment types](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/deployment-types) | `Data zone`, `Global` | `01/02` |
| PTU đầy thì chuyển tải sang Standard thế nào? | `spillover traffic management provisioned deployments` | [Spillover](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/spillover-traffic-management) | `spilloverDeploymentName` | `01/02` |
| TPM, RPM và lỗi 429? | `manage Azure OpenAI quota TPM rate limits` | [Quota](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/quota) | `TPM` | `01/02` |
| Chặn truy cập từ Internet công cộng? | `configure network isolation for Microsoft Foundry` | [Network isolation](https://learn.microsoft.com/en-us/azure/foundry/how-to/configure-private-link) | `private endpoint` | `00` |
| Guardrail chặn ở bước nào? | `guardrails and controls Microsoft Foundry` | [Guardrails](https://learn.microsoft.com/en-us/azure/foundry/guardrails/guardrails-overview) | `intervention point` | `01/05` |
| Chặn prompt độc, gõ trực tiếp hoặc giấu trong tài liệu? | `content filter prompt shields spotlighting` | [Prompt Shields](https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/content-filter-prompt-shields) | `Spotlighting`, `indirect` | `01/05` |
| Nội dung độc hại có mấy mức severity? | `content filtering severity levels` | [Harm categories](https://learn.microsoft.com/en-us/azure/ai-services/content-safety/concepts/harm-categories) | `severity` | `01/05` |
| Chọn SFT, DPO hay RFT? | `fine-tuning methods SFT DPO RFT` | [Fine-tuning](https://learn.microsoft.com/en-us/azure/foundry/fine-tuning/overview) | `DPO`, `RFT` | `01/06` |
| Chạy evaluation trong CI/CD? | `azure ai evaluation github action` | [GitHub Action](https://learn.microsoft.com/en-us/azure/foundry/how-to/evaluation-github-action) | `GitHub` | `.github/` |
| Chấm chất lượng câu trả lời RAG? | `RAG evaluators groundedness relevance` | [RAG evaluators](https://learn.microsoft.com/en-us/azure/foundry/concepts/evaluation-evaluators/rag-evaluators) | `Groundedness` | `01/05`, `09/06` |
| Agent có hiểu ý và làm đúng việc không? | `agent evaluators intent resolution task adherence` | [Agent evaluators](https://learn.microsoft.com/en-us/azure/foundry/concepts/evaluation-evaluators/agent-evaluators) | `Task Adherence` | `09/02` |
| Bật trace cho agent? | `trace agents Foundry OpenTelemetry` | [Tracing](https://learn.microsoft.com/en-us/azure/foundry/observability/concepts/trace-agent-concept) | `OpenTelemetry` | `09/01`, `09/03-05` |
| Tự chấm agent khi đang chạy thật? | `continuous evaluation agents` | [Continuous evaluation](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/continuous-scheduled-evaluation) | `continuous` | `09/02` |

### 4.2 GenAI & agent — 30–35%

| Khi đề hỏi | Từ khóa | Mở trang | Ctrl+F | Lab |
|---|---|---|---|---|
| Responses API nối nhiều lượt chat thế nào? | `azure openai responses api` | [Responses API](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/responses) | `previous_response_id` | `02/02`, `04/03` |
| Ép model trả đúng JSON schema? | `structured outputs azure openai` | [Structured outputs](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/structured-outputs) | `strict`, `additionalProperties` | `02/04` |
| Chỉnh mức suy nghĩ của reasoning model? | `reasoning models reasoning_effort` | [Reasoning models](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/reasoning) | `reasoning_effort` | `02/06` |
| Gửi ảnh vào chat, chọn mức chi tiết? | `azure openai vision enabled chat models detail parameter` | [Vision chat](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/gpt-with-vision) | `detail` | `02/05` |
| Tự chọn model cho từng câu hỏi? | `model router` | [Model router](https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-router) | `model router` | chưa có lab |
| Tạo prompt agent? | `prompt agent Foundry quickstart` | [Prompt agent](https://learn.microsoft.com/en-us/azure/foundry/agents/quickstarts/prompt-agent) | `create_version` | `03/01` |
| Agent, conversation, response liên hệ ra sao? | `conversations responses runtime components Foundry agent` | [Runtime components](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/runtime-components) | `conversation` | `04/02` |
| Function calling: trả kết quả hàm về agent thế nào? | `use function calling with Microsoft Foundry agents` | [Function calling](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/function-calling) | `function_call_output` | `03/02` |
| Bắt người duyệt trước khi gọi MCP? | `connect MCP server Foundry agents require_approval` | [MCP tool](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/model-context-protocol) | `require_approval` | `03/04` |
| Gọi một agent khác? | `Agent2Agent A2A tool foundry` | [A2A tool](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/agent-to-agent) | `A2A` | `03/12-14` |
| Cho agent đọc file qua vector store? | `agent file search tool vector store` | [File search](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/file-search) | `vector store` | `03/03` |
| Cho agent chạy code Python? | `code interpreter foundry agent` | [Code Interpreter](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/code-interpreter) | `container` | `03/03` |
| Cho agent tra web bằng Bing? | `Bing grounding tool agents` | [Bing](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/bing-tools) | `Grounding with Bing` | `03/07` |
| Cho agent gọi REST API có sẵn? | `OpenAPI tool foundry agents` | [OpenAPI](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/openapi) | `anonymous`, `operationId` | `03/08` |
| Cho agent tra web bằng Web IQ? | `Web IQ overview` | [Web IQ](https://learn.microsoft.com/en-us/web-iq/overview), [so sánh với Bing](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/web-overview) | `Web IQ` | `03/10`, `03/11` |
| Agent gọi Azure Functions qua queue? | `azure functions tool foundry agents` | [Azure Functions](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/azure-functions) | `queue` | `03/09` |
| Đóng gói code agent của mình rồi chạy trên Foundry? | `hosted agents Foundry` | [Hosted agents](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/hosted-agents) | `container` | `03/06` |
| Publish agent lên Teams? | `publish agent Teams Foundry` | [Portal](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/publish-copilot), [API](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/publish-copilot-virtual-network) | `publishScope` | `03/15`, `03/16` |
| Ghim hoặc lùi version agent? | `configure agent Foundry` | [Configure agent](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/configure-agent) | `version_selector` | `03/17` |
| Cho agent khác gọi agent của mình? | `enable A2A endpoint Foundry` | [A2A](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/enable-agent-to-agent-endpoint) | `agentCard` | `03/18` |
| Nhớ người dùng qua nhiều phiên? | `Foundry Agent Service memory` | [Memory](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-memory) | `scope` | `04/05` |
| Các agent chạy lần lượt? | `Microsoft Agent Framework orchestrations` | [Sequential](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/sequential) | `SequentialBuilder` | `05/01` |
| Các agent chạy cùng lúc? | `Microsoft Agent Framework orchestrations` | [Concurrent](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/concurrent) | `ConcurrentBuilder` | `05/02` |
| Chuyển quyền cho agent chuyên môn? | `agent framework handoff orchestration` | [Handoff](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/handoff) | `HandoffBuilder` | `05/03` |
| Manager tự lập kế hoạch? | `agent framework magentic orchestration` | [Magentic](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/magentic) | `MagenticBuilder` | `05/04b` |
| Nhiều agent thảo luận, phản biện? | `agent framework group chat` | [Group chat](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/group-chat) | `GroupChatBuilder` | `05/05` |
| Dừng workflow chờ người duyệt? | `agent framework workflow checkpoint human in the loop` | [Human in the loop](https://learn.microsoft.com/en-us/agent-framework/workflows/human-in-the-loop) | `request_info` | `05/06` |

### 4.3 Vision — 10–15%

| Khi đề hỏi | Từ khóa | Mở trang | Ctrl+F | Lab |
|---|---|---|---|---|
| Chọn visual feature nào? | `Image Analysis 4.0 visual features` | [Analyze API 4.0](https://learn.microsoft.com/en-us/azure/ai-services/computer-vision/how-to/call-analyze-image-40) | `denseCaptions`, `smartCrops` | `07/01`, `adv 07/01` |
| Tỉ lệ khung cho smart crop? | `smart crops aspect ratios image analysis` | [Smart crops](https://learn.microsoft.com/en-us/azure/ai-services/computer-vision/concept-generate-thumbnails-40) | `aspect ratio` | `07/02`, `adv 07/02` |
| Sửa một vùng ảnh bằng mask? | `image generation gpt-image edit mask input_fidelity` | [Image generation](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/dall-e) | `mask`, `input_fidelity` | `07/08`, `adv 07/17` |
| Tạo hoặc sửa video? | `video generation sora 2 foundry` | [Sora 2](https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/video-generation) | `remix`, `seconds` | `07/09`, `adv 07/17` |
| Chứng minh ảnh do AI tạo? | `watermark C2PA content credentials image generation` | [Content provenance](https://learn.microsoft.com/en-us/azure/foundry/responsible-ai/content-safety/provenance-disclosure) | `C2PA` | chưa có lab |
| Phân tích video thành từng đoạn? | `Content Understanding video` | [CU video](https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/video/overview) | `segment` | `08/04`, `adv 08/11` |

### 4.4 Text, Speech, Translator — 10–15%

| Khi đề hỏi | Từ khóa | Mở trang | Ctrl+F | Lab |
|---|---|---|---|---|
| Che PII bằng ký tự hay bằng nhãn? | `detect PII in text redaction policy` | [PII text](https://learn.microsoft.com/en-us/azure/ai-services/language-service/personally-identifiable-information/how-to/redact-text-pii) | `redaction` | `07/03`, `adv 07/04` |
| Khen chê theo từng khía cạnh? | `sentiment opinion mining` | [Opinion mining](https://learn.microsoft.com/en-us/azure/ai-services/language-service/sentiment-opinion-mining/how-to/call-api) | `opinionMining` | `adv 07/05` |
| Tóm tắt extractive hay abstractive? | `extractive abstractive summarization` | [Summarize](https://learn.microsoft.com/en-us/azure/ai-services/language-service/summarization/how-to/summarize) | `sentenceCount`, `abstractive` | `07/04`, `adv 07/06` |
| Chỉnh ngưỡng cho intent `None` của CLU? | `conversational language understanding none score threshold` | [CLU best practices](https://learn.microsoft.com/en-us/azure/ai-services/language-service/conversational-language-understanding/concepts/best-practices) | `None` | `07/04`, `adv 07/08` |
| Khi nào dùng Custom Speech? | `custom speech overview` | [Custom speech](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/custom-speech-overview) | `base model` | `adv 07/13` |
| Có ít từ riêng, không muốn train? | `improve recognition accuracy with phrase list` | [Phrase list](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/improve-accuracy-phrase-list) | `phrase list` | `adv 07/13` |
| Đo độ sai khi nhận dạng giọng nói? | `evaluate custom speech model word error rate` | [Word error rate](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/how-to-custom-speech-evaluate-data) | `WER` | `adv 07/13` |
| Nhận diện ngôn ngữ một lần hay liên tục? | `language identification at-start continuous` | [Language ID](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-identification) | `at-start`, `continuous` | `adv 07/12` |
| Phân biệt ai đang nói? | `real-time diarization quickstart` | [Diarization](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/get-started-stt-diarization) | `Guest` | `adv 07/14` |
| Chỉnh giọng đọc bằng SSML? | `SSML voice and sound prosody express-as` | [SSML](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-synthesis-markup-voice) | `mstts:express-as`, `prosody` | `07/06`, `adv 07/15` |
| Voice Live: ngắt lời, khử ồn, khử vọng? | `voice live api customize turn detection` | [Voice Live](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/voice-live-how-to) | `azure_semantic_vad`, `echo` | `07/07`, `adv 07/16` |
| Dịch lời nói? | `speech translation` | [Speech translation](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-translation) | `translation` | chưa có lab riêng |
| Translator v3: từ tục, dịch HTML? | `translator text translation v3 profanityAction` | [Translate v3](https://learn.microsoft.com/en-us/azure/ai-services/translator/text-translation/reference/v3/translate) | `profanityAction`, `textType` | `adv 07/10` |
| Translator mới: chọn giọng văn, giới tính? | `text translation preview translate method deployment tone gender` | [Translate 2026-06-06](https://learn.microsoft.com/en-us/azure/ai-services/translator/text-translation/2026-06-06/translate-api) | `tone`, `gender` | `adv 07/09` |
| Dịch tài liệu kèm bảng thuật ngữ? | `document translation glossary` | [Glossary](https://learn.microsoft.com/en-us/azure/ai-services/translator/document-translation/how-to-guides/create-use-glossaries) | `glossary` | `07/05`, `adv 07/11` |

### 4.5 RAG & trích thông tin — 10–15%

| Khi đề hỏi | Từ khóa | Mở trang | Ctrl+F | Lab |
|---|---|---|---|---|
| Cú pháp simple, dấu `-`, `any` hay `all`? | `simple query syntax azure ai search` | [Simple syntax](https://learn.microsoft.com/en-us/azure/search/query-simple-syntax) | `searchMode` | `adv 06/02` |
| Fuzzy, proximity, boost, regex? | `full lucene query syntax` | [Lucene syntax](https://learn.microsoft.com/en-us/azure/search/query-lucene-syntax) | `fuzzy`, `proximity` | `adv 06/03` |
| Lọc bằng OData? | `OData filter search.ismatch search.in` | [OData filter](https://learn.microsoft.com/en-us/azure/search/search-query-odata-filter) | `search.ismatch` | `adv 06/04` |
| Semantic ranker làm được gì? | `semantic ranker` | [Semantic ranking](https://learn.microsoft.com/en-us/azure/search/semantic-search-overview) | `captions`, `answers` | `06/02`, `adv 06/05` |
| Hybrid trộn điểm thế nào? | `hybrid search RRF ranking` | [RRF](https://learn.microsoft.com/en-us/azure/search/hybrid-search-ranking) | `RRF` | `adv 06/07` |
| Lọc trước hay sau khi tìm vector? | `vector query exhaustive k filter mode prefilter` | [Vector filters](https://learn.microsoft.com/en-us/azure/search/vector-search-filters) | `preFilter`, `postFilter` | `adv 06/06` |
| Đẩy tài liệu mới hoặc gần lên đầu? | `add scoring profiles freshness magnitude tag distance` | [Scoring profiles](https://learn.microsoft.com/en-us/azure/search/index-add-scoring-profiles) | `freshness`, `magnitude` | `adv 06/08` |
| Thêm từ đồng nghĩa? | `synonym map` | [Synonyms](https://learn.microsoft.com/en-us/azure/search/search-synonyms) | `synonym` | `adv 06/09` |
| Field cần thuộc tính nào? | `field attributes searchable filterable facetable` | [Index](https://learn.microsoft.com/en-us/azure/search/search-what-is-an-index) | `filterable`, `facetable` | `06/01b` |
| Indexer lỗi thì xem ở đâu? | `monitor azure ai search indexer status` | [Monitor indexer](https://learn.microsoft.com/en-us/azure/search/search-monitor-indexers) | `status` | `06/03`, `adv 06/10` |
| Gọi code riêng trong skillset? | `skillset custom web api skill` | [Custom Web API](https://learn.microsoft.com/en-us/azure/search/cognitive-search-custom-skill-web-api) | `batchSize`, `timeout` | `adv 06/15` |
| Cắt chunk theo độ dài? | `text split skill` | [Text Split](https://learn.microsoft.com/en-us/azure/search/cognitive-search-skill-textsplit) | `maximumPageLength`, `pageOverlapLength` | `adv 06/12` |
| Cắt chunk theo tiêu đề? | `document layout skill` | [Document Layout](https://learn.microsoft.com/en-us/azure/search/cognitive-search-skill-document-intelligence-layout) | `markdownHeaderDepth` | `adv 06/14` |
| Một tài liệu thành nhiều chunk trong index? | `index projections` | [Index projections](https://learn.microsoft.com/en-us/azure/search/search-how-to-define-index-projections) | `projectionMode` | `adv 06/17` |
| Agentic retrieval của Foundry IQ là gì? | `agentic retrieval overview` | [Agentic retrieval](https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-overview) | `knowledge base` | `06/04` |
| Mức suy luận minimal, low, medium? | `set retrieval reasoning effort` | [Reasoning effort](https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-how-to-set-retrieval-reasoning-effort) | `minimal` | `adv 06/11` |
| Trả câu trả lời hay trả đoạn gốc? | `answer synthesis knowledge base` | [Answer synthesis](https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-how-to-answer-synthesis) | `answerSynthesis` | `adv 06/11` |
| Gắn knowledge base vào agent? | `connect foundry IQ knowledge base to agent` | [Foundry IQ + agent](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/foundry-iq-connect) | `MCP` | `06/05` |
| Cho agent đọc mail, lịch, Teams? | `Work IQ foundry agents` | [Work IQ + agent](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/work-iq), [Work IQ API](https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/work-iq-api-overview) | `WorkIQAgent.Ask` | `06/06-08` |
| Cho agent hỏi dữ liệu Fabric? | `Fabric IQ foundry agents` | [Fabric IQ + agent](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/fabric-iq) | `Fabric IQ` | `06/09` |
| DI hay CU? | `choose Document Intelligence or Content Understanding` | [Chọn công cụ](https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/choosing-right-ai-tool) | `Document Intelligence` | `08` |
| DI: chọn read, layout hay prebuilt? | `choose Document Intelligence or Content Understanding` | [Chọn model DI](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/concept/choose-model-feature) | `layout` | `adv 08/01` |
| DI: có add-on nào? | `document intelligence add-on capabilities` | [Add-on](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/concept/add-on-capabilities) | `queryFields`, `ocrHighResolution` | `adv 08/02` |
| DI: template hay neural? | `custom template vs neural model` | [Custom model](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/train/custom-model) | `template`, `neural` | `adv 08/05` |
| DI: tách file gộp nhiều hồ sơ? | `custom classification model split` | [Classifier DI](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/train/custom-classifier) | `split` | `adv 08/06` |
| DI: ghép nhiều model? | `composed model document intelligence` | [Composed model](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/train/composed-models) | `classifier` | `adv 08/07` |
| DI: con số giới hạn? | `document intelligence service limits` | [Giới hạn DI](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/service-limits) | `Max` | `08` |
| CU: analyzer có option nào? | `Content Understanding analyzer` | [Analyzer reference](https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/concepts/analyzer-reference) | `enableSegment`, `contentCategories` | `adv 08/09`, `adv 08/10` |
| CU: có sẵn analyzer nào? | `Content Understanding prebuilt analyzers` | [Prebuilt](https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/concepts/prebuilt-analyzers) | `prebuilt-` | `08/03` |
| CU: phân loại rồi chuyển hướng? | `Content Understanding classifier` | [Classifier CU](https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/concepts/classifier) | `classif` | `adv 08/13` |
<!-- /BANG -->

## 5. Tên cũ → tên nên gõ

| Đừng gõ | Gõ | Cần biết |
|---|---|---|
| Azure AI Studio, Azure AI Foundry | **Microsoft Foundry** | Gõ tên cũ ra nhiều video và code mẫu. |
| Azure AI User / Owner / Account Owner / Project Manager | **Foundry User / Owner / Account Owner / Project Manager** | Chỉ đổi tên, quyền chính giữ nguyên. Còn có **Foundry Agent Consumer** cho người chỉ gọi agent. |
| Azure Cognitive Search | tên tính năng, ví dụ `semantic ranker` | Tài liệu hiện ghi **Foundry IQ (Azure AI Search)**. |
| On Your Data | **Foundry IQ** | Đã ngừng ngày 14/10/2026. |
| Assistants API, thread, run | **Agent Service, conversation, response** | Assistants API đã ngừng. Đổi: thread → conversation, run → response. |
| `azure-ai-agents` (Python) | **`azure-ai-projects`** | Tạo agent bằng `agents.create_version()`. |
| Connected agents | **A2A tool** | Agent mới không có connected agents. Microsoft khuyên dùng A2A tool. |
| Foundry workflows (kéo thả) | **Microsoft Agent Framework** | Microsoft ghi ngừng từ 01/12/2026. |
| Semantic Kernel, AutoGen | **Microsoft Agent Framework** | Hai framework đời trước. |
| `azure-ai-inference` | **OpenAI SDK** | SDK cũ đã ngừng. |
| Form Recognizer | **Document Intelligence** | Content Understanding là dịch vụ **khác**, không phải tên mới. |
| LUIS | **conversational language understanding** (CLU) | CLU sẽ ngừng ngày 31/03/2029, hiện vẫn dùng được. |
| Content Moderator | **Azure AI Content Safety** | Có trang hướng dẫn chuyển đổi. |
| Language Studio | **Microsoft Foundry** | Đóng sau 20/03/2027. |
| CU classifier API riêng | **`contentCategories`** | Việc phân loại nay nằm trong analyzer. |
| — | **Image Analysis 4.0** | Không đổi tên. Sẽ ngừng ngày 25/09/2028. (Cuối trang Microsoft còn ghi 2026, mâu thuẫn với phần đầu.) |

**Nếu đề dùng tên cũ:** hãy tra bằng tên mới, nhưng chọn trong các đáp án đề đưa ra.

## 6. Sửa gì so với cuộc chat Gemini

| Trong cuộc chat | Vấn đề | Dùng thay |
|---|---|---|
| Từ khóa `Foundry connected agents multi-agent workflow` | Ra trang classic và Q&A. | `Agent2Agent A2A tool foundry`, hoặc từ khóa Agent Framework ở mục 4.2 |
| So sánh "Connected Agents vs. Workflows" | Một bên là bản classic. Một bên ngừng từ 01/12/2026. | Học sequential, concurrent, handoff, magentic, group chat (lab `05`) |
| "Gắn tool hoặc thread/memory" | Thread là cách gọi cũ. | `conversations responses runtime components Foundry agent` |
| `Microsoft Foundry Agent Service Python SDK` | Ra trang hosted agent. | `prompt agent Foundry quickstart` |
| `Azure AI Language PII detection Python` | Đầu tiên là Q&A, bị chặn khi thi. | `detect PII in text redaction policy` |
| `Azure OpenAI image edit inpainting mask` | Đầu tiên là trang .NET. | `image generation gpt-image edit mask input_fidelity` |
| `indirect prompt injection images Content Safety` | Ra trang Copilot. | `content filter prompt shields spotlighting` |
| Xếp Azure AI Search và Content Understanding vào nhóm tên cũ | Sai. Cả hai vẫn đang dùng. | Giữ nguyên để học và tra |
| Form Recognizer → "Document Intelligence & Content Understanding" | Dễ hiểu nhầm. Chỉ Document Intelligence là tên mới. | Xem mục 5 |
| "Thêm từ khóa Python" | Dễ kéo Q&A và code mẫu lên đầu. | Bỏ chữ Python, chọn tab Python trên trang |
| Không nói Q&A bị chặn và đồng hồ vẫn chạy | Thiếu hai luật quan trọng. | Mục 1 |

**Phần đúng, giữ lại:** tỉ trọng 5 nhóm, role Foundry đã đổi tên, tên class mới trong `azure-ai-projects`,
ngày ngừng On Your Data, ngày đóng Language Studio, và từ khóa spillover.

## 7. Tập trước ngày thi

Đừng nhìn mục 4. Đặt đồng hồ 90 giây cho mỗi câu.

1. Role ít quyền nhất cho người **chỉ gọi** agent là gì?
2. Muốn chunk theo tiêu đề trong skillset thì chỉnh tham số nào?
3. Tham số nào bắt người duyệt trước khi agent gọi MCP?
4. Tham số nào của Translator v3 xử lý từ tục?
5. Tìm vector có filter mà thiếu kết quả thì đổi filter mode sang giá trị nào?

<details><summary>Đáp án</summary>

1. `Foundry Agent Consumer`
2. `markdownHeaderDepth`
3. `require_approval`
4. `profanityAction`
5. `preFilter`

</details>

**Cách đã thử:** gọi đúng API mà trang search của Learn dùng (tiếng Anh, không đăng nhập) và xem 4 kết quả đầu.
Sau đó tải từng trang để kiểm cụm `Ctrl+F`. Chưa thử được bên trong phần mềm thi thật.

Xem thêm: [COVERAGE.md](COVERAGE.md) (lab ↔ kỹ năng thi) · [ENDPOINTS.md](ENDPOINTS.md) (endpoint, scope) · bẫy đề ở
[06](06_rag_and_foundry_iq_grounding/advanced_labs/README.md),
[07](07_vision_language_and_speech/advanced_labs/README.md),
[08](08_information_extraction/advanced_labs/README.md).
