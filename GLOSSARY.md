# Glossary · AI-103

Thuật ngữ trong bộ lab & hệ sinh thái Microsoft Foundry / Azure AI — **232 thuật ngữ** + **103 từ viết tắt**.
Cột *Tiền nhiệm* = tên cũ / SDK cũ. Xem thêm `PLAN.md`, `COVERAGE.md`, `ERROR_CODES.md`, `MINDMAP.html`.

Mục lục: [Từ viết tắt](#từ-viết-tắt) · [Nền tảng Foundry](#nền-tảng-foundry) · [Xác thực &amp; Bảo mật](#xác-thực--bảo-mật) · [Generative AI](#generative-ai) · [SDK &amp; API](#sdk--api) · [Agents](#agents) · [Multi-agent](#multi-agent) · [RAG &amp; Search](#rag--search) · [Computer Vision](#computer-vision) · [Language](#language) · [Speech](#speech) · [Information Extraction](#information-extraction) · [Responsible AI](#responsible-ai) · [Observability &amp; Ops](#observability--ops) · [Kỳ thi](#kỳ-thi)

## Từ viết tắt

> Gom từ mọi chương và quiz. Thi hay viết tắt, nên phải đọc ra được nghĩa. Cột *Chương* = chương có dùng từ này.

| Viết tắt | Viết đầy đủ | Nghĩa ngắn | Chương |
|---|---|---|---|
| **A2A** | Agent-to-Agent protocol | giao thức để agent gọi agent của hệ thống/đội khác | 03 · 05 |
| **ACR** | Azure Container Registry | kho chứa image container | 03 |
| **AKS** | Azure Kubernetes Service | dịch vụ Kubernetes quản lý sẵn | 00 |
| **AML** | Azure Machine Learning | nền tảng ML cũ hơn Foundry, vẫn dùng cho custom model/compute | 01 · 06 |
| **ANN** | Approximate Nearest Neighbor | tìm vector gần nhất kiểu gần đúng, nhanh | 06 |
| **APIM** | Azure API Management | cổng API đặt trước model: giới hạn token, đo metric, cân tải | 00 · 01 · 03 · 06 · 09 |
| **APM** | Application Performance Monitoring | theo dõi hiệu năng ứng dụng | 09 |
| **ASR** | Attack Success Rate | tỉ lệ tấn công red teaming thành công | 09 |
| **BLEU** | Bilingual Evaluation Understudy | metric so khớp n-gram với đáp án mẫu, hay dùng cho dịch | 09 |
| **BM25** | Best Matching 25 | thuật toán chấm điểm full-text theo từ khoá | 06 |
| **BYO** | Bring Your Own | tự mang tài nguyên của mình (Key Vault, storage, search…) | 00 · 01 · 03 |
| **C2PA** | Coalition for Content Provenance and Authenticity | chuẩn Content Credentials đánh dấu ảnh do AI tạo | 02 · 07 |
| **CCCD** | Căn cước công dân | giấy tờ tuỳ thân Việt Nam | 08 |
| **CI/CD** | Continuous Integration / Continuous Delivery | pipeline tự động build, test, deploy | 00 · 09 |
| **CLU** | Conversational Language Understanding | nhận intent + entity từ câu nói (thay LUIS) | 07 |
| **CMK** | Customer-Managed Key | khoá mã hoá do bạn tự giữ trong Key Vault (ngược với Microsoft-managed key) | 00 · 01 |
| **CMS** | Content Management System | hệ thống quản lý nội dung web | 07 |
| **CNV** | Custom Neural Voice | giọng đọc tuỳ chỉnh huấn luyện từ giọng thật | 07 |
| **CSKH** | Chăm sóc khách hàng | customer service | 07 |
| **CSP** | Cloud Solution Provider | kiểu subscription mua qua đối tác | 01 |
| **CU** | Content Understanding | dịch vụ trích xuất đa phương thức: tài liệu, ảnh, audio, video | 06 · 08 |
| **DI** | Document Intelligence | trích xuất tài liệu (tên cũ: Form Recognizer) | 06 · 08 |
| **DNS** | Domain Name System | phân giải tên miền ra IP; private endpoint cần private DNS zone | 00 · 03 |
| **DOB** | Date of Birth | ngày sinh | 08 |
| **DPO** | Direct Preference Optimization | fine-tune bằng cặp câu trả lời tốt/xấu | 01 |
| **DR** | Disaster Recovery | dự phòng thảm hoạ, chạy lại ở region khác | 08 |
| **ERP** | Enterprise Resource Planning | hệ thống quản trị doanh nghiệp (kế toán, kho…) | 03 · 08 |
| **EULA** | End User License Agreement | điều khoản sử dụng; container AI phải có `Eula=accept` | 07 |
| **F1** | F1 score | trung bình điều hoà của precision và recall | 09 |
| **FAQ** | Frequently Asked Questions | câu hỏi thường gặp | 05 · 06 · 07 |
| **FPR** | False Positive Rate | tỉ lệ báo nhầm là dương tính | 09 |
| **FQDN** | Fully Qualified Domain Name | tên miền đầy đủ, vd `x.openai.azure.com` | 00 |
| **GA** | General Availability | bản chính thức, không còn preview | 00 · 01 · 02 · 03 · 04 · 05 · 06 · 08 · 09 |
| **GDPR** | General Data Protection Regulation | luật bảo vệ dữ liệu cá nhân của EU | 04 · 08 |
| **GPT** | Generative Pre-trained Transformer | họ model của OpenAI | 02 |
| **HIPAA** | Health Insurance Portability and Accountability Act | luật Mỹ về dữ liệu y tế | 07 |
| **HITL** | Human-in-the-loop | có người duyệt trước khi agent làm việc rủi ro | 03 · 05 |
| **HNSW** | Hierarchical Navigable Small World | thuật toán ANN mặc định của vector search | 06 |
| **HR** | Human Resources | phòng nhân sự | 05 · 08 · 09 |
| **IAM** | Identity and Access Management | quản lý danh tính và quyền (Access control trên portal) | 01 |
| **ITN** | Inverse Text Normalization | đổi chữ thành số/ngày, vd 'hai mươi' → 20 | 07 |
| **ITSM** | IT Service Management | hệ thống ticket IT, vd ServiceNow | 03 · 04 |
| **IVR** | Interactive Voice Response | tổng đài trả lời tự động bằng giọng nói | 07 |
| **JSONL** | JSON Lines | mỗi dòng là một object JSON; định dạng dữ liệu fine-tune/evaluation | 01 · 09 |
| **KB** | Knowledge Base | kho tri thức của Foundry IQ, gom nhiều knowledge source | 06 |
| **KNN** | k-Nearest Neighbors | tìm vector gần nhất kiểu vét cạn, chính xác nhưng chậm | 06 |
| **KQL** | Kusto Query Language | ngôn ngữ truy vấn log trong Log Analytics / App Insights | 09 |
| **LLM** | Large Language Model | mô hình ngôn ngữ lớn | 00 · 01 · 04 · 06 · 07 · 08 · 09 |
| **LRO** | Long-Running Operation | tác vụ chạy lâu, gọi `begin_*` rồi poll kết quả | 07 |
| **LUIS** | Language Understanding Intelligent Service | dịch vụ cũ đã retire, thay bằng CLU | 07 |
| **M365** | Microsoft 365 | Office, Teams, SharePoint… | 03 |
| **MCP** | Model Context Protocol | giao thức chuẩn để agent gọi tool bên ngoài | 02 · 03 · 05 · 06 · 07 |
| **MCR** | Microsoft Container Registry | kho image Docker chính thức của Microsoft (`mcr.microsoft.com`) | 07 |
| **METEOR** | Metric for Evaluation of Translation with Explicit ORdering | metric dịch, có tính từ đồng nghĩa | 09 |
| **MI** | Managed Identity | danh tính do Azure cấp cho tài nguyên, không cần secret | 00 · 01 |
| **ML** | Machine Learning | học máy | 00 · 06 · 07 · 08 |
| **NAT** | Network Address Translation | đổi IP nội bộ ra một IP public khi đi ra ngoài | 00 |
| **NDCG** | Normalized Discounted Cumulative Gain | metric chất lượng thứ hạng kết quả retrieval | 09 |
| **NER** | Named Entity Recognition | nhận diện tên người, nơi chốn, tổ chức… trong câu | 01 · 07 |
| **NLP** | Natural Language Processing | xử lý ngôn ngữ tự nhiên | 09 |
| **NMT** | Neural Machine Translation | dịch máy bằng mạng nơ-ron | 07 |
| **OCR** | Optical Character Recognition | đọc chữ trong ảnh/scan | 01 · 05 · 06 · 07 · 08 |
| **OIDC** | OpenID Connect | CI/CD đăng nhập Azure bằng federated credential, không cần secret | 00 · 09 |
| **ONNX** | Open Neural Network Exchange | định dạng model mở, chạy được trên nhiều nền tảng (vd Windows ML) | 07 |
| **PAT** | Personal Access Token | token cá nhân thay mật khẩu | 03 |
| **PHI** | Protected Health Information | thông tin sức khoẻ cần bảo vệ | 07 |
| **PII** | Personally Identifiable Information | thông tin nhận diện cá nhân: tên, SĐT, email… | 01 · 03 · 06 · 07 |
| **POC** | Proof of Concept | bản thử để chứng minh ý tưởng | 03 |
| **PSTN** | Public Switched Telephone Network | mạng điện thoại thường | 07 |
| **PTU** | Provisioned Throughput Unit | mua trước dung lượng xử lý cố định, latency ổn định | 00 · 01 · 02 · 03 · 09 |
| **QPS** | Queries Per Second | số truy vấn mỗi giây | 06 · 09 |
| **RAG** | Retrieval-Augmented Generation | tìm tài liệu trước rồi cho model trả lời dựa trên đó | 00 · 01 · 02 · 03 · 04 · 06 · 08 · 09 |
| **RBAC** | Role-Based Access Control | cấp quyền bằng role | 00 · 06 |
| **REST** | Representational State Transfer | kiểu API gọi qua HTTP | 02 · 03 · 06 · 07 · 08 |
| **RFT** | Reinforcement Fine-Tuning | fine-tune bằng grader chấm điểm | 01 |
| **RG** | Resource Group | nhóm tài nguyên | 00 |
| **ROUGE** | Recall-Oriented Understudy for Gisting Evaluation | metric so khớp với đáp án mẫu, hay dùng cho tóm tắt | 09 |
| **RPD** | Requests Per Day | số request mỗi ngày | 01 |
| **RPM** | Requests Per Minute | số request mỗi phút | 01 |
| **RRF** | Reciprocal Rank Fusion | trộn thứ hạng full-text + vector trong hybrid search | 06 |
| **SAML** | Security Assertion Markup Language | chuẩn đăng nhập một lần (SSO) kiểu cũ | 00 |
| **SAS** | Shared Access Signature | URL kèm token tạm để đọc/ghi blob | 07 · 08 |
| **SFT** | Supervised Fine-Tuning | fine-tune bằng cặp hỏi–đáp mẫu | 01 |
| **SK** | Semantic Kernel | SDK cũ, đã gộp vào Microsoft Agent Framework | 05 |
| **SKU** | Stock Keeping Unit | gói/tier của dịch vụ, vd Basic, Standard | 00 · 01 · 06 |
| **SLA** | Service Level Agreement | cam kết uptime của Microsoft; không SLA = không dùng production | 01 · 06 |
| **SOC** | Security Operations Center | đội trực bảo mật | 00 |
| **SSML** | Speech Synthesis Markup Language | XML chỉnh giọng, tốc độ, cách đọc khi TTS | 07 |
| **STT** | Speech-to-Text | giọng nói → chữ | 07 |
| **TPM** | Tokens Per Minute | quota token mỗi phút của deployment | 01 · 09 |
| **TPR** | True Positive Rate | tỉ lệ bắt đúng dương tính (recall) | 09 |
| **TTL** | Time To Live | thời gian sống trước khi tự xoá | 04 |
| **TTS** | Text-to-Speech | chữ → giọng nói | 07 |
| **UPIA** | User Prompt Injection Attack | jailbreak trực tiếp trong câu người dùng gõ | 09 |
| **URLA** | Uniform Residential Loan Application | mẫu đơn vay mua nhà 1003 của Mỹ | 08 |
| **VAD** | Voice Activity Detection | phát hiện lúc nào có người nói | 07 |
| **VM** | Virtual Machine | máy ảo | 01 · 03 |
| **W3C** | World Wide Web Consortium | tổ chức chuẩn web; W3C Trace Context dùng trong tracing | 09 |
| **WER** | Word Error Rate | tỉ lệ sai từ của nhận dạng giọng nói | 07 |
| **XDCG** | eXtended Discounted Cumulative Gain | metric thứ hạng retrieval của Foundry | 09 |
| **XDR** | Extended Detection and Response | Defender XDR: gom cảnh báo bảo mật | 00 |
| **XPIA** | Cross-domain Prompt Injection Attack | prompt injection gián tiếp, giấu trong tài liệu/kết quả tool | 03 · 09 |
| **YAML** | YAML Ain't Markup Language | định dạng file cấu hình | 05 · 09 |

## Nền tảng Foundry

| Thuật ngữ | Giải thích | Tiền nhiệm |
|---|---|---|
| **Microsoft Foundry** | Nền tảng xây dựng, deploy, vận hành app và agent AI trên Azure. | Azure AI Foundry |
| **New Foundry toggle** | Công tắc ở banner trên cùng portal, chuyển giữa giao diện New và Classic, giữ nguyên project đang mở. | |
| **Foundry (classic)** | Giao diện Foundry cũ; vẫn cần cho vài tính năng chưa có ở new (network isolation đầy đủ, hub-based project, một số fine-tune). | |
| **Foundry project** | Đơn vị trung tâm chứa agent, deployment, connection và dữ liệu của 1 giải pháp. | |
| **Model catalog / Discover → Models** | Nơi duyệt và deploy model (ở new portal: Discover → Models). | |
| **Deployment** | Một bản triển khai model, có TÊN riêng; code gọi model qua tên deployment này. | |
| **Standard / Global Standard / PTU (Provisioned Throughput Unit)** | Các kiểu deployment: token-based theo region / token-based toàn cầu / Provisioned (throughput cố định, trả theo giờ). | |
| **Playground** | Nơi thử model/agent trực quan trên portal, không cần viết code; có View code. | |
| **Connection / Connected resources** | Liên kết project tới tài nguyên ngoài (AI Search, Storage, Key Vault, Bing, model provider). | |
| **Quota / Rate limit · TPM / RPM (Tokens / Requests Per Minute)** | Giới hạn dung lượng và tốc độ gọi model. Đơn vị: TPM/RPM (hoặc PTU), tính theo subscription + region + model + loại deployment. Vượt thì lỗi 429. | |
| **Global Batch / Data Zone Batch** | Deployment cho job bất đồng bộ, không realtime: rẻ ~50%, xong trong 24 giờ, quota tách riêng khỏi online. | |
| **Data Zone (deployment)** | Kiểu deployment xử lý dữ liệu chỉ trong một vùng địa lý (vd EU/US); dùng khi cần giữ dữ liệu trong vùng. | |
| **Priority processing / Flex** | Priority: trả thêm để latency thấp, ổn định (`service_tier`). Flex: rẻ hơn, chậm hơn, cho việc không gấp. | |
| **Spillover** | Khi PTU đầy (429), request tự tràn sang 1 deployment Standard. Bật theo deployment hoặc theo request (header `x-ms-spillover-deployment`). | |
| **Model router** | Một deployment tự chọn model: câu dễ dùng model rẻ, câu khó dùng model mạnh. Chế độ Balanced (mặc định) / Quality / Cost. Context window = model nhỏ nhất trong nhóm. | |
| **versionUpgradeOption** | Cách deployment tự nâng phiên bản model: `OnceNewDefaultVersionAvailable` / `OnceCurrentVersionExpired` / `NoAutoUpgrade`. | |
| **Foundry Local** | Chạy model ngay trên máy/on-prem (không cần cloud), vd khi mạng chập chờn hoặc yêu cầu dữ liệu không rời công ty. | |
| **SKU** | Gói/tier của dịch vụ (vd Basic, Standard); với deployment là loại deployment (`sku.name`). | |
| **Basic vs Standard setup (Agent Service)** | Basic: dữ liệu agent nằm trong storage do Microsoft quản lý. Standard: dữ liệu nằm trong resource CỦA BẠN (Cosmos DB, Storage, AI Search) — cho tuân thủ, cô lập, VNet injection. | |
| **BYO** | Tự mang tài nguyên của mình (Key Vault, Storage, Search, VNet…) thay vì dùng bản Microsoft quản lý. | |
| **customSubDomainName / allowProjectManagement** | Thiết lập CHỈ đặt được lúc tạo Foundry resource (cùng VNet injection) — không sửa sau. | |

## Xác thực & Bảo mật

| Thuật ngữ | Giải thích | Tiền nhiệm |
|---|---|---|
| **Microsoft Entra ID** | Dịch vụ quản lý danh tính (user, group, app, managed identity). | Azure Active Directory (Azure AD) |
| **DefaultAzureCredential** | Credential keyless tự thử lần lượt nhiều nguồn: Environment → ManagedIdentity → AzureCli… | |
| **Service principal** | Danh tính cho phần mềm (app registration) trong tenant; BẠN tự giữ secret/cert, dùng được MỌI NƠI (local/CI-CD/cloud khác). Managed identity là 1 loại SP đặc biệt. | |
| **Managed identity** | SP ĐẶC BIỆT do Azure tự tạo & quản lý credential cho 1 tài nguyên Azure (VM/App Service/Function) → KHÔNG secret, chỉ dùng khi workload chạy TRÊN Azure. Khác SP thường: Azure giữ mật khẩu hộ. System-assigned (gắn 1 resource) vs user-assigned (dùng chung). | |
| **Keyless vs API key** | Keyless = token Entra ID (khuyến nghị); API key = chuỗi bí mật tĩnh (dễ lộ). | |
| **token provider (get_bearer_token_provider)** | Hàm cấp & tự làm mới access token; truyền vào api_key của OpenAI /v1 client. | |
| **Token scope** | Phạm vi quyền của token (vd https://ai.azure.com/.default cho Azure OpenAI v1). | |
| **RBAC** | Phân quyền = principal + role + scope; quyền thừa kế xuống các cấp dưới. | |
| **Principal (security principal)** | Danh tính ĐƯỢC gán quyền: user, group, service principal hoặc managed identity. Trong code, `principal_type` chỉ rõ loại. | |
| **Role assignment** | Phép gán cụ thể = principal + role definition + scope. Xoá assignment để thu hồi quyền. | |
| **Role definition (built-in / custom)** | Bộ quyền của một role (actions/dataActions). Built-in: Azure định sẵn (vd Foundry User, Cognitive Services OpenAI User). Custom: tự tạo khi built-in không vừa. | |
| **RBAC scope (4 cấp)** | Phạm vi gán quyền: Management group → Subscription → Resource group → Resource; thừa kế xuống. KHÁC Token scope (OAuth). | |
| **Control plane vs Data plane** | Control plane (actions): quản lý resource qua ARM. Data plane (dataActions): thao tác dữ liệu bên trong (gọi model, đọc blob) — keyless cần role data-plane. | |
| **Least privilege** | Nguyên tắc: cấp role hẹp nhất, scope nhỏ nhất đủ dùng. | |
| **Private Endpoint / VNet (Virtual Network) / NSG (Network Security Group)** | Mạng riêng: IP riêng cho dịch vụ PaaS, tắt public access; NSG là firewall theo IP/port. | |
| **Key Vault** | Dịch vụ lưu secret/key/cert tập trung; app lấy qua managed identity. | |
| **Foundry User / Foundry Project Manager / Foundry Owner** | Role built-in của Foundry. User: dùng project, gọi model, tạo/test agent (không tạo deployment). Project Manager: quản lý project, publish agent. Owner: toàn quyền. | Azure AI User / Azure AI Project Manager / Azure AI Owner |
| **Foundry Agent Consumer** | Role MỚI (không phải đổi tên): chỉ gọi/consume agent đã tạo, không sửa project. | |
| **Search Index Data Reader** | Role data plane của AI Search: query document trong index — least privilege cho RAG đọc dữ liệu. | |
| **Log Analytics Reader** | Role để xem trace/log trong App Insights / Log Analytics (vd tab Traces trống vì thiếu quyền). | |
| **Agent identity** | Mỗi agent một danh tính Entra riêng để gọi tool → gán quyền theo từng agent (least privilege). Khác managed identity của project (dùng chung, cho hạ tầng). | |
| **Workload identity (WorkloadIdentityCredential)** | Pod AKS gọi Azure không cần secret, dùng federated token của Kubernetes service account. | |
| **Entra ID Conditional Access** | Xét thiết bị, vị trí, rủi ro đăng nhập TRƯỚC khi cấp token (vd chặn thiết bị không đạt chuẩn gọi AI endpoint). | |
| **APIM (Azure API Management) — AI gateway** | Cổng API đặt trước model: `llm-token-limit` chặn app đốt token (429/403), `llm-emit-token-metric` đo token theo app, cân tải. | |
| **CMK (Customer-Managed Key)** | Khoá mã hoá do bạn tự giữ trong Key Vault (ngược với Microsoft-managed key). Mã hoá dữ liệu lưu trữ, KHÔNG lọc nội dung. | |
| **Managed VNet / VNet injection** | Kiểm soát đường ĐI RA: Managed VNet do Foundry tự quản; VNet injection = agent chạy trong subnet của bạn (`Microsoft.App/environments`, /27+, đặt lúc tạo, cần standard setup). Private endpoint lo đường ĐI VÀO. | |
| **Azure Policy** | Quy định tài nguyên ĐƯỢC PHÉP có cấu hình gì (chỉ model đã duyệt, bắt buộc tắt key, private link…), áp cho mọi người kể cả Owner. RBAC = AI được làm gì. | |
| **Defender for Cloud (AI threat protection)** | Giám sát & cảnh báo mối đe doạ trên workload AI (vd jailbreak, lộ dữ liệu); không chặn theo thiết bị. | |

## Generative AI

| Thuật ngữ | Giải thích | Tiền nhiệm |
|---|---|---|
| **LLM / SLM (Large / Small Language Model)** | Large / Small Language Model — mô hình ngôn ngữ lớn/nhỏ. | |
| **Multimodal model** | Model nhận nhiều phương thức đầu vào/ra (text, ảnh, audio). | |
| **Embedding** | Vector số biểu diễn ngữ nghĩa của text, dùng cho tìm kiếm/RAG. | |
| **Token** | Đơn vị văn bản model xử lý; dùng để tính chi phí và giới hạn. | |
| **Temperature / top_p** | Tham số điều chỉnh độ ngẫu nhiên/đa dạng của đầu ra (0 = ổn định). | |
| **System message** | Chỉ dẫn định hình vai trò/giọng điệu cho model. | |
| **Few-shot** | Cho ví dụ mẫu trong prompt để model bắt chước định dạng. | |
| **Grounding** | Chèn dữ liệu thật vào ngữ cảnh để giảm 'bịa'. | |
| **Hallucination / fabrication** | Model bịa thông tin sai; grounding/RAG giúp giảm. | |
| **Structured output · response_format (json_object vs json_schema)** | Ép model trả JSON. `json_object` chỉ đảm bảo JSON hợp lệ; `json_schema` + `strict` (additionalProperties=false) đảm bảo đúng schema. | |
| **Streaming** | Nhận đầu ra theo từng mảnh (delta) theo thời gian thực. | |
| **Context window** | Giới hạn số token model nhớ được trong 1 lần gọi. | |
| **Prompt engineering** | Kỹ thuật viết prompt + chỉnh tham số để tối ưu đầu ra. | |
| **Reasoning model (o-series, gpt-5…)** | Model tự suy luận trước khi trả lời: dùng `max_completion_tokens` / `max_output_tokens` + `reasoning_effort`; KHÔNG nhận `temperature`/`top_p`/`max_tokens`. | |
| **Prompt caching** | Phần đầu prompt giống nhau ≥ 1.024 token được giảm giá và nhanh hơn; tự bật. | |
| **Predicted outputs** | Đưa trước đoạn output gần giống (vd sửa nhẹ file code) để model trả nhanh hơn; chỉ Chat Completions. | |
| **Fine-tuning (SFT/DPO/RFT)** | Customize model bằng dữ liệu JSONL (JSON Lines). SFT = Supervised Fine-Tuning; DPO = Direct Preference Optimization; RFT = Reinforcement Fine-Tuning. | |
| **tool_choice** | `auto` (model tự quyết, mặc định) / `required` (bắt buộc gọi ≥1 tool) / `none` (không gọi tool). | |
| **C2PA (Coalition for Content Provenance and Authenticity)** | Chuẩn Content Credentials đánh dấu ảnh/video do AI tạo. | |

## SDK & API

| Thuật ngữ | Giải thích | Tiền nhiệm |
|---|---|---|
| **openai SDK** | Thư viện Python gọi model OpenAI/Azure OpenAI/Foundry Models. | |
| **AzureOpenAI (classic)** | Lớp client dùng azure_endpoint + api_version; vẫn chạy nhưng không còn ưu tiên. | openai<1.0 (openai.ChatCompletion) |
| **OpenAI /v1 API** | Cách KHUYẾN NGHỊ: OpenAI client + base_url .../openai/v1/, KHÔNG cần api_version, auto-refresh token. | |
| **Responses API** | API thế hệ mới cho agentic/multi-turn; nối lượt qua previous_response_id. | Chat Completions + Assistants API |
| **previous_response_id** | Nối hội thoại liên tục mà không gửi lại toàn bộ lịch sử (state nhẹ phía server). | |
| **Conversations API · Thread / Run** | Quản lý hội thoại server-managed (create/items/delete); conversation giữ lịch sử phía server. Thread/Run là kiểu cũ của Assistants (Run = 1 lần xử lý). | Threads/Runs (Assistants) |
| **azure-ai-projects / AIProjectClient** | SDK vào Foundry project; chứa agents, connections, get_openai_client. | azure-ai-agents (đã gộp) |
| **agents.create_version / PromptAgentDefinition** | Cách tạo agent trong azure-ai-projects 2.x. | create_agent |
| **azure-ai-inference** | SDK suy luận Foundry Models — ĐÃ NGỪNG từ 2026-08-26 → dùng OpenAI /v1. | |
| **Foundry Models / MaaS (Serverless API)** | Catalog model (OpenAI & non-OpenAI) qua endpoint OpenAI /v1 thống nhất; MaaS = Model-as-a-Service. | |
| **Rate-limit headers (`x-ratelimit-remaining-*`, `retry-after-ms`)** | Header cho biết token/request còn lại và thời gian chờ; SDK OpenAI mặc định retry 2 lần có backoff. | |
| **context_length_exceeded** | Lỗi 400: prompt + output vượt context window. Sửa: tóm tắt lịch sử, chunk nhỏ hơn, model context lớn hơn. | |
| **context_management (compaction phía server)** | Responses API tự nén lịch sử khi vượt `compact_threshold`. Khác compaction của Agent Framework (phía client, chỉ khi `store=False`). | |

## Agents

| Thuật ngữ | Giải thích | Tiền nhiệm |
|---|---|---|
| **Prompt agent** | Agent định nghĩa bằng model + instructions (+ tools/knowledge); tạo trong playground. | |
| **Hosted agent / sandbox** | Agent đóng gói thành HTTP endpoint chuẩn Responses để triển khai. Mỗi phiên chạy trong sandbox riêng (cô lập VM), không có replica để chỉnh, phiên rảnh tự dừng; image phải build `linux/amd64`. | Agent Application (minReplicas/maxReplicas) |
| **Tool (Configured vs Catalog)** | Khả năng gắn cho agent: Configured = built-in (Code Interpreter, File Search); Catalog = thêm (Bing, AI Search, MCP…). | |
| **Function tool** | Hàm tự viết gắn cho agent qua JSON schema; agent gọi khi cần. | |
| **Code Interpreter** | Built-in tool chạy code (tính toán/biểu đồ). | |
| **File Search** | Built-in tool tra cứu file đã index (cần vector store). | |
| **Vector store** | Kho vector cho File Search; chứa file đã nhúng. | |
| **MCP** | Chuẩn mở kết nối tool/data từ server ngoài vào agent. | |
| **A2A** | Một agent gọi agent khác như endpoint từ xa. | |
| **OpenAPI tool** | Gắn API ngoài bằng OpenAPI spec; agent tự gọi REST, không cần code wrapper. | |
| **Azure Functions tool** | Agent kích hoạt function serverless qua storage queue (async). | |
| **Grounding with Bing** | Tool web search cho dữ liệu mới + citation; có chi phí & điều khoản riêng. | |
| **Microsoft Agent Framework** | SDK code-first dựng agent (class Agent, FoundryChatClient); async-first, Python ≥3.11. | Semantic Kernel + AutoGen (hợp nhất) |
| **FoundryChatClient** | Client của Agent Framework dùng endpoint Responses của Foundry. | |
| **AgentSession / thread persistence** | Quản lý phiên hội thoại của Agent Framework; serialize/khôi phục để resume. | |
| **web_search tool / Web IQ** | Web IQ: bộ API tra web công khai (web, news, images, videos, places, browse, auto), trả đoạn trích kèm nguồn (`url_citation`). Khác Foundry IQ (tài liệu nội bộ). Tool web_search gắn thẳng vào agent thì chạy bằng Web IQ; đặt trong toolbox thì chạy bằng Grounding with Bing. | |
| **Toolbox** | Bộ tool dùng chung cho nhiều agent; chỉ chạy bằng Entra ID (không nhận API key). | |
| **allowed_tools (MCP)** | Giới hạn agent chỉ dùng vài tool của MCP server. ⚠ Danh sách rỗng `[]` = cho phép TẤT CẢ. | |
| **require_approval · mcp_approval_request / mcp_approval_response** | Buộc người duyệt trước khi agent chạy tool nhạy cảm. Tool MCP mặc định cần duyệt: model trả `mcp_approval_request`, app gửi lại `mcp_approval_response`. `require_approval: "never"` để bỏ. | |
| **oauth_consent_request (OAuth identity passthrough)** | MCP gọi dịch vụ DƯỚI TÊN từng người dùng: lần đầu trả `consent_link`, user đồng ý xong gọi tiếp bằng `previous_response_id`. | |
| **Output items (function_call…)** | Responses API không còn `requires_action`; vòng lặp tool hiện thành item trong output: `function_call`, `mcp_approval_request`, `oauth_consent_request`. | requires_action (Assistants API) |
| **Foundry Memory (FoundryMemoryProvider)** | Bộ nhớ dài hạn do Foundry quản lý (preview): tự trích/recall fact theo `scope` (vd theo user); `delete_scope` xoá memory của 1 người, có TTL. | |
| **FileMemoryProvider / ContextWindowCompactionStrategy** | Memory provider lưu fact ra file; compaction tự nén lịch sử khi dài (phía client, chỉ khi app giữ lịch sử). | |
| **Human-in-the-loop / Autonomous / Suggestion-only execution** | 3 mức tự chủ của agent. Human-in-the-loop: agent đề xuất, người duyệt rồi mới chạy (việc rủi ro). Autonomous: agent tự chạy, không ai duyệt. Suggestion-only: agent chỉ gợi ý, không tự thực thi. Cách cài trong workflow: xem dòng Human-in-the-loop (request_info) ở Multi-agent. | |
| **Task-scoped API access** | Least privilege cho agent: chỉ cấp đúng các thao tác (API) nó cần cho việc của nó. Không cho truy cập thẳng database, không gán Contributor, không dùng account key dùng chung. | |

## Multi-agent

| Thuật ngữ | Giải thích | Tiền nhiệm |
|---|---|---|
| **Sequential pipeline** | Điều phối tuần tự: output bước này là input bước sau. | |
| **Concurrent (fan-out/fan-in)** | Chạy song song nhiều nhánh (fan-out) rồi tổng hợp (fan-in). | |
| **Handoff** | Định tuyến động: router chuyển việc cho agent chuyên gia theo intent. | |
| **Supervisor / agent-as-tool (as_tool())** | Agent điều phối gọi các agent con như tool, kiểm soát tập trung. `as_tool()` biến 1 agent con thành tool của agent giám sát. | |
| **Group chat / Reflection** | Vòng phản biện Generator ↔ Critic (self-critique) tới khi đạt tiêu chí. | |
| **Magentic / MagenticBuilder** | Manager agent lập kế hoạch (task ledger: facts + plan) rồi điều phối nhiều participant qua NHIỀU VÒNG tới khi xong; hợp cho task mở, không biết trước số bước. Khác Supervisor: participant là agent độc lập (không phải tool). | |
| **WorkflowBuilder · Executor / edge** | Tự vẽ GRAPH: Executor (node xử lý) nối bằng edge (`@handler` + `ctx.send_message/yield_output`). Edge hỗ trợ điều kiện, switch-case, fan-out/fan-in, vòng lặp. Dùng khi builder dựng sẵn không đủ. | |
| **Human-in-the-loop (request_info)** | Workflow dừng chờ người trả lời: executor gọi `ctx.request_info(...)`, app nhận event `request_info` rồi chạy tiếp với `responses={request_id: answer}`. | |
| **Checkpoint** | Lưu trạng thái workflow để chạy tiếp sau lỗi/dừng (`checkpoint_id`). | |
| **max_round_count / max_stall_count / max_reset_count** | Giới hạn của Magentic: số vòng tối đa / số lần bế tắc liên tiếp trước khi lập lại kế hoạch (replan) / số lần reset kế hoạch. Chạm giới hạn → dừng và trả kết quả tốt nhất hiện có, tránh chạy mãi tốn token. | |

## RAG & Search

| Thuật ngữ | Giải thích | Tiền nhiệm |
|---|---|---|
| **RAG** | Kiến trúc: truy xuất tài liệu liên quan rồi đưa vào ngữ cảnh để model trả lời có dẫn chứng. | |
| **Azure AI Search** | Dịch vụ tìm kiếm (keyword + vector + semantic) làm nền RAG. | Azure Cognitive Search |
| **Index** | Kho tài liệu đã cấu trúc để truy vấn. | |
| **Indexer** | Thành phần tự động kéo dữ liệu từ nguồn (blob…) vào index. | |
| **Skillset** | Chuỗi enrichment AI (OCR, split/chunk, embedding) khi ingest. | |
| **Index projection (SearchIndexerIndexProjection) · parent_key_field_name** | Ánh xạ 1 tài liệu nguồn → NHIỀU document con (chunk) trong index khi skillset split. `parent_key_field_name` nối chunk về cha (phải là string filterable, không phải key). `SKIP_INDEXING_PARENT_DOCUMENTS` để không index bản cha. Cốt lõi của chunk-level RAG qua indexer. | |
| **Integrated vectorization / Import data (new)** | Wizard tự chunk + tạo embedding khi index và khi query. | Import and vectorize data |
| **Vector search / Hybrid search** | Tìm theo ngữ nghĩa (vector) / kết hợp keyword (BM25) + vector. | |
| **Semantic ranker** | Xếp hạng lại (L2) kết quả + trích caption/answer; cần semantic configuration. Caption và answer chỉ có extractive, tức trích nguyên văn từ tài liệu, không viết lại. | |
| **Search Explorer** | Công cụ thử truy vấn index ngay trên Azure Portal. | |
| **Foundry IQ** | Toàn bộ lớp quản lý tri thức chạy TRÊN Azure AI Search — gói cả knowledge base (lấy từ đâu + ai xem) lẫn agentic retrieval (truy xuất thế nào). Không thay AI Search; dựng nhanh lớp tri thức chuẩn cho agent thay vì tự tinh chỉnh index/vector/ranking. Ví như cả hệ thống thư viện thông minh. | |
| **Work IQ** | Lớp dữ liệu công việc Microsoft 365 cho agent (mail, lịch, Teams, file). Luôn chạy thay mặt người dùng. | |
| **Fabric IQ** | Lớp dữ liệu kinh doanh trong Microsoft Fabric cho agent (ontology, semantic model, data agent). | |
| **Knowledge source** | Một nguồn dữ liệu đầu vào đơn lẻ (1 index AI Search · 1 Blob container · 1 thư mục SharePoint · file…). Ví như từng kệ sách. Số source tối đa mỗi knowledge base tùy gói: Free 3; Basic 10 (service tạo trước 03/04/2024 chỉ 5); Standard và Storage Optimized 10. | |
| **Knowledge base** | Gom nhiều knowledge source sau 1 endpoint thống nhất, gắn phân quyền (ACL/identity) để ai được xem tài liệu nào. Trả lời: "lấy tri thức từ đâu & ai được xem?". Ví như cổng đọc chung gom nhiều kệ. | |
| **Agentic retrieval** | LLM tách câu hỏi phức tạp thành nhiều subquery, truy vấn đa nguồn qua AI Search, lọc theo quyền rồi ghép câu trả lời kèm citation. Mức minimal không dùng LLM tách câu hỏi. | |
| **Reasoning effort** | Mức suy luận của agentic retrieval; đổi cost/latency. minimal: không dùng LLM lập kế hoạch, nhận intents và từ chối messages. low: LLM lập kế hoạch một lượt. medium: có thể thêm lượt truy vấn thứ hai. auto chỉ có ở preview. | |
| **Query type (simple / full / semantic)** | Cách hiểu câu tìm kiếm. simple: từ khoá thường (mặc định). full: cú pháp Lucene như fuzzy laptp~1. semantic: thêm semantic ranker. Không có giá trị vector hay hybrid trong SearchClient.search(). | |
| **Search mode (any / all)** | any (mặc định): khớp một từ là đủ. all: phải khớp mọi từ. Có dấu trừ như wireless -bluetooth thì dùng all, vì any hiểu thành 'wireless HOẶC không có bluetooth'. | |
| **RRF** | Cách hybrid gộp danh sách keyword và danh sách vector: dựa vào thứ hạng, không cộng điểm gốc. Vì vậy điểm cuối rất nhỏ. | |
| **Pre-filter / Post-filter (vector)** | Pre-filter (mặc định): lọc trước, tìm sau, nên đủ k kết quả nếu có đủ dữ liệu. Post-filter: tìm trước, lọc sau, nên có thể còn ít hơn k. | |
| **Vectorizer / VectorizableTextQuery** | Vectorizer là cấu hình trong index để Search tự embed câu hỏi. App chỉ gửi chữ bằng VectorizableTextQuery. Nếu app tự embed thì dùng VectorizedQuery. | |
| **Multimodal embeddings (Azure Vision)** | Đưa ảnh và text vào CÙNG một không gian vector. Nhờ vậy tìm ảnh bằng câu chữ, hoặc tìm bằng một ảnh mẫu. | |
| **Scoring profile** | Cộng thêm điểm theo nghiệp vụ: trọng số field, freshness (độ mới), magnitude (giá trị số), distance (khoảng cách), tag. Không đổi điểm của vector thuần. | |
| **Analyzer / Normalizer** | Analyzer tách từ cho full-text search (vd `standard.lucene` mặc định, `standardasciifolding.lucene` tìm không dấu, `keyword` giữ nguyên chuỗi, analyzer ngôn ngữ `vi.microsoft`). Normalizer chuẩn hoá giá trị cho filter / sort / facet (vd `lowercase`, `asciifolding`). | |
| **Chunking (fixed-size / structure-aware / semantic / parent-child)** | Cách chia tài liệu dài cho RAG. Fixed-size: SplitSkill. Structure-aware theo heading: Document Layout skill. Semantic theo chủ đề: ContentUnderstandingSkill. Parent-child: tìm trên đoạn nhỏ, đưa ngữ cảnh lớn cho LLM. | |
| **Output mode (extractiveData / answerSynthesis)** | Thứ knowledge base trả về. extractiveData: đoạn trích nguyên văn, LLM của bạn tự viết câu trả lời. answerSynthesis: câu trả lời viết sẵn có trích dẫn, cần model trong knowledge base. | |
| **Replica / Partition** | Replica = bản sao để tăng sức chịu query (và HA); partition = chia nhỏ để tăng dung lượng lưu trữ / tốc độ index. | |
| **ThrottledSearchQueriesPercentage** | Metric % query bị throttle (bị bỏ, trả 503) → thêm replica hoặc nâng tier; nên đặt alert. | |
| **Document Layout skill (DocumentIntelligenceLayoutSkill)** | Skill gọi Document Intelligence, ra Markdown, chunk theo heading h1…h6 → structure-aware chunking. SplitSkill không biết cấu trúc. | |
| **ContentUnderstandingSkill** | Skill AI Search gọi Content Understanding: nhận file gốc (`file_data`), OCR + layout, ra `text_sections` đã chunk (lab 06/03b). | |
| **Built-in skills (OcrSkill / SplitSkill / MergeSkill / WebApiSkill)** | OCR ảnh / cắt text thành chunk / gộp text OCR vào nội dung / gọi API tự viết (custom skill). | |
| **Vector quantization (scalar / binary) + oversampling** | Nén vector: scalar nhỏ ~4 lần, binary ~28–32 lần. `oversampling` chỉ hợp lệ trên field có nén + rescoring (không thì lỗi 400). | |
| **Document-level security (ingestionPermissionOptions / x-ms-query-source-authorization)** | Lọc tài liệu theo quyền từng người: lưu quyền lúc nạp, lúc hỏi gửi token người dùng qua header (preview). Không tự bật. | |
| **Strictness / Retrieved documents (Azure OpenAI On Your Data)** | Strictness 1–5, mặc định 3: tăng lên thì lọc bỏ tài liệu kém liên quan (quá cao thì dễ không có câu trả lời). Retrieved documents = top N đoạn đưa cho model, mặc định 5: tăng lên thì nhiều ngữ cảnh hơn nhưng cũng nhiều nhiễu hơn. | |

## Computer Vision

| Thuật ngữ | Giải thích | Tiền nhiệm |
|---|---|---|
| **Image Analysis 4.0** | API phân tích ảnh: caption, dense captions, tags, Read(OCR), objects, people, smart crops. | Computer Vision 3.x |
| **Read / OCR (Optical Character Recognition)** | Đọc chữ (in & viết tay) trong ảnh. | OCR cũ |
| **Dense captions / Smart crops** | Mô tả chi tiết từng vùng / cắt ảnh thông minh theo aspect ratio. | |
| **bounding_box vs bounding_polygon** | Toạ độ trong Image Analysis: bounding_box (x,y,width,height) cho OBJECTS/PEOPLE/DENSE_CAPTIONS/SMART_CROPS; bounding_polygon (danh sách điểm) cho READ/OCR lines+words. CAPTION & TAGS KHÔNG có toạ độ. | |
| **Image generation** | Tạo ảnh từ text + chỉnh sửa (inpainting/mask) — vd gpt-image-1, MAI-Image-2. | |
| **Video generation (Sora)** | Tạo video từ text/ảnh (async job); text/image/video-to-video. Deprecated: sora-2 trên Foundry ngừng ngày 02/11/2026. | |
| **Vision Studio** | Giao diện demo Image Analysis (portal.vision.cognitive.azure.com). | |
| **Spatial Analysis** | Tính năng Azure Vision cho video camera trực tiếp: có người không, đếm người, người đi qua vạch (line) hoặc vào/ra vùng (zone). Chạy dạng container ở edge (gần camera). | |
| **Video Indexer: multi-language detection** | `sourceLanguage` = `multi` cho video nhiều ngôn ngữ; `auto` cho 1 ngôn ngữ chưa biết. | |
| **Video Indexer: custom language model** | Dạy Video Indexer nghe đúng từ ngành. File text: mỗi dòng một câu, nhiều câu nói thật. Tránh: lặp lại một câu nhiều lần, ký tự đặc biệt (~ # @ % &), nhồi quá nhiều câu. | |

## Language

| Thuật ngữ | Giải thích | Tiền nhiệm |
|---|---|---|
| **Text Analytics** | Nhóm tính năng Language: NER, PII, sentiment, summarization. | azure-cognitiveservices-language-textanalytics |
| **NER (Named Entity Recognition)** | Nhận diện thực thể (người, địa điểm, tổ chức…). | |
| **PII (Personally Identifiable Information) redaction** | Phát hiện + che thông tin nhạy cảm (trả redacted_text). | |
| **Sentiment / opinion mining** | Phân tích cảm xúc theo câu + theo khía cạnh. | |
| **Summarization (extractive/abstractive)** | Tóm tắt bằng trích câu / viết lại. | |
| **CLU** | Hiểu intent/entity của hội thoại. | LUIS |
| **Language Studio** | Giao diện tạo/huấn luyện CLU & các tính năng Language (đang migrate sang Foundry 20/03/2027). | |
| **Translator / Document translation** | Dịch text nhanh / dịch file giữ layout. Batch: nhiều file, async, qua blob nguồn→đích. Single: 1 file, đồng bộ, không cần blob. | |
| **Text Analytics for Health / PHI** | Text Analytics for Health trích thuốc, liều, chẩn đoán từ bệnh án và nhận ra câu phủ định. Còn PII với domain_filter='phi' chỉ che thông tin sức khoẻ cá nhân, không trích thuốc hay chẩn đoán. | |
| **Custom Translator / Dynamic dictionary** | Custom Translator: model dịch tự train cho cả bộ thuật ngữ ngành; allow_fallback=False để báo lỗi thay vì dùng model chung. Dynamic dictionary: ép cách dịch vài từ. | |
| **Pseudonymization (PII placeholder)** | Thay PII bằng placeholder có nhãn (vd `[DOC_1_PERSON_1]`), giữ bảng map ở server, LLM chỉ thấy placeholder, rồi khôi phục trước khi hiển thị. Khác `redacted_text` (mất dữ liệu). | |
| **Precision / Recall / F1** | Chỉ số đánh giá CLU (Conversational Language Understanding). Precision = TP / tất cả cái model đoán là dương (đoán đúng bao nhiêu). Recall = TP / tất cả cái thật sự dương (bắt sót bao nhiêu). F1 = trung bình điều hoà của hai cái. TP = True Positive. | |
| **BLEU (Bilingual Evaluation Understudy)** | Điểm đo bản dịch máy giống bản dịch người cỡ nào. Custom Translator: thang 0–100, 40–60 là tốt. Evaluator NLP của Foundry: thang 0–1. | |

## Speech

| Thuật ngữ | Giải thích | Tiền nhiệm |
|---|---|---|
| **STT / TTS (Speech-to-Text / Text-to-Speech)** | Speech-to-text / Text-to-speech. | |
| **SSML (Speech Synthesis Markup Language)** | Ngôn ngữ đánh dấu điều khiển TTS. Thẻ: prosody (tốc độ, cao độ, âm lượng) / break (khoảng dừng) / say-as (cách đọc số, ngày) / phoneme (cách phát âm) / lexicon (từ điển phát âm). | |
| **Neural voice** | Giọng đọc chất lượng cao của TTS. | |
| **Speech Studio** | Giao diện thử STT/TTS/SSML/custom voice (speech.microsoft.com). | |
| **Voice Live** | Giọng nói thời gian thực (speech-to-speech), hợp nhất STT+LLM+TTS; SDK azure-ai-voicelive (async). | |
| **Voice Live session (modalities / echo cancellation / noise reduction)** | Cấu hình trong `session.update`. modalities: `["text"]` chỉ chữ; `["text","audio"]` để nói chuyện bằng giọng; thêm avatar nếu cần mặt người ảo. Echo cancellation: khử tiếng vọng từ loa của chính agent. Noise reduction: lọc tiếng ồn nền. | |
| **Azure Speech MCP Server (Model Context Protocol)** | Gắn vào agent để agent dùng STT/TTS như tool. Xác thực bằng key của Foundry resource. Container SAS URL cần quyền đọc + ghi; SAS của từng file chỉ cần đọc. | |
| **Phrase list** | Gợi ý vài tên riêng hoặc mã sản phẩm để STT nghe đúng. Không cần train. Gắn vào recognizer, không gắn vào SpeechConfig. | |
| **Custom Speech · endpoint_id** | Model STT tự train rồi deploy. Gọi bằng `SpeechConfig.endpoint_id`; không đặt = dùng base model. Thuật ngữ ngành: train bằng text. Môi trường ồn: train bằng audio + transcript thu tại đúng môi trường đó. | |
| **Diarization (ConversationTranscriber)** | Chép lời và tách ai nói câu nào. Chỉ cho nhãn ẩn danh Guest-1, Guest-2; không cho biết danh tính. | |
| **server_vad / Semantic VAD (Voice Activity Detection)** | Turn detection của Voice Live (biết khách nói xong chưa). server_vad (mặc định): dựa vào khoảng im lặng/năng lượng (`threshold`, môi trường ồn thì tăng). Semantic VAD: dựa vào ý nghĩa nên ít cắt lời hơn; bỏ từ đệm bằng remove_filler_words. Nhiều ngôn ngữ: `azure_semantic_vad_multilingual`. | |
| **Audio format: pcm16 vs g711_ulaw / g711_alaw** | `pcm16` 24kHz cho web/mobile; `g711_*` 8kHz cho tổng đài SIP/PSTN. Chốt ở `session.update` đầu tiên (Voice Live). | |

## Information Extraction

| Thuật ngữ | Giải thích | Tiền nhiệm |
|---|---|---|
| **Document Intelligence** | Trích cấu trúc/field từ tài liệu (layout, invoice, ID…). | Form Recognizer |
| **Prebuilt models (Document Intelligence)** | Các `model_id` có sẵn (v4.0, 2024-11-30) cho `begin_analyze_document`. Chung: `prebuilt-read` (OCR), `prebuilt-layout` (cấu trúc, bảng, selection marks; add-on `keyValuePairs`). Tài chính: `prebuilt-invoice`, `prebuilt-receipt`, `prebuilt-bankStatement.us`… Cá nhân: `prebuilt-idDocument`. Còn có nhóm thuế / vay nhà Mỹ (`prebuilt-tax.us`, `prebuilt-mortgage.us.*`) và `prebuilt-contract`. v4.0 bỏ `prebuilt-document` (→ Layout + `keyValuePairs`) và `prebuilt-businessCard`. | |
| **Confidence** | Độ tin cậy của field trích được. | |
| **Document Intelligence Studio** | Giao diện thử model DI (documentintelligence.ai.azure.com). | Form Recognizer Studio |
| **Content Understanding** | Trích xuất đa phương thức (document/image/audio/video) theo schema/markdown. | |
| **Analyzer (Content Understanding, prebuilt/custom)** | Bộ phân tích của CU. Prebuilt: `prebuilt-documentSearch` / `imageSearch` / `audioSearch` / `videoSearch` + bộ theo ngành trùng tên DI (`prebuilt-invoice`…). Custom analyzer định nghĩa schema riêng. | |
| **extract / generate / classify · estimateFieldSourceAndConfidence** | 3 kiểu field trong custom analyzer: rút giá trị có sẵn / model sinh hoặc suy luận / phân loại (chọn 1 giá trị trong enum). extract cần `estimateFieldSourceAndConfidence=true` — config cho field có confidence + vị trí nguồn, mặc định TẮT. | |
| **Content Understanding Studio** | Giao diện tạo & test analyzer (chọn 'new Content Understanding experience'). | |
| **Add-on (Document Intelligence) · queryFields** | Khả năng bật thêm khi analyze. Tính tiền: ocrHighResolution, formulas, styleFont, queryFields. Miễn phí: barcodes, languages, keyValuePairs. queryFields = hỏi thêm field tự đặt tên trên `prebuilt-layout` (thay `prebuilt-businessCard` đã deprecated); phải bật feature và truyền tên field. | |
| **Searchable PDF** | PDF scan được thêm lớp chữ để tìm kiếm. Chỉ prebuilt-read làm được, với output=pdf. Miễn phí. | |
| **Custom model: template / neural** | template: form bố cục cố định, train nhanh và miễn phí. neural: cùng loại tài liệu nhưng nhiều bố cục. Cả hai cần ít nhất 5 mẫu đã gán nhãn. | |
| **Classifier / Composed model** | Classifier nhận ra loại tài liệu; train cần ít nhất 2 loại, mỗi loại 5 mẫu. Composed model gom nhiều custom model vào một model ID; ở v4.0 bắt buộc có classifier. | |
| **Copy model / Copy analyzer** | DI: resource đích gọi authorize_model_copy, rồi nguồn gọi begin_copy_model_to. CU ngược lại: nguồn gọi grant_copy_authorization, rồi đích gọi begin_copy_analyzer. | |
| **Base analyzer (Content Understanding)** | Analyzer cha để tạo custom analyzer. Chỉ có 4: prebuilt-document, prebuilt-image, prebuilt-audio, prebuilt-video. Không kế thừa được từ prebuilt-invoice. | |
| **Content categories (Content Understanding)** | Phân loại nội dung bằng lời mô tả, không cần train, và có thể chuyển mỗi loại sang một analyzer. enableSegment=true để tách PDF gộp. Nên thêm category other để hứng nội dung lạ. | |
| **contentRange (Content Understanding)** | Chỉ phân tích một đoạn: document tính theo TRANG, audio/video tính theo MILLISECOND. | |

## Responsible AI

| Thuật ngữ | Giải thích | Tiền nhiệm |
|---|---|---|
| **Content Safety · Harm categories** | Kiểm duyệt nội dung theo 4 nhóm hại (Hate, SelfHarm, Sexual, Violence) + mức severity. | Content Moderator |
| **Guardrails & controls · intervention points** | Khu cấu hình content filter/prompt shields trong New Foundry. 4 điểm kiểm: User input → Tool call → Tool response → Output (Tool call/response chỉ có với agent). Hành động: Annotate (chỉ gắn nhãn) / Annotate and block (gắn nhãn và chặn). | |
| **Content filter / severity** | Lọc theo 4 mức (0 safe / 2 / 4 / 6); mặc định medium; 'safe' chỉ annotate. | |
| **Prompt Shields** | Chống prompt injection / jailbreak. | |
| **Evaluator (groundedness/relevance/safety)** | Bộ chấm điểm chất lượng/an toàn (azure-ai-evaluation), dùng 1 model giám khảo. | |
| **Groundedness** | Mức câu trả lời bám dữ liệu nguồn (ngược với bịa). | |
| **Asynchronous Filter (streaming)** | Token gửi ngay, content filter chạy nền; tín hiệu kiểm duyệt đến trong ~1.000 ký tự đầu (`content_filter_offsets`). Default = lọc xong mới gửi. | |
| **Blocklist / Custom categories (standard / rapid)** | Blocklist = danh sách từ cụ thể cần chặn. Custom categories = mẫu nội dung riêng do bạn định nghĩa. Standard: chỉ text, train từ nhiều ví dụ. Rapid: text + ảnh, chỉ cần vài ví dụ, dùng được ngay (vd chính sách ảnh của công ty). | |
| **Protected material** | Chặn output trả nguyên văn nội dung có bản quyền (lời bài hát, code). | |
| **XPIA (Cross-Prompt Injection Attack)** | Lệnh độc ẩn trong dữ liệu ngoài (tài liệu, email, web) mà agent đọc vào — Prompt Shields phát hiện. | |
| **Agent evaluators (Intent Resolution / Tool Call Accuracy / Task Adherence / Task Completion)** | Hiểu đúng ý user / gọi đúng tool (cần `tool_definitions`) / làm đúng luật system prompt / làm xong việc. | |
| **Red teaming / ASR (Attack Success Rate)** | Tự động tấn công thử agent/model; ASR = tỉ lệ tấn công thành công. | |
| **Safety signals (RAIRejectedRequests…)** | Metric đếm request bị content filter chặn (Blocked Volume), request độc hại, user lạm dụng. | |

## Observability & Ops

| Thuật ngữ | Giải thích | Tiền nhiệm |
|---|---|---|
| **OpenTelemetry / tracing / span** | Chuẩn ghi vết; span = 1 bước; trace = chuỗi span của 1 run. | |
| **Application Insights** | Nơi lưu trace/metric; bật tracing bằng cách connect vào project. | |
| **enable_instrumentation** | Bật Agent Framework phát span OTel. Tracing cần 2 bước: `configure_azure_monitor` (nối exporter → App Insights) + `enable_instrumentation` (bật phát span). Thiếu bước 2 → agent chạy nhưng KHÔNG sinh span (im lặng, không báo lỗi). | |
| **Online / continuous evaluation (EvaluationRule) · error analysis** | Chấm điểm trên traffic thật: Foundry tự chấm câu trả lời (lấy mẫu) ngay khi agent trả lời xong, cấu hình bằng `EvaluationRule`. Error analysis = phân tích mẫu lỗi/điểm thấp. | |
| **Annotations** | Phản hồi con người gắn vào run để giám sát chất lượng. | |
| **CI/CD (Continuous Integration / Continuous Delivery)** | Tự động build→test→deploy; đăng nhập keyless bằng OIDC (OpenID Connect) + federated credential, không secret. | |
| **uv** | Trình quản lý package/môi trường Python (thay pip) dùng trong repo này. | |
| **GenAI span names (invoke_agent / execute_tool / chat)** | Tên span chuẩn OpenTelemetry GenAI; `invoke_agent` lồng nhau = agent gọi sub-agent. | |
| **configure_azure_monitor** | Hàm bật export trace/metric sang Application Insights (connection string hoặc tự lấy từ project). | |
| **Scheduled evaluation / drift** | Chấm bộ test cố định theo lịch để so điểm giữa các ngày → phát hiện drift. Foundry không có metric tên "drift". | |
| **Offline evaluation** | Chạy evaluator trên bộ dữ liệu có sẵn (local/SDK) trước khi deploy. | |
| **Evaluation Alerts / Agent Monitoring Dashboard** | Tab Monitor của agent: token, latency, run success rate, điểm evaluation; alert khi điểm tụt. | |
| **ai-agent-evals (evaluation gate)** | GitHub Action (preview) / `azd ai eval --fail-on` chấm agent trong CI/CD, điểm thấp thì chặn merge/deploy. | |
| **Diagnostic setting / KQL (Kusto Query Language)** | Log của resource KHÔNG tự có: phải tạo diagnostic setting để ghi vào Log Analytics (`AzureDiagnostics`), truy vấn bằng KQL. | |
| **HTTP 401 / 403 / 404 / 429** | Mã lỗi hay gặp — xem [ERROR_CODES.md](ERROR_CODES.md). | |

## Kỳ thi

| Thuật ngữ | Giải thích | Tiền nhiệm |
|---|---|---|
| **AI-103** | Chứng chỉ 'Developing AI Apps and Agents on Azure' (Azure AI Apps and Agents Developer Associate, beta). | |
| **Skills measured** | Dàn ý kỹ năng thi (5 nhóm) — xem COVERAGE.md để map lab. | |

---

Tài liệu học — đối chiếu Microsoft Learn khi cần.
