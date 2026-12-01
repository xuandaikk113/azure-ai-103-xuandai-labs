# 08 · Information Extraction — Advanced Labs (cheat sheet ôn thi)

Chạy lab: `uv run 08_information_extraction/advanced_labs/<file>.py` (đứng ở thư mục gốc repo).

---

## 1. Chương này đề thi hỏi gì

Đề thi hỏi bạn **chọn đúng công cụ và đúng model** để rút thông tin từ tài liệu (và audio/video):
dùng **Document Intelligence** (DI, tiền nhiệm *Form Recognizer*) với model nào (read / layout / prebuilt / custom),
bật add-on gì, train custom kiểu template hay neural, gộp nhiều loại tài liệu bằng classifier + composed model.
Phần còn lại là **Content Understanding** (CU): định nghĩa field bằng lời mô tả (LLM), xử lý đa phương thức và route tài liệu theo category.

---

## 2. Bản đồ khái niệm

| Thành phần | Dùng để làm gì | Khi nào chọn |
|---|---|---|
| **DI `DocumentIntelligenceClient`** | Phân tích (analyze) & phân loại (classify) tài liệu | PDF/ảnh/Office, cần OCR + bố cục chính xác, kết quả ổn định có confidence |
| **DI `DocumentIntelligenceAdministrationClient`** | Build / compose / copy / xoá custom model & classifier | Khi prebuilt không đủ, phải train bằng mẫu gán nhãn |
| **DI prebuilt models** | Model dựng sẵn theo nghiệp vụ (invoice, receipt, ID…) | Tài liệu chuẩn, không muốn train |
| **DI custom model** (template / neural) | Trích field riêng của tổ chức | Form nội bộ, prebuilt thiếu field |
| **DI classifier + composed model** | Nhận diện loại tài liệu rồi route sang model phù hợp | Một luồng nhận nhiều loại tài liệu |
| **CU `ContentUnderstandingClient`** | Phân tích document / image / audio / video bằng analyzer | Đa phương thức, field mô tả bằng lời, không cần train |
| **CU analyzer** (prebuilt / custom) | "Công thức" phân tích: base + config + field schema | Custom kế thừa từ 4 base analyzer |

---

## 3. Các chủ đề chính

### 3.1 DI — chọn model: read vs layout vs prebuilt vs custom

Bắt đầu từ model rẻ nhất đủ dùng; chỉ train custom khi prebuilt không có field cần.

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| `prebuilt-read` | OCR chữ in + viết tay, nhận ngôn ngữ | **Rẻ nhất**; không bảng, không checkbox; duy nhất hỗ trợ **searchable PDF** |
| `prebuilt-layout` | Bảng, checkbox, heading, section, figure → nền RAG | Thay `prebuilt-document` cũ (bật `keyValuePairs`); hỗ trợ markdown & cắt figures |
| `prebuilt-invoice` / `prebuilt-receipt` | Hoá đơn, biên lai (kể cả khách sạn) | Field chuẩn: VendorName, InvoiceTotal, Items… |
| `prebuilt-idDocument` | CCCD, bằng lái, hộ chiếu | Trả `doc_type` dạng `idDocument.passport`… |
| `prebuilt-contract` | Hợp đồng: các bên, ngày, jurisdiction | |
| `prebuilt-tax.us` (+ W-2, 1040, 1099…) | Thuế Mỹ, bản *unified* tự phân loại | `queryFields` **không** dùng với tax models |
| `prebuilt-businessCard` | — | **Deprecated ở v4.0** → layout + queryFields hoặc CU |

### 3.2 DI — add-on features

Bật thêm khả năng cho analyze; một số **tính thêm tiền**.

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| `ocrHighResolution` | Bản vẽ kỹ thuật, bản đồ, chữ nhỏ | **Add-on tính tiền** |
| `formulas` | Bài báo khoa học, đề toán (→ LaTeX) | **Tính tiền** |
| `styleFont` | Phân biệt viết tay vs in, đậm/màu | **Tính tiền** |
| `queryFields` | Thêm vài field lẻ **không cần train** | Tính tiền riêng; phải bật feature **và** truyền danh sách field |
| `barcodes` | Nhãn vận chuyển, QR/Code128 | **Miễn phí** |
| `languages` | Hồ sơ đa ngôn ngữ, route dịch | **Miễn phí** |
| `keyValuePairs` | Form chung không có prebuilt | **Miễn phí**; thay `prebuilt-document` |

`prebuilt-read` không hỗ trợ `keyValuePairs`/`queryFields`.

### 3.3 DI — output: text vs markdown (và PDF/figures)

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| `markdown` | Chunk RAG / đưa vào LLM (giữ heading, bảng) | Chỉ layout & model dựa trên layout, **không** có ở read |
| `output=pdf` | Biến kho scan thành PDF tìm kiếm được | **Chỉ `prebuilt-read`**, add-on tính tiền |
| `output=figures` | Cắt ảnh từng hình/biểu đồ | Dùng layout |
| `pages="1-3"` | Hợp đồng 200 trang chỉ lấy trang ký | Chỉ trả tiền các trang được phân tích |

