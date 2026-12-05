# Review 04 · Agent Conversation Management

> Quản lý trạng thái hội thoại: stateless thủ công vs Conversations/threads server vs previous_response_id vs Agent Framework thread vs memory provider + context compaction. Ôn nhanh + bẫy thi.

`Conversation state` `Threads` `previous_response_id` `Memory`

## 1. Tóm tắt

- **5 cách giữ ngữ cảnh**, từ nhẹ client đến bền server: (1) tự quản `messages[]` stateless; (2) **Conversations API** server-managed; (3) **previous_response_id** (Responses chaining); (4) **Agent Framework session** (AgentSession + history provider); (5) **memory provider** + context compaction.
- **Stateless (04/01):** client giữ TOÀN BỘ lịch sử, phải **gửi lại mỗi lượt** → tốn token khi dài; cần tự `trim`/nén.
- **Conversations API (04/02):** tạo `conversations.create()`, add message, rồi `responses.create(conversation=conv.id)` — server **tự nhớ**, khỏi gửi lại lịch sử. (Thay cho Threads/Runs của Assistants cũ.)
- **previous_response_id (04/03):** nối lượt chỉ bằng id của response trước — **state nhẹ server-side**, không cần tạo conversation object. Bỏ tham số này → model không nhớ.
- **Agent Framework session (04/04):** `AgentSession` (định danh phiên) + `FileHistoryProvider` (context provider TỰ lưu/nạp lịch sử ra file theo session_id) — không serialize/nhồi prompt tay. (Thay `ChatHistory` của Semantic Kernel.)
- **Memory (04/05):** `FileMemoryProvider` tự trích/recall fact theo user (Foundry-managed: `FoundryMemoryProvider`); **context compaction** dựng sẵn `ContextWindowCompactionStrategy` gắn vào Agent (tự nén khi dài).

## 2. Cú pháp cần nhớ

```python
# (1) Stateless — client tự giữ & gửi lại toàn bộ:
messages = [{"role":"system","content":"..."}]
messages.append({"role":"user","content":q})
messages = trim_history(messages)                       # giữ system + N lượt gần nhất
r = client.chat.completions.create(model=dep, messages=messages)
messages.append({"role":"assistant","content":r.choices[0].message.content})

# (2) Conversations API — server giữ lịch sử:
conv = oai.conversations.create()
oai.conversations.items.create(conversation_id=conv.id,
    items=[{"type":"message","role":"user","content":q}])
resp = oai.responses.create(model=dep, conversation=conv.id)   # khỏi gửi lại
oai.conversations.delete(conversation_id=conv.id)

# (3) previous_response_id — state nhẹ, không cần conversation object:
r1 = client.responses.create(model=dep, input="...")
r2 = client.responses.create(model=dep, input="...",
                             previous_response_id=r1.id)  # bỏ -> KHÔNG nhớ

# (4) Agent Framework — AgentSession + FileHistoryProvider (framework tự lưu/nạp):
agent = Agent(client=cc, instructions="...", context_providers=[FileHistoryProvider(dir)])
await agent.run(q, session=AgentSession(session_id="user-1"))   # tự lưu theo session_id
# phiên sau (cùng session_id): lịch sử TỰ nạp lại, khỏi serialize/nhồi prompt

# (5) Memory + compaction (dựng sẵn):
memory = FileMemoryProvider(store=FileSystemAgentFileStore(dir))      # tự nhớ/recall fact user
agent = Agent(client=cc, context_providers=[memory],
              compaction_strategy=ContextWindowCompactionStrategy(    # tự nén khi hội thoại dài
                  max_context_window_tokens=8000, max_output_tokens=1000))
```

## 3. Dễ nhầm với service khác

| Cặp dễ nhầm | Phân biệt |
|---|---|
| previous_response_id vs Conversations API | `previous_response_id` = nối **chuỗi tuyến tính** bằng id, không có object quản lý. Conversations = **object** (`conv.id`) chứa nhiều item, add message độc lập, query/xoá được. Đề "quản lý phiên nhiều message, nhiều người/kênh" → Conversations. |
| previous_response_id vs manual history (stateless) | Chaining = server giữ, chỉ gửi **input mới**. Manual = client gửi **cả messages[]** mỗi lượt (tốn token, nhưng toàn quyền kiểm soát/cắt). Đề "giảm token, khỏi gửi lại lịch sử" → previous_response_id. |
| Conversations (Responses) vs Threads/Runs (Assistants cũ) | Assistants API dùng Threads + Runs (queued→in_progress→completed). Chuẩn mới hợp nhất về **Conversations + Responses**. Đề nhắc `runs.create`/poll run = ngữ cảnh API cũ. |
| Memory vs context compaction | Memory = **kiến thức bền** theo user, chọn lọc, dùng lại nhiều phiên (fact/preference). Compaction = **nén lịch sử hội thoại hiện tại** thành tóm tắt để vừa context window. Khác mục đích: nhớ lâu vs gói gọn. |
| Agent Framework session vs Foundry Conversations | Session Agent Framework = state **code-first**, provider lưu local (`FileHistoryProvider`) tự quản phía bạn. Conversations = state do **Foundry server** giữ. Đề "portable, lưu file, resume offline" → Agent Framework session. |

## 4. Exam tips & bẫy

- Đề nói **"không gửi lại toàn bộ lịch sử, state nhẹ"** → **previous_response_id** (Responses chaining).
- Đề nói **"server giữ phiên, nhiều message, xoá/quản lý được"** → **Conversations API**.
- Đề nói **"toàn quyền kiểm soát ngữ cảnh / cắt-nén tay"** → **stateless messages[]**.
- Đề nói **"nhớ sở thích người dùng qua nhiều phiên"** → **memory provider**, KHÔNG phải fine-tune.
- Đề nói **"hội thoại quá dài, vượt context"** → **context compaction** (tóm tắt) hoặc trim, không phải tăng model.
- `chat.completions` KHÔNG có `previous_response_id` — muốn nhớ phải tự gửi lại `messages` hoặc dùng Conversations.
- Stateless: luôn giữ **system message** khi trim; chỉ cắt các lượt user/assistant cũ.
- Bỏ `previous_response_id`/`conversation` = model mất trí nhớ lượt trước (lỗi logic, không phải lỗi quyền).

### Bẫy từ đề practice (xem `review_questions/REVIEW_QUESTIONS.md`)

- **Bộ nhớ dài hạn phải "scalable" và "semantic".** Đề nói agent cần nhớ qua rất nhiều phiên, nhồi cả lịch sử thì vượt context window. Đáp án dễ nhầm là "định kỳ tóm tắt thành một đoạn văn bản rồi chèn đầu mỗi phiên". Sai, vì đoạn tóm tắt đó vẫn **dài dần theo thời gian** và cuối cùng vẫn vượt context. Đáp án đúng là **lưu tóm tắt các lần trao đổi vào vector index, mỗi phiên chỉ lấy top-K đoạn liên quan nhất**. Như vậy phần chèn vào prompt luôn có kích thước cố định, dù lịch sử dài bao nhiêu. Lấy toàn bộ lịch sử thô từ SQL thì tốn token; tăng context window chỉ đẩy vấn đề ra xa hơn và đắt hơn.

Chương: [◀ 03](../03_build_and_deploy_agents/_REVIEW.md) [05 ▶](../05_multi_agent_orchestration_patterns/_REVIEW.md)

> Tài liệu ôn tập — không phải nguồn chính thức; luôn đối chiếu Microsoft Learn 2026 (API conversation/memory đổi thường xuyên).
