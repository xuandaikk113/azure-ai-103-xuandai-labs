# Review 05 · Multi-Agent Orchestration Patterns

> Microsoft Agent Framework: sequential, concurrent (fan-out/fan-in), handoff, group chat / reflection, magentic, supervisor agent-as-tool, WorkflowBuilder (graph); human-in-the-loop, checkpoint, declarative YAML, hosting trên Foundry, A2A; khi nào KHÔNG nên dùng nhiều agent. Ôn nhanh + bẫy thi + case study.

`Agent Framework` `Sequential` `Concurrent` `Handoff` `Group chat` `Magentic` `HITL` `Checkpoint` `A2A`

> Từ viết tắt: xem bảng chung ở [GLOSSARY.md › Từ viết tắt](../GLOSSARY.md#từ-viết-tắt).

## 1. Tóm tắt

```
Bậc thang (chỉ leo khi bậc dưới không đủ):
  gọi model trực tiếp  →  1 agent + tool  →  nhiều agent (orchestration)

5 orchestration dựng sẵn (agent_framework.orchestrations):
  Sequential   A → B → C                         pipeline có thứ tự
  Concurrent   ┌ A ┐                             chạy song song, gộp kết quả
          in ──┼ B ┼── aggregator
               └ C ┘
  Handoff      triage ⇄ tech ⇄ billing           không có trung tâm, chuyển hẳn quyền
  Group chat        orchestrator                 trung tâm chọn ai nói tiếp (viết ↔ chấm)
               ↙      ↓      ↘
  Magentic     manager lập kế hoạch (ledger) → giao việc → theo dõi → lập lại kế hoạch
+ Supervisor agent-as-tool (agent.as_tool())  + WorkflowBuilder (graph tự vẽ)
```

- **Nền chung:** Microsoft Agent Framework (Python ≥ 3.11), hợp nhất **Semantic Kernel + AutoGen**. Lõi `agent-framework-core`; 5 orchestration dựng sẵn ở gói **`agent-framework-orchestrations`**.
- **Microsoft khuyên:** 1 agent làm được thì **dùng 1 agent**. Nhiều agent tốn thêm latency, token, lỗi khó dò. Chỉ chia khi: việc thuộc nhiều lĩnh vực khác nhau, cần ranh giới bảo mật riêng, hoặc chạy song song thật sự có lợi.
- **Sequential:** output bước trước là input bước sau. Dừng khi agent cuối xong.
- **Concurrent:** N agent chạy song song, aggregator gộp; nhớ **gắn nhãn nguồn** khi gộp.
- **Handoff:** agent đang giữ cuộc trò chuyện **chuyển hẳn quyền** cho agent khác (bằng tool call tự sinh). Là orchestration duy nhất **mặc định hỏi lại người dùng** khi agent không chuyển tiếp.
- **Group chat:** một orchestrator ở giữa **chọn ai nói tiếp** (hàm chọn, hoặc một agent làm orchestrator). Hợp vòng viết ↔ chấm. Phải có `max_rounds` + điều kiện dừng.
- **Magentic:** **manager** lập kế hoạch tường minh (task ledger), giao việc, theo dõi tiến độ (progress ledger), bế tắc thì lập lại kế hoạch. Cho việc **mở, không biết trước số bước**. Tốn token nhất.
- **Supervisor (agent-as-tool):** agent con biến thành **tool** (`.as_tool()`) của 1 agent chính; agent chính giữ quyền và tổng hợp.
- **WorkflowBuilder:** tự vẽ graph `Executor` + edge (điều kiện, switch-case, fan-out/fan-in, vòng lặp), có **checkpoint** và **human-in-the-loop**.

## 2. Cú pháp cần nhớ

### 2.1 Mẫu chung

```python
from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from agent_framework.orchestrations import (
    SequentialBuilder, ConcurrentBuilder, HandoffBuilder, GroupChatBuilder, MagenticBuilder)
with DefaultAzureCredential() as credential:
    client = FoundryChatClient(project_endpoint=endpoint, model=MODEL, credential=credential)
    researcher = Agent(client=client, name="researcher", instructions="...")
```

- `credential` + `client` tạo **MỘT LẦN**, dùng chung cho mọi agent.
- Các builder nằm ở gói riêng `agent-framework-orchestrations`.

### 2.2 Sequential

```python
workflow = SequentialBuilder(participants=[researcher, writer, reviewer]).build()
result = await workflow.run(topic); print(result.get_outputs())
```

### 2.3 Concurrent: fan-in gắn nhãn nguồn

```python
def aggregate(responses):
    return "\n".join(f"== {r.executor_id} ==\n{r.agent_response.text}" for r in responses)
workflow = ConcurrentBuilder(participants=[marketing, technical, risk]).with_aggregator(aggregate).build()
```

- `responses` là `list[AgentExecutorResponse]`.
- Fan-in nên **GẮN NHÃN** nguồn (`executor_id`) cho từng kết quả.
### 2.4 Handoff

```python
workflow = (HandoffBuilder(participants=[triage, tech, billing],
                           termination_condition=lambda conversation: len(conversation) > 10)
            .with_start_agent(triage).add_handoff(triage, [tech, billing]).build())
```

- Framework **tự sinh tool** "chuyển cho X".

### 2.5 Group chat

```python
workflow = (GroupChatBuilder(participants=[generator, critic])
            .with_termination_condition(stop_on_pass_marker).with_max_rounds(6).build())
GroupChatBuilder(..., selection_func=lambda state: "critic")
GroupChatBuilder(..., orchestrator_agent=moderator)
```

- Orchestrator chọn lượt; **luôn** có giới hạn vòng + điều kiện dừng chặt.
- Chọn lượt bằng **hàm**: `selection_func=...`.
- Hoặc bằng **1 agent**: `orchestrator_agent=moderator`.

### 2.6 Magentic

```python
workflow = MagenticBuilder(participants=[translator, summarizer], manager_agent=manager,
                           max_round_count=10, max_stall_count=3, max_reset_count=2,
                           enable_plan_review=True).build()
```

- Manager **lập kế hoạch** nhiều vòng.
- `enable_plan_review=True`: **người duyệt kế hoạch** trước khi chạy.

### 2.7 Supervisor: agent con thành TOOL

```python
translate_tool = translator.as_tool(name="translate", description="...", arg_name="text")
supervisor = Agent(client=client, name="supervisor", tools=[translate_tool], instructions="...")
```

### 2.8 WorkflowBuilder: graph tự vẽ

```python
from agent_framework import WorkflowBuilder, Executor, WorkflowContext, handler, Case, Default
class Classifier(Executor):
    @handler
    async def handle(self, text: str, ctx: WorkflowContext[str]) -> None:
        await ctx.send_message(text)
workflow = (WorkflowBuilder(start_executor=classifier, max_iterations=10)
            .add_switch_case_edge_group(classifier, [Case(condition=is_refund, target=refund), Default(target=general)])
            .build())
```

- `ctx.send_message(...)`: gửi message theo **edge** tới executor kế tiếp.
- `ctx.yield_output(...)`: trả **output của workflow**.

### 2.9 Checkpoint + resume

```python
from agent_framework import FileCheckpointStorage
storage = FileCheckpointStorage("checkpoints")
workflow = WorkflowBuilder(start_executor=..., checkpoint_storage=storage)...build()
await workflow.run(checkpoint_id=saved_id, stream=True)
```

- Builder **nào cũng có** `checkpoint_storage=`.
- `run(checkpoint_id=...)`: **chạy tiếp** từ checkpoint.

### 2.10 Human-in-the-loop

```python
await ctx.request_info(request_data=..., response_type=...)
workflow.run(responses={event.request_id: answer}, stream=True)
@tool(approval_mode="always_require")
agent.as_tool(..., approval_mode="always_require")
SequentialBuilder(...).with_request_info(agents=["editor"])
```

- `ctx.request_info(...)`: gọi **trong executor**; phương thức `@response_handler` nhận câu trả lời.
- Phía app: thấy `event.type == "request_info"` → gọi `workflow.run(responses=...)`.
- Duyệt tool: `@tool(approval_mode="always_require")` hoặc `agent.as_tool(..., approval_mode="always_require")`.
- `with_request_info(agents=[...])`: **dừng sau 1 agent** để người xem.

## 3. Dễ nhầm

| Cặp dễ nhầm | Phân biệt |
|---|---|
| 1 agent + nhiều tool vs nhiều agent | Bậc thang của Microsoft: model → **1 agent + tool** → nhiều agent. Nhiều agent chỉ khi khác lĩnh vực, khác ranh giới bảo mật, hoặc cần song song. Chia nhỏ không lý do = chậm hơn, đắt hơn, khó debug hơn. |
| Handoff vs Supervisor (agent-as-tool) | Handoff: **chuyển hẳn quyền**, agent đích trả lời thẳng người dùng (không có trung tâm). Supervisor: agent con chỉ là **tool**, agent chính giữ quyền và **tổng hợp**. "Chuyển hẳn cho chuyên gia" → handoff; "một agent điều phối và gộp kết quả" → supervisor. |
| Magentic vs Supervisor | Supervisor: planning **ngầm** trong vòng tool-calling của 1 agent, cho việc **rõ ràng**. Magentic: manager riêng lập **kế hoạch tường minh** (ledger), nhiều vòng, phát hiện bế tắc (`max_stall_count`) và lập lại kế hoạch, cho việc **mở**. |
| Magentic vs Group chat | Group chat: orchestrator chỉ **chọn ai nói tiếp**, không lập kế hoạch. Magentic: manager **lập và sửa kế hoạch**, theo dõi tiến độ. |
| Sequential vs Concurrent | Sequential: bước sau **phụ thuộc** bước trước. Concurrent: các nhánh **độc lập**, nhanh hơn nhưng tốn tài nguyên cùng lúc, cần aggregator. |
| Orchestration dựng sẵn vs WorkflowBuilder | Dựng sẵn: 5 mẫu phổ biến, ít code. WorkflowBuilder: graph tự vẽ với điều kiện, switch-case, vòng lặp, kiểu dữ liệu rõ ràng. Không vừa mẫu nào → WorkflowBuilder. |
| Checkpoint vs session/history (chương 04) | **Session/history**: nhớ **hội thoại** của 1 agent. **Checkpoint**: lưu **trạng thái cả workflow** (đang ở bước nào, request nào đang chờ) sau mỗi superstep để chạy tiếp khi lỗi hoặc khi chờ người duyệt. |
| Human-in-the-loop vs tool approval | **Tool approval** (`approval_mode="always_require"`): duyệt **trước khi gọi một tool**. **Request info**: workflow **dừng giữa chừng** hỏi người (duyệt bản nháp, chọn phương án), rồi chạy tiếp. |
| Agent Framework (code) vs Foundry Agent Service (dịch vụ) | Agent Framework: điều phối **trong code** của bạn, chạy ở đâu cũng được. Foundry: chạy agent phía dịch vụ; gọi agent khác qua **A2A tool** (Connected Agents không còn ở Foundry mới). Workflow trên **portal Foundry đã retire 2026-12-01**. |
| A2A vs MCP | **A2A**: agent gọi **agent khác** (giao việc). **MCP**: agent gọi **tool/dữ liệu** (lấy thông tin, thực hiện hành động). |
| Reflection (generator ↔ critic) vs 1 lần gọi | Reflection tốn token hơn nhưng chất lượng cao hơn; **bắt buộc** có điều kiện dừng (marker chặt + max vòng). |

## 4. Từng chủ đề

### 4.1 Chọn orchestration

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `SequentialBuilder` | Pipeline | Nghiên cứu → viết → duyệt bài blog. | Mặc định mỗi agent thấy toàn bộ hội thoại trước. Trộn được agent và `Executor` tự viết. |
| `ConcurrentBuilder` | Fan-out / fan-in | Phân tích sản phẩm dưới góc marketing, kỹ thuật, rủi ro cùng lúc; hoặc nhiều agent "bỏ phiếu". | Aggregator mặc định gộp mỗi agent 1 message; tự viết thì gắn nhãn nguồn. Tốn tài nguyên cùng lúc. |
| `HandoffBuilder` | Chuyển quyền | Tổng đài: triage chuyển sang kỹ thuật hoặc thanh toán. | Không có trung tâm. Agent không chuyển tiếp → workflow **hỏi người dùng** (`HandoffAgentUserRequest`). `with_autonomous_mode` *(experimental)* để agent tự chạy tiếp không hỏi. Agent phải chạy tool cục bộ được. |
| `GroupChatBuilder` | Trung tâm chọn lượt | Người viết ↔ người chấm; thảo luận nhiều vai. | Chọn lượt bằng `selection_func` (hàm) hoặc `orchestrator_agent` (agent). Luôn đặt `max_rounds` + `termination_condition`. |
| `MagenticBuilder` | Manager lập kế hoạch | Nghiên cứu mở: "tìm, so sánh và viết báo cáo về 5 đối thủ". | `max_round_count`, `max_stall_count` (bế tắc bao nhiêu lần thì lập lại kế hoạch), `max_reset_count`. `enable_plan_review=True` cho người duyệt kế hoạch. Tốn token nhất; Microsoft ghi hiệu năng ngoài thiết kế gốc là "chưa kiểm chứng". |
| Báo cáo gộp từ nhiều agent | Aggregator minh bạch | Agent security và agent code quality cùng review code, mỗi agent trả vị trí code, độ tin cậy, bằng chứng, khuyến nghị. | Để người duyệt kiểm tra được: **nhóm theo vị trí code**, **giữ attribution** (agent nào kết luận gì), **chỉ ra chỗ đồng ý / mâu thuẫn**. Không gộp thành 1 bản tóm tắt (mất nguồn gốc). |
| `agent.as_tool()` | Supervisor | Trợ lý chính gọi agent dịch và agent tóm tắt như công cụ. | Agent chính giữ quyền; có thể đặt `approval_mode` cho từng agent-tool. |

### 4.2 WorkflowBuilder (graph)

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `Executor` + `@handler` | Một nút | Bước xử lý không phải agent (gọi API, kiểm tra dữ liệu). | `ctx.send_message()` gửi sang nút sau; `ctx.yield_output()` trả output workflow; `ctx.set_state` / `get_state` chia sẻ trạng thái. |
| `add_edge(a, b, condition=...)` | Edge có điều kiện | Chỉ chuyển sang bước duyệt khi điểm thấp. | Edge có thể tạo **vòng lặp**; luôn đặt `max_iterations`. |
| `add_switch_case_edge_group` | Rẽ nhánh nhiều hướng | Phân loại yêu cầu: hoàn tiền / khiếu nại / khác. | `Case(condition=, target=)` + `Default(target=)`. |
| `add_fan_out_edges` / `add_fan_in_edges` | Song song tự vẽ | Gửi 1 tài liệu cho 3 bước kiểm tra rồi gộp. | Fan-in chờ đủ các nhánh rồi mới chạy tiếp. |
| `workflow.run(..., stream=True)` | Theo dõi sự kiện | Hiển thị tiến độ từng bước lên UI. | Event: `output`, `intermediate`, `request_info`… Không có `run_stream`. |
| `workflow.as_agent()` | Bọc workflow thành agent | Dùng cả workflow như 1 agent trong workflow khác. | |

### 4.3 Human-in-the-loop

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `@tool(approval_mode="always_require")` | Duyệt trước khi gọi tool | Agent định chuyển tiền / xoá dữ liệu phải có người bấm duyệt. | Chạy với mọi builder. Trả lời bằng `to_function_approval_response(approved=True)`. |
| `ctx.request_info(...)` + `@response_handler` | Dừng hỏi người | Bản nháp hợp đồng phải được luật sư duyệt mới gửi. | App thấy event `request_info`, gửi lại `workflow.run(responses={request_id: ...})`. Request đang chờ được **lưu trong checkpoint**. |
| `SequentialBuilder(...).with_request_info(agents=["editor"])` | Dừng sau 1 agent | Biên tập viên xem bài trước bước đăng. | Tên agent phải khớp chính xác. Trả lời `AgentRequestInfoResponse.approve()`. |
| Magentic plan review | Duyệt kế hoạch | Người duyệt kế hoạch của manager trước khi chạy tốn tiền. | `MagenticPlanReviewRequest` → `.approve()` hoặc `.revise(feedback)`. |
| Mặc định | Ai tự dừng hỏi người? | | Chỉ **Handoff** tự hỏi người dùng. Sequential / Concurrent / Group chat **không** tự dừng: phải thêm request info. |

### 4.4 Checkpoint & độ tin cậy

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `InMemoryCheckpointStorage` | Bộ nhớ | Test. | Mất khi tắt process. |
| `FileCheckpointStorage(path)` | File | Chạy lâu trên 1 máy. | Dùng cơ chế đọc an toàn; thêm kiểu tự định nghĩa qua `allowed_checkpoint_types`. |
| `CosmosCheckpointStorage` | Cosmos DB | Workflow chạy lâu trên nhiều máy, chờ duyệt nhiều ngày. | Gói `agent-framework-azure-cosmos`. |
| Superstep | Khi nào lưu | Biết workflow chạy lại từ đâu. | Checkpoint được lưu cuối mỗi **superstep** (khi mọi nút trong bước đã xong). |
| Resume | Chạy tiếp | Server khởi động lại giữa chừng. | `workflow.run(checkpoint_id=..., stream=True)`; ID của executor/agent phải giữ nguyên khi dựng lại workflow. |
| Chống chạy mãi | Giới hạn | Vòng viết ↔ chấm không bao giờ đạt. | `max_rounds`, `max_iterations`, `max_round_count`, `max_stall_count`, termination condition bằng **marker chặt** (vd `PASS`, không so `"ĐẠT" in text` vì khớp nhầm "CHƯA ĐẠT"). |

### 4.5 Tích hợp: hosting, YAML, A2A, migrate

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| Foundry **hosted agent** | Chạy code agent/workflow trên Foundry | Đưa workflow Agent Framework lên dịch vụ quản lý. | Hosted agent GA; gói hosting Python còn prerelease. Deploy bằng `azd ai agent init/run/deploy`. Checkpoint qua store của Foundry. |
| Declarative YAML | Workflow mô tả bằng YAML | Đội không code muốn đổi luồng. | Gói `agent-framework-declarative`; action như `InvokeAzureAgent`, `If`, `Foreach`, `Question`. |
| Workflow trên portal Foundry | Đã **retire 2026-12-01** | Có workflow cũ làm trên portal. | Chuyển sang Agent Framework (khuyên dùng), Logic Apps (nếu cần thiết kế kéo-thả), hoặc A2A (1 agent gọi 1 agent). YAML cũ vẫn chạy nếu deploy thành hosted agent. |
| Tool **A2A** (Foundry) | Agent gọi agent khác | Agent bán hàng gọi agent kho hàng của đội khác. | Thay cho **Connected Agents** (không có ở Foundry mới). A2A tool GA; chỉ text, không streaming. |
| `agent-framework-a2a` | A2A trong code *(beta)* | Gọi / mở agent qua giao thức A2A. | `A2AAgent(url=...)` để gọi; agent card ở `/.well-known/agent-card.json`. |
| Migrate từ AutoGen | Đổi tên mẫu | Code AutoGen cũ. | `RoundRobinGroupChat` → Sequential (hoặc Group chat round-robin); `MagenticOneGroupChat` → `MagenticBuilder`; `GraphFlow` → `WorkflowBuilder`; Swarm ≈ Handoff; SelectorGroupChat ≈ Group chat có `orchestrator_agent`. |

#### A2A vs workflow vs agent-as-tool: chọn theo "agent chạy ở đâu, ai quản lý"

| Cách | Nối nhau ra sao | Chọn khi |
|---|---|---|
| **Agent-as-tool** (`.as_tool()`) | Trong **cùng code/tiến trình**; agent chính gọi agent con như gọi hàm. | Cùng team, cùng app; một agent điều phối và tổng hợp. |
| **Multi-agent workflow** (Sequential/Concurrent/Handoff/WorkflowBuilder…) | Trong **cùng code**; thứ tự chạy vẽ sẵn. | Quy trình rõ bước, cần checkpoint, cần người duyệt. |
| **A2A** | Qua **mạng (HTTP/JSON-RPC)**; hai bên chỉ biết nhau qua **Agent Card**. | Agent của **đội khác / hệ thống khác / framework khác**, có **ranh giới bảo mật** riêng. |

Kết hợp hay gặp: bên trong đội dùng workflow hoặc agent-as-tool; **một bước** trong workflow gọi agent của đội khác qua A2A (vd workflow HR có bước gọi Payroll Agent của phòng Kế toán).

**Best practice A2A:**

1. **Chỉ dùng khi thật cần**: gọi qua mạng thì chậm hơn, dễ lỗi hơn, khó debug hơn. Cùng app thì dùng agent-as-tool hoặc workflow.
2. **Agent Card rõ ràng**: skill, input/output, URL, cách xác thực. **Không để secret trong card**; card chỉ ghi *cách* xác thực.
3. **Xác thực bằng Entra ID**: token scope `https://ai.azure.com/.default`, bên gọi cần role **Foundry Agent Consumer** (lab `03/18`). A2A của Foundry không nhận API key.
4. **Bên nhận tự kiểm tra quyền**: không tin bên gọi; tự xét ai đang gọi và được xem dữ liệu nào (vd dữ liệu lương).
5. **Xử lý theo trạng thái task**: `submitted` → `working` → `input-required` / `auth-required` → `completed` / `failed`. Bên gọi phải xử lý cả `input-required` và `failed`, không chỉ chờ `completed`.
6. **Chuẩn bị cho lúc bên kia sập**: đặt timeout, báo lỗi gọn, không để app crash.
7. **Trên Foundry**: dùng `A2ATool` + connection (thay Connected Agents). Giới hạn: chỉ text, không streaming.
8. **Mạng**: Foundry chạy trên cloud nên **không gọi được `localhost`**; remote agent phải có URL mà Foundry với tới được.

### 4.6 Quan sát (trace) nhiều agent

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `enable_instrumentation()` + OpenTelemetry | Span cho workflow | Tìm agent nào làm chậm hoặc làm sai. | Span: `invoke_workflow`, `executor.process {id}`, `edge_group.process`, `message.send` + span GenAI của từng agent. Span của nút nhận được **link** với nút gửi (không lồng). Mặc định không ghi nội dung nhạy cảm. Xem chương 09. |
| Chia sẻ ngữ cảnh | Agent thấy gì của nhau | Lo lắng agent này thấy dữ liệu tool của agent kia. | Các agent **không** dùng chung session. Group chat / Handoff phát lại message người dùng và agent, nhưng **lọc bỏ** tool call, kết quả tool, yêu cầu duyệt. |

## 5. ⚠️ Bẫy đề thi

### 5.1 Chọn cách làm

- Đề nói **"việc đơn giản, một lĩnh vực, vài tool"** → **1 agent + tool**, không chia nhiều agent.
- Đề nói **"quy trình nhiều bước có thứ tự"** → **Sequential**.
- Đề nói **"nhiều phân tích độc lập, giảm thời gian"** → **Concurrent** + aggregator có nhãn.
- Đề nói **"định tuyến theo loại yêu cầu, chuyên gia trả lời trực tiếp"** → **Handoff**.
- Đề nói **"một điều phối viên gọi trợ lý con như công cụ và tổng hợp"** → **Supervisor `.as_tool()`**.
- Đề nói **"viết và tự phản biện tới khi đạt"** → **Group chat** (generator ↔ critic) + max vòng + marker chặt.
- Đề nói **"việc mở, không biết trước các bước, cần lập và sửa kế hoạch"** → **Magentic**.
- Đề nói **"rẽ nhánh theo điều kiện, vòng lặp, kiểu dữ liệu rõ"** → **WorkflowBuilder** (switch-case, conditional edge).
- Đề nói **"phải có người duyệt trước khi agent thực hiện hành động"** → **tool approval** (`always_require`) hoặc **request info**.
- Đề nói **"workflow chạy nhiều giờ/ngày, server có thể khởi động lại"** → **checkpoint** (Cosmos/File) + resume bằng `checkpoint_id`.
- Đề nói **"agent của đội khác, chạy ở hệ thống khác"** → **A2A**.
- Đề nói **"các agent cùng một app, cùng team"** mà đáp án có A2A → thường là **bẫy**; chọn agent-as-tool hoặc workflow (A2A tốn thêm mạng, auth, độ trễ).
- Đề nói **"remote agent trả về cần thêm thông tin"** → task ở trạng thái **`input-required`**; bên gọi phải hỏi lại rồi gửi tiếp.

### 5.2 Chọn option

- Cách bật checkpoint **chung cho mọi builder** là truyền **`checkpoint_storage=`**. `with_checkpointing(...)` chỉ có ở Handoff / Group chat / Magentic; Sequential, Concurrent, WorkflowBuilder không có.
- Không có `run_stream`: dùng `workflow.run(..., stream=True)`.
- Sequential / Concurrent / Group chat **không tự** dừng hỏi người; Handoff thì có.
- **Connected Agents** không còn ở Foundry mới → A2A. **Workflow trên portal** đã retire → Agent Framework / Logic Apps.
- Custom group chat orchestrator phải tự đặt `max_rounds` và điều kiện dừng; giá trị của builder bị bỏ qua.
- Agent Framework là **async**: nhớ `await` / `asyncio.run`; dùng chung 1 credential + 1 chat client cho mọi agent.
- Đề nhắc Semantic Kernel / AutoGen riêng lẻ là ngữ cảnh cũ → Agent Framework.

### 5.3 Bẫy từ đề practice

- **Q36 — Điểm tin cậy cho mọi câu trả lời** (chi tiết ở chương 02). Cùng ý với mẫu generator ↔ critic: dùng **một model/agent riêng chấm** sau khi sinh, không để model tự đánh giá bằng lời.
- **P6-31 — Gộp findings của nhiều agent (security + code quality) thành báo cáo minh bạch cho Responsible AI review.** Đúng là **nhóm theo vị trí code + giữ attribution (agent nào nói gì) + chỉ ra chỗ đồng ý / mâu thuẫn**. Mồi: xếp theo timestamp (không thấy đồng ý hay mâu thuẫn) · nhóm theo severity (không gom finding cùng đoạn code) · thay bằng 1 bản tóm tắt confidence cao nhất (mất nguồn gốc).

## 6. Tình huống → chọn gì

| Chủ đề | Tình huống | Chọn gì | Vì sao |
|---|---|---|---|
| Thiết kế | Bot trả lời FAQ nội bộ, có 3 tool tra cứu. | **1 agent + 3 tool**. | Một lĩnh vực; chia nhiều agent chỉ thêm chậm và đắt. |
| Pipeline | Tạo bài blog: nghiên cứu → viết → biên tập, biên tập viên người thật duyệt cuối. | **Sequential** + `with_request_info(agents=["editor"])`. | Bước sau cần kết quả bước trước; dừng cho người duyệt. |
| Song song | Đánh giá 1 hợp đồng dưới góc pháp lý, tài chính, kỹ thuật trong thời gian ngắn. | **Concurrent** + aggregator gắn nhãn. | 3 góc nhìn độc lập, chạy cùng lúc. |
| Song song | Gộp findings của agent security và agent code quality thành báo cáo để người duyệt Responsible AI kiểm tra. | Nhóm theo **vị trí code** + giữ **attribution** + chỉ ra **đồng ý / mâu thuẫn**. | Người duyệt biết ai nói gì và so sánh được; gộp thành 1 bản tóm tắt thì mất nguồn gốc. |
| Định tuyến | Tổng đài: kỹ thuật, thanh toán, đổi trả; khách nói chuyện thẳng với chuyên gia. | **Handoff** từ triage. | Chuyển hẳn quyền; mặc định hỏi lại khách khi cần. |
| Định tuyến | Trợ lý chính cần dịch rồi tóm tắt, rồi tự trả lời khách. | **Supervisor `.as_tool()`**. | Agent chính giữ quyền và tổng hợp. |
| Chất lượng | Viết slogan tới khi người chấm cho `PASS`, tối đa 6 vòng. | **Group chat** generator ↔ critic, termination bằng marker `PASS`, `max_rounds=6`. | Có vòng cải thiện và điểm dừng rõ. |
| Việc mở | "Nghiên cứu thị trường và viết báo cáo so sánh đối thủ" không biết trước các bước. | **Magentic** + `enable_plan_review`. | Manager lập, theo dõi và sửa kế hoạch; người duyệt kế hoạch trước khi tốn tiền. |
| Luồng phức tạp | Phân loại yêu cầu rồi rẽ 3 nhánh, nhánh hoàn tiền > 5 triệu phải có người duyệt. | **WorkflowBuilder**: switch-case + conditional edge + `request_info`. | Không mẫu dựng sẵn nào vừa. |
| Tin cậy | Workflow duyệt khoản vay chờ người ký 2 ngày, server deploy lại giữa chừng. | **Checkpoint** (Cosmos) + resume bằng `checkpoint_id`; request đang chờ được lưu. | Không mất trạng thái, không chạy lại từ đầu. |
| An toàn | Agent có tool chuyển tiền. | `approval_mode="always_require"` trên tool đó. | Người phải duyệt trước mỗi lần gọi. |
| Tích hợp | Agent của bạn cần giao việc cho agent của đội khác, chạy ở hệ thống khác. | **A2A** (tool A2A trên Foundry hoặc `A2AAgent`). | Giao thức chuẩn agent ↔ agent. |
| Migrate | Công ty có workflow làm trên portal Foundry. | Viết lại bằng **Agent Framework** (deploy thành hosted agent), hoặc Logic Apps nếu cần kéo-thả. | Workflow portal đã retire 2026-12-01. |
| Debug | Workflow 5 agent chậm, không biết agent nào. | Bật OpenTelemetry (`enable_instrumentation`) → xem span `executor.process` trong App Insights. | Mỗi executor/agent có span riêng. |

## 7. Case study: ghép mọi thứ lại

**Case 1 — Ngân hàng xử lý hồ sơ vay**

1. Agent tiếp nhận (1 agent + tool OCR) — không chia nhỏ phần này.
2. **Concurrent**: 3 agent kiểm tra tín dụng, giấy tờ, gian lận chạy song song; aggregator gắn nhãn.
3. **WorkflowBuilder** switch-case: điểm cao → duyệt tự động; điểm thấp → từ chối; ở giữa → `request_info` cho chuyên viên.
4. **CosmosCheckpointStorage**: chuyên viên duyệt sau 2 ngày vẫn chạy tiếp được.
5. Tool giải ngân có `approval_mode="always_require"`.
6. Deploy thành **hosted agent** trên Foundry; trace bằng OpenTelemetry vào App Insights.

**Case 2 — Đội marketing tạo nội dung**

- **Magentic** cho nghiên cứu thị trường (việc mở) với plan review.
- **Sequential** viết → biên tập; **Group chat** viết ↔ chấm cho slogan, tối đa 6 vòng.
- Gọi agent pháp chế của đội khác qua **A2A** để kiểm tra nội dung.

## 8. Lab nào học gì

| Lab | Học gì |
|---|---|
| `05/01` | `SequentialBuilder`: pipeline researcher → writer → reviewer. |
| `05/02` | `ConcurrentBuilder` + aggregator gắn nhãn nguồn. |
| `05/03` | `HandoffBuilder`: triage chuyển cho chuyên gia. |
| `05/04` | Supervisor `agent.as_tool()`. |
| `05/04b` | `MagenticBuilder`: manager lập kế hoạch nhiều vòng. |
| `05/05` | `GroupChatBuilder`: generator ↔ critic, dừng bằng marker chặt. |
| `05/06` | `WorkflowBuilder`: Executor + edge, vòng lặp có giới hạn. |

Chương: [◀ 04](../04_agent_conversation_management/_REVIEW.md) [06 ▶](../06_rag_and_foundry_iq_grounding/_REVIEW.md)

> Tài liệu ôn tập — không phải nguồn chính thức; luôn đối chiếu Microsoft Learn 2026 (API orchestration đổi thường xuyên). Nguồn chính: learn.microsoft.com/agent-framework (workflows/orchestrations, human-in-the-loop, checkpoints, edges, declarative, observability, hosting/foundry-hosted-agent, a2a, migration-guide/from-autogen), azure/foundry/agents (concepts/workflow, tools/agent-to-agent), azure/architecture ai-agent-design-patterns. Tên API đã đối chiếu với gói `agent-framework-core` 1.26 / `agent-framework-orchestrations` đang cài.
