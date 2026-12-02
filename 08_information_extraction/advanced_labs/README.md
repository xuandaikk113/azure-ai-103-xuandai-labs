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

> Cột **Source** chỉ chỗ option nằm trong code Python (tên lấy từ các lab).
> Với CU, nhiều lab truyền analyzer dạng **JSON dict** → ghi theo đường dẫn JSON (vd `config.tableFormat`).

### 3.1 DI — chọn model: read vs layout vs prebuilt vs custom

Bắt đầu từ model rẻ nhất đủ dùng; chỉ train custom khi prebuilt không có field cần.

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `DocumentIntelligenceClient.begin_analyze_document(model_id="prebuilt-read")` | `prebuilt-read` | Phòng hành chính có kho thư, biên bản scan (cả chữ in lẫn viết tay) và chỉ cần lấy chữ ra để tìm kiếm, kèm biết đoạn nào là ngôn ngữ gì. | Đây là model **rẻ nhất**, nhưng **không** trả bảng và **không** trả checkbox. Nó là model **duy nhất** tạo được **searchable PDF**, nên đề hỏi "PDF tìm kiếm được" thì chỉ có thể là read. |
| `begin_analyze_document(model_id="prebuilt-layout")` | `prebuilt-layout` | Nhóm làm chatbot nội bộ cần đưa sổ tay chính sách vào RAG: phải giữ bảng, checkbox, heading, section và figure để chia chunk đúng ý. | Layout **thay `prebuilt-document` cũ**: muốn cặp key-value thì bật thêm `keyValuePairs`. Layout hỗ trợ output markdown và cắt figures, nên là nền chuẩn cho RAG. |
| `begin_analyze_document(model_id="prebuilt-invoice")` / `"prebuilt-receipt"` | `prebuilt-invoice` / `prebuilt-receipt` | Phòng kế toán nhận hoá đơn nhà cung cấp và biên lai công tác phí (kể cả biên lai khách sạn), muốn tự điền vào hệ thống ERP. | Trả sẵn field chuẩn như `VendorName`, `InvoiceTotal`, `Items`… nên **không cần train**. Chỉ chuyển sang custom khi thiếu field riêng của công ty. |
| `begin_analyze_document(model_id="prebuilt-idDocument")` → `result.documents[].doc_type` | `prebuilt-idDocument` | Ngân hàng làm eKYC: khách chụp CCCD, bằng lái hoặc hộ chiếu, hệ thống cần đọc họ tên, ngày sinh, số giấy tờ. | Kết quả có `doc_type` dạng `idDocument.passport`, `idDocument.driverLicense`… Nhờ đó code biết khách vừa gửi loại giấy tờ nào mà không cần classifier riêng. |
| `begin_analyze_document(model_id="prebuilt-contract")` | `prebuilt-contract` | Phòng pháp chế có hàng trăm hợp đồng, cần lập bảng: các bên ký, ngày hiệu lực, luật áp dụng (jurisdiction). | Đây là prebuilt cho hợp đồng, trả sẵn các bên, ngày và thẩm quyền tài phán. Nên thử nó trước khi nghĩ đến train custom cho hợp đồng. |
| `begin_analyze_document(model_id="prebuilt-tax.us")` (hoặc `prebuilt-tax.us.w2`…) | `prebuilt-tax.us` (+ W-2, 1040, 1099…) | Công ty dịch vụ thuế ở Mỹ nhận một xấp form W-2, 1099, 1040 lẫn lộn từ khách và muốn trích hết một lần. | Bản *unified* `prebuilt-tax.us` **tự phân loại** rồi route sang đúng form, không cần classifier. `queryFields` **không** dùng được với tax models, nên đừng chọn nó để thêm field cho form thuế. |
| `begin_analyze_document(model_id="prebuilt-businessCard")` | `prebuilt-businessCard` | Đội sales muốn số hoá danh thiếp thu được ở hội chợ. | Model này **đã deprecated ở v4.0**. Thay bằng `prebuilt-layout` + `queryFields`, hoặc dùng CU; chọn businessCard trong đề v4.0 là sai. |

### 3.2 DI — add-on features

