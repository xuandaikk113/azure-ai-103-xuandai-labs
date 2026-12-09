# Review 04 · Agent Conversation Management

> Quản lý trạng thái hội thoại: stateless thủ công vs Conversations API vs previous_response_id vs Agent Framework session; `store`, retention, compaction, prompt caching; bộ nhớ dài hạn (Foundry Memory, memory provider); thiết kế nhiều người dùng. Ôn nhanh + bẫy thi + case study.

`Conversation state` `Conversations API` `previous_response_id` `Memory` `Compaction`

> Từ viết tắt: xem bảng chung ở [GLOSSARY.md › Từ viết tắt](../GLOSSARY.md#từ-viết-tắt).

## 1. Tóm tắt

- **5 cách giữ ngữ cảnh**, từ nhẹ client đến bền server: (1) tự quản `messages[]` stateless; (2) **Conversations API** server-managed; (3) **previous_response_id** (Responses chaining); (4) **Agent Framework session** (AgentSession + history provider); (5) **memory** dài hạn + context compaction.
- **Stateless (04/01):** client giữ TOÀN BỘ lịch sử, phải **gửi lại mỗi lượt** → tốn token khi dài; cần tự `trim`/nén, luôn giữ system message và chừa chỗ cho output.
- **Conversations API (04/02):** tạo `conversations.create()`, add message, rồi `responses.create(conversation=conv.id)` — server **tự nhớ**, khỏi gửi lại lịch sử. Conversation là object **bền**, có id, dùng lại được qua nhiều phiên. (Thay cho Threads/Runs của Assistants cũ.)
- **previous_response_id (04/03):** nối lượt chỉ bằng id của response trước — **state nhẹ server-side**, không cần tạo conversation object. Bỏ tham số này → model không nhớ. Cần `store=True` (mặc định).
- **`store`:** mặc định **True** (server lưu response). `store=False` = không lưu gì ở server (hợp với zero data retention), nhưng khi đó **không dùng được `previous_response_id`**: phải tự gửi lại các output item.
- **Lưu bao lâu:** response của Responses API giữ **30 ngày**; conversation của Agent Service (basic setup) giữ **60 ngày** rồi tự xoá (standard setup: trong Cosmos DB của bạn, chỉnh được TTL).
- **Agent Framework session (04/04):** `AgentSession` (định danh phiên) + `FileHistoryProvider` (context provider TỰ lưu/nạp lịch sử ra file theo session_id) — không serialize/nhồi prompt tay. (Thay `ChatHistory` của Semantic Kernel.)
- **Memory (04/05):** `FileMemoryProvider` tự trích/recall fact theo `scope` (vd theo user); bản do Foundry quản lý: **Foundry Memory** *(preview)* / `FoundryMemoryProvider`. **Context compaction** (`ContextWindowCompactionStrategy`…) tự nén khi dài — **chỉ có tác dụng khi lịch sử do client giữ** (`store=False`).

### Ngắn hạn vs dài hạn

```
NGẮN HẠN (trong 1 cuộc trò chuyện)          DÀI HẠN (qua nhiều cuộc trò chuyện)
  messages[] / conversation / response id       Memory: sở thích, fact, tóm tắt chủ đề cũ
  → quá dài thì trim / compaction                → lấy ra phần liên quan (vector + top-K), theo scope = user
```

## 2. Cú pháp cần nhớ

### 2.1 Stateless: client tự giữ và gửi lại toàn bộ

```python
messages = [{"role":"system","content":"..."}]
messages.append({"role":"user","content":q})
messages = trim_history(messages)
r = client.chat.completions.create(model=dep, messages=messages)
messages.append({"role":"assistant","content":r.choices[0].message.content})
```

- `trim_history`: giữ **system** + N lượt gần nhất.

### 2.2 Conversations API: server giữ lịch sử

```python
conv = oai.conversations.create()
oai.conversations.items.create(conversation_id=conv.id,
    items=[{"type":"message","role":"user","content":q}])
resp = oai.responses.create(model=dep, conversation=conv.id)
oai.conversations.delete(conversation_id=conv.id)
```

- `conversation=conv.id`: **khỏi gửi lại** lịch sử, server tự nạp.

### 2.3 previous_response_id: state nhẹ, không cần conversation object

```python
r1 = client.responses.create(model=dep, input="...")
r2 = client.responses.create(model=dep, input="...",
                             previous_response_id=r1.id)
```

- Bỏ `previous_response_id` → model **KHÔNG nhớ** lượt trước.

### 2.4 store=False (zero data retention): server không lưu, tự nối output item

```python
r1 = client.responses.create(model=dep, input=items, store=False,
                             include=["reasoning.encrypted_content"])
items += r1.output
```

- `include=["reasoning.encrypted_content"]`: giữ phần suy luận đã **mã hoá** để gửi lại lượt sau.
- `items += r1.output`: tự nối output vào input; **KHÔNG** dùng `previous_response_id` ở đây.

### 2.5 Compaction của chính Responses API

```python
client.responses.create(..., context_management=[{"type": "compaction", "compact_threshold": 200000}])
compacted = client.responses.compact(model=dep, previous_response_id=r2.id)
```

- `context_management`: tự nén khi vượt `compact_threshold`.
- `responses.compact(...)`: hoặc **gọi tay** để nén.

### 2.6 Agent Framework: AgentSession + FileHistoryProvider (framework tự lưu/nạp)

```python
agent = Agent(client=cc, instructions="...", context_providers=[FileHistoryProvider(dir)],
              default_options={"store": False})
await agent.run(q, session=AgentSession(session_id="user-1"))
session_state = session.to_dict(); AgentSession.from_dict(session_state)
```

- `default_options={"store": False}`: **client** giữ lịch sử, server không.
- `session=AgentSession(session_id=...)`: tự lưu lịch sử theo `session_id`.
- `to_dict()` / `from_dict()`: lưu / khôi phục session.

### 2.7 Memory + compaction (dựng sẵn)

```python
memory = FileMemoryProvider(store=FileSystemAgentFileStore(dir), scope="user-1")
agent = Agent(client=cc, context_providers=[memory],
              compaction_strategy=ContextWindowCompactionStrategy(
                  max_context_window_tokens=8000, max_output_tokens=1000),
              default_options={"store": False})
```

- `scope="user-1"`: memory chia theo **USER**.
- `ContextWindowCompactionStrategy`: tự nén khi hội thoại dài.
- Compaction **chỉ chạy khi client giữ lịch sử** (`store: False`).

### 2.8 Foundry Memory (preview) gắn vào prompt agent

```python
MemorySearchPreviewTool(memory_store_name="store", scope="{{$userId}}", update_delay=1)
```

## 3. Dễ nhầm với service khác

| Cặp dễ nhầm | Phân biệt |
|---|---|
| previous_response_id vs Conversations API | `previous_response_id` = nối **chuỗi tuyến tính** bằng id, không có object quản lý. Conversations = **object** (`conv.id`) chứa nhiều item, add message độc lập, query/xoá được. Đề "quản lý phiên nhiều message, nhiều người/kênh" → Conversations. |
| previous_response_id vs manual history (stateless) | Chaining = server giữ, chỉ gửi **input mới**. Manual = client gửi **cả messages[]** mỗi lượt (tốn token, nhưng toàn quyền kiểm soát/cắt). Đề "giảm token, khỏi gửi lại lịch sử" → previous_response_id. |
| `store=True` vs `store=False` | True (mặc định): server lưu response, dùng được `previous_response_id`, background mode. False: server **không** lưu (hợp zero data retention), app phải tự gửi lại output item; nên kèm `include=["reasoning.encrypted_content"]` để giữ phần suy luận của model reasoning. |
| Conversations (Responses) vs Threads/Runs (Assistants cũ) | Assistants API dùng Threads + Runs (queued→in_progress→completed). Chuẩn mới hợp nhất về **Conversations + Responses**. Đề nhắc `runs.create`/poll run = ngữ cảnh API cũ. |
| Memory vs context compaction | Memory = **kiến thức bền** theo user, chọn lọc, dùng lại nhiều phiên (fact/preference). Compaction = **nén lịch sử hội thoại hiện tại** thành tóm tắt để vừa context window. Khác mục đích: nhớ lâu vs gói gọn. |
| Compaction của Agent Framework vs compaction của Responses API | Agent Framework compaction chạy **ở phía client**, chỉ khi app giữ lịch sử (`store=False`); với Foundry agent hay Responses có `store=True` thì **không có tác dụng**. Responses API có compaction **phía server** (`context_management` / `responses.compact`), tạo một item nén đã mã hoá. |
| Memory vs Foundry IQ vs File Search | Memory = điều **riêng của từng người dùng** học được qua hội thoại. Foundry IQ = **kiến thức chung của tổ chức** đã được tuyển chọn. File Search = **tài liệu người dùng đưa vào**. |
| Agent Framework session vs Foundry Conversations | Session Agent Framework = state **code-first**, provider lưu local (`FileHistoryProvider`) tự quản phía bạn. Conversations = state do **Foundry server** giữ. Đề "portable, lưu file, resume offline" → Agent Framework session. Không trộn hai kiểu trong cùng một agent. |
| Prompt caching vs memory | Prompt caching = **giảm giá và giảm độ trễ** khi phần đầu prompt giống hệt lần trước (≥1.024 token). Không làm model "nhớ" thêm gì. |

## 4. Từng chủ đề

### 4.1 Responses API: `store`, response id, retention

| Source (param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `previous_response_id` | Nối lượt bằng id | Chatbot đơn giản, mỗi lượt chỉ gửi câu mới. | Cần response trước được **lưu** (`store=True`, mặc định). Response giữ **30 ngày**, xoá được bằng id. |
| `store=False` | Không lưu phía server | Bệnh viện yêu cầu không để dữ liệu hội thoại nằm lại trên dịch vụ. | App tự giữ và gửi lại các output item. **Không** dùng `previous_response_id` với response không lưu. **Background mode** cũng cần `store=True`. |
| `include=["reasoning.encrypted_content"]` | Suy luận đã mã hoá | Dùng model reasoning ở chế độ không lưu, vẫn muốn lượt sau "nhớ" cách nó đã suy luận. | Phần suy luận trả về dạng mã hoá; app giữ an toàn và gửi lại đúng thứ tự trong `input`. Chỉ gửi lại tin nhắn thì mất phần suy luận. |
| `truncation` | `auto` / `disabled` | Hội thoại rất dài có thể vượt context window. | `disabled`: vượt thì lỗi. `auto`: bỏ bớt item cũ để vừa. Với conversation của Agent Service, khi vượt context thì model tự dùng **một phần** hội thoại (conversation không bị cắt). |
| `context_management` / `responses.compact()` | Compaction phía server | Agent chạy hàng trăm lượt tool, context phình rất to. | Vượt `compact_threshold` thì tự nén thành một **item nén đã mã hoá** (không đọc được). Chạy được cả khi `store=False`. Dùng `previous_response_id` thì **đừng tự cắt** item. |

### 4.2 Conversations API (Foundry Agent Service)

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `conversations.create(items=..., metadata=...)` | Object hội thoại bền | Khách quay lại ngày hôm sau và tiếp tục đúng cuộc trò chuyện cũ. | Có `id` dùng lại qua nhiều phiên; `metadata` tối đa 16 cặp key-value (vd lưu user id, kênh). |
| `conversations.items.create` / xoá item | Thêm hoặc xoá item | Thêm ghi chú hệ thống vào giữa hội thoại; xoá một tin nhắn có dữ liệu nhạy cảm. | Conversation lưu **item** (tin nhắn, tool call, tool output), không chỉ tin nhắn chat. Agent trả lời xong thì output tự được thêm vào conversation. |
| `responses.create(conversation=conv.id)` qua `get_openai_client(agent_name=...)` | Gọi agent trên conversation | Agent trả lời dựa trên toàn bộ lịch sử. | Mọi item của conversation được đưa vào trước input. |
| Thêm **critique prompt** vào **cùng** conversation | Reflection / self-critique | Agent tóm tắt sự cố đôi khi bỏ sót nguyên nhân khác, có giả định không có căn cứ; cần sửa mỗi bản **1 lần** và **giữ bản đầu làm ngữ cảnh**. | Gửi thêm prompt phê bình vào **cùng** conversation rồi sinh **thêm 1 response**: bản đầu vẫn nằm trong lịch sử. Mở **conversation mới** thì mất bản đầu. **Retry** chỉ dành cho lỗi tạm thời, không sửa chất lượng. Xin **JSON plan** rồi chạy plan là đổi luồng việc, không phải phê bình bản đã có. |
| Retention | Basic 60 ngày / Standard chỉnh được | Công ty phải giữ hội thoại 1 năm để kiểm toán, hoặc phải xoá sau 7 ngày. | **Basic:** Microsoft giữ 60 ngày rồi tự xoá (hết hạn thì trả **404**). **Standard:** nằm trong Cosmos DB của bạn (container `run-state-v1`), TTL mặc định 60 ngày, **chỉnh được**. Đã xoá thì không khôi phục được. |

### 4.3 Context window: cắt, nén, cache

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| Trim thủ công (tiktoken) | Cắt lượt cũ | App Chat Completions bị lỗi vì hội thoại quá dài. | Mẫu của Microsoft: xoá từ phần tử **index 1** (giữ system message ở index 0) tới khi `token hội thoại + max_response_tokens` nhỏ hơn giới hạn, tức là **chừa chỗ cho output**. Nhược điểm: model quên dần phần đầu. |
| Sliding window / tóm tắt | Giữ N lượt gần nhất, tóm tắt phần cũ | Trợ lý hỗ trợ kỹ thuật có phiên dài cả giờ. | Thứ tự ưu tiên khi cắt: system prompt (không bao giờ cắt) → bản tóm tắt → kết quả tool → lượt quan trọng → lượt cũ. Tool result thường rất dài: cắt bớt chỉ còn field cần. |
| Agent Framework `compaction_strategy` | `ToolResultCompactionStrategy`, `SummarizationStrategy`, `SlidingWindowStrategy`, `TruncationStrategy`, `TokenBudgetComposedStrategy`, `ContextWindowCompactionStrategy` | Agent code-first cần tự nén mà không viết code cắt tay. | Chỉ chạy khi **client giữ lịch sử** (`store=False`). Luôn giữ system message; tool call và kết quả của nó được giữ hoặc bỏ **cùng nhau**. Nên dùng cách nhẹ trước: nén tool result → tóm tắt → sliding window → cắt cứng. |
| Prompt caching | Giảm giá phần đầu prompt giống nhau | Mỗi lượt đều gửi lại system prompt dài 3.000 token. | Cần ≥ **1.024 token** đầu **giống hệt**; khác 1 ký tự là trượt cache. Đặt phần cố định ở **đầu**, phần thay đổi ở **cuối**, giữ hội thoại **chỉ thêm vào cuối** (cắt đầu là phá cache). Xem `cached_tokens` trong `usage`. |
| RAG thay vì nhồi | Không nhét tài liệu vào system message | Nhét cả cuốn sổ tay 200 trang vào system prompt. | Dùng embedding / Foundry IQ để lấy đúng đoạn liên quan khi hỏi (chương 06). |

### 4.4 Bộ nhớ dài hạn: Foundry Memory *(preview)*

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `project.beta.memory_stores.create(...)` | Memory store | Trợ lý mua sắm nhớ khách bị dị ứng đậu phộng và thích hàng hữu cơ. | Cần deployment **chat model** và **embedding model**. Khuyên **mỗi agent một memory store**. Cách hoạt động: LLM **trích** fact → **gộp** trùng, giải quyết mâu thuẫn → **tìm** khi cần. |
| 3 loại memory | User profile / Chat summary / Procedural | Nhớ sở thích (profile), nhớ đã bàn chủ đề gì tuần trước (summary), nhớ cách làm một việc lặp lại (procedural). | **User profile** (tĩnh) nạp **đầu** cuộc trò chuyện; **chat summary** tìm **mỗi lượt**; **procedural** khi gặp việc quen. Bật sẵn cả ba. |
| `MemorySearchPreviewTool(scope="{{$userId}}", update_delay=...)` | Gắn memory vào prompt agent | Mỗi khách có bộ nhớ riêng, không lẫn với khách khác. | `{{$userId}}` lấy từ header `x-memory-user-id` hoặc từ danh tính Entra của người gọi. Agent trả lời xong thì memory tự cập nhật sau `update_delay` giây không có hoạt động. Người dùng nói "nhớ X" / "quên X" thì có hiệu lực ngay. |
| `search_memories`, `begin_update_memories` | API cấp thấp | App tự quyết lúc nào đọc/ghi memory. | Phải truyền `scope` **tự tay**. |
| `delete_scope`, `default_ttl_seconds`, `user_profile_details` | Quyền riêng tư | Khách yêu cầu xoá toàn bộ dữ liệu về mình (GDPR). | `delete_scope` xoá memory của một người. TTL tự hết hạn (`0` = không bao giờ). `user_profile_details` dặn không lưu dữ liệu nhạy cảm. |
| Giới hạn | Quota | Thiết kế cho nhiều người dùng. | 100 scope mỗi store, 10.000 memory mỗi scope; **chưa hỗ trợ VNet**. Rủi ro: memory bị **đầu độc** qua prompt injection → bật Prompt Shields. |

### 4.5 Agent Framework: session, history provider, memory provider

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `agent.create_session()`, `AgentSession(session_id=...)`, `to_dict()` / `from_dict()` | Session | App web lưu phiên vào database rồi khôi phục khi người dùng quay lại. | Coi session là **hộp kín**; khôi phục với cùng cấu hình agent/provider. |
| Local vs service-managed | Lịch sử nằm đâu | Chọn giữa tự giữ lịch sử và để Foundry giữ. | Local: lịch sử trong `session.state` (`InMemoryHistoryProvider`, tự thêm nếu không có history provider). Service: `service_session_id` trỏ tới `resp_*` / `conv_*`. Client Responses (`OpenAIChatClient`, `FoundryChatClient`) mặc định **server giữ**; muốn tự giữ thì `default_options={"store": False}`. Không trộn hai kiểu. |
| `HistoryProvider` (`InMemory`, `File`, Cosmos DB, Redis…) | Nơi lưu lịch sử | Lưu lịch sử vào Cosmos DB để nhiều server dùng chung. | Chỉ **một** provider được `load_messages=True`; provider thứ hai để audit thì `load_messages=False`. |
| `ContextProvider` (`before_run` / `after_run`) | Chen ngữ cảnh | Trước mỗi lượt, chèn thông tin hồ sơ khách vào instructions. | Dùng `context.extend_instructions(...)`, `extend_tools(...)`. |
| `FileMemoryProvider(scope=...)`, `FoundryMemoryProvider(scope=...)`, Mem0, Redis | Memory provider | Nhớ sở thích người dùng qua nhiều phiên. | **Không đặt `scope` thì mặc định theo session** → phiên mới không nhớ. Đặt `scope` theo user, lấy từ danh tính **đã xác thực ở server**. |

### 4.6 Nhiều người dùng, nhiều kênh

- **Không tin conversation id do client gửi lên.** Id `conv_*` / `resp_*` thuộc phạm vi project, không thuộc từng người dùng. Lưu mapping `user → conversation id` ở server, kiểm tra quyền sở hữu trước khi cho tiếp tục.
- **Mỗi người dùng một session / conversation riêng.** Hosted agent tự tách hội thoại theo danh tính Entra của người gọi. Nếu người dùng đăng nhập bằng hệ thống khác (Google…), server trung gian gửi header **`x-ms-user-identity`** (cần quyền `UserIdentityImpersonation`), giá trị lấy từ danh tính đã xác thực ở server, không lấy từ trình duyệt.
- **Memory theo user dùng chung giữa các agent** dùng cùng store: thêm ranh giới app vào scope, hoặc tách store.
- **Dữ liệu cá nhân:** không lưu secret trong prompt hay lịch sử. Dùng retention (TTL), `store=False`, `delete_scope` khi cần xoá.

## 5. ⚠️ Bẫy đề thi

### 5.1 Chọn cách làm

- Đề nói **"không gửi lại toàn bộ lịch sử, state nhẹ"** → **previous_response_id** (Responses chaining).
- Đề nói **"server giữ phiên, nhiều message, xoá/quản lý được"** → **Conversations API**.
- Đề nói **"toàn quyền kiểm soát ngữ cảnh / cắt-nén tay"** → **stateless messages[]**.
- Đề nói **"nhớ sở thích người dùng qua nhiều phiên"** → **memory** (Foundry Memory / memory provider), KHÔNG phải fine-tune.
- Đề nói **"hội thoại quá dài, vượt context"** → **context compaction** (tóm tắt) hoặc trim, không phải tăng model.
- Đề nói **"không được để dữ liệu hội thoại lưu lại trên dịch vụ"** → **`store=False`** và tự gửi lại output item (kèm encrypted reasoning nếu là model reasoning). Bẫy: vẫn dùng `previous_response_id` là sai, vì response không được lưu.
- Đề nói **"phải giữ hội thoại agent lâu hơn 60 ngày" / "TTL riêng"** → **standard setup** (Cosmos DB của bạn, chỉnh TTL). Basic setup cố định 60 ngày.
- Đề nói **"khách yêu cầu xoá dữ liệu về mình"** → xoá conversation của họ + `delete_scope` trong memory store.
- Đề nói **"giảm chi phí vì system prompt dài lặp lại mỗi lượt"** → **prompt caching**: phần cố định đặt đầu, ≥1.024 token, đừng sửa phần đầu.
- `chat.completions` KHÔNG có `previous_response_id` — muốn nhớ phải tự gửi lại `messages` hoặc dùng Conversations.
- Stateless: luôn giữ **system message** khi trim; chỉ cắt các lượt user/assistant cũ; **chừa token cho output**.
- Bỏ `previous_response_id`/`conversation` = model mất trí nhớ lượt trước (lỗi logic, không phải lỗi quyền).

### 5.2 Chọn option

- **Compaction không chạy khi server giữ lịch sử.** Đề cho agent dùng Foundry/Responses với `store` mặc định, bật compaction của Agent Framework mà context vẫn phình → vì compaction chỉ áp cho lịch sử **phía client**. Sửa: `store=False` (client giữ lịch sử), hoặc dùng compaction **phía server** của Responses API.
- **Memory provider không đặt scope = nhớ theo session.** Đề nói phiên mới không nhớ gì dù đã bật memory → thiếu `scope` theo user.
- **Scope lấy từ client là lỗ hổng.** Người dùng A gửi scope/conversation id của B sẽ đọc được dữ liệu của B. Đúng: lấy từ danh tính đã xác thực ở server.
- **Hai history provider cùng `load_messages=True`** → lịch sử bị nạp hai lần. Chỉ một provider được nạp.
- **Cắt phần đầu hội thoại phá prompt cache.** Muốn vừa nén vừa giữ cache thì giữ nguyên phần đầu cố định, nén phần giữa.
- **Background mode cần `store=True`.**
- **30 ngày vs 60 ngày:** Responses API giữ response 30 ngày; conversation của Agent Service (basic) giữ 60 ngày.

### 5.3 Bẫy từ đề practice

- **P6-05 — Sửa bản tóm tắt 1 lần, giữ bản đầu làm ngữ cảnh.** Đúng là **thêm critique prompt vào CÙNG conversation, sinh thêm 1 response**. Mồi: xin JSON plan rồi chạy plan (đổi luồng việc) · retry khi lỗi tạm thời (không sửa chất lượng) · mở conversation mới với critique prompt (mất bản đầu).
- **Bộ nhớ dài hạn phải "scalable" và "semantic".** Đề nói agent cần nhớ qua rất nhiều phiên, nhồi cả lịch sử thì vượt context window. Đáp án dễ nhầm là "định kỳ tóm tắt thành một đoạn văn bản rồi chèn đầu mỗi phiên". Sai, vì đoạn tóm tắt đó vẫn **dài dần theo thời gian** và cuối cùng vẫn vượt context. Đáp án đúng là **lưu tóm tắt các lần trao đổi vào vector index, mỗi phiên chỉ lấy top-K đoạn liên quan nhất**. Như vậy phần chèn vào prompt luôn có kích thước cố định, dù lịch sử dài bao nhiêu. Lấy toàn bộ lịch sử thô từ SQL thì tốn token; tăng context window chỉ đẩy vấn đề ra xa hơn và đắt hơn.
- **P3-19 — Sở thích người dùng nhớ qua nhiều phiên, nhiều thiết bị, tách theo user đã xác thực.** Đúng là **Foundry Agent Service memory** (scope theo user, `{{$userId}}`), không phải lịch sử của một conversation.

## 6. Tình huống → chọn gì

| Chủ đề | Tình huống | Chọn gì | Vì sao |
|---|---|---|---|
| Giữ hội thoại | Chatbot hỏi đáp đơn giản, muốn mỗi lượt chỉ gửi câu mới để đỡ code. | `previous_response_id`. | Server giữ chuỗi hội thoại, app chỉ cần nhớ id của response trước. |
| Giữ hội thoại | Khách chat trên web hôm nay, mai mở app điện thoại và tiếp tục đúng cuộc trò chuyện. | **Conversations API**, lưu `conv.id` gắn với user ở server. | Conversation là object bền, dùng lại được qua nhiều phiên và nhiều kênh. |
| Giữ hội thoại | Ứng dụng cần toàn quyền chọn tin nhắn nào gửi cho model (lọc, che dữ liệu nhạy cảm). | Stateless `messages[]` (hoặc Agent Framework với `store=False`). | App giữ lịch sử nên muốn cắt, sửa, che gì cũng được. |
| Tuân thủ | Bệnh viện cấm lưu nội dung hội thoại trên dịch vụ AI. | `store=False` + gửi lại output item + `include=["reasoning.encrypted_content"]`. | Không có gì được lưu ở server; suy luận mã hoá giúp model reasoning vẫn liền mạch. |
| Tuân thủ | Công ty cần giữ hội thoại của agent 1 năm để kiểm toán. | **Standard setup**, chỉnh TTL của Cosmos DB. | Basic setup tự xoá sau 60 ngày; standard để dữ liệu trong Cosmos DB của bạn với TTL tuỳ chỉnh. |
| Giữ hội thoại | Agent phải tự rà và sửa bản tóm tắt một lần trước khi trả về, giữ bản đầu làm ngữ cảnh. | Thêm **critique prompt** vào **cùng** conversation, sinh thêm 1 response. | Bản đầu vẫn nằm trong lịch sử; conversation mới thì mất bản đầu. |
| Context dài | Agent chạy rất nhiều tool call, kết quả tool dài làm context phình to. | Compaction: nén **tool result** trước (Agent Framework với `store=False`, hoặc `context_management` của Responses). | Tool result chiếm nhiều token nhất và ít cần giữ nguyên văn. |
| Context dài | App Chat Completions báo lỗi vượt giới hạn token sau 40 lượt. | Trim từ lượt cũ nhất (giữ system message) và chừa `max_response_tokens` cho output. | Tổng token đầu vào + đầu ra phải nằm trong giới hạn của model. |
| Chi phí | Mỗi lượt gửi lại system prompt + tài liệu cố định 5.000 token. | Đặt phần cố định ở đầu để **prompt caching** hoạt động. | Phần đầu giống hệt ≥1.024 token được tính giá rẻ hơn và nhanh hơn. |
| Memory | Trợ lý mua sắm phải nhớ dị ứng và sở thích của từng khách qua nhiều tháng. | **Foundry Memory** (memory search tool, `scope="{{$userId}}"`) hoặc memory provider với scope theo user. | Memory trích và gộp fact riêng của từng người, nạp lại ở phiên sau. |
| Memory | Khách yêu cầu xoá mọi dữ liệu về mình. | `delete_scope` cho scope của khách + xoá conversation của khách. | Xoá đúng phần của một người mà không ảnh hưởng người khác. |
| Bảo mật | App nhận `conversation_id` từ trình duyệt rồi gọi agent. | Lưu mapping user → conversation ở server, kiểm tra quyền sở hữu trước khi gọi. | Id conversation không gắn với người dùng; tin id từ client thì A đọc được hội thoại của B. |

## 7. Case study: ghép mọi thứ lại

**Case 1 — Trợ lý chăm sóc khách hàng đa kênh (web + app + Teams)**

1. Mỗi khách đăng nhập → server tìm hoặc tạo **conversation** của khách, lưu `user_id → conv.id` trong database của mình (không tin id từ client).
2. Agent trả lời bằng `responses.create(conversation=conv.id)`; khách đổi kênh vẫn tiếp tục đúng hội thoại.
3. **Foundry Memory** với `scope="{{$userId}}"` nhớ sở thích và vấn đề cũ của khách qua nhiều tháng.
4. Standard setup để hội thoại nằm trong Cosmos DB của công ty, TTL 180 ngày theo chính sách.
5. Khách yêu cầu xoá dữ liệu → xoá conversation + `delete_scope`.

**Case 2 — Trợ lý y tế không được lưu dữ liệu**

- Dùng Responses API với **`store=False`**; app tự giữ lịch sử trong bộ nhớ phiên và gửi lại output item mỗi lượt, kèm encrypted reasoning.
- Không dùng `previous_response_id`, không dùng memory dài hạn (hoặc chỉ lưu fact đã được phép, có TTL).
- Context dài → compaction phía client (Agent Framework, `store=False`) hoặc compaction phía server (chạy được với `store=False`).

**Case 3 — Agent phân tích dữ liệu chạy hàng trăm tool call**

- Bật compaction, ưu tiên **nén tool result** (giữ field cần), sau đó mới tóm tắt và cắt lượt cũ.
- Giữ phần đầu prompt cố định để **prompt caching** vẫn trúng.
- Theo dõi token mỗi lượt trong trace (chương 09) để thấy compaction có làm giảm token không.

## 8. Lab nào học gì

| Lab | Học gì |
|---|---|
| `04/01` | Stateless: tự giữ `messages[]`, tự cắt lịch sử, giữ system message. |
| `04/02` | Conversations API: server giữ lịch sử, thêm item, xoá conversation. |
| `04/03` | `previous_response_id`: nối lượt bằng id, bỏ đi thì mất trí nhớ. |
| `04/04` | Agent Framework: `AgentSession` + `FileHistoryProvider`, lưu và khôi phục lịch sử ra file (`store=False`). |
| `04/05` | `FileMemoryProvider` với `scope` theo user (nhớ qua phiên khác) + `ContextWindowCompactionStrategy` (`store=False`). |

Chương: [◀ 03](../03_build_and_deploy_agents/_REVIEW.md) [05 ▶](../05_multi_agent_orchestration_patterns/_REVIEW.md)

> Tài liệu ôn tập — không phải nguồn chính thức; luôn đối chiếu Microsoft Learn 2026 (API conversation/memory đổi thường xuyên; Foundry Memory đang preview; compaction trong Agent Framework Python còn experimental). Nguồn chính: learn.microsoft.com/azure/foundry (responses, runtime components, what-is-memory, memory-usage, prompt-caching, isolate sessions per user), learn.microsoft.com/agent-framework (conversations, storage, context providers, compaction).
