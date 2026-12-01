# 06 · advanced_labs: Azure AI Search, Foundry IQ và chunking (ôn AI-103)

> Chạy lab: `uv run 06_rag_and_foundry_iq_grounding/advanced_labs/<file>.py`.
> Mỗi lab tự tạo tài nguyên tạm và tự xoá khi chạy xong. Biến `.env` cần dùng được ghi ở header từng file.

## 1. Chương này đề thi hỏi gì

Đề thường cho một tình huống tìm kiếm hoặc RAG rồi hỏi nên **chọn option nào**: loại truy vấn
(simple/full/semantic), chế độ khớp (any/all), lọc vector trước hay sau, có cần semantic ranker không,
nên chunk tài liệu theo cách nào, và nên chọn mức reasoning effort nào cho Foundry IQ. Phần này
không cần thuộc SDK, chỉ cần hiểu **cái gì dùng cho việc gì** và các bẫy hay gặp.

## 2. Bản đồ khái niệm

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

## 3. Từng chủ đề

### 3.1 Query type

Hiện có đúng **3 giá trị**: `simple` (mặc định), `full` (Lucene) và `semantic`. Giá trị `semantic` dùng parser
simple và thêm bước rerank L2, và bắt buộc index phải có **semantic configuration**.

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| `simple` | Ô tìm kiếm thông thường | Toán tử `+ - \| * "" ()` |
| `full` | Sửa lỗi chính tả, tìm theo field, tăng trọng số | `title:x`, fuzzy `laptp~1`, proximity `"a b"~5`, boost `^`, regex `/.../`, wildcard |
| `semantic` | Câu hỏi tự nhiên | Cần semantic config, không có giá trị "vector" hay "hybrid" |

### 3.2 Search mode

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| `any` (mặc định) | Muốn nhiều kết quả | `wireless -bluetooth` với `any` thành "wireless OR NOT bluetooth" nên ra gần hết |
| `all` | Phải khớp tất cả từ khoá | Dùng `all` khi có toán tử loại trừ `-` |

### 3.3 Filter, facet, sort

Filter viết bằng OData và chỉ chạy trên field được đánh dấu **filterable**. Tương tự, facet cần field
**facetable**, sort cần field **sortable**.

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| `filter` | Lọc category, giá, tenant | `search.in(category, 'A,B')`, mảng: `tags/any(t: t eq 'x')` |
| `geo.distance` | Cửa hàng trong vòng 10 km | Dùng được cả trong filter lẫn sort |
| `facets` | Đếm theo danh mục hoặc khoảng giá | `"price,interval:500"`; GeographyPoint không facet được |
| `order_by` | Sắp theo giá hoặc ngày | Field là collection thì không sort được |
| `top` / `skip` | Phân trang | `skip` tối đa 100.000 |

### 3.4 Semantic ranker

Semantic ranker xếp hạng lại **top 50** kết quả L1, cho điểm `reranker_score` từ 0 đến 4. Ranker chỉ chạy khi `query_type=semantic`.

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| Caption `extractive` | Lấy đoạn trích mỗi tài liệu đưa vào prompt | Chỉ có extractive, **không có abstractive**; tắt highlight để caption không lẫn thẻ HTML |
| Answer `extractive` | Câu trả lời trực tiếp kiểu featured snippet | Kết quả có thể rỗng; chỉnh bằng count và threshold |
| Error mode `partial` | Chatbot có SLA chặt | Dùng kèm max wait: nếu L2 chạy quá lâu thì trả kết quả L1 |

### 3.5 Vector và hybrid

**Hybrid** là gửi cả từ khoá lẫn vector trong cùng truy vấn. Hai danh sách kết quả được gộp bằng **RRF**, nên điểm cuối rất nhỏ (khoảng 0,01–0,03).

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| `VectorizedQuery` | Ứng dụng tự gọi model embedding | Gửi vector có sẵn |
| `VectorizableTextQuery` | Không muốn tự embed lúc truy vấn | Index cần **vectorizer** (integrated vectorization) |
| Filter **pre** (mặc định) | Vector kết hợp filter, cần đủ k kết quả | Lọc trước nên luôn đủ k và chính xác |
| Filter **post** | Filter chỉ loại rất ít tài liệu | Lọc sau nên có thể trả **ít hơn k** kết quả |
| `weight` | Tăng hoặc giảm vai trò của vector trong RRF | Câu hỏi tự nhiên thì tăng, mã SKU thì giảm |
| `exhaustive=True` | Đo recall của HNSW | Brute-force nên chậm với dữ liệu lớn |
| HNSW / Exhaustive KNN | HNSW: ANN nhanh. Exhaustive: chính xác 100% | Embedding OpenAI dùng metric cosine |
| Scalar / Binary quantization | Tiết kiệm bộ nhớ vector | Scalar nhỏ hơn khoảng 4 lần, binary khoảng 28–32 lần; dùng thêm rescoring và oversampling |