Bật thêm khả năng cho analyze; một số **tính thêm tiền**.

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `begin_analyze_document(features=[DocumentAnalysisFeature.OCR_HIGH_RESOLUTION])` | `ocrHighResolution` | Công ty xây dựng cần đọc bản vẽ kỹ thuật, bản đồ khổ lớn có chữ chú thích rất nhỏ mà OCR thường bỏ sót. | Đây là **add-on tính tiền**. Chỉ bật khi tài liệu thật sự có chữ nhỏ, vì bật cho mọi file sẽ đội chi phí mà không thêm gì. |
| `features=[DocumentAnalysisFeature.FORMULAS]` | `formulas` | Nhà xuất bản số hoá bài báo khoa học và đề thi toán, muốn giữ công thức dưới dạng LaTeX. | **Tính tiền**. Công thức nằm ở `result.pages[].formulas`; không bật thì công thức chỉ thành chữ lộn xộn. |
| `features=[DocumentAnalysisFeature.STYLE_FONT]` | `styleFont` | Bộ phận kiểm tra hồ sơ cần biết phần nào là chữ viết tay, phần nào là chữ in, chữ nào in đậm hoặc có màu. | **Tính tiền**. Kết quả nằm ở `result.styles` (font style, weight, color, viết tay hay không). |
| `features=[DocumentAnalysisFeature.QUERY_FIELDS]` + `query_fields=["ProductName", ...]` | `queryFields` | Kho hàng dùng layout cho phiếu kỹ thuật, chỉ cần thêm 2 field lẻ như tên sản phẩm và công suất mà **không muốn train**. | Tính tiền **riêng**. Phải **bật feature VÀ truyền danh sách tên field**; thiếu một trong hai thì không có field nào trả về. |
| `features=[DocumentAnalysisFeature.BARCODES]` | `barcodes` | Công ty logistics đọc nhãn vận chuyển và phiếu kho có mã QR hoặc Code128. | **Miễn phí**. Mã vạch nằm ở `result.pages[].barcodes`. |
| `features=[DocumentAnalysisFeature.LANGUAGES]` | `languages` | Văn phòng di trú nhận hồ sơ đa ngôn ngữ và cần biết đoạn nào tiếng gì để chuyển đúng người dịch. | **Miễn phí**. Kết quả ở `result.languages`, mỗi mục có locale và confidence. |
| `features=[DocumentAnalysisFeature.KEY_VALUE_PAIRS]` | `keyValuePairs` | Phòng nhân sự có nhiều mẫu đơn nội bộ không có prebuilt nào khớp, chỉ cần lấy cặp "nhãn: giá trị". | **Miễn phí**. Đây chính là cách **thay `prebuilt-document`** cũ: dùng layout + `keyValuePairs`. |

`prebuilt-read` không hỗ trợ `keyValuePairs`/`queryFields`.

### 3.3 DI — output: text vs markdown (và PDF/figures)

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `begin_analyze_document(output_content_format=DocumentContentFormat.MARKDOWN)` | `markdown` | Nhóm RAG muốn chia tài liệu theo heading và đưa vào LLM mà vẫn giữ bảng, tiêu đề. | Chỉ có ở **layout và các model dựa trên layout**, **không** có ở read. Mặc định là `text`, nên quên đặt markdown thì mất cấu trúc heading/bảng. |
| `begin_analyze_document(output=[AnalyzeOutputOption.PDF])` → `get_analyze_result_pdf(model_id=, result_id=)` | `output=pdf` | Thư viện số có hàng nghìn sách scan dạng ảnh, muốn biến thành PDF gõ Ctrl+F tìm được chữ. | **Chỉ `prebuilt-read`** làm được, và đây là **add-on tính tiền**. `result_id` lấy từ `poller.details["operation_id"]`. |
| `begin_analyze_document(output=[AnalyzeOutputOption.FIGURES])` → `get_analyze_result_figure(figure_id=)` | `output=figures` | Đội phân tích muốn cắt riêng từng biểu đồ trong báo cáo thường niên ra file ảnh để đưa vào mô hình thị giác. | Dùng với **layout**. Mỗi hình được tải bằng `figure.id`; tài liệu không có figure thì danh sách rỗng. |
| `begin_analyze_document(pages="1-3")` | `pages="1-3"` | Phòng pháp chế có hợp đồng 200 trang nhưng chỉ cần trang chữ ký ở cuối. | Bạn **chỉ trả tiền cho các trang được phân tích**. Không giới hạn trang thì bị tính tiền cả 200 trang. |

Kết quả analyze lưu trên service **24 giờ** (`delete_analyze_result(model_id=, result_id=)` để xoá sớm nếu dữ liệu nhạy cảm).

### 3.4 DI — custom model: template vs neural