Kết quả analyze lưu trên service **24 giờ**; xoá sớm nếu dữ liệu nhạy cảm.

### 3.4 DI — custom model: template vs neural

Train bằng **≥ 5 mẫu đã gán nhãn** cùng loại (gán nhãn ở Studio / Foundry), dữ liệu lấy từ Blob (SAS Read + List).

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| **template** | Form in sẵn, tờ khai bố cục **cố định** | Train vài phút, **miễn phí**; tối đa 500 trang / 50 MB; nhiều ngôn ngữ hơn |
| **neural** | Cùng loại nhưng **nhiều bố cục** (hoá đơn từ nhiều NCC) | **10 giờ train free/tháng**, sau đó tính phí; tối đa 50.000 trang / 1 GB; Learn khuyên **thử neural trước** |

Confidence thấp (vd < 0.8) → đưa **human-in-the-loop**; muốn tăng → thêm mẫu đa dạng, gán nhãn nhất quán.

### 3.5 DI — classifier & split

Classifier nhận diện **loại** tài liệu, **không cần gán nhãn field**; cần **≥ 2 loại × ≥ 5 mẫu mỗi loại**.

| Variant (`split`) | Use case thực tế | Cần nhớ |
|---|---|---|
| `none` | Mỗi file là 1 tài liệu | Phân loại cả file |
| `perPage` | Scan hàng loạt biên lai 1 trang | Mỗi trang = 1 tài liệu |
| `auto` | PDF gộp nhiều hồ sơ nhiều trang | Service tự tìm ranh giới |

### 3.6 DI — compose & copy

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| **Composed model** | 1 endpoint xử lý nhiều loại tài liệu | v4.0 **bắt buộc classifier** + map `doc_types`; tối đa **500** model; `confidence_threshold` để tránh route sai; tính tiền classify mọi trang + extract trang được route |
| **Copy model** | Dev → prod, DR sang region khác | 2 bước: **authorize ở resource ĐÍCH**, rồi gọi copy từ resource **NGUỒN** |

### 3.7 CU — base analyzers & prebuilt

Custom analyzer **chỉ** kế thừa từ 4 base; prebuilt dùng LLM nên cần map model → deployment ở cấp resource trước.

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| Base: `prebuilt-document` / `-image` / `-audio` / `-video` | Nền để tạo custom analyzer | Chỉ 4 base này được kế thừa |
| `prebuilt-read` / `prebuilt-layout` | Trích nội dung thuần | **Không** cần LLM |
| `prebuilt-documentSearch` / `audioSearch` / `videoSearch` | Ingest RAG (markdown, tóm tắt, chunk, cảnh video) | Cần LLM |
| `prebuilt-invoice`, `-receipt`, `-idDocument`, `-contract` | Nghiệp vụ chuẩn | Production: **copy** thành custom (định nghĩa prebuilt có thể đổi) |

### 3.8 CU — analyzer config (document)

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| `returnDetails` | Cần paragraphs/tables/figures, vị trí, confidence | |
| `tableFormat` html / markdown | html cho bảng phức tạp (merge cell); markdown ít token cho LLM | Mặc định html |
| `enableFigureDescription` / `enableFigureAnalysis` | Alt text cho hình; trích dữ liệu biểu đồ/sơ đồ | Cần LLM; mặc định tắt |
| `estimateFieldSourceAndConfidence` | Cần confidence + vị trí mọi field | Mặc định tắt |
| `processingLocation` | Compliance: dữ liệu không rời khu vực | Mặc định `global`; chặt → `geography` / `dataZone` |

### 3.9 CU — field schema: extract / generate / classify

Mỗi field có `description` đóng vai trò **mini-prompt** — càng cụ thể càng chính xác.

| Variant (`method`) | Use case thực tế | Cần nhớ |
|---|---|---|
| `extract` | Số hoá đơn, ngày — có **nguyên văn** trong tài liệu | **Bắt buộc** `estimateSourceAndConfidence=true` |
| `generate` | Tóm tắt, suy luận, tính tổng | Giá trị không cần có sẵn trong tài liệu |
| `classify` | Mức rủi ro, nhóm chi phí | Chọn 1 trong `enum` |

### 3.10 CU — audio / video

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| Base `prebuilt-audio` | Transcript + tóm tắt cuộc gọi | Config chỉ có `returnDetails` + `locales` (gợi ý ngôn ngữ) |
| Base `prebuilt-video` | Chia cảnh, mô tả, key frame | Mặc định **làm mờ khuôn mặt**; chỉ **1** content category |
| `contentRange` | Chỉ xử lý một đoạn | Document = **trang**; audio/video = **millisecond** |

### 3.11 CU — content categories (phân loại & route)

Mô tả category bằng lời; mỗi category có thể route sang một analyzer (vd prebuilt-invoice). Không gắn analyzer = chỉ phân loại.

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| `enableSegment=false` | Phân loại cả file | |
| `enableSegment=true` | PDF gộp nhiều hồ sơ (≈ DI `split=auto`) | |
| `segmentPerPage=true` | Mỗi trang 1 hồ sơ (≈ DI `perPage`) | |
| Category `"other"` | Hứng nội dung không khớp | **Luôn thêm**, nếu không nội dung bị ép vào category khác |

