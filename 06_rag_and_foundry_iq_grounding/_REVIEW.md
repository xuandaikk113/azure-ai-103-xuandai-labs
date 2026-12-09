# Review 06 · RAG & Foundry IQ Grounding

> Azure AI Search: vector + hybrid (BM25), semantic ranker, indexer/skillset enrichment, Foundry IQ knowledge base & agentic retrieval. Ôn nhanh + bẫy thi.

`Implement RAG` `Azure AI Search` `Hybrid & Semantic` `Foundry IQ`

> Từ viết tắt: xem bảng chung ở [GLOSSARY.md › Từ viết tắt](../GLOSSARY.md#từ-viết-tắt).

## 1. Tóm tắt

- **Azure AI Search** (cũ: *Azure Cognitive Search*) = engine retrieval cho RAG. Index chứa field text + field **vector**.
- **3 kiểu truy vấn:** **keyword/BM25** (`search_text`) · **vector** (`vector_queries`, ngữ nghĩa) · **hybrid** = cả hai cùng lúc (hợp nhất bằng RRF).
- **Semantic Ranker** = lớp **L2 rerank** trên top kết quả, thêm `@search.reranker_score` + **captions** & **answers**. Cần cấu hình semantic trên index.
- **Indexer + Skillset** = pipeline ingest tự động: data source (blob) → indexer kéo dữ liệu → skillset AI enrichment (OCR/Split/Embedding) → index. Khác với tự `push` document bằng tay.
- **Foundry IQ** (mới 2026) = **knowledge base** + **agentic retrieval** chạy trên AI Search: truy vấn đa nguồn (mức `low`/`medium` có LLM lập kế hoạch), hỗ trợ lọc theo quyền (phải cấu hình), có citation + activity log.
- **Reasoning effort** của agentic retrieval đổi cost/latency; mức **minimal không dùng LLM lập kế hoạch**: chỉ nhận `intents`, từ chối `messages`.

## 1b. Giải phẫu Foundry IQ (metaphor thư viện)

> 5 thành phần lồng nhau: **Foundry IQ ⊃ { Knowledge base ⊃ Knowledge source*, Agentic retrieval } → chạy trên Azure AI Search**. Nhớ cái nào trả lời câu hỏi gì là phân biệt được ngay.

| Thành phần | Ví như | Vai trò / trả lời câu hỏi gì |
|---|---|---|
| **Azure AI Search** | Kho sách + hệ thống mục lục | Lõi: lưu trữ, đánh index vector/keyword, thực thi search nền tảng. Foundry IQ chạy **trên** nó. |
| **Knowledge source** | Từng kệ sách / nguồn | 1 nguồn dữ liệu đơn lẻ (1 index · 1 Blob · 1 thư mục SharePoint · file). "*Dữ liệu đến từ đâu?*" |
| **Knowledge base** | Cổng đọc chung gom nhiều kệ | Gom nhiều source sau 1 endpoint. Hỗ trợ lọc theo quyền, nhưng phải cấu hình (mục 1c). "*Lấy tri thức từ đâu?*" |
| **Agentic retrieval** | Thủ thư thông minh | Tách câu hỏi → nhiều subquery (mức `low`/`medium`), truy đa nguồn, gộp kết quả có citation. Lọc quyền nếu đã cấu hình. "*Truy xuất & ghép thông tin thế nào?*" |
| **Foundry IQ** | Cả hệ thống thư viện | Gói **knowledge base + agentic retrieval** trên AI Search. Không thay AI Search — dựng nhanh lớp tri thức chuẩn cho agent. |

<a id="chon-retrieval"></a>  ## 1c. Chọn cách cấp tri thức nào? (Foundry IQ và 3 lựa chọn khác)

> Xếp từ **tự kiểm soát nhiều nhất** đến **làm sẵn nhiều nhất**.

| Lựa chọn | Bản chất | Bạn phải làm gì | Nguồn dữ liệu | Chọn khi |
|---|---|---|---|---|
| **1. AI Search thuần** `SearchClient.search()` | Động cơ tìm kiếm, bạn tự viết luồng RAG. | Dựng index, chọn chunking và kiểu truy vấn, tự gọi LLM. | Mỗi lần gọi tìm trên 1 index. Muốn gộp nhiều index thì tự code. | Cần kiểm soát ranking, chunking, chi phí, hoặc không dùng agent. |
| **2. Agent + Azure AI Search tool** `AzureAISearchTool` | Agent tự gọi 1 index khi cần (lab 06/05). | Dựng index trước, tạo connection, chọn `query_type`. | 1 index cho mỗi tool. | Đã có index tốt và chỉ cần agent tra index đó. |
| **3. Foundry IQ** knowledge base | Lớp tri thức nhiều nguồn, chạy trên AI Search (lab 06/04). | Khai báo knowledge source, gom vào knowledge base, cấu hình quyền. | Nhiều nguồn sau 1 endpoint: index, Blob, SharePoint, Web... | Agent cần nhiều nguồn, câu hỏi nhiều vế, có trích dẫn. |
| **4. File Search** `FileSearchTool` | Tool có sẵn của agent, dùng vector store (lab 03/03). | Upload file. Việc chunk và embed được làm sẵn. | Chỉ các file trong vector store. | Làm thử nhanh, chỉ hỏi đáp trên file đã upload. |

**Foundry IQ không có nghĩa là "không phải làm gì".**

| Việc | Ai lo? | Cần nhớ |
|---|---|---|
| Chọn nguồn, tạo knowledge base, nối vào agent | Bạn | Agent nối qua MCP tool `knowledge_base_retrieve`. |
| Tách câu hỏi, chọn nguồn | Azure, ở mức `low`/`medium` | Cần LLM. Mức `minimal` không tách câu hỏi: nó chạy các `intents` bạn gửi. |
| Tìm trên các nguồn, xếp hạng lại, gộp kết quả | Azure | Nếu nguồn là index có sẵn, index đó phải có semantic configuration. |
| Viết câu trả lời | Bạn chọn | Mặc định chỉ trả đoạn trích (`extractiveData`). Muốn có câu trả lời thì bật `answerSynthesis` và cần LLM. |
| Phân quyền từng tài liệu | Bạn cấu hình, Azure lọc | Không tự bật. Nguồn có index: lưu quyền lúc nạp (`ingestionPermissionOptions`). Lúc hỏi: gửi token người dùng (header `x-ms-query-source-authorization`, preview). |

LLM là **tùy chọn**: `minimal` + `extractiveData` chạy được mà không cần LLM.

## 2. Cú pháp cần nhớ

### 2.1 Hybrid search

```python
from azure.search.documents import SearchClient
from azure.search.documents.models import VectorizedQuery
vector_query = VectorizedQuery(vector=embedding, k_nearest_neighbors=5, fields="contentVector")
results = search_client.search(
    search_text=query,
    vector_queries=[vector_query])
```

- **HYBRID** = `search_text` (keyword, BM25) + `vector_queries` (ngữ nghĩa) trong **cùng 1 call**.

### 2.2 Semantic ranker (L2 rerank + captions/answers)

```python
from azure.search.documents.models import QueryType
results = search_client.search(
    search_text="Làm sao để đổi trả hàng?",
    query_type=QueryType.SEMANTIC,
    semantic_configuration_name="my-semantic-config")
for doc in results:
    print(doc["@search.reranker_score"])
```

- `query_type=QueryType.SEMANTIC`: bật semantic ranking.
- `@search.reranker_score`: điểm L2 (**0-4**), khác `@search.score` (BM25).

### 2.3 Foundry IQ: agentic retrieval từ 1 knowledge base

```python
client = KnowledgeBaseRetrievalClient(endpoint, knowledge_base_name="kb1",
                                      credential=DefaultAzureCredential())
result = client.retrieve(retrieval_request=request)
```

- `retrieval_reasoning_effort` cao → tìm **kỹ hơn**, nhưng tốn và chậm hơn.

### 2.4 Indexer + skillset (control plane, `azure.search.documents.indexes`)

```python
SearchIndexerSkillset(skills=[OcrSkill, MergeSkill, SplitSkill, AzureOpenAIEmbeddingSkill],
                      index_projection=...)
SearchIndexer(..., parameters=IndexingParameters(configuration=IndexingParametersConfiguration(
    image_action=BlobIndexerImageAction.GENERATE_NORMALIZED_IMAGES)))
projection_mode=SKIP_INDEXING_PARENT_DOCUMENTS
```

- `index_projection`: 1 chunk → 1 document con.
- `GENERATE_NORMALIZED_IMAGES`: **BẮT BUỘC** để OCR có ảnh.
- `SKIP_INDEXING_PARENT_DOCUMENTS`: chỉ index chunk con, không index cả file.

### 2.5 Một skill thay cả OCR + Merge + Split

```python
ContentUnderstandingSkill(inputs=[file_data], outputs=[text_sections], chunking_properties=...)
DocumentIntelligenceLayoutSkill(inputs=[file_data], output_format=MARKDOWN)
IndexingParametersConfiguration(allow_skillset_to_read_file_data=True)
```

- Hai skill này gọi thẳng engine, input là **FILE GỐC**.
- `ContentUnderstandingSkill`: xem lab 03b. `DocumentIntelligenceLayoutSkill`: xem adv 14.
- `allow_skillset_to_read_file_data=True`: **BẮT BUỘC** để có `/document/file_data`.

## 3. Dễ nhầm với service khác

| Cặp dễ nhầm | Phân biệt |
|---|---|
| Vector vs Hybrid vs Semantic Ranker | Vector = tìm theo embedding (ngữ nghĩa). Hybrid = vector + BM25 keyword gộp (RRF). Semantic Ranker = **rerank L2** *sau* truy vấn + captions/answers — là bước thêm, không thay hybrid. |
| Indexer/Skillset vs manual push | Indexer = tự **pull** từ data source theo lịch + enrich bằng skillset. Manual push = app tự đẩy document qua `upload_documents` (tự lo chunking/embedding). |
| Knowledge source vs Knowledge base | **Source** = 1 nguồn lẻ (1 index / 1 Blob / 1 thư mục SharePoint). **Base** = gom nhiều source sau 1 endpoint. 1 base chứa nhiều source (tối đa tùy tier, xem mục 4). |
| Knowledge base vs Agentic retrieval | **Base** trả lời "*lấy tri thức từ đâu?*" (các nguồn). **Agentic retrieval** trả lời "*truy xuất & tổng hợp thế nào?*" (tách subquery, đa nguồn, citation). Hai mảnh ghép khác nhau của Foundry IQ. |
| 4 loại IQ: Work / Fabric / Foundry / Web | **Work IQ** = mail, lịch, Teams, file Microsoft 365. **Fabric IQ** = dữ liệu kinh doanh (doanh thu, khách hàng). **Foundry IQ** = chính sách, tài liệu công ty. **Web IQ** = web công khai. Work IQ chỉ chạy thay mặt người dùng, không có app-only (lab 06/06-09). |
| Foundry IQ agentic retrieval vs plain query | Plain query = 1 câu → 1 lần search. Agentic retrieval = LLM **tách câu hỏi thành nhiều subquery**, chạy nhiều lượt, tổng hợp có citation. Mức `minimal` bỏ bước LLM tách câu hỏi: app tự gửi truy vấn qua `intents`. |
| AI Search RAG vs Bing grounding | AI Search = tri thức **nội bộ** bạn tự index (riêng tư). Grounding with Bing = tri thức **web công khai, mới** (lab 03/07). Đề "dữ liệu nội bộ công ty" → AI Search; "tin tức/web mới nhất" → Bing. |
| ContentUnderstandingSkill vs DocumentIntelligenceLayoutSkill | Cả hai là skill AI Search **gọi thẳng engine**, nhận file gốc (`file_data`), tự OCR + hiểu layout + ra Markdown. **DI Layout** = engine Document Intelligence, chunk theo heading h1…h6, chunk không vượt trang. **CU** = engine Content Understanding (mới hơn): bảng kéo dài nhiều trang, chunk vượt trang, có **semantic chunking** + mô tả ảnh bằng LLM, nhận thêm TXT/MD/RTF/EML; **không** có 20 doc miễn phí, không dùng qua APIM. |
| Semantic Ranker vs Semantic/vector search | Semantic Ranker (L2 rerank, tốn thêm tier) ≠ "semantic" nghĩa chung của vector search. Reranker_score thang 0-4; score BM25 không giới hạn. |

## 4. Tổng quan các option

Đề thường cho một tình huống tìm kiếm hoặc RAG rồi hỏi nên **chọn option nào**: loại truy vấn
(simple/full/semantic), chế độ khớp (any/all), lọc vector trước hay sau, có cần semantic ranker không,
nên chunk tài liệu theo cách nào, và nên chọn mức reasoning effort nào cho Foundry IQ. Phần này
không cần thuộc SDK, chỉ cần hiểu **cái gì dùng cho việc gì** và các bẫy hay gặp.

| Thành phần | Dùng để làm gì | Khi nào chọn |
|---|---|---|
| **Query type** (simple / full / semantic) | Quyết định cách hiểu chuỗi tìm kiếm | Tìm từ khoá thường, cú pháp Lucene nâng cao, hoặc câu hỏi tự nhiên |
| **Search mode** (any / all) | Khớp một từ bất kỳ hay phải khớp tất cả | Cần nhiều kết quả (recall) hay cần kết quả chính xác (precision) |
| **Filter / facet / sort** | Lọc cứng, đếm theo nhóm, sắp xếp | Bộ lọc kiểu e-commerce, phân quyền theo tenant, sắp theo giá hoặc ngày |
| **Semantic ranker** | Xếp hạng lại (L2) top kết quả, sinh caption và answer | Câu hỏi tự nhiên cần kết quả liên quan nhất ở trên cùng |
| **Vector / hybrid search** | Tìm theo nghĩa bằng embedding, gộp với tìm từ khoá | RAG, khi người dùng không dùng đúng từ khoá có trong tài liệu |
| **Scoring profile** | Cộng điểm theo field hoặc theo hàm (rating, độ mới, khoảng cách, tag) | Muốn ưu tiên theo nghiệp vụ |
| **Analyzer / normalizer / synonym** | Cách tách từ, bỏ dấu, chuẩn hoá, từ đồng nghĩa | Tìm không dấu, filter không phân biệt hoa thường, "notebook" phải ra "laptop" |
| **Indexer + skillset** | Tự kéo dữ liệu từ nguồn (Blob, SQL...) và làm giàu (OCR, chia đoạn, embedding) | Dữ liệu nằm ở nguồn có sẵn, cần xử lý AI khi nạp |
| **Foundry IQ** (knowledge base, agentic retrieval) | LLM lập kế hoạch truy vấn trên nhiều nguồn, trả dữ liệu hoặc câu trả lời có trích dẫn | Câu hỏi hội thoại phức tạp, nhiều nguồn tri thức |
| **Chunking** | Chia tài liệu dài thành đoạn để embed và truy xuất | Mọi pipeline RAG có tài liệu dài |

## 5. Từng chủ đề

> Cột **Source** cho biết option nằm ở đâu trong code Python (`azure-search-documents`). Ví dụ
> `SearchClient.search(query_type=)` nghĩa là tham số `query_type` của hàm `search()` trên `SearchClient`.

### 5.1 Query type

Hiện có đúng **3 giá trị**: `simple` (mặc định), `full` (Lucene) và `semantic`. Giá trị `semantic` dùng parser
simple và thêm bước rerank L2, và bắt buộc index phải có **semantic configuration**.

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `SearchClient.search(query_type=QueryType.SIMPLE)` | `simple` | Ô tìm kiếm trên trang bán hàng, khách gõ vài từ khoá như "tai nghe không dây". Không cần cú pháp đặc biệt, chỉ cần tìm nhanh. | Đây là giá trị mặc định khi không truyền `query_type`. Chỉ hiểu các toán tử `+ - \| * "" ()`; gõ `laptp~1` thì `~` không có nghĩa fuzzy nên không ra kết quả. |
| `SearchClient.search(query_type=QueryType.FULL)` | `full` | Khách hay gõ sai chính tả ("laptp"), hoặc admin muốn tìm đúng trong field `title`, hay muốn một từ quan trọng hơn từ khác. | Bật cú pháp Lucene: tìm theo field `title:x`, fuzzy `laptp~1`, proximity `"a b"~5`, boost `^`, regex `/.../`, wildcard. Không chọn `full` thì các ký hiệu này bị coi là chữ thường. |
| `SearchClient.search(query_type=QueryType.SEMANTIC)` | `semantic` | Người dùng hỏi cả câu tự nhiên như "chính sách đổi trả laptop thế nào?" và muốn kết quả đúng ý nhất nằm trên cùng. | Index phải có semantic config (`SemanticSearch`), nếu không sẽ lỗi. Không có giá trị "vector" hay "hybrid" trong `QueryType`. Semantic dùng parser simple nên không hiểu cú pháp Lucene. |

### 5.2 Search mode

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `SearchClient.search(search_mode=SearchMode.ANY)` | `any` (mặc định) | Trang tìm kiếm chung muốn trả về càng nhiều kết quả càng tốt, chỉ cần tài liệu khớp một từ là được. | Recall cao nhưng dễ sai khi có dấu trừ: `wireless -bluetooth` với `any` thành "wireless OR NOT bluetooth", nên trả về gần như toàn bộ tài liệu. |
| `SearchClient.search(search_mode=SearchMode.ALL)` | `all` | Khách lọc kỹ "tai nghe wireless nhưng không phải bluetooth", mọi từ khoá đều phải khớp. | Dùng `all` khi câu truy vấn có toán tử loại trừ `-`, nếu không kết quả bị loại sẽ vẫn lọt vào. Có thể thay bằng cách viết `+wireless -bluetooth`. |

### 5.3 Filter, facet, sort

Filter viết bằng OData và chỉ chạy trên field được đánh dấu **filterable**. Tương tự, facet cần field
**facetable**, sort cần field **sortable**.

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `SearchClient.search(filter=)` | `filter` | Trang bán hàng lọc theo danh mục và khoảng giá, hoặc hệ thống nhiều khách hàng chỉ cho mỗi tenant thấy dữ liệu của mình. | Viết bằng OData, field phải `filterable=True`, không thì lỗi 400. Nhiều giá trị dùng `search.in(category, 'A,B')` (nhanh hơn chuỗi `or` dài); field mảng dùng `tags/any(t: t eq 'x')`. |
| `SearchClient.search(filter=)` / `search(order_by=)` với `geo.distance(...)` | `geo.distance` | Ứng dụng "tìm cửa hàng gần tôi" chỉ hiện cửa hàng trong vòng 10 km quanh vị trí khách. | Dùng được cả trong filter (lọc bán kính) lẫn sort (sắp gần đến xa). Field phải kiểu `GeographyPoint` và bật filterable/sortable. |
| `SearchClient.search(facets=)` | `facets` | Thanh bên trái của trang bán hàng hiện "Laptop (12), Audio (8)" hoặc số sản phẩm theo từng khoảng giá. | Field phải `facetable=True`. Khoảng giá viết `"price,interval:500"`. Field `GeographyPoint` không facet được. |
| `SearchClient.search(order_by=)` | `order_by` | Khách bấm "sắp theo giá tăng dần" hoặc "mới nhất trước". | Field phải `sortable=True`. Field kiểu collection (mảng như `tags`) không sort được vì có nhiều giá trị. |
| `SearchClient.search(top=, skip=)` | `top` / `skip` | Hiện kết quả theo trang, mỗi trang 20 sản phẩm. | `skip` tối đa 100.000, nên không dùng để duyệt toàn bộ index lớn. `include_total_count` chỉ là số gần đúng và tốn thêm chi phí. |

### 5.4 Semantic ranker

Semantic ranker xếp hạng lại **top 50** kết quả L1, cho điểm `reranker_score` từ 0 đến 4. Ranker chỉ chạy khi `query_type=semantic`.

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `SearchClient.search(query_caption=QueryCaptionType.EXTRACTIVE, query_caption_highlight_enabled=)` | Caption `extractive` | Chatbot RAG lấy một đoạn trích ngắn, đúng ý nhất từ mỗi tài liệu để đưa vào prompt cho LLM, thay vì nhét cả tài liệu. | Chỉ có extractive, **không có abstractive**: caption là câu lấy nguyên văn từ tài liệu. Nên tắt highlight (`query_caption_highlight_enabled=False`) để caption không lẫn thẻ HTML `<em>` khi đưa vào prompt. |
| `SearchClient.search(query_answer=QueryAnswerType.EXTRACTIVE, query_answer_count=, query_answer_threshold=)` | Answer `extractive` | Trang hỗ trợ muốn hiện ngay một câu trả lời trực tiếp ở đầu trang, giống "featured snippet" của Google. | Kết quả có thể rỗng nếu không câu nào đủ tin cậy. Chỉnh bằng count (mặc định 1) và threshold (mặc định 0,7): threshold cao thì khắt khe, dễ không có answer. |
| `SearchClient.search(semantic_error_mode=SemanticErrorMode.PARTIAL, semantic_max_wait_in_milliseconds=)` | Error mode `partial` | Chatbot có SLA chặt, phải trả lời dưới 1 giây dù semantic ranker đang chậm. | Dùng kèm max wait (tối thiểu 700 ms): nếu L2 chạy quá lâu hoặc lỗi thì vẫn trả kết quả L1. Mặc định là `FAIL`, tức L2 lỗi thì cả request lỗi. |

### 5.5 Vector và hybrid

**Hybrid** là gửi cả từ khoá lẫn vector trong cùng truy vấn. Hai danh sách kết quả được gộp bằng **RRF**, nên điểm cuối rất nhỏ (khoảng 0,01–0,03).

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `SearchClient.search(vector_queries=[VectorizedQuery(vector=)])` | `VectorizedQuery` | Ứng dụng đã tự gọi model embedding (ví dụ text-embedding-3) để biến câu hỏi thành vector, rồi gửi vector đó đi tìm. | Gửi vector có sẵn. Ứng dụng phải tự lo bước embed và số chiều phải khớp field vector. Tham số `fields` là chuỗi phân cách dấu phẩy, không phải list. |
| `VectorizableTextQuery(text=)` + `VectorSearch(vectorizers=)` / `VectorSearchProfile(vectorizer_name=)` | `VectorizableTextQuery` | Ứng dụng chỉ muốn gửi chữ, không muốn tự gọi model embedding mỗi lần người dùng hỏi. | Index cần cấu hình **vectorizer** (integrated vectorization) để Search tự embed câu hỏi. Thiếu vectorizer thì truy vấn bằng text không chạy. |
| `SearchClient.search(vector_filter_mode=VectorFilterMode.PRE_FILTER)` | Filter **pre** (mặc định) | Tìm "tai nghe chơi game" nhưng chỉ trong sản phẩm giá dưới 100 đô, và luôn cần đủ k kết quả. | Lọc trước rồi mới tìm láng giềng trong tập đã lọc, nên luôn đủ k (nếu có dữ liệu) và chính xác. |
| `SearchClient.search(vector_filter_mode=VectorFilterMode.POST_FILTER)` | Filter **post** | Filter chỉ loại bỏ rất ít tài liệu, muốn truy vấn nhanh hơn một chút. | Lấy k láng giềng trên toàn bộ index rồi mới lọc, nên có thể trả **ít hơn k** kết quả, thậm chí 0. |
| `VectorizedQuery(weight=)` | `weight` | Hybrid cho chatbot: câu hỏi dài tự nhiên thì muốn vector quan trọng hơn; tìm theo mã SKU thì muốn từ khoá quan trọng hơn. | Tăng hoặc giảm vai trò của vector trong RRF (mặc định 1,0, phần text luôn 1,0). Câu hỏi tự nhiên thì tăng, mã SKU thì giảm. |
| `VectorizedQuery(exhaustive=True)` | `exhaustive=True` | Kỹ sư muốn đo xem HNSW có bỏ sót kết quả không, bằng cách so với kết quả quét toàn bộ (ground truth). | Ép quét brute-force toàn bộ vector, chính xác 100% nhưng chậm với dữ liệu lớn. Chỉ nên dùng để kiểm tra, không dùng cho production lớn. |
| `VectorSearch(algorithms=[HnswAlgorithmConfiguration \| ExhaustiveKnnAlgorithmConfiguration])` | HNSW / Exhaustive KNN | HNSW cho index hàng triệu vector cần trả lời nhanh. Exhaustive KNN cho tập nhỏ cần chính xác tuyệt đối. | HNSW là ANN (gần đúng) nhanh; Exhaustive chính xác 100%. Embedding OpenAI dùng metric cosine. |
| `VectorSearch(compressions=[ScalarQuantizationCompression \| BinaryQuantizationCompression])` + `VectorizedQuery(oversampling=)` | Scalar / Binary quantization | Index có hàng chục triệu vector 3072 chiều, chi phí bộ nhớ quá cao, cần nén lại. | Scalar nhỏ hơn khoảng 4 lần, binary khoảng 28–32 lần. Nén làm giảm độ chính xác, nên bật thêm rescoring và oversampling. `oversampling` chỉ hợp lệ trên field có compression, nếu không sẽ lỗi 400. |

### 5.5b Multimodal embeddings: tìm bằng ảnh hoặc bằng chữ

Ví dụ: sổ tay PDF/Word/PowerPoint có ảnh chụp, sơ đồ. Kỹ thuật viên gửi **ảnh + câu hỏi**. Cần giữ **số trang + vị trí (bounding region)** của ảnh, và tìm được **bằng chữ hoặc bằng ảnh**.

| Phần | Chọn | Vì sao |
|---|---|---|
| Agent nhận ảnh + chữ | **Vision-enabled chat model** (model chat đọc được ảnh). | Embedding model chỉ tạo vector; speech synthesis chỉ tạo giọng nói; model chat chỉ-text không đọc được ảnh. |
| Pipeline index | **Document Layout skill + multimodal embeddings**. | Layout skill tách ảnh kèm **trang + bounding region**. Multimodal embeddings (Azure Vision) đưa **ảnh và chữ vào cùng một không gian vector**, nên truy vấn bằng chữ hay bằng ảnh đều tìm được. |

Mồi: **Document Extraction + text embeddings** (không giữ vị trí ảnh, không tìm bằng ảnh) · **image verbalization** (biến ảnh thành chữ mô tả, nên không tìm bằng ảnh được) · **Text Split + image embeddings** (không trích layout).

### 5.6 Scoring profile và analyzer

Scoring profile chỉ tác động lên **điểm text**. Analyzer quyết định cách tách từ và chỉ đặt được lúc tạo field.

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `ScoringProfile(text_weights=TextWeights(weights=))` + `SearchClient.search(scoring_profile=)` | `TextWeights` | Trang tin tức: bài có từ khoá ở tiêu đề nên xếp trên bài chỉ nhắc từ đó trong thân bài. | Đặt trọng số theo field (ví dụ title gấp 5 lần content). Chỉ đổi điểm phần text (BM25), không đổi điểm vector thuần. |
| `ScoringProfile(functions=[MagnitudeScoringFunction \| FreshnessScoringFunction \| DistanceScoringFunction \| TagScoringFunction])` + `search(scoring_parameters=)` | Hàm magnitude / freshness / distance / tag | Ưu tiên sản phẩm rating cao, tin mới đăng trong 30 ngày, cửa hàng gần khách, hoặc sản phẩm có tag hợp sở thích người dùng. | Field dùng trong hàm phải filterable. Boost phải lớn hơn 0 và khác 1,0. Hàm distance và tag nhận giá trị lúc truy vấn qua `scoring_parameters` dạng `"tên-giá trị"`. |
| `SearchableField(analyzer_name=LexicalAnalyzerName.EN_MICROSOFT)` | `<lang>.microsoft` / `<lang>.lucene` | Website đa ngôn ngữ muốn tìm "running" cũng ra tài liệu chứa "ran" hay "run". | Microsoft dùng lemmatization (chính xác hơn, chậm hơn), Lucene dùng stemming (nhanh, thô hơn). Tiếng Việt chỉ có `vi.microsoft`. Analyzer không đổi được sau khi tạo field. |
| `SearchableField(analyzer_name=LexicalAnalyzerName.STANDARD_ASCII_FOLDING_LUCENE)` | `standardasciifolding.lucene` | Người dùng Việt gõ không dấu "chong nuoc" vẫn phải tìm ra "chống nước". | Bỏ dấu khi tách từ. Có thể thay bằng `CustomAnalyzer` có token filter `asciifolding`. |
| `SimpleField(normalizer_name=)` + `CustomNormalizer` / `LexicalNormalizerName.LOWERCASE` | Normalizer `lowercase` | Filter thương hiệu `brand eq 'samsung'` phải khớp cả "Samsung" và "SAMSUNG". | Filter không đi qua analyzer nên phải dùng normalizer. Normalizer áp cho filter, sort và facet, không áp cho full-text. |
| `SearchIndexClient.create_synonym_map(SynonymMap(synonyms=))` + `SearchableField(synonym_map_names=)` | `SynonymMap` | Khách gõ "notebook" nhưng sản phẩm trong index lại ghi "laptop", vẫn phải tìm ra. | `a, b, c` là tương đương hai chiều; `a => b` là một chiều. Synonym map phải tạo trước khi index tham chiếu tới nó, mỗi field tối đa 1 map. |

### 5.7 Indexer và skillset

Indexer kéo dữ liệu từ nguồn vào index theo lịch. Thứ tự xử lý: **field mappings** chạy trước skill,
còn **output field mappings** chạy sau skill.

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `IndexingParametersConfiguration(image_action=)` + `SearchIndexerSkillset → OcrSkill` (+ `MergeSkill`) | `image_action=generateNormalizedImages` + OcrSkill (+ MergeSkill) | Công ty có kho hợp đồng giấy được scan thành PDF, cần đọc chữ trong ảnh để tìm kiếm được. | `image_action` khác `none` bắt buộc phải có skillset. Thiếu `image_action` thì OcrSkill không có ảnh để đọc. PDF scan nguyên trang có thể dùng `generateNormalizedImagePerPage`; MergeSkill ghép chữ OCR vào lại nội dung chính. |
| `IndexingParametersConfiguration(parsing_mode=BlobIndexerParsingMode.DELIMITED_TEXT)` | `parsing_mode=delimitedText` | File CSV danh sách sản phẩm trên Blob, muốn mỗi dòng thành một tài liệu trong index. | Bật `first_line_contains_headers` để dòng đầu được hiểu là tên cột. Nếu để parsing mode mặc định thì cả file thành một tài liệu. |
| `SearchIndexer(field_mappings=[FieldMapping(mapping_function=FieldMappingFunction(name="base64Encode"))])` | FieldMapping `base64Encode` | Dùng đường dẫn blob làm key cho mỗi tài liệu trong index. | Áp lên `metadata_storage_path`, vì đường dẫn chứa ký tự `/` và `:` không hợp lệ làm key. Field mapping chạy trước skillset. |
| `SearchIndexerDataSourceConnection(data_change_detection_policy=HighWaterMarkChangeDetectionPolicy, data_deletion_detection_policy=SoftDeleteColumnDeletionDetectionPolicy)` | Change / deletion detection | Bảng sản phẩm trong Azure SQL đổi mỗi ngày, chỉ muốn nạp lại các dòng đã sửa hoặc xoá thay vì nạp lại toàn bộ. | High water mark (ví dụ cột rowversion) để biết dòng nào mới đổi, soft delete column (ví dụ `IsDeleted`) để biết dòng nào đã xoá. Thiếu deletion policy thì tài liệu đã xoá ở nguồn vẫn còn trong index. |
| `SearchIndexerSkillset(cognitive_services_account=AIServicesAccountIdentity \| AIServicesAccountKey)` | Gắn AI Services account | Pipeline dùng skill tính phí (OCR, Document Layout...) để xử lý hàng nghìn tài liệu mỗi ngày. | Không gắn thì chỉ được 20 tài liệu miễn phí mỗi indexer mỗi ngày, sau đó bị chặn. Riêng `ContentUnderstandingSkill` **không có** 20 doc miễn phí: luôn phải gắn. Nên gắn bằng managed identity (keyless) thay vì key; identity của Search cần role **Cognitive Services User** trên Foundry resource. |
| `SearchIndexerSkillset → ContentUnderstandingSkill(extraction_options=, chunking_properties=, model_name=, model_deployment=)` (lab `03b`) | Skill gọi thẳng **Content Understanding** | Kho PDF lẫn scan, bảng dài nhiều trang, muốn 1 skill duy nhất ra chunk Markdown kèm số trang để trích dẫn. | Thay cả `OcrSkill` + `MergeSkill` + `SplitSkill`, không cần `image_action`. Input `file_data` nên indexer phải bật `allow_skillset_to_read_file_data=True`. Output `text_sections` (`content` Markdown, `locationMetadata.pageNumberFrom/To`). `chunking_properties`: `fixedSize` + `characters` (300–50000, có overlap) hoặc `semantic` + `tokens` (100–8000, không overlap). `model_name` + `model_deployment` đi cặp để sinh mô tả ảnh. |
| `SearchIndexerSkillset → DocumentIntelligenceLayoutSkill(output_format=, markdown_header_depth=, chunking_properties=)` (adv `14`) | Skill gọi thẳng **Document Intelligence** layout model | Sổ tay có heading rõ, muốn mỗi chunk là một mục kèm breadcrumb "Chương 2 > Nghỉ phép". | Cũng nhận `file_data` (bật `allow_skillset_to_read_file_data`). `MARKDOWN` ra `markdown_document` (chia theo h1…h6), `TEXT` ra `text_sections` (+ `chunking_properties` theo ký tự). Không nhận .txt/.md. Mục quá dài vẫn ra 1 chunk to → thêm `SplitSkill` chạy trên `/document/markdownDocument/*/content` để cắt nhỏ tiếp. |
| `SearchIndexerSkillset → WebApiSkill(uri=)` | `WebApiSkill` (custom skill) | Cần logic riêng mà không có skill dựng sẵn, ví dụ gọi một Azure Function để chia chunk theo cách tự viết. | Đây là cách mở rộng khi không có skill dựng sẵn: Search gọi API của bạn qua HTTP cho từng nhóm tài liệu. |

### 5.7b Danh sách skill dựng sẵn (đề hay hỏi "skill nào làm X")

Theo trang *Skills reference* (Microsoft Learn, 2026-11): **19 skill dựng sẵn** (14 built-in + 5 utility) và **2 loại custom**. Riêng **Document Layout** (`DocumentIntelligenceLayoutSkill`) không nằm trong bảng của trang đó nhưng vẫn có, được mô tả ở trang riêng (adv `14`). Hai skill "đọc tài liệu cả gói" cần phân biệt: **Content Understanding** (nhóm B, có trong bảng) và **Document Layout** (Document Intelligence, chia chunk theo heading).

| Nhóm | Skill | Làm gì | Ghi chú thi |
|---|---|---|---|
| **A. Built-in, gọi Foundry Tools** (tính tiền qua Foundry resource gắn vào skillset) | OCR | Đọc chữ trong ảnh | Cần `image_action` để có ảnh. |
| | Image Analysis | Mô tả nội dung ảnh | |
| | Azure Vision multimodal embeddings *(preview)* | Vector cho ảnh + text | |
| | Language Detection | Nhận diện ngôn ngữ | 1 mã ngôn ngữ / tài liệu. |
| | Key Phrase Extraction | Lấy cụm từ quan trọng | |
| | Entity Recognition | Người, địa điểm, tổ chức… | |
| | Entity Linking | Nối entity tới Wikipedia | |
| | PII Detection | Tìm và che thông tin cá nhân | |
| | Sentiment | Tích cực / trung lập / tiêu cực | |
| | Text Translation | Dịch | |
| | Custom Entity Lookup | Tìm từ trong danh sách tự định nghĩa | Không phải custom skill dù tên có "Custom". |
| **B. Built-in, gọi model/resource bạn deploy** | Azure OpenAI Embedding | Vector bằng model embedding của bạn | Integrated vectorization. |
| | GenAI Prompt | Gọi model chat để tóm tắt, phân loại, mô tả ảnh… | |
| | Azure Content Understanding (`ContentUnderstandingSkill`, `#Microsoft.Skills.Util.ContentUnderstandingSkill`) | Phân tích tài liệu (OCR + layout + mô tả ảnh) + chia chunk, 1 skill thay OcrSkill + MergeSkill + SplitSkill | Không có 20 doc miễn phí; không qua APIM; lab `03b`. |
| **C. Utility** (không gọi AI, hầu hết miễn phí, không cần key) | Document Extraction | Lấy nội dung từ **file** trong pipeline | Chỉ cần khi muốn tự điều khiển việc parse; bình thường indexer tự làm. |
| | Text Split | Chia text thành chunk/page | |
| | Text Merge | Ghép text, vd chữ OCR vào text gốc | |
| | Shaper | Gom field thành kiểu phức hợp | Hay dùng trước khi đưa vào knowledge store. |
| | Conditional | Lọc / gán mặc định theo điều kiện | |
| **D. Custom** (bạn tự viết code) | Web API | Gọi API HTTP của bạn | Logic riêng không có skill sẵn. |
| | AML | Gọi model trên Azure ML / Foundry | |

**Mẹo:** "đọc **file**" → Document Extraction · "chia chunk" → Text Split · "ghép chữ OCR" → Text Merge · "đọc chữ trong **ảnh**" → OCR · "tìm từ trong danh sách của mình" → Custom Entity Lookup · "logic riêng" → Web API.

### 5.8 Foundry IQ (agentic retrieval)

Knowledge base gom nhiều knowledge source lại với nhau. Khi nhận câu hỏi, LLM lập kế hoạch truy vấn rồi chạy truy vấn
trên các nguồn. KB trả về **dữ liệu trích xuất** (`extractiveData`) hoặc **câu trả lời tổng hợp** (`answerSynthesis`).

| Source (class · method · param) | Reasoning effort | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `KnowledgeBaseRetrievalRequest(retrieval_reasoning_effort=KnowledgeRetrievalMinimalReasoningEffort(), intents=)` | `minimal` | Ứng dụng đã có bộ lập truy vấn riêng, chỉ cần KB chạy các truy vấn đó thật rẻ và nhanh. | Không dùng LLM để lập kế hoạch nên rẻ nhất. Chỉ nhận `intents` (`KnowledgeRetrievalSemanticIntent`), **từ chối `messages`**: gửi lịch sử chat sẽ bị lỗi. |
| `KnowledgeBaseRetrievalRequest(retrieval_reasoning_effort=KnowledgeRetrievalLowReasoningEffort(), messages=)` | `low` | Chatbot hỗ trợ khách hàng thông thường, nhận câu hỏi hội thoại và tìm trên vài nguồn tri thức. | LLM lập kế hoạch một lượt và tự chọn nguồn, nên KB cần có model. Là mức cân bằng giữa chi phí và chất lượng. |
| `KnowledgeBaseRetrievalRequest(retrieval_reasoning_effort=KnowledgeRetrievalMediumReasoningEffort(), messages=)` | `medium` | Câu hỏi phức tạp nhiều vế như "bảo hành bao lâu và có bao gồm hư do nước không?", chấp nhận chậm hơn để đủ thông tin. | Thêm vòng truy vấn thứ hai nếu kết quả lượt đầu chưa đủ, nên tốn thời gian và chi phí hơn. Có thể đặt trần bằng `max_runtime_in_seconds`, `max_output_documents`. |
| `KnowledgeBaseRetrievalRequest(output_mode=KnowledgeRetrievalOutputMode.EXTRACTIVE_DATA)` | Output mode `extractiveData` | Bạn đã có agent hoặc LLM riêng và muốn tự kiểm soát prompt. KB chỉ đi tìm và đưa về các đoạn văn liên quan, sau đó LLM của bạn đọc các đoạn đó và viết câu trả lời. | KB trả về **đoạn trích nguyên văn**, KB **không** viết câu trả lời. Việc viết câu trả lời là phần của bạn. |
| `KnowledgeBaseRetrievalRequest(output_mode=KnowledgeRetrievalOutputMode.ANSWER_SYNTHESIS)` | Output mode `answerSynthesis` | Một chatbot đơn giản, ít code, muốn hỏi một câu là nhận ngay câu trả lời hoàn chỉnh. | KB tự dùng LLM để **viết sẵn câu trả lời kèm trích dẫn**. Vì vậy KB phải có model được cấu hình. Output mode ghi trong request sẽ ghi đè cấu hình mặc định của KB. |

Bản GA chỉ có 3 mức trên, mức `auto` mới là preview. Quyền RBAC: **Search Index Data Reader** để truy vấn,
**Search Service Contributor** để tạo hoặc sửa KB.

LLM là tùy chọn: `minimal` + `extractiveData` chạy được mà không cần LLM. Để so sánh Foundry IQ với AI Search thuần,
Azure AI Search tool và File Search, xem [mục 1c](#chon-retrieval).

**Phân quyền và nối với agent** (các mục này nằm ở REST hoặc cấu hình agent, lab 11 không chạy phần này):

| Source (REST · header · tool) | Chủ đề | Use case thực tế | Cần nhớ |
|---|---|---|---|
| Knowledge source: `ingestionPermissionOptions` | Lưu quyền lúc nạp | Nạp tài liệu từ Blob và muốn mỗi người chỉ thấy file mình được phép xem. | Chỉ dùng cho nguồn có index. Nguồn remote không cần vì không nạp dữ liệu vào index. |
| Header `x-ms-query-source-authorization` | Lọc quyền lúc hỏi | Chatbot nội bộ, nhân viên và quản lý hỏi cùng một câu nhưng được xem tài liệu khác nhau. | Gửi token của **người dùng**, lấy với scope `https://search.azure.com/.default`. Đang preview. Thiếu token thì kết quả **không được lọc**. |
| `MCPTool(allowed_tools=["knowledge_base_retrieve"], project_connection_id=)` | Nối KB với Foundry agent | Agent Foundry cần tra cứu một KB có nhiều nguồn. | Connection loại `RemoteTool` (preview), xác thực bằng managed identity của project. Identity này cần role **Search Index Data Reader**. |

### 5.8b Azure OpenAI On Your Data: Strictness

**On Your Data** là tính năng cũ của Azure OpenAI: gắn index AI Search vào chat để trả lời theo dữ liệu công ty. Tính năng này đã ngừng (14/10/2026) và được thay bằng Foundry IQ, nhưng **đề vẫn hỏi**.

| Tham số | Làm gì | Khi nào chỉnh |
|---|---|---|
| **Strictness** (1–5, mặc định 3) | **Ngưỡng liên quan**: tài liệu có điểm thấp hơn ngưỡng bị loại. **Tăng** Strictness = lọc mạnh hơn. | Đề nói "câu trả lời chưa đủ chính xác", "lọc tài liệu ít liên quan", "ưu tiên tài liệu liên quan nhất" → **tăng Strictness**. |
| Retrieved documents (top N, mặc định 5) | Số tài liệu điểm cao nhất được đưa vào model. | Tăng thì thêm ngữ cảnh nhưng cũng **thêm nhiễu**. Đây không phải cách lọc. |
| Limit responses to your data | Chỉ trả lời từ dữ liệu của bạn. | Khi không cho model dùng kiến thức chung. |
| Content data / File name / Title | Map field nào trong index chứa nội dung / tên file / tiêu đề. | Chỉ là cấu hình index, không ảnh hưởng độ liên quan. |

Mồi hay gặp: **hybrid search** (chỉ là cách tìm, không lọc theo độ liên quan) · **giảm chunk size** (chỉ đổi độ mịn của dữ liệu) · **tăng retrieved documents** (thêm nhiễu).

### 5.9 Chunking

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `SearchIndexerSkillset → SplitSkill(text_split_mode=TextSplitMode.PAGES, maximum_page_length=, page_overlap_length=)` | Fixed-size theo ký tự: SplitSkill `pages` | Bộ chính sách bảo hành dạng file `.txt`, không có heading, cần cắt nhỏ để embed và làm RAG. | SplitSkill **chỉ là fixed-size**, miễn phí, dễ đoán kích thước. Nên đặt overlap khoảng 10–15% để một ý bị cắt đôi vẫn còn trong chunk sau. |
| `SearchIndexerSkillset → SplitSkill(text_split_mode=TextSplitMode.SENTENCES)` | Theo câu: SplitSkill `sentences` | Trang FAQ với các câu trả lời ngắn, cần trích dẫn chính xác từng câu. | Mỗi câu thành một chunk. Chunk nhỏ nên dễ thiếu ngữ cảnh, LLM có thể không hiểu câu đứng một mình. |
| `REST 2026-11-01-preview: SplitSkill "unit": "azureOpenAITokens"` | Fixed-size theo **token** | Chunk phải vừa giới hạn token của model embedding (khuyến nghị khoảng 512 token), nhất là với tiếng Việt vốn tốn nhiều token hơn tiếng Anh. | Hiện chỉ có ở **preview, gọi qua REST**; SDK GA chưa có tham số `unit`. Khi bật, `maximumPageLength` và `pageOverlapLength` được tính bằng token thay vì ký tự. |
| `SearchIndexerSkillset → DocumentIntelligenceLayoutSkill(output_format=MARKDOWN, markdown_header_depth=)` | **Structure-aware** | Sổ tay nhân viên hoặc tài liệu kỹ thuật có heading và bảng, muốn mỗi chunk là một mục và biết chunk thuộc chương nào để trích dẫn. | Dùng **Document Layout skill**, chia theo **markdown header** (h1…h6). Đây là skill tính phí, và indexer phải bật `allow_skillset_to_read_file_data=True`. |
| `SearchIndexerSkillset → ContentUnderstandingSkill(chunking_properties=ContentUnderstandingSkillChunkingProperties(method=SEMANTIC, unit=TOKENS))` | **Semantic** chunking | Transcript cuộc họp hoặc blog không có heading, chủ đề thay đổi liên tục, cần cắt đúng chỗ chuyển ý. | Native qua **ContentUnderstandingSkill** (method `semantic`, unit `tokens`) hoặc tự viết custom skill (`WebApiSkill`). Đây **không phải** semantic ranker, hai khái niệm khác nhau hoàn toàn. |
| Không có skill dựng sẵn → `SplitSkill` (pages + overlap) hoặc `WebApiSkill` (tự viết) | Recursive / sliding window | File Markdown, code hoặc văn bản dài liên tục, muốn ưu tiên cắt ở ranh giới đoạn văn trước rồi mới cắt nhỏ hơn. | Không có skill dựng sẵn trong AI Search. Gần đúng bằng SplitSkill có overlap, hoặc đóng gói thuật toán của bạn thành custom skill. |
| `SearchIndexerIndexProjection(selectors=[SearchIndexerIndexProjectionSelector(parent_key_field_name=)], parameters=SearchIndexerIndexProjectionsParameters(projection_mode=IndexProjectionMode...))` | **Parent-child** (small-to-big) | Tìm trên chunk nhỏ cho chính xác, nhưng đưa cả văn bản cha cho LLM để đủ ngữ cảnh khi trả lời. | Dùng index projections: **SKIP** chỉ đưa chunk vào index, **INCLUDE** đưa cả tài liệu cha vào cùng index. Field `parent_key_field_name` phải là string filterable và không phải key. |

## 6. ⚠️ Bẫy đề thi

### 6.1 Chọn dịch vụ

- Đề nói **"kết hợp từ khoá chính xác + hiểu ngữ nghĩa"** → **Hybrid search** (search_text + vector_queries).
- Đề nói **"cải thiện thứ hạng kết quả, lấy câu trả lời trực tiếp/captions"** → bật **Semantic Ranker** (query_type=SEMANTIC + semantic config).
- Đề nói **"tự động ingest PDF scan từ blob, OCR rồi chunk + embed"** → **Indexer + Skillset** (OCR skill, Split skill, Embedding skill), không viết tay.
- **Bẫy OCR:** OcrSkill đọc `/document/normalized_images/*` → indexer PHẢI đặt `image_action = generateNormalizedImages`, nếu không normalized_images rỗng và OCR vô tác dụng.
- Đề nói **"ít skill nhất / 1 skill vừa OCR, vừa hiểu layout, vừa chunk"** → `ContentUnderstandingSkill` (mới, có semantic chunking) hoặc `DocumentIntelligenceLayoutSkill` (chunk theo heading). Cả hai nhận `file_data` → nhớ `allowSkillsetToReadFileData = true`; quên thì skill không có input.
- Đề nói **"ảnh/biểu đồ trong PDF phải tìm được bằng chữ, và lưu ảnh để hiển thị kèm câu trả lời"** → `ContentUnderstandingSkill` với `extractionOptions` có `images` + `modelName`/`modelDeployment` (mô tả ảnh chèn inline vào Markdown của chunk) + **knowledge store file projection** `/document/normalized_images/*` (lưu file ảnh ra blob). Ba công tắc độc lập: chỉ bật `images` thì có ảnh nhưng **không** có mô tả. `image_path` trong index là đường dẫn tương đối, không phải URL tải được (lab 03b).
- Đề nói **"agent tự quyết định truy vấn nhiều nguồn, permission-aware, có citation"** → **Foundry IQ knowledge base + agentic retrieval**.
- Đề nói **"dữ liệu nội bộ riêng tư"** → AI Search; **"thông tin web mới"** → Bing grounding. Đừng lẫn.
- Vector search cần index có **field vector** đã chứa embedding của tài liệu. Lúc truy vấn có 2 cách: app tự embed rồi gửi `VectorizedQuery`, hoặc gửi chữ bằng `VectorizableTextQuery` để **vectorizer** của index tự embed. Cả hai phía phải dùng cùng model embedding.
- Least privilege để agent chỉ **đọc** index RAG → role **Search Index Data Reader** (không phải Search Service Contributor).
- Số knowledge source tối đa mỗi knowledge base **tùy tier**: Free 3; Basic 10 (service Basic tạo trước 03/04/2024 chỉ 5); Standard và Storage Optimized 10.
- **Replica là để nhiều người hỏi cùng lúc, partition là để chứa nhiều dữ liệu.** Đề cho 500 user cùng truy vấn, index đã tối ưu, latency vẫn cao. Đáp án dễ nhầm là thêm partition. Đáp án đúng là **thêm replica**: mỗi replica là một bản sao đầy đủ của index, phục vụ query song song nên tăng số query mỗi giây (QPS). Partition chỉ tăng dung lượng lưu trữ và tốc độ indexing. Tăng tần suất indexer chỉ làm dữ liệu mới hơn, không tăng sức chịu query.
- **Agent cần tra AI Search lúc đang trò chuyện → dùng tool có sẵn.** Đáp án dễ nhầm là tự viết Azure Function bọc Search SDK rồi gắn vào agent. Cách đó chạy được nhưng thừa code. Đáp án đúng là **gắn index làm Azure AI Search tool / knowledge tool của agent** (lab 06/05). System prompt không tự gọi API được; snapshot index ra storage mỗi đêm thì dữ liệu cũ.

### 6.2 Chọn option

- **`QueryType` không có "vector".** Đề hỏi giá trị `query_type` nào để chạy hybrid trên `SearchClient.search()`, và cho sẵn đáp án "vector" hay "hybrid". Đáp án đúng: `QueryType` chỉ có `simple`, `full`, `semantic`; hybrid là truyền `search_text` cùng `vector_queries`. Riêng trong **agent tool** AI Search (`AISearchIndexResource(query_type=AzureAISearchQueryType...)`) thì `vector` và `vector_semantic_hybrid` mới là giá trị hợp lệ.
- **Semantic cần semantic configuration.** Đề cho index chưa cấu hình gì thêm rồi hỏi vì sao truy vấn `semantic` báo lỗi. Đáp án dễ chọn nhầm là "chưa bật vector". Đáp án đúng: index thiếu semantic configuration (`SemanticSearch`), vì ranker cần biết field nào là title, field nào là content.
- **Semantic không hiểu cú pháp Lucene.** Đề cho truy vấn `title:laptop~1` chạy với `semantic` và hỏi sao không ra kết quả mong đợi. Lý do: `semantic` dùng parser simple, nên `title:`, `~`, `^` bị coi là chữ thường. Muốn dùng cú pháp đó thì phải chọn `full`.
- **Caption và answer chỉ có extractive.** Đề hỏi cấu hình semantic để có câu trả lời "do AI viết lại" và đưa ra lựa chọn "abstractive". Đáp án đúng: semantic ranker chỉ có `extractive`, tức trích nguyên văn từ tài liệu. Muốn câu trả lời viết lại thì phải dùng LLM (RAG) hoặc Foundry IQ `answerSynthesis`.
- **Dấu trừ với search mode `any`.** Đề cho truy vấn `wireless -bluetooth` mà kết quả vẫn ra gần hết tài liệu, hỏi cần sửa gì. Đáp án dễ nhầm là đổi query type sang `full`. Đáp án đúng: đổi search mode sang `all`, vì với `any` câu truy vấn thành "wireless OR NOT bluetooth".
- **Post-filter có thể thiếu kết quả.** Đề cho truy vấn vector kèm filter, cần đủ k kết quả nhưng chỉ nhận được vài cái. Đáp án đúng: dùng pre-filter (`VectorFilterMode.PRE_FILTER`, cũng là mặc định). Post-filter lấy k láng giềng trước rồi mới lọc, nên có thể còn **ít hơn k**.
- **Hybrid gộp bằng RRF, không cộng điểm.** Đề hỏi Azure AI Search gộp kết quả từ khoá và vector thế nào, với lựa chọn "cộng điểm BM25 và cosine". Đáp án đúng: Reciprocal Rank Fusion (RRF), dựa trên thứ hạng. Vì vậy điểm hybrid rất nhỏ (khoảng 0,01–0,03) và không so được với điểm BM25.
- **Thuộc tính field quyết định filter/sort/facet.** Đề cho field đã `searchable` rồi hỏi sao filter, sort hay facet trên nó lại lỗi. Đáp án đúng: field phải bật đúng `filterable`, `sortable` hoặc `facetable`; `searchable` chỉ dành cho full-text.
- **`oversampling` chỉ dùng với field có nén.** Đề đặt `oversampling` trên field vector bình thường rồi hỏi vì sao lỗi 400. Lý do: oversampling chỉ hợp lệ khi field có compression (scalar hoặc binary quantization) và bật rescoring.
- **Scoring profile không đổi điểm vector.** Đề muốn ưu tiên sản phẩm rating cao trong truy vấn vector thuần và chọn scoring profile. Đáp án đúng: scoring profile chỉ tác động lên điểm text; khi dùng với semantic thì phải đặt `ranking_order=BoostedRerankerScore` thì profile mới có tác dụng lên thứ hạng cuối.
- **Filter không phân biệt hoa thường cần normalizer.** Đề muốn `brand eq 'samsung'` khớp cả "SAMSUNG" và chọn đổi analyzer. Đáp án đúng: dùng normalizer `lowercase`, vì filter không đi qua analyzer.
- **SplitSkill không làm semantic chunking.** Đề cần chia transcript theo chỗ đổi chủ đề và đưa SplitSkill ra làm đáp án. Đáp án đúng: SplitSkill chỉ chia fixed-size (theo ký tự hoặc theo câu). Semantic chunking dùng `ContentUnderstandingSkill` (method `semantic`) hoặc custom skill.
- **Chia theo token là preview.** Đề hỏi cách cấu hình SplitSkill đếm theo token bằng SDK GA. Đáp án đúng: tham số `unit=azureOpenAITokens` hiện chỉ có ở API **preview**, phải gọi qua REST; SDK GA chưa có tham số này.
- **Structure-aware chunking dùng Document Layout skill.** Đề có tài liệu nhiều heading và bảng, muốn chunk theo từng mục, và đưa SplitSkill ra làm đáp án. Đáp án đúng: **Document Layout skill** với output markdown, chia theo header h1…h6. SplitSkill không biết cấu trúc tài liệu.
- **Layout skill + SplitSkill, không phải chọn 1 trong 2.** Đề có mục rất dài vượt giới hạn token của model embedding và hỏi cần thêm gì sau Document Layout skill. Đáp án đúng: thêm `SplitSkill` cắt tiếp từng mục (`/document/markdownDocument/*/content`). Layout skill chia theo heading chứ không giới hạn độ dài. Ngược lại, `ContentUnderstandingSkill` có `chunking_properties` sẵn nên **không cần** SplitSkill.
- **Semantic chunking khác semantic ranker.** Đề dùng chữ "semantic" để gây nhầm giữa hai tính năng. Semantic chunking là cách **chia tài liệu** lúc nạp dữ liệu; semantic ranker là cách **xếp hạng lại kết quả** lúc truy vấn. Hai thứ không liên quan đến nhau.
- **Parent-child cần field cha đúng chuẩn.** Đề hỏi vì sao index projection báo lỗi hoặc kết quả bị lẫn tài liệu cha. Lý do: field `parent_key_field_name` phải là string filterable và không phải key; với mode INCLUDE thì truy vấn chunk phải lọc `parent_id ne null` để không trả lẫn tài liệu cha.
- **Foundry IQ không tự bật phân quyền.** Đề nói người dùng thấy tài liệu không được phép xem dù nguồn đã bật quyền. Đáp án đúng: kiểm tra xem request có gửi token người dùng qua `x-ms-query-source-authorization` không. Thiếu token thì kết quả không được lọc. Với nguồn có index, còn phải lưu quyền lúc nạp bằng `ingestionPermissionOptions`.
- **Foundry IQ `minimal` không nhận `messages`.** Đề muốn agentic retrieval rẻ nhất nhưng vẫn gửi lịch sử chat. Đáp án đúng: `minimal` chỉ nhận `intents`; gửi `messages` sẽ bị từ chối. Muốn gửi hội thoại thì phải dùng `low` hoặc `medium`. Ngoài ra bản GA không có mức `auto`, đó chỉ là preview.
- **Custom skill gọi API ngoài thỉnh thoảng timeout.** Đáp án dễ nhầm là retry với exponential backoff trong skill, hết lượt retry thì báo lỗi lên indexer. Cách này vẫn làm **hỏng cả lần chạy** khi lỗi kéo dài. Đáp án đúng là **skill trả về kết quả rỗng (null) khi timeout, cho indexer chấp nhận lỗi một phần (`maxFailedItems` / `maxFailedItemsPerBatch`), rồi chạy lại incremental cho những tài liệu bị lỗi**. Như vậy chỉ vài tài liệu bị ảnh hưởng, không phải index lại toàn bộ.
- **API bên ngoài giới hạn 100 request/giây, indexer đẩy 1.000 tài liệu/giây.** Đáp án đúng là **`batchSize` + `degreeOfParallelism` để giới hạn số call chạy cùng lúc, cộng thêm token bucket (bộ giới hạn tốc độ) trong code của skill**. Hai tham số kia chỉ giới hạn **số call đang chạy**, không ép được **số call mỗi giây**; token bucket mới giữ đúng mức 100 RPS. Tăng batch size không giảm số call ra API ngoài. Gặp 429 mà retry ngay chỉ làm bị chặn nặng hơn, phải backoff.
- **Skill chậm làm mỗi lần re-index rất lâu.** Thấy chữ **"re-indexing"** thì nghĩ ngay tới **skillset execution cache** (incremental enrichment). Indexer lưu output của skill vào Azure Storage; tài liệu nào input không đổi thì lấy lại kết quả cũ, không gọi skill nữa. Chạy song song vẫn phải gọi skill cho từng tài liệu; tăng timeout chỉ cho chạy lâu hơn; đổi region chỉ giảm độ trễ mạng.

### 6.3 Bẫy từ đề practice

- **P5-23 — Tóm tắt khiếu nại của khách thật chính xác mà vẫn giảm chi phí.** Đúng là **RAG với Azure AI Search làm grounding data**. Mồi: prompt engineering không có dữ liệu ngoài (không giải quyết nhu cầu dữ liệu riêng) · dùng model không grounding (kém chính xác) · fine-tune (đắt hơn nhiều, không lấy được dữ liệu mới).
- **P6-02 + P6-14 — On Your Data: lọc tài liệu ít liên quan / ưu tiên tài liệu liên quan nhất.** Đúng là **tăng Strictness**. Mồi: Retrieved documents (chỉ là số tài liệu lấy về, tăng thì thêm nhiễu) · Content data / File name (chỉ map field) · hybrid search · giảm chunk size.
- **P3-2 — Trích nội dung từ file bên trong skillset.** Đúng là **`Microsoft.Skills.Util.DocumentExtractionSkill`**. KeyPhrase, Split, EntityRecognition đều chạy trên text có sẵn, không đọc file. Bình thường indexer tự tách nội dung file nên không cần skill này; dùng khi muốn tự điều khiển việc parse/đặt tên/chia chunk.
- **P4-10 — Lưu enrichment ra bảng để phân tích.** Đúng là **knowledge store + table projection**. Synonym map, suggester, scoring profile là tính năng truy vấn.
- **P5-40 — Agent nhận ảnh + câu hỏi, index phải giữ trang và bounding region của ảnh, tìm được bằng chữ hoặc ảnh.** Đúng là **vision-enabled chat model** + **Document Layout skill và multimodal embeddings**. Mồi: Document Extraction + text embeddings · image verbalization · Text Split + image embeddings · embedding model / speech synthesis / model chỉ-text cho phần agent.
- **P4-44 — QPS tăng gấp đôi, dữ liệu không đổi.** Thêm **replica** (partition dành cho dữ liệu lớn hơn).

## 7. Tình huống → chọn gì

| Chủ đề | Tình huống | Chọn gì | Vì sao |
|---|---|---|---|
| AI Search · Query type | Người dùng hay gõ sai chính tả (vd "laptp") nhưng vẫn muốn ra kết quả đúng. | Đặt `query_type=full` và thêm `~` sau từ khoá để bật fuzzy, vd `laptp~1`. | Fuzzy `~` là cú pháp Lucene nên chỉ chạy với `full`. Với `simple` hoặc `semantic`, dấu `~` bị coi là chữ thường nên không ra kết quả. |
| AI Search · Query type | Người dùng hỏi cả câu tự nhiên (vd "chính sách đổi trả laptop thế nào?") và muốn kết quả đúng ý nhất nằm trên cùng. | Chạy hybrid (gửi `search_text` cùng `vector_queries`) và đặt `query_type=semantic` để semantic ranker xếp hạng lại. | Vector bắt được ý nghĩa dù không trùng từ khoá, từ khoá bắt được từ chính xác, còn semantic ranker đưa kết quả hợp ý nhất lên đầu. Index phải có semantic configuration. |
| AI Search · Search mode | Khách tìm "tai nghe wireless nhưng không phải bluetooth" (`wireless -bluetooth`), mọi từ khoá đều phải khớp. | Đặt `search_mode=all`. | Với mặc định `any`, truy vấn thành "wireless OR NOT bluetooth" nên ra gần hết tài liệu. Đổi sang `full` không sửa được lỗi này. |
| AI Search · Semantic ranker | Trang hỗ trợ muốn hiện ngay một câu trả lời trực tiếp ở đầu trang, giống "featured snippet" của Google. | Dùng `query_type=semantic` và `query_answer=extractive` (chỉnh thêm `query_answer_count`, `query_answer_threshold` nếu cần). | Answer là câu lấy nguyên văn từ tài liệu, không có kiểu "abstractive". Nếu không câu nào đủ tin cậy thì answer có thể rỗng. |
| AI Search · Vector | Truy vấn vector có kèm filter (vd giá dưới 100 đô), cần đủ k kết quả nhưng chỉ nhận được vài cái. | Đặt `vector_filter_mode=preFilter` (đây cũng là mặc định). | Pre-filter lọc trước rồi mới tìm k láng giềng, nên đủ k nếu có dữ liệu. Post-filter lấy k láng giềng trước rồi mới lọc, nên có thể còn ít hơn k, thậm chí 0. |
| AI Search · Vector | Ứng dụng chỉ muốn gửi chữ, không muốn tự gọi model embedding mỗi lần người dùng hỏi. | Cấu hình **vectorizer** trên vector profile của index và truy vấn bằng `VectorizableTextQuery(text=)`. | Vectorizer giúp Search tự embed câu hỏi lúc truy vấn. Thiếu vectorizer thì truy vấn bằng text không chạy. |
| AI Search · Vector | Index có hàng chục triệu vector, tốn quá nhiều bộ nhớ, cần nén lại. | Bật scalar hoặc binary quantization (`compressions`), kèm rescoring và `oversampling`. | Scalar nhỏ hơn khoảng 4 lần, binary khoảng 28–32 lần. Nén làm giảm độ chính xác nên cần rescoring và oversampling để bù lại. |
| AI Search · Scoring profile | Muốn ưu tiên tin mới đăng gần đây hoặc sản phẩm có rating cao lên trên. | Tạo scoring profile có hàm `freshness` (theo ngày) hoặc `magnitude` (theo rating), rồi truyền `scoring_profile=` khi search. | Scoring profile cộng điểm theo nghiệp vụ. Lưu ý nó chỉ tác động lên điểm text, không đổi điểm của truy vấn vector thuần. |
| AI Search · Analyzer | Người dùng Việt gõ không dấu (vd "chong nuoc") nhưng vẫn phải tìm ra "chống nước". | Gán analyzer có ASCII folding cho field, vd `standardasciifolding.lucene` (hoặc custom analyzer có token filter `asciifolding`). | ASCII folding bỏ dấu khi tách từ nên chữ có dấu và không dấu khớp nhau. Analyzer chỉ đặt được lúc tạo field. |
| Indexer · Skillset | Công ty có kho hợp đồng giấy được scan thành PDF, cần đọc chữ trong ảnh để tìm kiếm được. | Dùng indexer với `image_action=generateNormalizedImages` và skillset có `OcrSkill` (thêm `MergeSkill` để ghép chữ OCR vào nội dung). | PDF scan chỉ là ảnh, không có chữ để index. Thiếu `image_action` thì OcrSkill không có ảnh để đọc. |
| Indexer · Skillset | Kho PDF có bảng kéo dài nhiều trang, muốn ít skill nhất mà vẫn ra chunk Markdown giữ nguyên bảng và có số trang để trích dẫn. | Dùng 1 `ContentUnderstandingSkill` (input `file_data`, output `text_sections`, `extraction_options=["locationMetadata"]`) và bật `allow_skillset_to_read_file_data=True` trên indexer. | Skill gọi thẳng Content Understanding nên tự OCR, hiểu layout và chunk; thay được cả OCR + Merge + Split. DI Layout skill không nhận bảng kéo dài nhiều trang và chunk không vượt trang. |
| RAG | Tóm tắt khiếu nại của khách phải chính xác theo dữ liệu công ty, đồng thời giảm chi phí. | **RAG với Azure AI Search** làm grounding data. | Đưa đúng dữ liệu riêng vào prompt; rẻ hơn fine-tune nhiều và luôn dùng dữ liệu mới. |
| On Your Data | Chat dùng "On Your Data" trả lời chưa chính xác, cần lọc bớt tài liệu ít liên quan. | **Tăng Strictness**. | Strictness là ngưỡng liên quan; tăng retrieved documents chỉ thêm nhiễu. |
| Multimodal | Kỹ thuật viên gửi ảnh + câu hỏi; index sổ tay phải giữ trang và vị trí ảnh, tìm được bằng chữ hoặc ảnh. | **Vision-enabled chat model** + **Document Layout skill + multimodal embeddings**. | Model đọc được ảnh; layout giữ vị trí; ảnh và chữ nằm chung một không gian vector. |
| Foundry IQ | Ứng dụng đã tự lập sẵn truy vấn và muốn chạy agentic retrieval rẻ, nhanh nhất. | Đặt reasoning effort `minimal` và gửi truy vấn qua `intents` (không gửi `messages`). | `minimal` không dùng LLM lập kế hoạch nên rẻ nhất. Nó từ chối `messages`, nên gửi lịch sử chat sẽ bị lỗi. |
| Foundry IQ | Chatbot đơn giản, ít code, muốn hỏi một câu là KB trả về ngay câu trả lời hoàn chỉnh kèm trích dẫn. | Đặt `output_mode=answerSynthesis`, và KB phải có model được cấu hình. Muốn KB nhận cả lịch sử chat (`messages`) thì đặt thêm reasoning effort `low` hoặc `medium`. | Với `answerSynthesis`, KB tự dùng LLM viết câu trả lời có trích dẫn. Còn `extractiveData` chỉ trả về đoạn trích nguyên văn, bạn phải tự viết câu trả lời. Output mode và reasoning effort là hai lựa chọn riêng. |
| Chunking | Sổ tay hoặc tài liệu kỹ thuật có heading rõ ràng, muốn mỗi chunk là một mục. | Dùng **Document Layout skill** với output markdown, chia theo markdown header (h1…h6). | Skill này hiểu cấu trúc tài liệu nên chunk theo đúng từng mục. SplitSkill chỉ cắt theo kích thước, không biết heading. Mục nào quá dài thì thêm SplitSkill phía sau để cắt nhỏ tiếp. |
| Chunking | Transcript cuộc họp hoặc blog không có heading, chủ đề thay đổi liên tục, cần cắt đúng chỗ chuyển ý. | Dùng semantic chunking qua `ContentUnderstandingSkill` (method `semantic`), hoặc tự viết custom skill (`WebApiSkill`). | SplitSkill chỉ cắt fixed-size nên dễ cắt giữa một ý. Semantic chunking khác hoàn toàn semantic ranker. |
| Chunking | Muốn tìm trên chunk nhỏ cho chính xác, nhưng đưa cả văn bản cha cho LLM để đủ ngữ cảnh khi trả lời. | Dùng parent-child (small-to-big) với **index projections** (mode `SKIP` hoặc `INCLUDE`). | Chunk nhỏ giúp tìm trúng, văn bản cha giúp LLM đủ ngữ cảnh. Field `parent_key_field_name` phải là string filterable và không phải key. |
| Agent tool | Agent Foundry dùng tool Azure AI Search để làm RAG và cần chất lượng truy xuất tốt nhất. | Đặt `query_type` của tool là `AzureAISearchQueryType.VECTOR_SEMANTIC_HYBRID`. | Mức này gộp từ khoá, vector và semantic ranker nên cho kết quả tốt nhất. Giá trị này chỉ có ở agent tool, `SearchClient.search()` không có `query_type` "vector" hay "hybrid". |
| AI Search · Scale | Số người dùng tăng lên 500, nhiều người truy vấn cùng lúc nên latency cao, index đã tối ưu. | Thêm **replica**. | Mỗi replica là một bản sao index phục vụ query song song nên tăng QPS. Partition chỉ tăng dung lượng lưu trữ và tốc độ indexing. |
| AI Search · Scale | Trace cho thấy bước vector search thường 200 ms nhưng thỉnh thoảng lên 3 giây. | Xem lại cấu hình **replica và partition** của AI Search. | Chậm thỉnh thoảng ở bước search là dấu hiệu search service quá tải. Lỗi ở model sẽ nằm ở span gọi LLM, không phải span search. |
| Indexer · Skill | Custom skill gọi API ngoài, API này thỉnh thoảng timeout và làm hỏng cả lần chạy indexer. | Skill trả về null khi timeout, đặt `maxFailedItems` cho indexer, rồi chạy lại incremental. | Chỉ những tài liệu lỗi bị ảnh hưởng, còn lại vẫn được index; không phải chạy lại toàn bộ kho tài liệu. |
| Indexer · Skill | API ngoài giới hạn 100 request/giây, indexer lại đẩy rất nhiều tài liệu cùng lúc. | `batchSize` + `degreeOfParallelism` để giới hạn số call cùng lúc, cộng token bucket trong code của skill. | Giới hạn số call cùng lúc chưa đủ để giữ đúng mức "mỗi giây"; token bucket mới làm được việc đó. |
| Indexer · Skill | Custom skill rất chậm làm mỗi lần re-index tốn hàng giờ, dù phần lớn tài liệu không đổi. | Bật **skillset execution cache** (incremental enrichment). | Output của skill được lưu trong Azure Storage và dùng lại cho tài liệu không đổi, nên skill chậm chỉ chạy cho tài liệu mới hoặc đã sửa. |

## 8. Lab advanced nào học gì

Chạy: `uv run 06_rag_and_foundry_iq_grounding/advanced_labs/<file>.py` (đứng ở thư mục gốc repo).

| File | Chủ đề |
|---|---|
| `advanced_labs/01_query_type_simple_full_semantic.py` | So sánh 3 query type trên cùng truy vấn |
| `advanced_labs/02_search_mode_any_all_simple_syntax.py` | Any vs all, cú pháp simple |
| `advanced_labs/03_full_lucene_fuzzy_proximity_boost_regex_highlight.py` | Cú pháp Lucene đầy đủ và highlight |
| `advanced_labs/04_filter_facets_orderby_select_paging.py` | Filter OData, facet, sort, phân trang |
| `advanced_labs/05_semantic_ranker_captions_answers_options.py` | Semantic ranker, caption, answer |
| `advanced_labs/06_vector_query_knn_exhaustive_weight_filter_mode.py` | Vector query, HNSW, quantization, pre/post filter |
| `advanced_labs/07_hybrid_vector_semantic_filter_combo.py` | Kết hợp hybrid, semantic và filter |
| `advanced_labs/08_scoring_profiles_functions_statistics.py` | Scoring profile và BM25 |
| `advanced_labs/09_analyzers_normalizers_synonyms.py` | Analyzer, normalizer, synonym |
| `advanced_labs/10_indexer_datasource_skillset_options_offline.py` | Tuỳ chọn indexer, data source, skillset (offline) |
| `advanced_labs/11_foundry_iq_retrieval_effort_output_mode_source_params.py` | Reasoning effort và output mode của Foundry IQ |
| `advanced_labs/12_chunking_fixed_size_characters_split_skill.py` | SplitSkill pages/sentences, overlap |
| `advanced_labs/13_chunking_fixed_size_tokens_preview_rest.py` | Chia theo token (preview, REST) |
| `advanced_labs/14_chunking_structure_aware_document_layout_skill.py` | Document Layout skill, chia theo markdown header |
| `advanced_labs/15_chunking_semantic_embedding_breakpoints.py` | Semantic chunking |
| `advanced_labs/16_chunking_recursive_character_local.py` | Recursive và sliding window (offline) |
| `advanced_labs/17_chunking_parent_child_small_to_big_projection_modes.py` | Parent-child, projection SKIP vs INCLUDE |

Chương: [◀ 05](../05_multi_agent_orchestration_patterns/_REVIEW.md) [07 ▶](../07_vision_language_and_speech/_REVIEW.md)

> Tài liệu ôn tập — không phải nguồn chính thức; luôn đối chiếu Microsoft Learn 2026 (API Foundry IQ/agentic retrieval còn đổi).