Train bằng **≥ 5 mẫu đã gán nhãn** cùng loại (gán nhãn ở Studio / Foundry), dữ liệu lấy từ Blob (SAS Read + List).

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `DocumentIntelligenceAdministrationClient.begin_build_document_model(BuildDocumentModelRequest(build_mode=DocumentBuildMode.TEMPLATE))` | **template** | Sở thuế địa phương có một mẫu tờ khai in sẵn, mọi bản đều cùng **bố cục cố định**, cần trích field nhanh và rẻ. | Train trong vài phút và **miễn phí**; tối đa 500 trang / 50 MB và hỗ trợ nhiều ngôn ngữ hơn neural. Nếu bố cục thay đổi giữa các bản, template sẽ trích sai. |
| `begin_build_document_model(BuildDocumentModelRequest(build_mode=DocumentBuildMode.NEURAL, max_training_hours=))` | **neural** | Phòng mua hàng nhận hoá đơn từ hàng chục nhà cung cấp: cùng loại tài liệu nhưng **mỗi bên một bố cục**. | Có **10 giờ train miễn phí mỗi tháng**, sau đó tính phí; tối đa 50.000 trang / 1 GB. Microsoft Learn khuyên **thử neural trước** vì nó chịu được bố cục đa dạng. |

Confidence thấp (vd < 0.8) → đưa **human-in-the-loop**; muốn tăng → thêm mẫu đa dạng, gán nhãn nhất quán.

### 3.5 DI — classifier & split

Classifier nhận diện **loại** tài liệu, **không cần gán nhãn field**; cần **≥ 2 loại × ≥ 5 mẫu mỗi loại**
(build bằng `begin_build_classifier(BuildDocumentClassifierRequest(doc_types={...: ClassifierDocumentTypeDetails(...)}))`).

| Source (class · method · param) | Variant (`split`) | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `DocumentIntelligenceClient.begin_classify_document(classifier_id, split=SplitMode.NONE)` | `none` | Hộp mail nhận hồ sơ, mỗi file đính kèm chắc chắn chỉ chứa đúng 1 tài liệu. | Cả file được coi là **1 tài liệu** và nhận **1 loại** duy nhất. Nếu file thật ra gộp nhiều hồ sơ thì chúng bị dán chung một nhãn sai. |
| `begin_classify_document(split=SplitMode.PER_PAGE)` | `perPage` | Máy scan chạy hàng loạt biên lai, mỗi biên lai đúng 1 trang, tất cả gộp vào một PDF. | **Mỗi trang = 1 tài liệu**. Không dùng khi một hồ sơ dài nhiều trang, vì nó sẽ bị cắt vụn từng trang. |
| `begin_classify_document(split=SplitMode.AUTO)` | `auto` | Một PDF scan gộp lẫn lộn: hoá đơn 2 trang, rồi biên lai 1 trang, rồi hợp đồng 5 trang. | Service **tự tìm ranh giới** giữa các tài liệu. Đây là đáp án khi đề nói "một file gộp nhiều tài liệu có số trang khác nhau". |

### 3.6 DI — compose & copy

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `begin_compose_model(ComposeDocumentModelRequest(classifier_id=, doc_types={...: DocumentTypeDetails(model_id=, confidence_threshold=)}))` | **Composed model** | Công ty bảo hiểm muốn **1 endpoint** nhận mọi loại giấy tờ bồi thường; classifier đoán loại rồi chuyển sang đúng custom model. | Ở v4.0 **bắt buộc có classifier** và phải map `doc_types` → model; tối đa **500** model. Đặt `confidence_threshold` để tránh route sai khi classifier không chắc. Chi phí = classify **mọi trang** + extract các trang được route. |
| `target_client.authorize_model_copy(AuthorizeCopyRequest(model_id=))` → `source_client.begin_copy_model_to(model_id, authorization)` | **Copy model** | Đội ML train xong ở resource dev và muốn đưa model lên prod, hoặc chép sang region khác để dự phòng thảm hoạ (DR). | Có 2 bước: **authorize ở resource ĐÍCH** trước, rồi gọi copy **từ resource NGUỒN**. Đảo thứ tự hoặc authorize sai chỗ thì copy thất bại. |

### 3.7 CU — base analyzers & prebuilt

