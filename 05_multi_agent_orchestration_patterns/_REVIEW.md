# Review 05 · Multi-Agent Orchestration Patterns

> Microsoft Agent Framework: sequential pipeline, concurrent fan-out/fan-in, handoff routing, supervisor agent-as-tool, group chat / reflection loop. Ôn nhanh + bẫy thi.

`Agent Framework` `Sequential` `Concurrent` `Handoff` `Supervisor` `Magentic` `Reflection`

## 1. Tóm tắt

- **Nền chung:** Microsoft Agent Framework (code-first, async, Python ≥ 3.10/3.11). Hợp nhất **AutoGen (orchestration) + Semantic Kernel (workflow)**. Mỗi pattern = tạo vài `Agent(client=FoundryChatClient(...))` rồi ghép.
- **Sequential:** output bước này là input bước sau (Researcher → Writer → Reviewer). Tuyến tính, dễ suy luận.
- **Concurrent (fan-out/fan-in):** chạy N agent SONG SONG (`ConcurrentBuilder`) rồi aggregator tổng hợp — nhớ **gắn nhãn nguồn** (`executor_id`) khi fan-in. Giảm latency.
- **Handoff:** router/triage đọc intent rồi **trao quyền** cho agent chuyên gia phù hợp — định tuyến động.
- **Supervisor (agent-as-tool):** supervisor coi agent con như **tool** (`.as_tool()`), tự quyết gọi cái nào, kiểm soát **tập trung**.
- **Magentic (`MagenticBuilder`):** một **manager agent** lập kế hoạch (task ledger: facts + plan) rồi điều phối nhiều **participant** qua **nhiều vòng**, theo dõi tiến độ tới khi xong — hợp task **mở/phức tạp, không biết trước số bước**.
- **Group chat / Reflection:** `GroupChatBuilder` điều phối lượt nói Generator ↔ Critic, có `max_rounds`; điều kiện dừng dùng **marker chặt** (vd `PASS`), tránh so khớp lỏng kiểu `"ĐẠT" in ...` (khớp nhầm "CHƯA ĐẠT").
- **Dựng sẵn:** cài `agent-framework-orchestrations` để dùng `SequentialBuilder` / `ConcurrentBuilder` / `HandoffBuilder` / `MagenticBuilder` / `GroupChatBuilder` (`.build()` → `Workflow`, `await wf.run(task)` → `.get_outputs()`); **WorkflowBuilder** cho graph `Executor` + edges tuỳ biến. Các lab 05 giờ dùng builder thật, bản ghép tay giữ trong comment để đối chiếu.

## 2. Cú pháp cần nhớ

```python
# Mẫu chung: credential + chat_client tạo MỘT LẦN, dùng chung cho mọi agent
from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from agent_framework.orchestrations import (
    SequentialBuilder, ConcurrentBuilder, HandoffBuilder, GroupChatBuilder, MagenticBuilder)   # gói agent-framework-orchestrations
with DefaultAzureCredential() as cred:
    client = FoundryChatClient(project_endpoint=ep, model=MODEL, credential=cred)
    researcher = Agent(client=client, name="researcher", instructions="...")   # tái dùng client

# (1) Sequential — builder tự nối output trước -> input sau
wf = SequentialBuilder(participants=[researcher, writer, reviewer]).build()
result = await wf.run(topic); print(result.get_outputs())

# (2) Concurrent — fan-out song song + fan-in GẮN NHÃN nguồn
def agg(responses):   # responses: list[AgentExecutorResponse]
    return "\n".join(f"== {r.executor_id} ==\n{r.agent_response.text}" for r in responses)
wf = ConcurrentBuilder(participants=[marketing, technical, risk]).with_aggregator(agg).build()

# (3) Handoff — handoff THẬT (framework tự sinh handoff tool cho start agent)
wf = (HandoffBuilder(participants=[triage, tech, billing])
      .with_start_agent(triage).add_handoff(triage, [tech, billing]).build())

# (4) Supervisor — agent con thành TOOL của supervisor (.as_tool)
translate_tool = translator.as_tool(name="translate", description="...", arg_name="text")
supervisor = Agent(client=client, name="supervisor", tools=[translate_tool], instructions="...")

# (5) Group chat / reflection — bounded rounds; dừng bằng MARKER chặt, KHÔNG 'ĐẠT' in ...
wf = GroupChatBuilder(participants=[generator, critic]).with_max_rounds(6).build()

# (6) Magentic — manager agent lập kế hoạch + điều phối participant qua NHIỀU VÒNG (xem lab 04b)
wf = MagenticBuilder(participants=[translator, summarizer],
                     manager_agent=manager, max_round_count=5).build()

# (phức tạp) WorkflowBuilder: Executor + @handler + ctx.send_message() -> graph fan-out/loop/điều kiện (xem lab 06)
```

## 3. Dễ nhầm với service khác

