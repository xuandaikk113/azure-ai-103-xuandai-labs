# Review 03 · Build & Deploy Agents

> Foundry Agent Service (create_version, get_openai_client), loại agent (prompt / hosted), function tools vs built-in tools, MCP/A2A, xác thực tool + agent identity, basic vs standard setup, guardrail + tool approval, version & publish, Microsoft Agent Framework. Ôn nhanh + bẫy thi + case study.

`Agent Service` `Tools` `MCP / A2A` `Agent identity` `Guardrails` `Agent Framework` `Grounding`

> Từ viết tắt: xem bảng chung ở [GLOSSARY.md › Từ viết tắt](../GLOSSARY.md#từ-viết-tắt).

## 1. Tóm tắt

- **Foundry Agent Service** = agent server-managed. Tạo qua `project.agents.create_version(agent_name=..., definition=PromptAgentDefinition(model=..., instructions=..., tools=[...]))`; gọi qua `project.get_openai_client(agent_name=...).responses.create(...)` (client đã gắn sẵn vào endpoint của agent).
- **SDK 2026:** gói riêng `azure-ai-agents` (`create_agent`) đã **GỘP vào `azure-ai-projects` 2.x** (`create_version`). `AIProjectClient` chỉ hỗ trợ **Entra ID** (keyless). Agent đời cũ (classic: thread/run) sẽ retire; mapping: **thread → conversation, run → response**.
- **Loại agent:** **prompt agent** (chỉ cấu hình: model + instructions + tools, không có code, không quản lý compute), **hosted agent** (code của bạn đóng thành container, Foundry chạy), và cách "không tạo agent": gọi **Responses API** thẳng với định nghĩa nằm trong code app. **Workflow agent trên portal đã ngừng từ 01/12/2026** (chuyển sang Agent Framework / Logic Apps / A2A).
- **Custom function tool** (`FunctionTool`): bạn tự chạy hàm Python → trả `FunctionCallOutput` trong vòng lặp tool-call. **Built-in tools**: Code Interpreter, File Search (cần **vector store**) chạy server-side.
- **Tool kết nối ngoài:** `MCPTool` (chuẩn mở tool/data, có `require_approval`), A2A (agent gọi agent), `OpenApiTool` (gọi REST theo spec), `AzureFunctionTool` (serverless qua Storage Queue), `BingGroundingTool` / web_search (tri thức web). Tối đa **128 tool** mỗi agent.
- **Agent identity:** agent mới có **danh tính Entra riêng** (Entra Agent ID), ban đầu **không có quyền gì**; bạn tự gán role trên resource đích. Tool gọi ra ngoài thì xác thực qua **connection** của project (key, managed identity, agent identity, hoặc OAuth thay mặt người dùng).
- **Standard setup** = tự mang Cosmos DB, Storage, AI Search của mình để giữ dữ liệu agent (hội thoại, file, vector store). Thêm **BYO VNet** = network-secured setup.
- **Guardrail cho agent** chặn ở 4 điểm: input người dùng, **tool call**, **tool response**, output. Hành động nhạy cảm thì bật **tool approval** (người duyệt trước khi tool chạy).
- **Microsoft Agent Framework** (code-first, async, Python ≥ 3.11): `Agent(client=FoundryChatClient(...))` rồi `await agent.run(...)`. Hợp nhất **Semantic Kernel + AutoGen**. Đổi provider = đổi client, cùng API.
- **Hosted agent** nói "ngôn ngữ" Responses (và Invocations, Activity, A2A): code chạy trong container, Foundry cấp endpoint.

### Chọn loại agent nào

```
Chỉ cần model + instructions + tool có sẵn, không muốn quản lý gì   → PROMPT AGENT
Cần code riêng (LangGraph, Agent Framework, logic phức tạp),
  protocol riêng (webhook), chọn CPU/RAM, chạy lâu                  → HOSTED AGENT (container)
Logic agent nằm luôn trong app, không cần quản lý tập trung         → gọi RESPONSES API thẳng
Trước đây dùng workflow trên portal                                  → Agent Framework workflow (deploy thành hosted agent)
```

## 2. Cú pháp cần nhớ

### 2.1 Tạo & gọi agent (Foundry Agent Service)

```python
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import PromptAgentDefinition, FunctionTool
with DefaultAzureCredential() as cred, \
     AIProjectClient(endpoint=ep, credential=cred) as project:
    agent = project.agents.create_version(
        agent_name="my-agent",
        definition=PromptAgentDefinition(model=MODEL, instructions="...", tools=[tool]))
    with project.get_openai_client(agent_name=agent.name) as oai:
        resp = oai.responses.create(input="...")
        print(resp.output_text)
    project.agents.delete_version(agent_name=agent.name,
                                  agent_version=agent.version, force=True)
```

- Gọi agent **qua Responses** (`oai.responses.create`).
- `delete_version(..., force=True)`: dọn agent sau khi test.

### 2.2 Custom function tool (vòng lặp tool-call)

```python
tool = FunctionTool(name="get_x", description="...", parameters={...}, strict=True)
for item in resp.output:
    if item.type == "function_call":
        out = my_python_func(**json.loads(item.arguments))
        tool_outputs.append(FunctionCallOutput(type="function_call_output",
                             call_id=item.call_id, output=json.dumps(out)))
resp = oai.responses.create(input=tool_outputs, previous_response_id=resp.id)
```

### 2.3 Built-in tools: Code Interpreter + File Search

```python
vs = oai.vector_stores.create(name="store")
oai.vector_stores.file_batches.upload_and_poll(vector_store_id=vs.id, files=[...])
tools=[CodeInterpreterTool(), FileSearchTool(vector_store_ids=[vs.id])]
```

- File Search **cần vector store**.

### 2.4 Tools ngoài

```python
MCPTool(server_label="x", server_url=URL, require_approval="always")
OpenApiTool(openapi=OpenApiFunctionDefinition(name=..., spec=spec,
            auth=OpenApiAnonymousAuthDetails()))
AzureFunctionTool(azure_function=AzureFunctionDefinition(input_binding=..., output_binding=...))
BingGroundingTool(bing_grounding=BingGroundingSearchToolParameters(
    search_configurations=[BingGroundingSearchConfiguration(project_connection_id=...)]))
tools=[{"type":"web_search"}]
```

- MCP: `require_approval="always"` là **MẶC ĐỊNH**.
- Duyệt MCP: output có item `mcp_approval_request` → gửi lại `mcp_approval_response(approve=True, approval_request_id=...)`.
- `web_search` built-in: **KHÔNG cần** agent/connection.

### 2.5 Responses: structured output + chạy nền

```python
oai.responses.create(input="...", text={"format": {"type": "json_schema", ...}})
oai.responses.create(input="...", background=True, store=True)
```

- Structured output trên Responses dùng `text.format`.
- Chạy nền: `background=True, store=True`, rồi lấy kết quả bằng `responses.retrieve(id)`.

### 2.6 Microsoft Agent Framework (code-first, async)

```python
from agent_framework import Agent, tool
from agent_framework.foundry import FoundryChatClient
@tool(approval_mode="always_require")
def refund(order_id: str) -> str: ...
agent = Agent(client=FoundryChatClient(project_endpoint=ep, model=MODEL,
              credential=DefaultAzureCredential()), instructions="...", tools=[refund])
result = await agent.run("...")
result = await agent.run(q, options={"response_format": MyPydanticModel})
```

- `@tool(approval_mode="always_require")`: **human-in-the-loop** (tên cũ: `@ai_function`).
- `agent.run(...)` → đọc `result.text`; cần duyệt thì xem `result.user_input_requests`.
- Có `response_format` (Pydantic) → đọc `result.value`.

## 3. Dễ nhầm với service khác

| Cặp dễ nhầm | Phân biệt |
|---|---|
| Prompt agent vs Hosted agent | Prompt agent chỉ là **cấu hình** (model, instructions, tools); không có code, Foundry tự scale. Hosted agent là **code của bạn trong container** (đẩy image lên ACR hoặc gửi file .zip); dùng khi cần logic riêng, framework khác, chọn CPU/RAM, hoặc protocol riêng như webhook. |
| Hosted agent vs Agent Application (cũ) | Hosted agent mới: **không có replica** để chỉnh; mỗi phiên chạy trong một sandbox riêng, tính tiền theo phiên. `minReplicas`/`maxReplicas` chỉ có ở kiểu deploy **Agent Application cũ**. |
| Custom function tool vs Azure Functions tool | `FunctionTool` chạy **in-process** (code Python của bạn trong vòng lặp tool-call). `AzureFunctionTool` chạy **serverless**, bất đồng bộ qua **Storage Queue** (input/output binding). Đề "logic chạy serverless, scale độc lập" → Azure Functions tool. ⚠ Trên Foundry mới, trạng thái của Azure Functions tool đang **không thống nhất** giữa các trang Learn; nếu có lựa chọn OpenAPI hoặc MCP trỏ tới Function thì đó là hướng an toàn hơn. |
| Bing grounding vs web_search vs RAG (AI Search) | Bing grounding = cần **connection "Grounding with Bing"** trong project (có phí, dữ liệu ra ngoài). web_search = built-in hosted tool, khai `{"type":"web_search"}` thẳng, KHÔNG cần agent/connection. RAG AI Search = tri thức **nội bộ** của bạn (chương 06). Đề "dữ liệu nội bộ công ty" → AI Search, không phải Bing. |
| Bing Grounding vs Bing Custom Search | Bing Grounding tìm **cả web**. Bing Custom Search *(preview)* chỉ tìm trong **danh sách domain bạn chọn** (vd chỉ trang tài liệu chính thức của hãng). |
| Web IQ vs Foundry IQ vs Grounding with Bing | **Web IQ** = thông tin trên **web công khai**. **Foundry IQ** = tài liệu **nội bộ** công ty. `web_search` gắn thẳng vào agent chạy bằng Web IQ; đặt trong **toolbox** thì vẫn chạy bằng **Grounding with Bing Search**. Dịch vụ Web IQ đã GA, còn `WebIQPreviewTool` là preview (lab 03/10, 03/11). |
| File Search vs Foundry IQ / AI Search tool | File Search = bạn **upload vài file** vào vector store của agent. Foundry IQ / AI Search = dùng **index có sẵn**, lớn, nhiều nguồn, có phân quyền (chương 06). |
| Publish agent: Shared vs Tenant | **Shared** = chỉ bạn (chia sẻ bằng link), không cần duyệt. **Tenant** = cả công ty, quản trị viên Microsoft 365 phải duyệt. Teams gọi agent qua **Activity**, agent khác gọi qua **A2A**, app tự viết gọi qua **Responses** (lab 15-18). Publish lên M365/Teams chỉ làm được trên **portal** (không có API publish công khai). |
| Agent vs gọi model trực tiếp | Agent = tài nguyên **server-managed** (có instructions + tools + version, quản lý vòng đời, có endpoint và identity riêng). Gọi model trực tiếp = chỉ một request. Đề "trợ lý bền, có tool, quản lý tập trung" → agent. |
| `azure-ai-agents` vs `azure-ai-projects` | Gói riêng `azure-ai-agents` (`create_agent`) đã **gộp** vào `azure-ai-projects` 2.x (`agents.create_version`). Đề nhắc `create_agent`/gói riêng/thread/run = dấu hiệu API cũ. |
| OpenAPI tool vs custom function tool | OpenAPI tool = nạp sẵn **spec**, agent tự gọi REST, KHÔNG cần code wrapper; auth qua **connection** của project. Function tool = bạn viết hàm. Đề "đã có REST API + spec sẵn" → OpenAPI tool. |
| MCP vs A2A | MCP = chuẩn mở để agent kết nối **tool/data** (một server tool). A2A = **agent gọi agent** khác như endpoint từ xa (phối hợp giữa hệ thống). Tìm agent qua **Agent Card** ở `/.well-known/agent-card.json`. Code: lab `03/12-14`. "Connected Agents" đời cũ không còn trên Foundry mới → dùng **A2A**. |
| MCP tool riêng lẻ vs Toolbox | Gắn MCP từng cái thì mỗi agent tự cấu hình auth. **Toolbox** gom nhiều tool thành **một endpoint MCP** có auth, guardrail, version, tìm tool tập trung; hosted agent lấy tool qua toolbox. |
| Project managed identity vs Agent identity | Managed identity của **project**: dùng chung cho cả project, chủ yếu cho hạ tầng (vd kéo image từ ACR). **Agent identity**: mỗi agent một danh tính riêng, dùng để gọi tool; gán quyền theo từng agent nên đúng **least privilege**. |
| Basic vs Standard setup | Basic: dữ liệu agent nằm trong storage do Microsoft quản lý. Standard: **dữ liệu nằm trong resource của bạn** (Cosmos DB, Storage, AI Search), phục vụ tuân thủ và cô lập theo project. |
| Agent Framework vs Semantic Kernel/AutoGen | Semantic Kernel + AutoGen đã **hợp nhất** thành Microsoft Agent Framework (`agent-framework-core` + `-foundry`). Đề nhắc SK/AutoGen/`ChatAgent`/`@ai_function` = ngữ cảnh cũ (nay là `Agent` / `@tool`). |

## 4. Từng chủ đề

### 4.1 Loại agent và hosted agent

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `PromptAgentDefinition` + `agents.create_version` | Prompt agent | Phòng nhân sự cần trợ lý trả lời chính sách, dùng model + File Search, không có dev chuyên trách. | Chỉ có cấu hình, không có code chạy. Tạo được trên portal, SDK, REST hoặc `azd`. Foundry tự scale. Có thêm biến thể **voice** chạy realtime qua Voice Live (phiên tối đa 60 phút). |
| Cấu hình tối thiểu của agent | `name` + `model` (deployment) + `instructions` | Tạo agent Foundry Agent Service trả lời có grounding từ tài liệu. | **Bắt buộc 3 thứ**: **name**, **model deployment**, **instructions**. **Tools là tuỳ chọn** (chỉ cần khi gọi khả năng bên ngoài). YAML chỉ là một định dạng khai báo, không phải thành phần bắt buộc. |
| Foundry portal | Tạo agent ít công nhất | Tạo agent gửi email báo cáo chi phí, giải pháp có nhiều loại agent, muốn **ít công quản trị nhất**. | Portal là giao diện **no-code** để tạo, cấu hình, test agent. SDK (kể cả Azure AI Agent Service SDK cũ) và REST API dành cho dev cần kiểm soát bằng code, tốn công hơn. |
| Hosted agent (container image trên ACR, hoặc .zip mã nguồn) | Hosted agent | Team đã viết agent bằng LangGraph, muốn chạy trên Foundry để có endpoint, identity, trace chung. | Deploy bằng `azd` (`azd ai agent init`, `azd up`) hoặc `create_version`. Build image `linux/amd64`. Role để deploy: **Foundry Project Manager**. Định nghĩa hosted agent **không có tham số `tools`**: tool lấy qua **Toolbox** lúc chạy. |
| Protocol của hosted agent | Responses / Invocations / Activity / A2A | Agent phải nhận webhook dạng JSON tuỳ ý từ hệ thống khác, đồng thời vẫn trả lời được trong Teams. | **Responses** (mặc định, Foundry giữ lịch sử), **Invocations** (JSON tuỳ ý, webhook), Invocations WebSocket (giọng nói), **Activity** (M365/Teams), **A2A**. Một agent bật được nhiều protocol. |
| Sandbox theo phiên | Scale của hosted agent | Lượng người dùng tăng gấp đôi vào cuối tháng. | **Không có replica để chỉnh**: mỗi phiên một sandbox riêng (cô lập bằng VM). Chọn kích cỡ từ 0.25 vCPU/0.5 GiB tới 16 vCPU/32 GiB. Phiên rảnh bị dừng sau thời gian chờ (mặc định 15 phút), xoá sau 30 ngày không dùng. Tính tiền theo phiên. |
| Responses API gọi thẳng | Agent "tạm" trong code | App nhỏ cần gọi model với vài tool, không cần quản lý agent trên Foundry. | Định nghĩa agent nằm trong code app. Không có version, endpoint, identity riêng của agent. |
| Workflow trên portal | Đã ngừng (01/12/2026) | Trước đây dựng quy trình nhiều agent bằng kéo thả. | Chuyển sang: **Agent Framework workflow** deploy thành hosted agent (khuyên dùng), **Azure Logic Apps** (low-code), hoặc **A2A** cho chuyển việc đơn giản. |

### 4.2 Danh mục tool: dùng tool nào cho việc gì

| Source (tool) | Trạng thái | Use case thực tế | Cần nhớ |
|---|---|---|---|
| Function calling (`FunctionTool`) | GA | Agent cần tra đơn hàng trong hệ thống nội bộ mà chỉ code của bạn gọi được. | Code **phía bạn** chạy hàm rồi gửi `function_call_output`. `strict=True` để model tuân thủ đúng schema. |
| Code Interpreter | GA | Người dùng upload file Excel và muốn agent tính tổng, vẽ biểu đồ. | Python chạy trong sandbox của Foundry. |
| File Search | GA | Agent đọc vài chục file PDF chính sách mà bạn upload. | Cần **vector store**. File tối đa 512 MB; mỗi file trong vector store tối đa 2.000.000 token. |
| Foundry IQ / Azure AI Search | GA | Agent tra kho tài liệu lớn đã có index, cần phân quyền và trích dẫn. | Xem chương 06. Khi agent dùng tool này, **đừng chấm bằng evaluator tool-call/groundedness** (chương 09). |
| Web Search (`web_search`) | GA | Agent cần tin tức mới trên web, không muốn tạo resource Bing. | Khai thẳng, không cần connection. |
| Grounding with Bing Search | GA | Như trên nhưng công ty đã có resource Bing và muốn cấu hình riêng (thị trường, số kết quả). | Cần connection; dữ liệu rời khỏi ranh giới tuân thủ của Azure. |
| Grounding with Bing Custom Search | Preview | Chatbot sản phẩm chỉ được tìm trên trang tài liệu chính thức của hãng. | Giới hạn trong danh sách domain bạn chọn. |
| OpenAPI | GA | Đã có REST API thời tiết với file spec OpenAPI 3.0. | Mỗi operation cần `operationId`. Auth qua **connection** (kể cả anonymous). |
| MCP | GA | Muốn agent dùng tool của GitHub, hoặc MCP server nội bộ. | Server phải là **remote** (MCP local phải host lên Container Apps / Functions). Gọi không stream bị timeout sau **100 giây**. `require_approval` mặc định `always`. |
| A2A | GA | Agent bán hàng cần nhờ agent kho hàng của team khác (chạy hệ thống riêng). | Thay cho "Connected Agents" cũ. |
| SharePoint | Preview | Agent trả lời từ tài liệu trên SharePoint của công ty. | Truy cập thay mặt người dùng. |
| Fabric Data Agent | Preview | Hỏi số liệu bán hàng nằm trong Microsoft Fabric. | Gọi một Fabric data agent có sẵn. |
| Work IQ | Preview | Agent cần email, lịch, file Microsoft 365 của người dùng. | Truy cập thay mặt người dùng (chương 06). |
| Browser Automation | Preview | Agent tự mở trang web, bấm nút, điền form. | Điều khiển trình duyệt bằng Playwright. |
| Computer Use | Preview | Agent thao tác ứng dụng desktop/trình duyệt bằng ảnh chụp màn hình. | Cần model `computer-use-preview`; chỉ có ở vài region. |
| Image Generation | Preview | Agent marketing tạo ảnh minh hoạ cho bài đăng. | Cần `gpt-image-1` + một model điều phối trong cùng project. |
| Memory (memory store) | Preview | Agent nhớ sở thích người dùng qua nhiều phiên. | Xem chương 04. |
| Deep Research | Không còn là tool | Muốn nghiên cứu sâu nhiều bước. | Trên Foundry mới: dùng model `o3-deep-research` + Web Search. |

**`tool_choice`:** `auto` (model tự quyết, mặc định), `required` (bắt buộc gọi ít nhất một tool), `none` (không gọi tool). Muốn ép agent **luôn** tra tài liệu trước khi trả lời thì dùng `required`.

**Một tool chạy được hay không còn tuỳ region và model.** Ví dụ File Search không có ở một số region; Computer Use chỉ ở vài region; tool không được model hỗ trợ thì agent sẽ không gọi.

### 4.3 Xác thực tool và agent identity

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| Entra **Agent ID** (agent identity) | Danh tính riêng của agent | Agent cần đọc blob trong Storage; công ty muốn mỗi agent chỉ có đúng quyền nó cần. | Tạo tự động khi tạo agent mới, **không có quyền gì** lúc đầu. Gán role trên resource đích cho **object ID của agent identity**. Hiện trong Entra admin center, nên áp được **Conditional Access**. Chuyển từ agent cũ sang mới sẽ ra **identity mới**: role cũ **không** đi theo. |
| MCP connection: key | API key / PAT | MCP server bên thứ ba chỉ nhận token tĩnh. | Lưu trong **connection**, không viết vào code. |
| MCP connection: agent identity / project managed identity | Entra, không có secret | MCP server nội bộ chạy trên Azure, hỗ trợ Entra. | Microsoft khuyên ưu tiên Entra khi server hỗ trợ, vì không có secret phải quản lý. |
| MCP connection: OAuth identity passthrough | Thay mặt người dùng | Agent tạo issue GitHub **dưới tên của từng người dùng**, không dùng một tài khoản chung. | Lần đầu, response trả item `oauth_consent_request` có `consent_link`; người dùng đồng ý xong thì gọi tiếp bằng `previous_response_id`. Thêm scope `offline_access` để token tự làm mới. Người dùng cần role **Foundry Agent Consumer**. |
| OpenAPI auth | Anonymous / API key / bearer / **project managed identity** | Gọi API nội bộ đặt sau Entra (vd Storage, Function có Entra auth). | Mọi kiểu đều qua **connection** của project. Managed identity cần khai `audience`. OpenAPI **không** hỗ trợ OAuth passthrough. |

### 4.4 Setup: basic, standard, mạng riêng

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| Basic setup | Microsoft quản lý dữ liệu | Thử nghiệm, POC, không có yêu cầu tuân thủ đặc biệt. | Dữ liệu agent nằm ở storage do Microsoft quản lý, tách logic. Hội thoại giữ 60 ngày. |
| Standard setup (BYO resource) | Dữ liệu trong resource của bạn | Ngân hàng yêu cầu mọi hội thoại và file của agent phải nằm trong subscription của ngân hàng. | **Cosmos DB** giữ hội thoại và định nghĩa agent (tối thiểu 3000 RU/s); **Storage** giữ file; **AI Search** giữ vector store. Managed identity của project cần role data-plane trên cả ba. **Không đổi được** cấu hình này trên project có sẵn: phải tạo project mới. |
| Network-secured setup (Standard + BYO VNet) | Mạng riêng | Agent chỉ được gọi tài nguyên nội bộ, không đi ra internet công cộng. | Subnet giao cho `Microsoft.App/environments`, tối thiểu **/27** (khuyên /24), **cùng region** với Foundry resource. Tắt public access, dùng private endpoint + private DNS. Với mạng riêng: MCP riêng tư cần Standard + VNet; một số tool (Bing, File Search từ blob, upload file cho Code Interpreter) bị giới hạn. |

### 4.5 Guardrail, tool approval, kiểm soát tool

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| Guardrail cho agent *(preview)* | 4 điểm chặn | Agent đọc email khách; sợ email chứa lệnh giấu "gửi dữ liệu ra ngoài". | Điểm chặn: **user input**, **tool call**, **tool response**, **output**. Rủi ro: hate/sexual/violence/self-harm, jailbreak, **indirect attack (XPIA)** ở tool response, protected material, PII, **Task Adherence**. Agent chỉ có hành động **annotate and block**. Guardrail gắn cho agent **thay thế hoàn toàn** guardrail của model; không gắn thì agent kế thừa guardrail của model deployment. |
| MCP `require_approval` | `always` (mặc định) / `never` / `{"never": [...]}` / `{"always": [...]}` | Agent được đọc dữ liệu tự do, nhưng **xoá** hay **chuyển tiền** thì phải có người duyệt. | Liệt kê tool nguy hiểm trong `{"always": [...]}`, còn lại `never`. Luồng: `mcp_approval_request` → app hỏi người → gửi `mcp_approval_response`. |
| MCP `allowed_tools` | Giới hạn tool | MCP server có 40 tool, agent chỉ được dùng 3. | Liệt kê 3 tool đó. ⚠ Danh sách **rỗng `[]` nghĩa là cho phép tất cả**. |
| Agent Framework `@tool(approval_mode="always_require")` | Human-in-the-loop trong code | Agent code-first cần người duyệt trước khi hoàn tiền. | Kết quả có `user_input_requests`; trả lời bằng approval response trong **cùng session**. |
| `tool_choice` | Ép / cấm dùng tool | Agent hay trả lời theo trí nhớ thay vì tra tài liệu. | `required` để buộc gọi tool; `none` để cấm. |

**Guardrail: 4 điểm can thiệp**

Thứ tự: **User input** → **Tool call** (agent gửi dữ liệu cho tool) → **Tool response** (tool trả kết quả về) → **Output** (câu trả lời cuối).

| Ý | Cần nhớ |
|---|---|
| Control theo rủi ro | Mỗi điểm chọn control theo loại rủi ro: Violence, Hate, Sexual, Self-harm, Jailbreak, Indirect attack, Protected material… |
| Hành động | **Annotate** (chỉ gắn nhãn) hoặc **Annotate and block** (gắn nhãn và chặn). |
| Tool call / Tool response | Chỉ có ý nghĩa với **agent** (model deployment không gọi tool). |
| Nội dung xấu lọt ở bước gọi tool | Thêm control đúng loại rủi ro cho **Tool call + Tool response**, gán custom guardrail cho **agent**, không đổi guardrail của model deployment. |
| Mồi hay gặp | **Protected material** là nội dung có bản quyền, không phải bạo lực. Chọn lại **User input + Output** là trùng chỗ đã chặn. |

**Task-scoped API access + HITL (Human-in-the-loop)**

Ví dụ: agent mua hàng dùng OpenAPI tool. Đơn trên $10,000 phải có quản lý duyệt. Ghi vào hệ thống production phải **least privilege** qua purchasing API.

| Yêu cầu | Chọn | Mồi |
|---|---|---|
| Việc rủi ro cao (đơn > $10,000) cần người duyệt | **Human-in-the-loop execution**: agent dừng, chờ người duyệt rồi mới chạy. | **Autonomous** (chỉ hợp việc rủi ro thấp) · **Suggestion-only** (chỉ gợi ý, không tạo đơn, phá quy trình) · **Block** (chặn luôn cả đơn hợp lệ). |
| Truy cập hệ thống production | **Task-scoped API access**: agent chỉ gọi được **đúng các thao tác cần** (tra vendor, tạo đơn) qua API đã duyệt. | **Direct database access** · **Contributor** trên resource group · **Shared account key**: quyền quá rộng. |

**Task-scoped** = quyền "theo việc": chỉ mở đúng thao tác của nhiệm vụ, không mở cả database.

### 4.6 Chạy agent qua Responses API

- **Không còn `requires_action`** như Assistants/agent cũ. Vòng lặp tool hiện ra thành **item trong output**: `function_call`, `mcp_approval_request`, `oauth_consent_request`. App đọc item, xử lý, rồi gửi tiếp.
- **Background mode:** `background=True` (cần `store=True`) cho tác vụ chạy lâu; hỏi lại bằng `responses.retrieve`, huỷ bằng `responses.cancel`.
- **Streaming:** `stream=True`, nhận các event như `response.output_text.delta`. Lỗi giữa chừng đến dưới dạng **event lỗi** dù HTTP vẫn là 200.
- **Structured output:** ở Responses API đặt schema trong **`text.format`** (Chat Completions mới dùng `response_format`).
- Response lưu mặc định **30 ngày**.

### 4.7 Version, endpoint, publish, giới hạn

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `create_version` | Version không đổi được | Sửa instructions của agent đang chạy. | Mỗi lần sửa là **một version mới**; version cũ giữ nguyên. Tối đa **1.000 version** mỗi agent (quá thì lỗi 400, phải xoá bớt). |
| Agent endpoint + `version_selector` / `update_details()` | Ghim version, lùi version | Version mới trả lời tệ; cần quay lại bản cũ mà Teams không phải cấu hình lại. | Endpoint của agent cố định; chỉ đổi version mà endpoint trỏ tới (lab 03/17). Một endpoint gửi **100%** traffic cho một version (không chia %). |
| Publish lên Teams / M365 | Shared / Tenant | Đưa agent cho cả công ty dùng trong Teams. | Chỉ làm trên **portal**. Tenant scope cần admin M365 duyệt. Agent Application là cách publish **cũ**. |
| Giới hạn cố định | Quota | Thiết kế agent có rất nhiều tool và file. | **128 tool**/agent; file 512 MB; vector store 2 triệu token/file; 120 connection/project. Đây là giới hạn cố định, không xin tăng được. |

### 4.8 Microsoft Agent Framework

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `FoundryChatClient`, `OpenAIChatClient`, client khác (Anthropic, Ollama, Foundry Local…) | Chọn provider | Muốn chạy thử local bằng Ollama rồi lên Foundry, không viết lại agent. | Đổi client, giữ nguyên `Agent`. Các class `AzureOpenAI*` cũ trong Python đã bỏ. `FoundryAgent` dùng để bọc một prompt agent có sẵn trên Foundry. |
| `@tool` | Function tool trong code | Cho agent gọi hàm Python. | Tên cũ `@ai_function`. Thêm `approval_mode` để bắt người duyệt. |
| `options={"response_format": Model}` | Structured output | Agent phải trả JSON đúng schema để app đọc. | Đọc kết quả ở `response.value`. |
| `agent.as_tool()`, `client.get_mcp_tool(...)` | Agent làm tool, tool MCP | Agent điều phối gọi agent chuyên môn như một tool. | Xem chương 05. |
| Middleware (`agent_middleware`, `function_middleware`…) | Chen logic | Ghi log mọi tool call, chặn tham số nguy hiểm. | Chạy trước/sau mỗi lần gọi agent hoặc tool. |
| DevUI, `ResponsesHostServer` | Chạy thử & host | Thử agent trên giao diện local; đóng gói thành hosted agent. | Agent Framework **không tự đọc `.env`**: nhớ `load_dotenv()`. Trace bằng OpenTelemetry (chương 09). |

## 5. ⚠️ Bẫy đề thi

### 5.1 Chọn dịch vụ / cách làm

- Đề nói **"tính toán/chạy code, vẽ biểu đồ"** → **Code Interpreter** (built-in), không phải custom function.
- Đề nói **"tra cứu trong tài liệu của tôi"** → **File Search** + **vector store** (cho vài file); nhiều/phức tạp → RAG AI Search (chương 06). So sánh 4 lựa chọn: [mục 1c chương 06](../06_rag_and_foundry_iq_grounding/_REVIEW.md#chon-retrieval).
- Đề nói **"thông tin web mới, có citation"** → **Bing grounding** (có connection) hoặc **web_search**; "dữ liệu nội bộ" → AI Search.
- Đề nói **"hành động nhạy cảm cần người duyệt"** → `require_approval` (vòng lặp `mcp_approval_request` → `mcp_approval_response`); code-first thì `@tool(approval_mode="always_require")`.
- Đề nói **"gọi REST API có sẵn, khỏi viết code"** → **OpenAPI tool**; "logic serverless của bạn" → **Azure Functions tool**.
- Đề nói **"code-first, chạy nhiều provider, portable"** → **Microsoft Agent Framework**; nhớ nó **async** + Python mới.
- Đề nói **"đã có agent viết bằng LangGraph / code riêng, muốn chạy trên Foundry"** → **hosted agent** (container). Đáp án dễ nhầm là viết lại thành prompt agent; không cần, vì hosted agent chạy được framework khác.
- Đề nói **"hosted agent cần chịu tải cao hơn, chỉnh replica"** → bẫy: hosted agent mới **không có replica**; mỗi phiên một sandbox, chỉ chọn **kích cỡ CPU/RAM**. Replica chỉ có ở Agent Application cũ.
- Đề nói **"agent chỉ được có đúng quyền nó cần trên Storage"** → gán role cho **agent identity** (Entra Agent ID) trên Storage. Đáp án dễ nhầm là gán cho managed identity của project; chạy được nhưng mọi agent trong project đều có quyền đó.
- Đề nói **"hội thoại và file của agent phải nằm trong subscription của công ty"** → **standard setup** (BYO Cosmos DB + Storage + AI Search). Muốn thêm mạng riêng → **BYO VNet**. Bẫy: project có sẵn **không đổi** sang standard được, phải tạo project mới.
- Đề nói **"agent gọi tool thay mặt từng người dùng (dưới tên của họ)"** → MCP với **OAuth identity passthrough**. OpenAPI tool **không** làm được kiểu này.
- Đề nói **"agent đọc tài liệu/email có thể chứa lệnh độc"** → guardrail chặn **indirect attack (XPIA)** ở điểm **tool response**.
- Đề nói **"Connected Agents"** → trên Foundry mới đã thay bằng **A2A**. Đề nói **"workflow trên portal"** → đã ngừng, dùng Agent Framework workflow.
- `AIProjectClient` KHÔNG nhận API key — chỉ `DefaultAzureCredential`; thiếu role data-plane → 401/403.
- Luôn **delete_version** agent test để dọn tài nguyên; với File Search nhớ xoá luôn **vector store** (`oai.vector_stores.delete(vs.id)`) kẻo tích tụ.

### 5.2 Chọn option

- **`require_approval` mặc định là `always`.** Đề hỏi vì sao agent dừng lại không gọi MCP tool: chưa xử lý `mcp_approval_request`. Muốn tự chạy thì đặt `never` (hoặc `{"never": [...]}` cho tool an toàn).
- **`allowed_tools=[]` cho phép tất cả tool**, không phải chặn tất cả.
- **Structured output ở Responses API nằm trong `text.format`**, không phải `response_format` (đó là Chat Completions / Agent Framework).
- **Không có `requires_action`** trong Responses: đề nhắc trạng thái này là ngữ cảnh Assistants/agent cũ.
- **MCP server phải là remote.** MCP chạy local (stdio) không gắn thẳng được; phải host lên Container Apps hoặc Functions. Gọi lâu hơn 100 giây thì dùng **background mode**.
- **Guardrail của agent thay thế guardrail của model**, không cộng dồn. Agent chỉ có hành động annotate **and block**.
- **Agent identity mới không có quyền gì.** Đề cho agent mới gọi Storage bị 403 → thiếu role cho agent identity, không phải lỗi code.
- **Một endpoint, một version, 100% traffic.** Muốn canary theo % thì phải đặt APIM phía trước (chương 01), không có traffic split trên agent endpoint.
- **`tool_choice="required"`** khi đề muốn agent **luôn** gọi tool trước khi trả lời.

### 5.3 Bẫy từ đề practice

- **P6-08 — Cấu hình tối thiểu khi tạo agent (chọn 3).** Đúng là **name + model deployment + instructions**. Mồi: **tools** (tuỳ chọn, chỉ cần khi gọi khả năng ngoài) · YAML file (chỉ là định dạng).
- **P6-28 — Tạo agent ít công quản trị nhất, giải pháp có nhiều loại agent.** Đúng là **Microsoft Foundry portal** (no-code). Mồi: Azure AI Agent Service SDK · Foundry SDK · Foundry REST API (đều cần viết code hoặc script).
- **P3-36 — Bảo đảm agent luôn có mã khách hàng và trả đúng JSON.** Đúng là **structured input bắt buộc gắn vào tham số OpenAPI tool** + **structured output** theo schema. Đáp án mồi là "dặn trong instructions": chỉ là lời nhờ, không bảo đảm. Tool choice ép gọi tool nhưng không ép có tham số.
- **P3-19 — Memory + knowledge + action.** Nhớ sở thích theo user qua nhiều phiên → **memory của Agent Service**; tài liệu có quản trị → **Foundry IQ knowledge base**; gọi API ITSM → **tool** của Agent Service.
- **P6-27 — Bạo lực bị chặn ở user input và output, nhưng lọt khi agent gửi dữ liệu cho tool và nhận kết quả từ tool.** Đúng là custom guardrail gán cho **agent**: **Violence controls cho Tool call + Tool response, Annotate and block**. Mồi: Protected material controls (là nội dung có bản quyền, không phải bạo lực) · Violence cho User input + Output (trùng chỗ đã chặn).
- **P5-49 — Agent mua hàng: đơn > $10,000 cần quản lý duyệt, ghi production phải least privilege.** Đúng là **Human-in-the-loop execution** cho đơn lớn + **Task-scoped API access** cho hệ thống production. Mồi: autonomous / suggestion-only / chặn tạo đơn · direct database access / Contributor / shared account key (quyền quá rộng).

## 6. Tình huống → chọn gì

| Chủ đề | Tình huống | Chọn gì | Vì sao |
|---|---|---|---|
| Loại agent | Phòng ban không có dev, cần trợ lý trả lời chính sách từ vài file PDF. | **Prompt agent** + File Search. | Chỉ cần cấu hình, Foundry tự chạy và scale, không có code để bảo trì. |
| Loại agent | Cần tạo nhanh nhiều loại agent, ít công quản trị nhất, không yêu cầu viết code. | **Microsoft Foundry portal**. | No-code; SDK/REST tốn công viết và bảo trì code. |
| Loại agent | Hỏi cấu hình bắt buộc khi tạo agent. | **Name + model deployment + instructions**. | Tools là tuỳ chọn; YAML chỉ là định dạng. |
| Loại agent | Team đã có agent viết bằng LangGraph, cần endpoint, identity và trace của Foundry. | **Hosted agent** (đóng container, deploy bằng `azd`). | Hosted agent chạy được code và framework bất kỳ; không phải viết lại. |
| Loại agent | Agent phải nhận webhook JSON tuỳ ý từ hệ thống ERP. | Hosted agent bật protocol **Invocations**. | Responses chỉ nhận định dạng của Responses API; Invocations nhận JSON bất kỳ. |
| Tool | Agent phải tính toán trên file Excel người dùng tải lên và vẽ biểu đồ. | **Code Interpreter**. | Chạy Python trong sandbox có sẵn, không cần viết tool. |
| Tool | Đã có REST API kho hàng kèm file OpenAPI, muốn agent gọi mà không viết code. | **OpenAPI tool** với connection cho auth. | Agent đọc spec và tự gọi đúng operation. |
| Tool | Chatbot chỉ được tìm trên trang tài liệu chính thức của hãng, không lấy web khác. | **Grounding with Bing Custom Search** *(preview)*. | Giới hạn tìm kiếm trong danh sách domain đã chọn. |
| Tool | Agent cần dùng tool của nhiều hệ thống (GitHub, Jira, MCP nội bộ) với auth và guardrail chung. | Gom vào **Toolbox** (một endpoint MCP). | Toolbox quản lý auth, guardrail, version tập trung, thay vì cấu hình từng agent. |
| Tool | Agent bán hàng cần hỏi agent kho hàng do team khác vận hành trên hệ thống riêng. | **A2A tool**. | A2A là chuẩn agent gọi agent qua endpoint; Connected Agents cũ không còn. |
| Bảo mật | Agent cần đọc một container Blob, công ty yêu cầu least privilege theo từng agent. | Gán **Storage Blob Data Reader** cho **agent identity** trên container đó. | Mỗi agent có identity riêng; gán cho managed identity của project sẽ cấp quyền cho mọi agent. |
| Bảo mật | Agent tạo issue GitHub phải mang tên của người dùng đang chat. | MCP với **OAuth identity passthrough**. | Mỗi người đồng ý một lần, agent dùng token của chính họ. |
| Tuân thủ | Ngân hàng yêu cầu hội thoại, file và vector store của agent nằm trong subscription ngân hàng, đi qua mạng riêng. | **Standard setup + BYO VNet**, tạo project mới. | Standard đưa dữ liệu vào Cosmos DB/Storage/AI Search của bạn; VNet chặn đường public. |
| An toàn | Agent đọc email khách hàng để tóm tắt và có quyền gửi email. | Guardrail chặn **indirect attack** ở điểm **tool response** + `require_approval` cho tool gửi email. | Lệnh độc có thể nằm trong email; chặn khi đọc vào và bắt người duyệt trước khi hành động. |
| An toàn | Bạo lực đã bị chặn ở user input và output, nhưng vẫn lọt khi agent gửi dữ liệu cho tool hoặc nhận kết quả từ tool. | Custom guardrail cho **agent**: **Violence** ở **Tool call + Tool response**, **Annotate and block**. | Chỉ thiếu 2 điểm của tool; không đổi guardrail của model deployment. |
| An toàn | Agent mua hàng: đơn trên $10,000 cần quản lý duyệt; ghi vào production phải least privilege. | **Human-in-the-loop execution** + **task-scoped API access**. | Người duyệt đúng việc rủi ro cao; agent chỉ gọi đúng thao tác cần qua API, không có quyền database rộng. |
| An toàn | MCP server có 40 tool, agent chỉ được dùng 3 tool đọc. | `allowed_tools` liệt kê đúng 3 tool. | Giới hạn bề mặt tấn công; nhớ `[]` nghĩa là cho phép tất cả. |
| Vận hành | Version mới của agent trả lời tệ, Teams đang trỏ vào agent. | Trỏ endpoint về version cũ (`update_details` / version selector). | Endpoint không đổi nên Teams không phải cấu hình lại (lab 03/17). |
| Vận hành | Tác vụ nghiên cứu của agent chạy vài phút, kết nối HTTP hay bị ngắt. | `background=True` + `store=True`, rồi `responses.retrieve`. | Background mode cho tác vụ dài không phụ thuộc kết nối đang mở. |

## 7. Case study: ghép mọi thứ lại

**Case 1 — Trợ lý hoàn tiền cho thương mại điện tử**

1. **Prompt agent** với instructions rõ vai trò và luật (chỉ hoàn tiền đơn dưới 2 triệu).
2. Tool: **OpenAPI** gọi API đơn hàng (auth bằng **agent identity**, có `audience`), **File Search** cho chính sách đổi trả, **MCP** của hệ thống thanh toán với `require_approval={"always": ["refund"]}`.
3. **Guardrail** của agent: chặn jailbreak ở user input, chặn XPIA ở tool response, bật Task Adherence.
4. Publish lên **Teams** (tenant scope, admin duyệt). Khi version mới lỗi → trỏ endpoint về version cũ.
5. Trace và evaluator Tool Call Accuracy, Task Adherence ở chương 09.

**Case 2 — Agent nội bộ của ngân hàng**

- **Standard setup + BYO VNet** ngay từ lúc tạo project (không đổi sau được).
- Agent dùng **Foundry IQ** trên index nội bộ, không dùng Bing/web (dữ liệu không được ra ngoài).
- Mỗi agent một **agent identity** với role tối thiểu; Conditional Access áp lên agent identity trong Entra.
- Tool ngoài đi qua **Toolbox** để auth và guardrail tập trung.

**Case 3 — Đưa agent LangGraph có sẵn lên Foundry**

- Đóng gói thành **hosted agent** (`azd ai agent init` → `azd up`), image `linux/amd64` trên ACR. Người deploy cần **Foundry Project Manager**.
- Bật protocol **Responses** cho app chat và **A2A** để agent khác gọi được.
- Tool lấy qua **Toolbox MCP endpoint** (hosted agent không khai `tools`).
- Tải tăng → chọn sandbox lớn hơn (CPU/RAM), không chỉnh replica.

## 8. Lab nào học gì

| Lab | Học gì |
|---|---|
| `03/01` | Prompt agent: `create_version`, gọi qua Responses, dọn version. |
| `03/02` | Function calling: vòng lặp `function_call` → `function_call_output`. |
| `03/03` | Code Interpreter + File Search (vector store). |
| `03/04` | MCP tool với `require_approval` (+ ghi chú A2A). |
| `03/05` | Microsoft Agent Framework với `FoundryChatClient` và client khác. |
| `03/06` | Host agent thành endpoint `/responses` (hiểu cách hosted agent nói chuyện). |
| `03/07` | Grounding with Bing. |
| `03/08` | OpenAPI tool từ file spec. |
| `03/09` | Azure Functions tool qua Storage Queue. |
| `03/10`, `03/11` | Web IQ: gắn vào agent, và gọi thẳng bằng SDK. |
| `03/12`–`03/14` | A2A: dựng remote agent, gọi bằng code, gọi từ Foundry agent qua `A2ATool`. |
| `03/15`, `03/16` | Publish agent lên Teams/M365: publish thẳng, hoặc tải gói ZIP. |
| `03/17` | Ghim version và lùi version trên agent endpoint. |
| `03/18` | Mở agent cho agent khác gọi qua A2A. |

Chương: [◀ 02](../02_genai_chat_alternatives/_REVIEW.md) [04 ▶](../04_agent_conversation_management/_REVIEW.md)

> Tài liệu ôn tập — không phải nguồn chính thức; luôn đối chiếu Microsoft Learn 2026 (API agent/tool đổi thường xuyên, nhiều tool đang preview). Nguồn chính: learn.microsoft.com/azure/foundry/agents (overview, hosted agents, toolbox, tools, MCP authentication, agent identity, standard setup, virtual networks, limits), foundry/guardrails, learn.microsoft.com/agent-framework.