Custom analyzer **chỉ** kế thừa từ 4 base; prebuilt dùng LLM nên cần map model → deployment ở cấp resource trước.

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `ContentAnalyzer(base_analyzer_id="prebuilt-document")` → `begin_create_analyzer(analyzer_id=, resource=)` | Base: `prebuilt-document` / `-image` / `-audio` / `-video` | Nhóm dev muốn tạo analyzer riêng cho hoá đơn tiếng Việt, cho ảnh sản phẩm, cho cuộc gọi tổng đài hay cho video quảng cáo. | **Chỉ 4 base này** được kế thừa. Đặt base là một prebuilt khác (vd `prebuilt-invoice`) là sai. |
| `ContentUnderstandingClient.begin_analyze_binary(analyzer_id="prebuilt-layout", binary_input=)` | `prebuilt-read` / `prebuilt-layout` | Ai đó chỉ cần chữ hoặc bố cục (bảng, đoạn) từ PDF bằng CU, không cần field hay tóm tắt. | Hai analyzer này **không cần LLM**, nên chạy được kể cả khi resource chưa map model deployment. |
| `begin_analyze(analyzer_id="prebuilt-documentSearch", model_deployments=)` · `get_defaults().model_deployments` | `prebuilt-documentSearch` / `audioSearch` / `videoSearch` | Đội RAG muốn ingest tài liệu, ghi âm và video thành markdown, tóm tắt, chunk và cảnh video để đưa vào search. | **Cần LLM**: phải cấu hình default model deployments cho resource (hoặc truyền `model_deployments`), nếu không lệnh analyze sẽ lỗi. |
| `begin_analyze_binary(analyzer_id="prebuilt-invoice")` · `get_analyzer(analyzer_id="prebuilt-invoice").field_schema` | `prebuilt-invoice`, `-receipt`, `-idDocument`, `-contract` | Phòng kế toán dùng CU đọc hoá đơn, biên lai, giấy tờ tuỳ thân, hợp đồng theo field chuẩn. | Khi lên **production**, hãy **copy** thành custom analyzer, vì Microsoft có thể đổi định nghĩa prebuilt và làm kết quả của bạn thay đổi bất ngờ. |

### 3.8 CU — analyzer config (document)

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `ContentAnalyzerConfig(return_details=True)` · JSON `config.returnDetails` | `returnDetails` | Ứng dụng duyệt hồ sơ cần paragraphs, tables, figures kèm vị trí và confidence để tô sáng trên màn hình. | Không bật thì kết quả chỉ có nội dung gọn (markdown/field), **không** có chi tiết vị trí. Bật khi bạn cần trỏ ngược về chỗ trong tài liệu. |
| `ContentAnalyzerConfig(table_format=TableFormat.HTML \| TableFormat.MARKDOWN)` · JSON `config.tableFormat` | `tableFormat` html / markdown | Báo cáo tài chính có bảng gộp ô (merge cell) cần hiển thị lại trên web → html; bảng đơn giản đưa vào LLM → markdown cho ít token. | **Mặc định là html**. Markdown không biểu diễn được merge cell, nên bảng phức tạp mà chọn markdown sẽ mất cấu trúc. |
| `ContentAnalyzerConfig(enable_figure_description=True, enable_figure_analysis=True)` · JSON `config.enableFigureDescription` / `config.enableFigureAnalysis` | `enableFigureDescription` / `enableFigureAnalysis` | Trang tin cần alt text cho từng hình (description); nhà phân tích cần lấy số liệu từ biểu đồ, sơ đồ (analysis). | **Cần LLM** và **mặc định tắt**. Quên bật thì hình chỉ là ảnh trống, không có mô tả hay dữ liệu biểu đồ. |
| JSON `config.estimateFieldSourceAndConfidence` | `estimateFieldSourceAndConfidence` | Quy trình kiểm toán bắt buộc mọi field trích ra phải có confidence và vị trí nguồn để người duyệt đối chiếu. | **Mặc định tắt**. Không bật thì field không có confidence, nên không làm được luật "confidence thấp → chuyển người duyệt". |
| `begin_analyze_binary(processing_location=ProcessingLocation.GEOGRAPHY)` (cũng có ở `begin_analyze`) | `processingLocation` | Ngân hàng ở EU bị GDPR ràng buộc: dữ liệu khách hàng không được xử lý ngoài khu vực. | **Mặc định `global`** (xử lý ở bất kỳ đâu, capacity tốt nhất). Yêu cầu chặt thì chọn `geography` hoặc `dataZone`; để mặc định là vi phạm compliance. |

### 3.9 CU — field schema: extract / generate / classify

Mỗi field có `description` đóng vai trò **mini-prompt** — càng cụ thể càng chính xác.

| Source (class · method · param) | Variant (`method`) | Use case thực tế | Cần nhớ |
|---|---|---|---|
| JSON `fieldSchema.fields.<Name>.method = "extract"` (`GenerationMethod.EXTRACT`) + `estimateSourceAndConfidence` | `extract` | Lấy số hoá đơn, ngày lập, tổng tiền — những giá trị có **nguyên văn** in trên tài liệu. | **Bắt buộc** `estimateSourceAndConfidence=true`. Giá trị phải có thật trong tài liệu; nếu cần suy luận thì dùng `generate`. |
| JSON `fieldSchema.fields.<Name>.method = "generate"` (`GenerationMethod.GENERATE`) | `generate` | Viết tóm tắt 1 câu, đếm số dòng hàng, hay trả lời "tổng tiền có trên 1000 không". | Giá trị **không cần có sẵn** trong tài liệu; LLM tự tạo ra. Vì là suy luận, nên kiểm tra lại với dữ liệu quan trọng. |
| JSON `fieldSchema.fields.<Name>.method = "classify"` + `enum` (+ `enumDescriptions`) | `classify` | Gắn nhóm chi phí (phần cứng / phần mềm / dịch vụ) cho hoá đơn, hoặc mức rủi ro cho hợp đồng. | Kết quả luôn là **1 giá trị trong `enum`**. Thêm `enumDescriptions` để LLM hiểu rõ từng nhóm, và nên có giá trị `other` cho trường hợp không khớp. |