| Cặp dễ nhầm | Phân biệt |
|---|---|
| Handoff vs Supervisor (agent-as-tool) | Handoff = **trao TOÀN BỘ quyền** cho agent kế tiếp, agent đích trực tiếp trả lời user (điều khiển **phi tập trung**). Supervisor = agent con chỉ là **tool**, supervisor giữ quyền và **tổng hợp** (điều khiển **tập trung**). Đề "một agent điều phối và gộp kết quả" → supervisor; "chuyển hẳn cho chuyên gia theo intent" → handoff. |
| Magentic vs Supervisor (agent-as-tool) | Cả hai đều có "một bộ não điều phối", nhưng khác nhau ở **planning** và **cách gọi agent con**. **Supervisor**: agent con là **tool** (`.as_tool()`) của **một** agent; LLM của supervisor tự quyết gọi tool nào trong **vòng tool-calling** của chính nó — planning **ngầm**, hợp task **rõ ràng** chia thành tool rời rạc, kiểm soát chặt. **Magentic**: có **manager agent** riêng lập **kế hoạch tường minh** (task ledger: facts + plan), điều phối các **participant độc lập** (agent, không phải tool) qua **nhiều vòng**, theo dõi tiến độ, **lập lại kế hoạch** và phát hiện bế tắc (`max_stall_count`) tới khi xong — hợp task **mở/phức tạp, không biết trước số bước**. Đề "điều phối viên gọi trợ lý con như công cụ, task rõ ràng" → **Supervisor**; "tự lập & điều chỉnh kế hoạch nhiều bước cho bài toán mở" → **Magentic**. |
| Sequential vs Concurrent | Sequential = output trước là input sau, có **phụ thuộc**, chậm hơn. Concurrent = các nhánh **độc lập** (`ConcurrentBuilder`), nhanh hơn, cần aggregator fan-in (có nhãn nguồn). Đề "giảm latency, nhiều góc nhìn độc lập" → concurrent; "quy trình có thứ tự" → sequential. |
| WorkflowBuilder vs ChatAgent/Agent | `Agent` = một agent gọi `.run()`. **WorkflowBuilder** = graph các `Executor` nối bằng edge (`@handler`, `ctx.send_message()`) cho luồng có fan-out/loop/điều kiện. Đề "điều phối phức tạp, nhiều nhánh/vòng, graph" → WorkflowBuilder. |
| Reflection vs single call | Reflection = vòng lặp Generator/Critic để tự cải thiện, **tốn token hơn** nhưng chất lượng cao. Đề "chất lượng cao, tự rà soát" → reflection; nhớ phải có **điều kiện dừng** (tiêu chí hoặc max vòng). |
| Agent Framework orchestration vs Foundry Connected Agents | Agent Framework = điều phối **code-first** (trong code bạn). Foundry cũng có cơ chế agent gọi agent (A2A/connected) ở phía service (chương 03). Đề "điều phối bằng code, portable" → Agent Framework. |

## 4. Exam tips & bẫy

- Đề nói **"quy trình nhiều bước có thứ tự, bước sau cần kết quả bước trước"** → **Sequential**.
- Đề nói **"nhiều phân tích độc lập, giảm thời gian"** → **Concurrent fan-out/fan-in** (`ConcurrentBuilder` + aggregator có nhãn).
- Đề nói **"định tuyến theo intent/loại yêu cầu"** → **Handoff** (router → specialist).
- Đề nói **"một điều phối viên kiểm soát, gọi trợ lý con như công cụ"** → **Supervisor agent-as-tool** (`.as_tool()`).
- Đề nói **"manager tự lập kế hoạch và điều phối nhiều agent qua nhiều vòng cho task mở/phức tạp"** → **Magentic** (`MagenticBuilder`, có `manager_agent`); KHÁC Supervisor (agent con là *tool*, planning ngầm) và Group chat (lượt nói luân phiên, KHÔNG có manager lập kế hoạch).
- Đề nói **"tự phản biện, cải thiện tới khi đạt"** → **Reflection/Group chat**; luôn có điều kiện dừng kẻo lặp vô hạn.
- Đề nói **"graph nhiều nhánh/vòng, điều kiện phức tạp"** → **WorkflowBuilder** (Executor + edges), không phải chuỗi `await` phẳng.
- Agent Framework là **async** — nhớ `await`/`asyncio.run`; **tái dùng 1 credential + 1 chat_client** cho mọi agent (tạo lại mỗi agent là lãng phí), dọn qua `with`.
- Semantic Kernel + AutoGen đã **hợp nhất** → đề nhắc riêng SK/AutoGen là ngữ cảnh cũ.

Chương: [◀ 04](../04_agent_conversation_management/_REVIEW.md) [06 ▶](../06_rag_and_foundry_iq_grounding/_REVIEW.md)

> Tài liệu ôn tập — không phải nguồn chính thức; luôn đối chiếu Microsoft Learn 2026 (API orchestration đổi thường xuyên).