### 3.6 Scoring profile và analyzer

Scoring profile chỉ tác động lên **điểm text**. Analyzer quyết định cách tách từ và chỉ đặt được lúc tạo field.

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| `TextWeights` | Khớp ở tiêu đề quan trọng hơn khớp ở nội dung | Đặt trọng số theo field |
| Hàm magnitude / freshness / distance / tag | Ưu tiên rating cao, tin mới, gần tôi, hợp sở thích | Field dùng trong hàm phải filterable |
| `<lang>.microsoft` / `<lang>.lucene` | Tìm theo ngôn ngữ | Microsoft dùng lemmatization, Lucene dùng stemming; tiếng Việt chỉ có `vi.microsoft` |
| `standardasciifolding.lucene` | Tìm không dấu | Hoặc custom analyzer có `asciifolding` |
| Normalizer `lowercase` | Filter/sort không phân biệt hoa thường | Áp cho filter, sort và facet, không áp cho full-text |
| `SynonymMap` | "notebook" phải ra "laptop" | `a, b, c` là tương đương hai chiều; `a => b` là một chiều |

### 3.7 Indexer và skillset

Indexer kéo dữ liệu từ nguồn vào index theo lịch. Thứ tự xử lý: **field mappings** chạy trước skill,
còn **output field mappings** chạy sau skill.

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| `image_action=generateNormalizedImages` + OcrSkill (+ MergeSkill) | PDF scan cần OCR | `image_action` khác `none` bắt buộc phải có skillset |
| `parsing_mode=delimitedText` | CSV, mỗi dòng thành một tài liệu | Bật `first_line_contains_headers` |
| FieldMapping `base64Encode` | Lấy key từ đường dẫn blob | Áp lên `metadata_storage_path` |
| Change / deletion detection | Cập nhật SQL theo kiểu incremental | High water mark + soft delete column |
| Gắn AI Services account | Skill tính phí | Không gắn thì chỉ được 20 tài liệu miễn phí mỗi indexer mỗi ngày |
| `WebApiSkill` (custom skill) | Logic riêng, ví dụ chạy trên Azure Function | Cách mở rộng khi không có skill dựng sẵn |

### 3.8 Foundry IQ (agentic retrieval)

Knowledge base gom nhiều knowledge source lại với nhau. Khi nhận câu hỏi, LLM lập kế hoạch truy vấn rồi chạy truy vấn
trên các nguồn. KB trả về **dữ liệu trích xuất** (`extractiveData`) hoặc **câu trả lời tổng hợp** (`answerSynthesis`).

| Reasoning effort | Use case thực tế | Cần nhớ |
|---|---|---|
| `minimal` | Rẻ, nhanh, ứng dụng tự lập truy vấn | Không dùng LLM để lập kế hoạch; chỉ nhận `intents`, **từ chối `messages`** |
| `low` | Chatbot thông thường | Lập kế hoạch một lượt và tự chọn nguồn |
| `medium` | Câu hỏi phức tạp nhiều vế | Thêm vòng truy vấn thứ hai |

Bản GA chỉ có 3 mức trên, mức `auto` mới là preview. Quyền RBAC: **Search Index Data Reader** để truy vấn,
**Search Service Contributor** để tạo hoặc sửa KB.

### 3.9 Chunking

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| Fixed-size theo ký tự: SplitSkill `pages` | Văn bản thuần, không có cấu trúc | SplitSkill **chỉ là fixed-size**; overlap khoảng 10–15% |
| Theo câu: SplitSkill `sentences` | FAQ ngắn, cần trích dẫn chính xác | Chunk nhỏ nên dễ thiếu ngữ cảnh |
| Fixed-size theo **token** | Khớp giới hạn token của model embedding | Hiện chỉ có ở **preview, gọi qua REST**; SDK GA chưa có |
| **Structure-aware** | Sổ tay, tài liệu kỹ thuật có heading và bảng | **Document Layout skill**, chia theo **markdown header** (h1…h6) |
| **Semantic** chunking | Transcript, blog có chuyển chủ đề | Native qua **ContentUnderstandingSkill** (method `semantic`, unit `tokens`) hoặc tự viết custom skill; **không phải** semantic ranker |
| Recursive / sliding window | Markdown, code, văn bản dài liên tục | Không có skill dựng sẵn; gần đúng bằng SplitSkill có overlap |
| **Parent-child** (small-to-big) | Tìm trên chunk nhỏ nhưng đưa ngữ cảnh lớn cho LLM | Dùng index projections: **SKIP** chỉ đưa chunk vào index, **INCLUDE** đưa cả tài liệu cha vào cùng index |