---

## 4. ⚠️ Bẫy đề thi

- `prebuilt-document` **không còn** ở v4.0 → `prebuilt-layout` + `keyValuePairs`; `businessCard` deprecated.
- Searchable PDF **chỉ** `prebuilt-read`; markdown output **không** có ở read.
- Add-on tính tiền: ocrHighResolution, formulas, styleFont, queryFields, searchable PDF. Miễn phí: barcodes, languages, keyValuePairs.
- `queryFields`: bật feature **+** truyền tên field; không dùng với tax models.
- Custom extraction ≥ 5 mẫu gán nhãn; classifier ≥ 2 loại × ≥ 5 mẫu, **không** cần nhãn field.
- Template = bố cục cố định, train free & nhanh; neural = bố cục đa dạng, 10h free/tháng.
- Composed v4.0 **bắt buộc classifier**; tối đa 500 model.
- Copy model: authorize ở **đích**, copy gọi từ **nguồn**.
- CU custom **chỉ** kế thừa 4 base (document/image/audio/video).
- CU `method=extract` cần `estimateSourceAndConfidence=true`; `classify` dùng `enum`; luôn có category "other".
- CU `contentRange`: document = trang, audio/video = millisecond; video chỉ 1 category; mặc định làm mờ mặt.
- DI chỉ xử lý **tài liệu**; audio/video → CU.

---

## 5. Tình huống → chọn gì

| Tình huống | Chọn |
|---|---|
| Chỉ cần chữ từ ảnh/PDF scan, rẻ nhất | DI `prebuilt-read` |
| Ảnh đơn lẻ, ít trang, cần gọi đồng bộ | Azure AI **Vision Read** (OCR) |
| Cần bảng, heading, checkbox, chunk RAG | DI `prebuilt-layout` + markdown |
| Hoá đơn / biên lai / ID / thuế chuẩn | DI prebuilt tương ứng |
| Prebuilt thiếu 2–3 field | DI `queryFields` (không train) hoặc CU custom analyzer |
| Form nội bộ bố cục cố định, train nhanh/rẻ | DI custom **template** |
| Cùng loại tài liệu, nhiều bố cục | DI custom **neural** (hoặc prebuilt nếu field chuẩn đủ) |
| Một luồng nhận nhiều loại tài liệu | DI **classifier + composed** hoặc CU `contentCategories` |
| PDF gộp nhiều hồ sơ / mỗi trang 1 hồ sơ | DI `split=auto` / `perPage` · CU `enableSegment` / `segmentPerPage` |
| Field cần suy luận / tóm tắt / phân loại | CU `method=generate` / `classify` |
| Audio cuộc gọi, video chia cảnh | CU (`prebuilt-callCenter`, `audioSearch`, `videoSearch`) |
| Ingest RAG tự động trong pipeline index | Azure AI Search **skillset** (Document Intelligence Layout skill / OCR skill) + indexer; RAG agentic → Foundry IQ |
| Dữ liệu không được rời khu vực | CU `processingLocation=geography` (DI: chọn region resource) |
| Hàng nghìn file trên Blob, xử lý đêm | DI batch analyze (Blob → Blob) |
| Chuyển model sang region/resource khác | DI copy model · CU copy analyzer |

**DI vs CU tóm gọn:** DI = tài liệu, train bằng nhãn, kết quả ổn định. CU = đa phương thức, field mô tả bằng lời (LLM), không cần train.

---

## 6. Lab nào học gì

| File | Chủ đề |
|---|---|
| `01_di_model_id_read_layout_prebuilt.py` | So sánh read / layout / invoice / idDocument, liệt kê model |
| `02_di_analysis_features_add_ons.py` | Các add-on features, queryFields, chi phí |
| `03_di_input_pages_locale_index_format.py` | Cách gửi input, chọn trang, locale, text vs markdown |
| `04_di_output_pdf_figures_result_lifecycle.py` | Searchable PDF, cắt figures, vòng đời kết quả |
| `05_di_custom_model_template_vs_neural.py` | Train custom template vs neural, confidence |
| `06_di_custom_classifier_split_modes.py` | Train classifier, 3 chế độ split |
| `07_di_compose_and_copy_models.py` | Composed model + copy model sang resource khác |
| `08_cu_analyze_inputs_location_deployments.py` | CU analyze, processing location, model deployments |
| `09_cu_document_analyzer_config_options.py` | Config analyzer document (table format, figure…) |
| `10_cu_field_schema_types_methods.py` | Field schema: extract / generate / classify |
| `11_cu_audio_video_locales_segments.py` | CU audio/video, locales, segment, làm mờ mặt |
| `12_combo_di_layout_markdown_rag_chunks.py` | Combo: layout + markdown → chunk RAG |
| `13_combo_cu_classify_route_to_prebuilt.py` | Combo: CU content categories → route sang prebuilt |

Biến `.env` cho lab 05–07: xem `.env.example` (container SAS train/classifier, file test, endpoint đích để copy).