### 3.10 CU — audio / video

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| JSON `baseAnalyzerId = "prebuilt-audio"` + `config.locales` / `config.returnDetails` | Base `prebuilt-audio` | Tổng đài chăm sóc khách hàng muốn có transcript, tóm tắt và cảm xúc khách cho mỗi cuộc gọi. | Config audio chỉ có `returnDetails` + `locales` (gợi ý ngôn ngữ, vd `vi-VN`, `en-US`). Không khai locales đúng thì transcript tiếng Việt dễ sai. |
| JSON `baseAnalyzerId = "prebuilt-video"` + `config.enableSegment` / `config.contentCategories` / `config.disableFaceBlurring` | Base `prebuilt-video` | Đài truyền hình muốn chia video thành cảnh, mô tả từng cảnh, lấy key frame và tách đoạn quảng cáo. | **Mặc định làm mờ khuôn mặt** (muốn tắt phải đặt `disableFaceBlurring`). Video chỉ cho **1** content category. |
| `begin_analyze_binary(content_range="0-5000")` · `AnalysisInput(content_range=)` | `contentRange` | Chỉ muốn phân tích 5 giây đầu của cuộc gọi, hoặc trang 1 của tài liệu dài, để tiết kiệm chi phí. | Với document, đơn vị là **trang**; với audio/video, đơn vị là **millisecond**. Nhầm đơn vị thì xử lý sai đoạn. |

### 3.11 CU — content categories (phân loại & route)

Mô tả category bằng lời; mỗi category có thể route sang một analyzer (vd prebuilt-invoice). Không gắn analyzer = chỉ phân loại.

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| JSON `config.contentCategories` + `config.enableSegment = false` | `enableSegment=false` | Mỗi file khách upload chỉ là một hồ sơ; cần biết đó là hoá đơn hay giấy tờ tuỳ thân rồi route. | Phân loại **cả file** vào đúng 1 category. File gộp nhiều hồ sơ sẽ bị dán chung một nhãn. |
| JSON `config.enableSegment = true` | `enableSegment=true` | Một PDF scan gộp nhiều hồ sơ khác loại, cần tách ra rồi gửi từng phần sang đúng analyzer. | Service tự cắt theo ranh giới logic, tương đương DI `split=auto`. Kết quả mỗi phần nằm ở `result.contents[i]` kèm category. |
| JSON `config.enableSegment = true` + `config.segmentPerPage = true` | `segmentPerPage=true` | Xấp biên lai scan, mỗi trang là một biên lai riêng. | Mỗi trang thành 1 segment, tương đương DI `perPage`. Phải bật `enableSegment` kèm theo thì mới có tác dụng. |
| JSON `config.contentCategories.other = {"description": ...}` (không có `analyzerId`) | Category `"other"` | Hứng mọi tài liệu lạ không khớp category nào (thư rác, tờ rơi…). | **Luôn thêm** category này. Không có nó thì nội dung lạ bị **ép** vào một category khác và route sai analyzer. |

---

## 4. ⚠️ Bẫy đề thi