## 4. ⚠️ Bẫy đề thi

- `QueryType` chỉ có simple/full/semantic. Trong **agent tool** AI Search thì `vector` và `vector_semantic_hybrid` mới là giá trị hợp lệ của `query_type`.
- `semantic` mà index không có semantic configuration thì truy vấn bị lỗi.
- Caption và answer của semantic ranker **chỉ có extractive**, không có abstractive.
- `-term` với search mode `any` cho ra gần như tất cả tài liệu, nên phải đổi sang `all`.
- Vector post-filter có thể trả **ít hơn k** kết quả. Muốn đủ k thì dùng pre-filter.
- Hybrid gộp bằng **RRF**, không phải cộng điểm.
- Field chưa bật filterable, sortable hoặc facetable thì filter, sort hay facet trên field đó đều bị lỗi.
- SplitSkill **không** làm semantic chunking, chỉ chia fixed-size.
- Chia theo đơn vị token là tính năng **preview**, chỉ gọi được qua REST.
- Structure-aware chunking dùng **Document Layout skill**, không phải SplitSkill.
- Semantic chunking và semantic ranker là hai khái niệm khác nhau.
- Foundry IQ effort `minimal` không nhận `messages`; GA không có `auto`.

## 5. Tình huống → chọn gì

| Tình huống | Chọn |
|---|---|
| Người dùng gõ sai chính tả | `full` + fuzzy `~` |
| Câu hỏi tự nhiên, cần hiểu ý người hỏi | Hybrid kết hợp `semantic` |
| Cần câu trả lời trực tiếp | Semantic answer `extractive` |
| Phải khớp tất cả từ khoá | Search mode `all` |
| Vector kết hợp filter nhưng thiếu kết quả | Pre-filter |
| Không muốn tự embed lúc truy vấn | Vectorizer + `VectorizableTextQuery` |
| Tiết kiệm bộ nhớ vector | Quantization + rescoring |
| Ưu tiên tin mới hoặc rating cao | Scoring profile freshness hoặc magnitude |
| Tìm tiếng Việt không dấu | Analyzer có ASCII folding |
| PDF scan | Indexer với OCR skill |
| Tài liệu có heading rõ ràng | Document Layout skill (markdown header) |
| Tài liệu chuyển chủ đề liên tục | Semantic chunking (ContentUnderstandingSkill) |
| Cần precision của chunk nhỏ nhưng ngữ cảnh lớn | Parent-child với index projections |
| Agentic retrieval rẻ nhất | Effort `minimal` + `intents` |
| KB tự trả lời kèm trích dẫn | `answerSynthesis` (effort low hoặc medium) |
| Agent tool tốt nhất cho RAG | `VECTOR_SEMANTIC_HYBRID` |

## 6. Lab nào học gì

| File | Chủ đề |
|---|---|
| `01_query_type_simple_full_semantic.py` | So sánh 3 query type trên cùng truy vấn |
| `02_search_mode_any_all_simple_syntax.py` | Any vs all, cú pháp simple |
| `03_full_lucene_fuzzy_proximity_boost_regex_highlight.py` | Cú pháp Lucene đầy đủ và highlight |
| `04_filter_facets_orderby_select_paging.py` | Filter OData, facet, sort, phân trang |
| `05_semantic_ranker_captions_answers_options.py` | Semantic ranker, caption, answer |
| `06_vector_query_knn_exhaustive_weight_filter_mode.py` | Vector query, HNSW, quantization, pre/post filter |
| `07_hybrid_vector_semantic_filter_combo.py` | Kết hợp hybrid, semantic và filter |
| `08_scoring_profiles_functions_statistics.py` | Scoring profile và BM25 |
| `09_analyzers_normalizers_synonyms.py` | Analyzer, normalizer, synonym |
| `10_indexer_datasource_skillset_options_offline.py` | Tuỳ chọn indexer, data source, skillset (offline) |
| `11_foundry_iq_retrieval_effort_output_mode_source_params.py` | Reasoning effort và output mode của Foundry IQ |
| `12_chunking_fixed_size_characters_split_skill.py` | SplitSkill pages/sentences, overlap |
| `13_chunking_fixed_size_tokens_preview_rest.py` | Chia theo token (preview, REST) |
| `14_chunking_structure_aware_document_layout_skill.py` | Document Layout skill, chia theo markdown header |
| `15_chunking_semantic_embedding_breakpoints.py` | Semantic chunking |
| `16_chunking_recursive_character_local.py` | Recursive và sliding window (offline) |
| `17_chunking_parent_child_small_to_big_projection_modes.py` | Parent-child, projection SKIP vs INCLUDE |