- **`prebuilt-document` đã bị bỏ ở v4.0.** Đề cho một form chung cần lấy cặp key-value và gợi ý `prebuilt-document`. Đáp án dễ chọn là `prebuilt-document`, nhưng đúng là **`prebuilt-layout` + feature `keyValuePairs`**, vì model cũ không còn trong v4.0. Tương tự, `prebuilt-businessCard` đã deprecated, nên thay bằng layout + `queryFields` hoặc CU.
- **Searchable PDF chỉ đến từ `prebuilt-read`.** Đề muốn biến kho scan thành PDF tìm kiếm được, đáp án gây nhiễu là `prebuilt-layout`. Đúng là **`prebuilt-read` với `output=pdf`**. Ngược lại, khi đề cần **markdown output** thì read **không** làm được, phải dùng layout.
- **Phân biệt add-on tính tiền và miễn phí.** Đề hỏi "bật thêm gì mà không tăng chi phí". Tính tiền: `ocrHighResolution`, `formulas`, `styleFont`, `queryFields`, searchable PDF. Miễn phí: `barcodes`, `languages`, `keyValuePairs`. Chọn nhầm nhóm là mất điểm ngay.
- **`queryFields` cần hai thứ.** Đề cho đoạn code chỉ truyền `query_fields=[...]` mà field vẫn không về. Lý do: phải **bật feature `QUERY_FIELDS` VÀ truyền danh sách tên field**. Thêm nữa, `queryFields` **không** dùng được với tax models, nên đừng chọn nó cho form thuế Mỹ.
- **Số mẫu tối thiểu khi train.** Custom extraction model cần **≥ 5 mẫu đã gán nhãn** cùng loại. Classifier cần **≥ 2 loại × ≥ 5 mẫu mỗi loại** và **không** cần gán nhãn field. Đề hay ghi "đã gán nhãn field cho classifier" như một bước bắt buộc — đó là bẫy.
- **Template hay neural.** Đề mô tả một mẫu đơn in sẵn, bố cục không đổi, muốn train nhanh và rẻ → **template** (train miễn phí, vài phút). Nếu tài liệu cùng loại nhưng nhiều bố cục (hoá đơn từ nhiều nhà cung cấp) → **neural** (10 giờ train miễn phí/tháng). Chọn template cho bố cục đa dạng sẽ trích sai.
- **Composed model ở v4.0 bắt buộc có classifier.** Đáp án cũ kiểu "chỉ cần liệt kê `component_model_ids`" là cách của Form Recognizer 3.x. Ở v4.0 phải có `classifier_id` + map `doc_types`, tối đa 500 model.
- **Thứ tự copy model.** Đề hỏi bước đầu tiên khi chép model sang resource khác. Đáp án gây nhiễu là "gọi copy từ resource nguồn". Đúng là **authorize ở resource ĐÍCH trước** (`authorize_model_copy`), rồi mới gọi copy **từ NGUỒN** (`begin_copy_model_to`).
- **CU custom chỉ kế thừa 4 base.** Đề gợi ý tạo custom analyzer với base là `prebuilt-invoice`. Sai: base chỉ được là `prebuilt-document`, `-image`, `-audio` hoặc `-video`. Muốn tuỳ biến invoice thì copy field schema của prebuilt vào analyzer có base `prebuilt-document`.
- **Ba method của CU field schema.** `method=extract` cần `estimateSourceAndConfidence=true` và giá trị phải có nguyên văn trong tài liệu. `classify` luôn đi kèm `enum`. Khi phân loại và route, luôn có category `"other"`, nếu không nội dung lạ bị ép vào category sai.
- **Đơn vị `contentRange` và giới hạn video.** Với document, `contentRange` tính theo **trang**; với audio/video tính theo **millisecond** — đề hay cho "0-5000" để bạn đoán là trang. Video chỉ có **1** content category, và **mặc định làm mờ khuôn mặt**.
- **DI không xử lý audio/video.** Đề cho file ghi âm cuộc gọi hoặc video và đưa DI vào đáp án. DI chỉ xử lý **tài liệu** (PDF, ảnh, Office); audio/video phải dùng **CU**.
- **CU prebuilt dùng LLM cần model deployment.** Đề báo `prebuilt-documentSearch` hay `prebuilt-invoice` của CU bị lỗi trên resource mới. Lý do thường là chưa map model → deployment (xem `get_defaults().model_deployments`). `prebuilt-read` / `prebuilt-layout` của CU thì không cần LLM nên vẫn chạy.
- **Kết quả analyze không lưu mãi.** Kết quả DI lưu trên service **24 giờ**. Với dữ liệu nhạy cảm, đáp án đúng là chủ động xoá sớm bằng `delete_analyze_result` thay vì chờ hết hạn.

---

## 5. Tình huống → chọn gì

| Chủ đề | Tình huống | Chọn gì | Vì sao |
|---|---|---|---|
| DI · Chọn model | Công ty có kho ảnh và PDF scan, chỉ cần lấy chữ ra với chi phí thấp nhất. | Dùng DI `begin_analyze_document(model_id="prebuilt-read")`. | Read là model rẻ nhất và đọc được cả chữ in lẫn chữ viết tay. Không chọn layout vì layout đắt hơn mà bảng, checkbox ở đây không cần. |
| DI · Chọn model | Nhóm làm chatbot RAG cần đưa tài liệu vào search mà vẫn giữ bảng, heading và checkbox để chia chunk đúng ý. | Dùng DI `begin_analyze_document(model_id="prebuilt-layout", output_content_format=DocumentContentFormat.MARKDOWN)`. | Layout trả bảng, checkbox, heading, section; markdown giữ cấu trúc đó để chia chunk theo heading. Read không trả bảng/checkbox và không có output markdown. |
| DI · Chọn model | Phòng kế toán nhận hoá đơn, biên lai, giấy tờ tuỳ thân hoặc form thuế Mỹ theo mẫu chuẩn và muốn lấy field mà không train. | Dùng DI prebuilt đúng loại: `model_id="prebuilt-invoice"`, `"prebuilt-receipt"`, `"prebuilt-idDocument"` hoặc `"prebuilt-tax.us"`. | Prebuilt trả sẵn field chuẩn (vd `VendorName`, `InvoiceTotal`) nên không cần gán nhãn hay train. Chỉ chuyển sang custom khi thiếu field riêng của công ty. |
| DI · Add-on | Model đang dùng (layout hoặc prebuilt) đã ổn nhưng còn thiếu 2–3 field lẻ, và công ty không muốn train model mới. | Trong `begin_analyze_document`, bật `features=[DocumentAnalysisFeature.QUERY_FIELDS]` **và** truyền `query_fields=["TenField", ...]`. Cách thay thế: CU custom analyzer mô tả field bằng lời. | `queryFields` thêm field mà không cần train; phải có cả feature lẫn danh sách tên field thì mới có kết quả. Lưu ý: nó tính tiền riêng và **không** dùng được với tax models. |
| DI · Batch | Công ty có hàng nghìn file nằm sẵn trên Blob Storage và muốn xử lý hết vào ban đêm, kết quả ghi lại vào Blob. | Dùng DI **batch analyze**: đọc từ container Blob nguồn và ghi kết quả ra container Blob đích. | Batch xử lý cả container trong một lần gọi, không phải tự lặp gọi analyze từng file. Hợp với việc chạy định kỳ, không cần kết quả ngay. |
| DI · Custom model | Sở thuế có một mẫu tờ khai nội bộ, mọi bản đều cùng bố cục cố định, và muốn train nhanh, rẻ. | Train DI custom **template**: `begin_build_document_model(BuildDocumentModelRequest(build_mode=DocumentBuildMode.TEMPLATE))`. | Template train trong vài phút và miễn phí, rất hợp với bố cục không đổi. Nếu bố cục thay đổi giữa các bản thì template sẽ trích sai. |
| DI · Custom model | Phòng mua hàng nhận cùng một loại tài liệu (vd hoá đơn) từ nhiều nhà cung cấp, mỗi bên một bố cục khác nhau. | Nếu field chuẩn của prebuilt đã đủ thì dùng prebuilt (vd `prebuilt-invoice`). Nếu cần field riêng thì train DI custom **neural**: `build_mode=DocumentBuildMode.NEURAL`. | Neural chịu được bố cục đa dạng; template thì không. Neural có 10 giờ train miễn phí mỗi tháng, sau đó tính phí. |
| DI · Classifier/Compose | Công ty bảo hiểm đã có nhiều custom model và muốn **một endpoint** nhận mọi loại giấy tờ, tự nhận loại rồi trích đúng field. | Train DI **classifier** (`begin_build_classifier`), rồi tạo **composed model** bằng `begin_compose_model(ComposeDocumentModelRequest(classifier_id=..., doc_types={...}))`. | Ở v4.0, composed model bắt buộc có classifier để route; chỉ liệt kê danh sách model như Form Recognizer 3.x là sai. Đặt `confidence_threshold` để tránh route sai. |
| DI · Classifier/Compose | Một PDF scan gộp nhiều hồ sơ dài ngắn khác nhau; hoặc một PDF mà mỗi trang là một biên lai riêng. | Dùng `begin_classify_document(..., split=SplitMode.AUTO)` cho file gộp nhiều hồ sơ dài ngắn khác nhau. Dùng `split=SplitMode.PER_PAGE` khi chắc chắn mỗi trang là một hồ sơ. | `auto` để service tự tìm ranh giới giữa các hồ sơ. `perPage` cắt mỗi trang thành một hồ sơ, nên dùng nó cho hồ sơ nhiều trang sẽ cắt vụn hồ sơ. |
| DI · Copy | Đội ML train xong model ở resource dev và muốn chuyển sang resource prod hoặc region khác. | Gọi `target_client.authorize_model_copy(...)` ở resource **đích** trước, rồi gọi `source_client.begin_copy_model_to(model_id, authorization)` ở resource **nguồn**. | Phải có authorization do resource đích cấp thì nguồn mới copy được. Gọi copy từ nguồn trước là đáp án gây nhiễu. |
| CU · Config | Ngân hàng ở EU bị ràng buộc compliance: dữ liệu khách hàng không được xử lý ngoài khu vực. | Với CU, truyền `processing_location=ProcessingLocation.GEOGRAPHY` (hoặc `DATA_ZONE`) khi gọi analyze. Với DI, chọn region của resource nằm trong khu vực đó. | CU mặc định là `global`, tức có thể xử lý ở bất kỳ đâu, nên để mặc định là vi phạm compliance. DI không có tham số này; dữ liệu được xử lý theo region của resource. |
| CU · Field schema | Cần một field không có nguyên văn trong tài liệu (vd tóm tắt, đếm số dòng hàng), hoặc cần xếp tài liệu vào một nhóm cố định. | Trong `fieldSchema`, đặt `method="generate"` cho field cần suy luận/tóm tắt; đặt `method="classify"` kèm `enum` cho field phân loại. | `extract` chỉ lấy giá trị có nguyên văn trong tài liệu. `generate` để LLM tự tạo giá trị; `classify` luôn trả 1 giá trị trong `enum`. |
| CU · Audio/Video | Tổng đài cần phân tích ghi âm cuộc gọi; đội RAG cần ingest audio, hoặc chia video thành từng cảnh. | Dùng CU: `prebuilt-callCenter` cho phân tích cuộc gọi; `prebuilt-audioSearch` / `prebuilt-videoSearch` để ingest audio/video cho RAG (video được chia cảnh). | DI chỉ xử lý tài liệu (PDF, ảnh, Office), không xử lý audio/video. Các analyzer này dùng LLM nên resource phải map model deployment trước. |
| CU · Category | Một luồng nhận nhiều loại tài liệu, nhưng đội dự án không muốn gán nhãn hay train classifier. | Dùng CU `config.contentCategories`: mô tả mỗi category bằng lời, có thể gắn `analyzerId` để route; thêm category `"other"`. | Category mô tả bằng lời (LLM) nên không cần train, khác với DI classifier phải có ≥ 2 loại × ≥ 5 mẫu. Thiếu `"other"` thì tài liệu lạ bị ép vào category sai. |
| CU · Category | Một PDF gộp nhiều hồ sơ khác loại; hoặc một PDF mà mỗi trang là một hồ sơ riêng — và đang dùng CU. | Đặt `config.enableSegment=true` cho file gộp nhiều hồ sơ. Đặt thêm `config.segmentPerPage=true` khi mỗi trang là một hồ sơ. | `enableSegment` tương đương DI `split=auto`; `segmentPerPage` tương đương DI `perPage`. `segmentPerPage` chỉ có tác dụng khi `enableSegment` cũng bật. |
| CU · Copy | Đội dev đã tạo xong custom analyzer ở một resource và muốn đưa sang resource hoặc region khác. | Gọi `grant_copy_authorization(analyzer_id, target_azure_resource_id=)` ở resource **nguồn**, rồi gọi `begin_copy_analyzer(analyzer_id, source_analyzer_id=, source_azure_resource_id=, source_region=)` ở resource **đích**. | CU cấp phép ở nguồn, rồi đích kéo analyzer về: **ngược với DI** (DI cấp phép ở đích, rồi copy từ nguồn). Copy trong cùng resource thì chỉ cần `begin_copy_analyzer`. |
| AI Search · Skillset | Đội search muốn mọi tài liệu mới được tự động OCR, tách cấu trúc và đưa vào index trong pipeline, không phải tự viết code gọi DI. | Dùng Azure AI Search **indexer + skillset** có **Document Layout skill** (dựa trên DI layout) hoặc **OCR skill**. Nếu cần RAG agentic thì dùng **Foundry IQ** (chạy trên Azure AI Search). | Skillset chạy tự động mỗi lần indexer chạy, nên không cần code riêng. Tự gọi DI rồi đẩy vào index chỉ cần khi muốn kiểm soát từng bước. |
| Vision · OCR | Ứng dụng chỉ cần đọc chữ trên một ảnh đơn lẻ (vd biển hiệu, ảnh chụp ít chữ) và muốn nhận kết quả ngay bằng một lệnh gọi đồng bộ. | Dùng Azure AI **Vision** Image Analysis với feature **Read** (OCR). | Vision Read trả kết quả đồng bộ, hợp với ảnh lẻ. DI dùng lệnh gọi bất đồng bộ (poller), hợp với tài liệu nhiều trang. |

**DI vs CU tóm gọn:** Document Intelligence (DI) chỉ xử lý tài liệu (PDF, ảnh, Office); muốn field riêng thì phải train bằng mẫu đã gán nhãn, và đổi lại kết quả rất ổn định, có confidence. Content Understanding (CU) xử lý được cả tài liệu, ảnh, audio và video; field được mô tả bằng lời và do LLM trích ra, nên không cần train, nhưng phải map model deployment cho resource trước.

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
