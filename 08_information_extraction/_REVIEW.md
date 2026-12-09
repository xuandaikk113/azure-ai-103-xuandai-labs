# Review 08 · Information Extraction

> Document Intelligence (layout/prebuilt/custom) vs Content Understanding (đa phương thức: doc/audio/video/image, analyzer + schema, extract/generate/classify). Ôn nhanh + bẫy thi.

`Document Intelligence` `Content Understanding` `prebuilt vs custom` `Multimodal`

> Từ viết tắt: xem bảng chung ở [GLOSSARY.md › Từ viết tắt](../GLOSSARY.md#từ-viết-tắt).

## 1. Tóm tắt

- **Document Intelligence** (cũ: *Form Recognizer*, SDK `azure-ai-formrecognizer` → `azure-ai-documentintelligence`) = chỉ **tài liệu**. Gọi `begin_analyze_document(model_id, ...)`.
- **Models DI:** `prebuilt-layout` (trang/đoạn/**bảng**/toạ độ) · `prebuilt-invoice`, `prebuilt-idDocument` (field chuẩn hoá + **confidence**) · **custom** (train model riêng theo mẫu form).
- **Content Understanding** (mới, GA 2025) = **đa phương thức**: document/audio/video/image dùng **chung 1 API** `begin_analyze(analyzer_id, ...)`, chỉ đổi analyzer.
- **CU analyzer:** prebuilt (vd `prebuilt-documentSearch`, `prebuilt-imageSearch`, `prebuilt-audioSearch`, `prebuilt-videoSearch`) hoặc **custom** với **schema field** tự định nghĩa (`begin_create_analyzer`). ⚠ CU có **~92 prebuilt**, gồm cả bộ theo ngành **trùng tên với DI** (`invoice`, `receipt`, `idDocument`, `contract`, `tax.us.*`, `mortgage.us.*`…) + `callCenter` (xem 5.7).
- **3 kiểu field trong CU schema:** **extract** (lấy giá trị có sẵn) · **generate** (model sinh/suy luận giá trị) · **classify** (phân loại).
- Tất cả đều **long-running** (poller). CU trước khi có SDK phải gọi REST tay — nay dùng `azure-ai-contentunderstanding`.

## 1b. Danh mục prebuilt Document Intelligence (2024-11-30 GA / v4.0)

> Toàn bộ `model_id` truyền vào `begin_analyze_document(model_id, ...)`. Nguồn: [Model overview v4.0](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/model-overview?view=doc-intel-4.0.0).

| Nhóm | Model ID | Dùng cho |
|---|---|---|
| General | `prebuilt-read` | OCR: dòng/từ/vị trí, ngôn ngữ, chữ viết tay. |
| General | `prebuilt-layout` | Cấu trúc: text, **bảng**, selection marks, section heading (+ add-on `keyValuePairs`, query fields). |
| Tài chính | `prebuilt-invoice` | Hoá đơn B2B: billing, due date, amount due, line items. |
| Tài chính | `prebuilt-receipt` | Biên lai bán lẻ POS: merchant, ngày, total; in + viết tay. |
| Tài chính | `prebuilt-creditCard` | Thẻ tín dụng/ghi nợ. |
| Tài chính | `prebuilt-check.us` | Séc ngân hàng Mỹ. |
| Tài chính | `prebuilt-bankStatement` | Sao kê ngân hàng Mỹ. Lưu ý: model này **không** có hậu tố `.us`, khác với `prebuilt-check.us` và `prebuilt-payStub.us`. |
| Tài chính | `prebuilt-payStub.us` | Phiếu lương. |
| US tax | `prebuilt-tax.us` | Unified (tự nhận loại). Biến thể: `.w2` `.w4` `.1040` `.1095A` `.1095C` `.1098` `.1098E` `.1098T` `.1099` `.1099SSA`. |
| US mortgage | `prebuilt-mortgage.us.*` | `.1003` (URLA) · `.1004` (thẩm định) · `.1005` (xác minh việc làm) · `.1008` (summary) · `.closingDisclosure`. |
| Cá nhân | `prebuilt-idDocument` | Bằng lái Mỹ + trang info hộ chiếu. |
| Cá nhân | `prebuilt-healthInsuranceCard.us` | Thẻ bảo hiểm y tế Mỹ. |
| Cá nhân | `prebuilt-marriageCertificate.us` | Giấy đăng ký kết hôn Mỹ. |
| Pháp lý | `prebuilt-contract` | Hợp đồng: parties, jurisdiction, contract ID, title. |
| ⚠ Bỏ ở v4.0 | ~~prebuilt-document~~ | General key-value đã gỡ → dùng `prebuilt-layout` + `keyValuePairs`. |
| ⚠ Bỏ ở v4.0 | ~~prebuilt-businessCard~~ | Deprecated trong 2024-11-30 (chỉ còn ở v3.x). |

## 2. Cú pháp cần nhớ

### 2.1 Document Intelligence — layout (bảng/cấu trúc)

```python
from azure.ai.documentintelligence import DocumentIntelligenceClient
poller = client.begin_analyze_document("prebuilt-layout", body=f)
result = poller.result()
for table in result.tables:
    ...
```

- Mỗi `table` có **cells + bounding regions**.

### 2.2 DI — prebuilt field có confidence (đổi `model_id`)

```python
client.begin_analyze_document("prebuilt-invoice", body=f)
client.begin_analyze_document("prebuilt-idDocument", body=f)
```

- `prebuilt-invoice`: trả field như `VendorName`, `Total`…
- `prebuilt-idDocument`: trả field + `.confidence`.

### 2.3 Content Understanding — chung 1 API, đổi `analyzer_id` cho mỗi modality

```python
from azure.ai.contentunderstanding import ContentUnderstandingClient
poller = client.begin_analyze(analyzer_id="prebuilt-documentSearch", ...)
poller = client.begin_analyze(analyzer_id="prebuilt-imageSearch", ...)
poller = client.begin_analyze(analyzer_id="prebuilt-audioSearch", ...)
poller = client.begin_analyze(analyzer_id="prebuilt-videoSearch", ...)
```

- `prebuilt-documentSearch` → **document**; `prebuilt-imageSearch` → **image** (file ảnh rời); `prebuilt-audioSearch` → **audio**; `prebuilt-videoSearch` → **video**.

### 2.4 CU — custom analyzer với schema (extract / generate / classify)

```python
analyzer_definition = {
    "baseAnalyzerId": "prebuilt-document",
    "models": {"completion": "gpt-4.1", "embedding": "text-embedding-3-large"},
    "fieldSchema": {"fields": {
        "PartyName": {"type": "string", "method": "extract",
                      "estimateSourceAndConfidence": True},
        "Summary":   {"type": "string", "method": "generate"},
        "RiskLevel": {"type": "string", "method": "classify",
                      "enum": ["low", "medium", "high"]}}}}
client.begin_create_analyzer(analyzer_id="my-analyzer", resource=analyzer_definition).result()
client.begin_analyze(analyzer_id="my-analyzer", ...)
client.delete_analyzer(analyzer_id="my-analyzer")
```

- `baseAnalyzerId`: **chỉ 4 base** — `prebuilt-document` / `-image` / `-audio` / `-video`.
- Mỗi field có `"method"`: `extract` | `generate` | `classify`.
- `extract` **BẮT BUỘC** có `"estimateSourceAndConfidence": True`.
- `classify` chọn **1 giá trị trong `enum`**.
- `begin_create_analyzer` truyền schema qua tham số **`resource`**.
- `delete_analyzer`: dọn tài nguyên test.

## 3. Dễ nhầm với service khác

| Cặp dễ nhầm | Phân biệt |
|---|---|
| Document Intelligence vs Content Understanding | DI = **chỉ document** (PDF/ảnh form). CU = **đa phương thức** (document + audio + video + image) chung 1 API. Đề có audio/video → CU, không phải DI. ⚠ Prebuilt theo ngành (invoice, receipt, idDocument, tax…) thì **cả hai đều có**: DI chạy bằng model train sẵn (ổn định, không cần LLM); CU chạy bằng LLM + schema (dễ sửa field, cần model deployment). |
| prebuilt-layout vs prebuilt-invoice/idDocument | Layout = cấu trúc chung (trang/đoạn/**bảng**/toạ độ), không field nghiệp vụ. prebuilt-invoice/idDocument = **field chuẩn hoá** cho loại tài liệu cụ thể + confidence. |
| prebuilt vs custom model | prebuilt = dùng ngay (hoá đơn/ID/receipt...). Custom = **train** trên mẫu form riêng của bạn khi prebuilt không khớp. |
| extract vs generate vs classify (CU) | extract = lấy giá trị có trong tài liệu. generate = model **suy luận/tóm tắt** ra giá trị mới. classify = gán **nhãn/loại**. |
| Form Recognizer (tên cũ) | Form Recognizer = tên cũ của Document Intelligence; SDK cũ `azure-ai-formrecognizer`. Đề/đáp án nhắc Form Recognizer = ngữ cảnh cũ. |
| Document Intelligence vs Image Analysis READ | DI = cấu trúc + field tài liệu (bảng, key-value). Image Analysis READ = OCR chữ thuần trong ảnh. Đề "bảng/field hoá đơn" → DI; "đọc chữ trên biển hiệu" → READ. |

## 4. Tổng quan các option

Đề thi hỏi bạn **chọn đúng công cụ và đúng model** để rút thông tin từ tài liệu (và audio/video):
dùng **Document Intelligence** (DI, tiền nhiệm *Form Recognizer*) với model nào (read / layout / prebuilt / custom),
bật add-on gì, train custom kiểu template hay neural, gộp nhiều loại tài liệu bằng classifier + composed model.
Phần còn lại là **Content Understanding** (CU): định nghĩa field bằng lời mô tả (LLM), xử lý đa phương thức và route tài liệu theo category.

| Thành phần | Dùng để làm gì | Khi nào chọn |
|---|---|---|
| **DI `DocumentIntelligenceClient`** | Phân tích (analyze) & phân loại (classify) tài liệu | PDF/ảnh/Office, cần OCR + bố cục chính xác, kết quả ổn định có confidence |
| **DI `DocumentIntelligenceAdministrationClient`** | Build / compose / copy / xoá custom model & classifier | Khi prebuilt không đủ, phải train bằng mẫu gán nhãn |
| **DI prebuilt models** | Model dựng sẵn theo nghiệp vụ (invoice, receipt, ID…) | Tài liệu chuẩn, không muốn train |
| **DI custom model** (template / neural) | Trích field riêng của tổ chức | Form nội bộ, prebuilt thiếu field |
| **DI classifier + composed model** | Nhận diện loại tài liệu rồi route sang model phù hợp | Một luồng nhận nhiều loại tài liệu |
| **CU `ContentUnderstandingClient`** | Phân tích document / image / audio / video bằng analyzer | Đa phương thức, field mô tả bằng lời, không cần train |
| **CU analyzer** (prebuilt / custom) | "Công thức" phân tích: base + config + field schema | Custom kế thừa từ 4 base analyzer |

## 5. Từng chủ đề

> Cột **Source** chỉ chỗ option nằm trong code Python (tên lấy từ các lab).
> Với CU, nhiều lab truyền analyzer dạng **JSON dict** → ghi theo đường dẫn JSON (vd `config.tableFormat`).

### 5.1 DI — chọn model: read vs layout vs prebuilt vs custom

Bắt đầu từ model rẻ nhất đủ dùng; chỉ train custom khi prebuilt không có field cần.

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `DocumentIntelligenceClient.begin_analyze_document(model_id="prebuilt-read")` | `prebuilt-read` | Phòng hành chính có kho thư, biên bản scan (cả chữ in lẫn viết tay) và chỉ cần lấy chữ ra để tìm kiếm, kèm biết đoạn nào là ngôn ngữ gì. | Đây là model **rẻ nhất**, nhưng **không** trả bảng và **không** trả checkbox. Nó là model **duy nhất** tạo được **searchable PDF**, nên đề hỏi "PDF tìm kiếm được" thì chỉ có thể là read. Định dạng nhận: **PDF, ảnh, Office (Word, Excel, PowerPoint), HTML**; **không** nhận TXT, JSON, XML. |
| `begin_analyze_document(model_id="prebuilt-layout")` | `prebuilt-layout` | Nhóm làm chatbot nội bộ cần đưa sổ tay chính sách vào RAG: phải giữ bảng, checkbox, heading, section và figure để chia chunk đúng ý. | Layout **thay `prebuilt-document` cũ**: muốn cặp key-value thì bật thêm `keyValuePairs`. Layout hỗ trợ output markdown và cắt figures, nên là nền chuẩn cho RAG. Model **General Document** (`prebuilt-document`) **đã deprecated**: đề nhắc General Document thì chọn **Layout**. Gọi Layout (không cần train) bằng **SDK, REST API hoặc Document Intelligence Studio**; "prebuilt model" là **loại** model, không phải **cách** gọi. Tài liệu nhạy cảm thì để trên **Azure Blob Storage** rồi cho Layout đọc, không cần xử lý tay. |
| `begin_analyze_document(model_id="prebuilt-invoice")` / `"prebuilt-receipt"` | `prebuilt-invoice` / `prebuilt-receipt` | Phòng kế toán nhận hoá đơn nhà cung cấp và biên lai công tác phí (kể cả biên lai khách sạn), muốn tự điền vào hệ thống ERP. | Trả sẵn field chuẩn như `VendorName`, `InvoiceTotal`, `Items`… nên **không cần train**. Chỉ chuyển sang custom khi thiếu field riêng của công ty. Câu hỏi "2 bước" hay gặp: **tạo resource Document Intelligence** + **dùng prebuilt invoice**. Có thêm **form riêng không theo mẫu chuẩn** thì **train custom model bằng dữ liệu có nhãn**. Đổi sang plain text làm mất cấu trúc; Layout chỉ là cấu trúc chung, không tối ưu cho hoá đơn. |
| `begin_analyze_document(model_id="prebuilt-idDocument")` → `result.documents[].doc_type` | `prebuilt-idDocument` | Ngân hàng làm eKYC: khách chụp CCCD, bằng lái hoặc hộ chiếu, hệ thống cần đọc họ tên, ngày sinh, số giấy tờ. | Kết quả có `doc_type` dạng `idDocument.passport`, `idDocument.driverLicense`… Nhờ đó code biết khách vừa gửi loại giấy tờ nào mà không cần classifier riêng. |
| `begin_analyze_document(model_id="prebuilt-contract")` | `prebuilt-contract` | Phòng pháp chế có hàng trăm hợp đồng, cần lập bảng: các bên ký, ngày hiệu lực, luật áp dụng (jurisdiction). | Đây là prebuilt cho hợp đồng, trả sẵn các bên, ngày và thẩm quyền tài phán. Nên thử nó trước khi nghĩ đến train custom cho hợp đồng. |
| `begin_analyze_document(model_id="prebuilt-tax.us")` (hoặc `prebuilt-tax.us.w2`…) | `prebuilt-tax.us` (+ W-2, 1040, 1099…) | Công ty dịch vụ thuế ở Mỹ nhận một xấp form W-2, 1099, 1040 lẫn lộn từ khách và muốn trích hết một lần. | Bản *unified* `prebuilt-tax.us` **tự phân loại** rồi route sang đúng form, không cần classifier. `queryFields` **không** dùng được với tax models, nên đừng chọn nó để thêm field cho form thuế. |
| `begin_analyze_document(model_id="prebuilt-businessCard")` | `prebuilt-businessCard` | Đội sales muốn số hoá danh thiếp thu được ở hội chợ. | Model này **đã deprecated ở v4.0**. Thay bằng `prebuilt-layout` + `queryFields`, hoặc dùng CU; chọn businessCard trong đề v4.0 là sai. |

### 5.2 DI — add-on features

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

**`keyValuePairs` vs `queryFields`: khác ở chỗ ai quyết định lấy field nào.**

| | `keyValuePairs` | `queryFields` |
|---|---|---|
| Ai chọn field | **Tài liệu** chọn: service tự quét mọi cặp "nhãn: giá trị" có sẵn trên giấy. | **Bạn** chọn: truyền tên field muốn lấy, vd `["ContractNumber", "SignDate"]`. |
| Tên key trả về | Đúng chữ in trên giấy (`"Ngày sinh:"`, `"DOB"`…), nên mỗi form một kiểu và code phải xử lý nhiều tên. | Đúng tên bạn đặt (`DateOfBirth`), ổn định dù form ghi kiểu gì. |
| Tài liệu không ghi nhãn | Không bắt được. | Vẫn có thể tìm ra, vì service đoán theo ý nghĩa. |
| Chi phí | Miễn phí. | Tính tiền riêng. |
| Hợp với | Form lạ, chưa biết có gì, muốn "quét hết xem sao" (thay `prebuilt-document`). | Biết rõ cần vài field cụ thể mà không có prebuilt nào hợp và không muốn train. |

**Layout không bắt buộc đi kèm add-on nào.** Chạy layout **một mình** là cách dùng phổ biến nhất: RAG (output markdown), trích bảng, checkbox, toạ độ. Chỉ bật thêm khi **cần field**:
- Form lạ, chấp nhận key lộn xộn → `keyValuePairs`.
- Biết rõ cần vài field → `queryFields`.
- Có prebuilt hợp (invoice, receipt, idDocument) → dùng prebuilt đó, bỏ layout.
- Cần nhiều field, form cố định, có mẫu để train → custom model (DI) hoặc custom analyzer (CU).

Mẹo đề: "cặp key-value chung / thay `prebuilt-document`" → layout + `keyValuePairs`. "Vài field cụ thể, không prebuilt, không train" → layout + `queryFields`. "Bảng / cấu trúc / RAG / markdown" → layout một mình.

### 5.3 DI — output: text vs markdown (và PDF/figures)

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `begin_analyze_document(output_content_format=DocumentContentFormat.MARKDOWN)` | `markdown` | Nhóm RAG muốn chia tài liệu theo heading và đưa vào LLM mà vẫn giữ bảng, tiêu đề. | Chỉ có ở **layout và các model dựa trên layout**, **không** có ở read. Mặc định là `text`, nên quên đặt markdown thì mất cấu trúc heading/bảng. |
| `begin_analyze_document(output=[AnalyzeOutputOption.PDF])` → `get_analyze_result_pdf(model_id=, result_id=)` | `output=pdf` | Thư viện số có hàng nghìn sách scan dạng ảnh, muốn biến thành PDF gõ Ctrl+F tìm được chữ. | **Chỉ `prebuilt-read`** làm được, và nó **miễn phí** (gọi là "add-on" vì phải bật thêm, chứ không tốn thêm tiền). `result_id` lấy từ `poller.details["operation_id"]`. |
| `begin_analyze_document(output=[AnalyzeOutputOption.FIGURES])` → `get_analyze_result_figure(figure_id=)` | `output=figures` | Đội phân tích muốn cắt riêng từng biểu đồ trong báo cáo thường niên ra file ảnh để đưa vào mô hình thị giác. | Dùng với **layout**. Mỗi hình được tải bằng `figure.id`; tài liệu không có figure thì danh sách rỗng. |
| `begin_analyze_document(pages="1-3")` | `pages="1-3"` | Phòng pháp chế có hợp đồng 200 trang nhưng chỉ cần trang chữ ký ở cuối. | Bạn **chỉ trả tiền cho các trang được phân tích**. Không giới hạn trang thì bị tính tiền cả 200 trang. |

Kết quả analyze lưu trên service **24 giờ** (`delete_analyze_result(model_id=, result_id=)` để xoá sớm nếu dữ liệu nhạy cảm).

### 5.4 DI — custom model: template vs neural

Train bằng **≥ 5 mẫu đã gán nhãn** cùng loại (gán nhãn ở Studio / Foundry), dữ liệu lấy từ Blob (SAS Read + List).

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `DocumentIntelligenceAdministrationClient.begin_build_document_model(BuildDocumentModelRequest(build_mode=DocumentBuildMode.TEMPLATE))` | **template** | Sở thuế địa phương có một mẫu tờ khai in sẵn, mọi bản đều cùng **bố cục cố định**, cần trích field nhanh và rẻ. | Train trong vài phút và **miễn phí**; tối đa 500 trang / 50 MB và hỗ trợ nhiều ngôn ngữ hơn neural. Nếu bố cục thay đổi giữa các bản, template sẽ trích sai. |
| `begin_build_document_model(BuildDocumentModelRequest(build_mode=DocumentBuildMode.NEURAL, max_training_hours=))` | **neural** | Phòng mua hàng nhận hoá đơn từ hàng chục nhà cung cấp: cùng loại tài liệu nhưng **mỗi bên một bố cục**. | Có **10 giờ train miễn phí mỗi tháng**, sau đó tính phí; tối đa 50.000 trang / 1 GB. Microsoft Learn khuyên **thử neural trước** vì nó chịu được bố cục đa dạng. |

Confidence thấp (vd < 0.8) → đưa **human-in-the-loop**; muốn tăng → thêm mẫu đa dạng, gán nhãn nhất quán.

### 5.5 DI — classifier & split

Classifier nhận diện **loại** tài liệu, **không cần gán nhãn field**; cần **≥ 2 loại × ≥ 5 mẫu mỗi loại**
(build bằng `begin_build_classifier(BuildDocumentClassifierRequest(doc_types={...: ClassifierDocumentTypeDetails(...)}))`).

| Source (class · method · param) | Variant (`split`) | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `DocumentIntelligenceClient.begin_classify_document(classifier_id, split=SplitMode.NONE)` | `none` | Hộp mail nhận hồ sơ, mỗi file đính kèm chắc chắn chỉ chứa đúng 1 tài liệu. | Cả file được coi là **1 tài liệu** và nhận **1 loại** duy nhất. Nếu file thật ra gộp nhiều hồ sơ thì chúng bị dán chung một nhãn sai. |
| `begin_classify_document(split=SplitMode.PER_PAGE)` | `perPage` | Máy scan chạy hàng loạt biên lai, mỗi biên lai đúng 1 trang, tất cả gộp vào một PDF. | **Mỗi trang = 1 tài liệu**. Không dùng khi một hồ sơ dài nhiều trang, vì nó sẽ bị cắt vụn từng trang. |
| `begin_classify_document(split=SplitMode.AUTO)` | `auto` | Một PDF scan gộp lẫn lộn: hoá đơn 2 trang, rồi biên lai 1 trang, rồi hợp đồng 5 trang. | Service **tự tìm ranh giới** giữa các tài liệu. Đây là đáp án khi đề nói "một file gộp nhiều tài liệu có số trang khác nhau". |

**DI classifier KHÔNG có sẵn class `other`.** Nó luôn ép mỗi tài liệu vào **một** trong các class đã train, kể cả khi không khớp (chỉ là `confidence` thấp). Nếu sẽ gặp loại tài liệu lạ, có 2 cách theo Microsoft Learn: (1) **tự thêm một class `"other"`** với vài mẫu tài liệu lạ (class này cũng cần ≥ 5 mẫu), hoặc (2) **đặt ngưỡng trên `confidence`** trong code. Cách này giống CU: CU cũng phải tự thêm category `"other"` (xem 5.11). Nguồn: [Custom classification model](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/train/custom-classifier?view=doc-intel-4.0.0), mục Best practices.

### 5.6 DI — compose & copy

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `begin_compose_model(ComposeDocumentModelRequest(classifier_id=, doc_types={...: DocumentTypeDetails(model_id=, confidence_threshold=)}))` | **Composed model** | Công ty bảo hiểm muốn **1 endpoint** nhận mọi loại giấy tờ bồi thường; classifier đoán loại rồi chuyển sang đúng custom model. | Ở v4.0 **bắt buộc có classifier** và phải map `doc_types` → model; tối đa **500** model. Đặt `confidence_threshold` để tránh route sai khi classifier không chắc. Chi phí = classify **mọi trang** + extract các trang được route. |
| `target_client.authorize_model_copy(AuthorizeCopyRequest(model_id=))` → `source_client.begin_copy_model_to(model_id, authorization)` | **Copy model** | Đội ML train xong ở resource dev và muốn đưa model lên prod, hoặc chép sang region khác để dự phòng thảm hoạ (DR). | Có 2 bước: **authorize ở resource ĐÍCH** trước, rồi gọi copy **từ resource NGUỒN**. Đảo thứ tự hoặc authorize sai chỗ thì copy thất bại. |

### 5.7 CU — base analyzers & prebuilt

Custom analyzer **chỉ** kế thừa từ 4 base; prebuilt dùng LLM nên cần map model → deployment ở cấp resource trước.

**CU có ~92 prebuilt analyzer, chia 5 nhóm** (theo Microsoft Learn, 29/10/2026):

| Nhóm | Số | Tên | Cần LLM? |
|---|---|---|---|
| Content extraction | 3 | `prebuilt-read`, `prebuilt-layout`, `prebuilt-digitalParse` | Không |
| Base (để kế thừa) | 4 | `prebuilt-document` / `-image` / `-audio` / `-video` | (là nền) |
| RAG | 4 | `prebuilt-documentSearch` / `-imageSearch` / `-audioSearch` / `-videoSearch` | Có |
| Utility | 2 | `prebuilt-documentFieldSchema`, `prebuilt-documentFields` | |
| Domain-specific | ~79 | Thuế Mỹ `tax.us.*` (54) · mua bán `invoice`, `receipt`, `purchaseOrder`… (8) · thế chấp `mortgage.us.*` (6) · tuỳ thân `idDocument`… (4) · tài chính `bankStatement.us`, `check.us`… · `payStub.us` · `contract` · `callCenter` | Có |

⚠ **Không phải chỉ DI mới có prebuilt theo ngành.** Bộ domain-specific của CU gần như **trùng tên** với DI. Khác nhau ở engine: DI = model train sẵn (ổn định, rẻ, không cần LLM); CU = LLM đọc theo schema (sửa field bằng lời, cần model deployment, nên copy thành custom khi lên production). Thi chỉ cần nhớ 3 nhóm đầu + `invoice`, `receipt`, `idDocument`, `contract`, `callCenter`.

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `ContentAnalyzer(base_analyzer_id="prebuilt-document")` → `begin_create_analyzer(analyzer_id=, resource=)` | Base: `prebuilt-document` / `-image` / `-audio` / `-video` | Nhóm dev muốn tạo analyzer riêng cho hoá đơn tiếng Việt, cho ảnh sản phẩm, cho cuộc gọi tổng đài hay cho video quảng cáo. | **Chỉ 4 base này** được kế thừa. Đặt base là một prebuilt khác (vd `prebuilt-invoice`) là sai. |
| `ContentUnderstandingClient.begin_analyze_binary(analyzer_id="prebuilt-layout", binary_input=)` | `prebuilt-read` / `prebuilt-layout` | Ai đó chỉ cần chữ hoặc bố cục (bảng, đoạn) từ PDF bằng CU, không cần field hay tóm tắt. | Hai analyzer này **không cần LLM**, nên chạy được kể cả khi resource chưa map model deployment. ⚠ **Trùng tên với DI.** Để phân biệt, nhìn tham số: `model_id` là DI, `analyzer_id` là CU. Chọn **DI** khi chỉ cần OCR/bảng, cần **searchable PDF** (chỉ DI có) hoặc cần chi phí thấp nhất. Chọn **CU** khi pipeline còn phải trích field/tóm tắt bằng LLM, hoặc phải xử lý cả audio/video/ảnh trong cùng một chỗ; lúc đó read/layout chỉ là bước nền. |
| `begin_analyze(analyzer_id="prebuilt-documentSearch", model_deployments=)` · `get_defaults().model_deployments` | `prebuilt-documentSearch` / `imageSearch` / `audioSearch` / `videoSearch` | Đội RAG muốn ingest tài liệu, ảnh rời, ghi âm và video thành markdown, mô tả ảnh, tóm tắt, chunk và cảnh video để đưa vào search. | **Cần LLM**: phải cấu hình default model deployments cho resource (hoặc truyền `model_deployments`), nếu không lệnh analyze sẽ lỗi. `documentSearch` chỉ mô tả **hình nằm trong tài liệu** (figure trong PDF); **file ảnh rời** (jpg/png) thì dùng `imageSearch`. |
| CU với **ảnh** (base `prebuilt-image` + field schema) | Ảnh → dữ liệu có cấu trúc | Chuỗi bán lẻ chụp ảnh kệ hàng, cần biết **vị trí sản phẩm** và **mức tồn kho**. | Content Understanding phân tích ảnh và **trích dữ liệu có cấu trúc** (đếm, tồn kho). Custom Vision tốn công train mà không hơn; Vision prebuilt chỉ ra bounding box, không trích dữ liệu sản phẩm; GPT tự nó không làm được. |
| `begin_analyze_binary(analyzer_id="prebuilt-invoice")` · `get_analyzer(analyzer_id="prebuilt-invoice").field_schema` | `prebuilt-invoice`, `-receipt`, `-idDocument`, `-contract` | Phòng kế toán dùng CU đọc hoá đơn, biên lai, giấy tờ tuỳ thân, hợp đồng theo field chuẩn. | Khi lên **production**, hãy **copy** thành custom analyzer, vì Microsoft có thể đổi định nghĩa prebuilt và làm kết quả của bạn thay đổi bất ngờ. |

### 5.8 CU — analyzer config (document)

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `ContentAnalyzerConfig(return_details=True)` · JSON `config.returnDetails` | `returnDetails` | Ứng dụng duyệt hồ sơ cần paragraphs, tables, figures kèm vị trí và confidence để tô sáng trên màn hình. | Không bật thì kết quả chỉ có nội dung gọn (markdown/field), **không** có chi tiết vị trí. Bật khi bạn cần trỏ ngược về chỗ trong tài liệu. |
| `ContentAnalyzerConfig(table_format=TableFormat.HTML \| TableFormat.MARKDOWN)` · JSON `config.tableFormat` | `tableFormat` html / markdown | Báo cáo tài chính có bảng gộp ô (merge cell) cần hiển thị lại trên web → html; bảng đơn giản đưa vào LLM → markdown cho ít token. | **Mặc định là html**. Markdown không biểu diễn được merge cell, nên bảng phức tạp mà chọn markdown sẽ mất cấu trúc. |
| `ContentAnalyzerConfig(enable_figure_description=True, enable_figure_analysis=True)` · JSON `config.enableFigureDescription` / `config.enableFigureAnalysis` | `enableFigureDescription` / `enableFigureAnalysis` | Trang tin cần alt text cho từng hình (description); nhà phân tích cần lấy số liệu từ biểu đồ, sơ đồ (analysis). | **Cần LLM** và **mặc định tắt**. Quên bật thì hình chỉ là ảnh trống, không có mô tả hay dữ liệu biểu đồ. |
| JSON `config.estimateFieldSourceAndConfidence` | `estimateFieldSourceAndConfidence` | Quy trình kiểm toán bắt buộc mọi field trích ra phải có confidence và vị trí nguồn để người duyệt đối chiếu. | **Mặc định tắt**. Không bật thì field không có confidence, nên không làm được luật "confidence thấp → chuyển người duyệt". |
| `begin_analyze_binary(processing_location=ProcessingLocation.GEOGRAPHY)` (cũng có ở `begin_analyze`) | `processingLocation` | Ngân hàng ở EU bị GDPR ràng buộc: dữ liệu khách hàng không được xử lý ngoài khu vực. | **Mặc định `global`** (xử lý ở bất kỳ đâu, capacity tốt nhất). Yêu cầu chặt thì chọn `geography` hoặc `dataZone`; để mặc định là vi phạm compliance. |

### 5.9 CU — field schema: extract / generate / classify

Mỗi field có `description` đóng vai trò **mini-prompt** — càng cụ thể càng chính xác.

| Source (class · method · param) | Variant (`method`) | Use case thực tế | Cần nhớ |
|---|---|---|---|
| JSON `fieldSchema.fields.<Name>.method = "extract"` (`GenerationMethod.EXTRACT`) + `estimateSourceAndConfidence` | `extract` | Lấy số hoá đơn, ngày lập, tổng tiền — những giá trị có **nguyên văn** in trên tài liệu. | **Bắt buộc** `estimateSourceAndConfidence=true`. Giá trị phải có thật trong tài liệu; nếu cần suy luận thì dùng `generate`. |
| JSON `fieldSchema.fields.<Name>.method = "generate"` (`GenerationMethod.GENERATE`) | `generate` | Viết tóm tắt 1 câu, đếm số dòng hàng, hay trả lời "tổng tiền có trên 1000 không". | Giá trị **không cần có sẵn** trong tài liệu; LLM tự tạo ra. Vì là suy luận, nên kiểm tra lại với dữ liệu quan trọng. |
| JSON `fieldSchema.fields.<Name>.method = "classify"` + `enum` (+ `enumDescriptions`) | `classify` | Gắn nhóm chi phí (phần cứng / phần mềm / dịch vụ) cho hoá đơn, hoặc mức rủi ro cho hợp đồng. | Kết quả luôn là **1 giá trị trong `enum`**. Thêm `enumDescriptions` để LLM hiểu rõ từng nhóm, và nên có giá trị `other` cho trường hợp không khớp. |

### 5.10 CU — audio / video

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| JSON `baseAnalyzerId = "prebuilt-audio"` + `config.locales` / `config.returnDetails` | Base `prebuilt-audio` | Tổng đài chăm sóc khách hàng muốn có transcript, tóm tắt và cảm xúc khách cho mỗi cuộc gọi. | Config audio chỉ có `returnDetails` + `locales` (gợi ý ngôn ngữ, vd `vi-VN`, `en-US`). Không khai locales đúng thì transcript tiếng Việt dễ sai. |
| JSON `baseAnalyzerId = "prebuilt-video"` + `config.enableSegment` / `config.contentCategories` / `config.disableFaceBlurring` | Base `prebuilt-video` | Đài truyền hình muốn chia video thành cảnh, mô tả từng cảnh, lấy key frame và tách đoạn quảng cáo. | **Mặc định làm mờ khuôn mặt** (muốn tắt phải đặt `disableFaceBlurring`). Video chỉ cho **1** content category. |
| `begin_analyze_binary(content_range="0-5000")` · `AnalysisInput(content_range=)` | `contentRange` | Chỉ muốn phân tích 5 giây đầu của cuộc gọi, hoặc trang 1 của tài liệu dài, để tiết kiệm chi phí. | Với document, đơn vị là **trang**; với audio/video, đơn vị là **millisecond**. Nhầm đơn vị thì xử lý sai đoạn. |

### 5.11 CU — content categories (phân loại & route)

Mô tả category bằng lời; mỗi category có thể route sang một analyzer (vd prebuilt-invoice). Không gắn analyzer = chỉ phân loại.

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| JSON `config.contentCategories` + `config.enableSegment = false` | `enableSegment=false` | Mỗi file khách upload chỉ là một hồ sơ; cần biết đó là hoá đơn hay giấy tờ tuỳ thân rồi route. | Phân loại **cả file** vào đúng 1 category. File gộp nhiều hồ sơ sẽ bị dán chung một nhãn. |
| JSON `config.enableSegment = true` | `enableSegment=true` | Một PDF scan gộp nhiều hồ sơ khác loại, cần tách ra rồi gửi từng phần sang đúng analyzer. | Service tự cắt theo ranh giới logic, tương đương DI `split=auto`. Kết quả mỗi phần nằm ở `result.contents[i]` kèm category. |
| JSON `config.enableSegment = true` + `config.segmentPerPage = true` | `segmentPerPage=true` | Xấp biên lai scan, mỗi trang là một biên lai riêng. | Mỗi trang thành 1 segment, tương đương DI `perPage`. Phải bật `enableSegment` kèm theo thì mới có tác dụng. |
| JSON `config.contentCategories.other = {"description": ...}` (không có `analyzerId`) | Category `"other"` | Hứng mọi tài liệu lạ không khớp category nào (thư rác, tờ rơi…). | **Luôn thêm** category này. Không có nó thì nội dung lạ bị **ép** vào một category khác và route sai analyzer. |

### 5.12 CU — chế độ xử lý: standard vs pro (cũ) vs agentic

> Đã kiểm tra Microsoft Learn (12/2026). **Pro mode** là tên của bản preview cũ `2025-05-01-preview`, nay **đã retire**. Bản thay thế là **agentic mode** trong `2026-06-01-preview`. Docs ghi rõ agentic **không phải bản thay thế 1-1** cho pro. Đề thi có thể dùng **một trong hai tên**, nên nhớ cả hai.

| Source | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| Mặc định (GA `2025-11-01`) | **Standard** | Trích field từ hoá đơn, ảnh, audio, video với số lượng lớn. | Là mặc định, chạy **mọi loại** nội dung (document, image, audio, video). Nhanh và rẻ. Có đủ `extract` / `generate` / `classify`, có confidence + grounding (khi bật). **Không** suy luận nhiều bước. |
| Preview cũ `2025-05-01-preview` (đã retire) | **Pro** | Kiểm hoá đơn + đơn đặt hàng **so với hợp đồng** để tìm chỗ lệch. | **Nhiều tài liệu đầu vào** + **reference data** (vd file hợp đồng, gắn lúc tạo analyzer); suy luận nhiều bước qua các tài liệu đó. **Chỉ document.** Chỉ có field `classify` / `generate`, **không** có `extract`, **không** có confidence/grounding. |
| `config.workflow = "agentic"` (`2026-06-01-preview`; lưu thành `"agentic.2026-06-01-preview"`) | **Agentic** | Sao kê phức tạp: tính lại tổng và đối chiếu với từng dòng chi tiết (P4-20). | Suy luận nhiều bước, **tính toán**, **kiểm tra điều kiện**, đọc bảng/hình. **Chỉ document**, **1 file mỗi request**, **không** có field `extract`, không cải thiện bằng mẫu đã gán nhãn. Tốn token và chậm hơn standard (docs khuyên ~400.000 TPM cho mỗi job). Trích field đơn giản thì vẫn dùng standard. |

**Nhớ nhanh:** Standard = **trích**. Pro (cũ) = **suy luận qua NHIỀU tài liệu + dữ liệu tham chiếu**. Agentic (mới) = **suy luận sâu trong 1 tài liệu** (tính lại, kiểm tra). Cả pro và agentic đều chỉ cho document và không có field `extract`.

## 6. ⚠️ Bẫy đề thi

### 6.1 Chọn dịch vụ

- Đề nói **"trích bảng + cấu trúc + toạ độ từ PDF"** → **prebuilt-layout**.
- Đề nói **"lấy field chuẩn (VendorName/Total) có độ tin cậy"** → **prebuilt-invoice** (hoặc prebuilt-idDocument cho CMND/hộ chiếu), đọc `.confidence`.
- Đề nói **"mẫu form riêng của công ty, prebuilt không khớp"** → **custom model** (DI) hoặc custom analyzer (CU).
- Đề nói **"định nghĩa field tự do, có field do model sinh ra"** → CU custom analyzer, field kiểu **generate**; field có sẵn → **extract**; gán loại → **classify**.
- Đề nói **"Form Recognizer"** trong đáp án = dấu hiệu tên cũ; service hiện tại là **Document Intelligence**.
- Mọi call đều **long-running** → dùng poller (`begin_analyze_document` / `begin_analyze`), nhớ `.result()`.
- Dọn tài nguyên test: xoá custom analyzer/model sau khi thử (`delete_analyzer`).

### 6.2 Chọn option

- **`prebuilt-document` đã bị bỏ ở v4.0.** Đề cho một form chung cần lấy cặp key-value và gợi ý `prebuilt-document`. Đáp án dễ chọn là `prebuilt-document`, nhưng đúng là **`prebuilt-layout` + feature `keyValuePairs`**, vì model cũ không còn trong v4.0. Tương tự, `prebuilt-businessCard` đã deprecated, nên thay bằng layout + `queryFields` hoặc CU.
- **Searchable PDF chỉ đến từ `prebuilt-read`.** Đề muốn biến kho scan thành PDF tìm kiếm được, đáp án gây nhiễu là `prebuilt-layout`. Đúng là **`prebuilt-read` với `output=pdf`**. Ngược lại, khi đề cần **markdown output** thì read **không** làm được, phải dùng layout.
- **Phân biệt add-on tính tiền và miễn phí.** Đề hỏi "bật thêm gì mà không tăng chi phí". Tính tiền: `ocrHighResolution`, `formulas`, `styleFont`, `queryFields` (queryFields còn tính giá riêng). Miễn phí (4): `barcodes`, `languages`, `keyValuePairs`, searchable PDF (`output=pdf`, chỉ với `prebuilt-read`). Bẫy: chữ "Add-On" trong chú thích của searchable PDF nghĩa là "phải bật thêm", không phải "tốn tiền". Chọn nhầm nhóm là mất điểm ngay.
- **`queryFields` cần hai thứ.** Đề cho đoạn code chỉ truyền `query_fields=[...]` mà field vẫn không về. Lý do: phải **bật feature `QUERY_FIELDS` VÀ truyền danh sách tên field**. Thêm nữa, `queryFields` **không** dùng được với tax models, nên đừng chọn nó cho form thuế Mỹ.
- **Số mẫu tối thiểu khi train.** Custom extraction model cần **≥ 5 mẫu đã gán nhãn** cùng loại. Classifier cần **≥ 2 loại × ≥ 5 mẫu mỗi loại** và **không** cần gán nhãn field. Đề hay ghi "đã gán nhãn field cho classifier" như một bước bắt buộc — đó là bẫy.
- **Template hay neural.** Đề mô tả một mẫu đơn in sẵn, bố cục không đổi, muốn train nhanh và rẻ → **template** (train miễn phí, vài phút). Nếu tài liệu cùng loại nhưng nhiều bố cục (hoá đơn từ nhiều nhà cung cấp) → **neural** (10 giờ train miễn phí/tháng). Chọn template cho bố cục đa dạng sẽ trích sai.
- **Composed model ở v4.0 bắt buộc có classifier.** Đáp án cũ kiểu "chỉ cần liệt kê `component_model_ids`" là cách của Form Recognizer 3.x. Ở v4.0 phải có `classifier_id` + map `doc_types`, tối đa 500 model.
- **Thứ tự copy model.** Đề hỏi bước đầu tiên khi chép model sang resource khác. Đáp án gây nhiễu là "gọi copy từ resource nguồn". Đúng là **authorize ở resource ĐÍCH trước** (`authorize_model_copy`), rồi mới gọi copy **từ NGUỒN** (`begin_copy_model_to`).
- **CU custom chỉ kế thừa 4 base.** Đề gợi ý tạo custom analyzer với base là `prebuilt-invoice`. Sai: base chỉ được là `prebuilt-document`, `-image`, `-audio` hoặc `-video`. Muốn tuỳ biến invoice thì copy field schema của prebuilt vào analyzer có base `prebuilt-document`.
- **Ba method của CU field schema.** `method=extract` cần `estimateSourceAndConfidence=true` và giá trị phải có nguyên văn trong tài liệu. `classify` luôn đi kèm `enum`. Khi phân loại và route, luôn có category `"other"`, nếu không nội dung lạ bị ép vào category sai.
- **Đơn vị `contentRange` và giới hạn video.** Với document, `contentRange` tính theo **trang**; với audio/video tính theo **millisecond** — đề hay cho "0-5000" để bạn đoán là trang. Video chỉ có **1** content category, và **mặc định làm mờ khuôn mặt**.
- **CU muốn có confidence phải bật config.** Đáp án đúng là `config.estimateFieldSourceAndConfidence=true`. Bẫy: thêm field `generate` yêu cầu LLM "tự chấm điểm", vì đó chỉ là con số LLM đoán, không phải confidence thật và không có `source`.
- **`prebuilt-invoice` không chỉ có ở DI.** Đề nhắc `prebuilt-invoice` / `prebuilt-receipt` / `prebuilt-idDocument` và bạn mặc định đó là DI. Cả DI lẫn CU đều có tên này. Nhìn tham số: `model_id` là DI, `analyzer_id` là CU. Đề nhắc LLM, model deployment hay sửa field bằng lời → CU; nhắc ổn định, rẻ, không cần LLM → DI.
- **DI không xử lý audio/video.** Đề cho file ghi âm cuộc gọi hoặc video và đưa DI vào đáp án. DI chỉ xử lý **tài liệu** (PDF, ảnh, Office); audio/video phải dùng **CU**.
- **CU prebuilt dùng LLM cần model deployment.** Đề báo `prebuilt-documentSearch` hay `prebuilt-invoice` của CU bị lỗi trên resource mới. Lý do thường là chưa map model → deployment (xem `get_defaults().model_deployments`). `prebuilt-read` / `prebuilt-layout` của CU thì không cần LLM nên vẫn chạy.
- **Kết quả analyze không lưu mãi.** Kết quả DI lưu trên service **24 giờ**. Với dữ liệu nhạy cảm, đáp án đúng là chủ động xoá sớm bằng `delete_analyze_result` thay vì chờ hết hạn.
- **Standard vs pro vs agentic.** Đề cần "đối chiếu hoá đơn với **hợp đồng / dữ liệu tham chiếu**, nhiều tài liệu" → **pro mode**. Đề cần "tính lại tổng, kiểm tra điều kiện trong **một** tài liệu" → **agentic mode** (`config.workflow="agentic"`). Chỉ trích field, hoặc là audio/video/ảnh → **standard**. Bẫy: pro và agentic **không** có field `extract` và chỉ nhận document.

### 6.3 Bẫy từ đề practice

- **P5-13 — Trích số hoá đơn, ngày đến hạn, tổng tiền từ hoá đơn nhiều định dạng (chọn 2).** Đúng là **provision Document Intelligence resource** + **prebuilt invoice model**. Mồi: **tạo custom model cho hoá đơn** (prebuilt đã đủ) · gán nhãn tay · cài server local · sửa hoá đơn cho đồng nhất.
- **P5-09 — Trích dữ liệu từ invoice, receipt và form riêng (chọn 2).** Đúng là **prebuilt invoice** + **train custom model bằng dữ liệu có nhãn** (cho form riêng). Mồi: **Layout** (chỉ cấu trúc chung, không tối ưu cho hoá đơn) · General Document (đã deprecated) · đổi sang plain text (mất cấu trúc).
- **P6-21 — Tài liệu nhạy cảm (hợp đồng, hoá đơn), trích dữ liệu có cấu trúc (chọn 2).** Đúng là **upload lên Azure Blob Storage** + **Layout model**. Mồi: **General Document** (đã deprecated) · AI Search (không cần) · xử lý tay để bỏ thông tin nhạy cảm.
- **P5-15 — Định dạng `prebuilt-read` hỗ trợ (chọn 3).** Đúng là **PDF, Word, Excel** (thêm PowerPoint, HTML, ảnh). Mồi: TXT · JSON · XML.
- **P6-20 — Cách gọi Layout model để trích bảng, không train (chọn 3).** Đúng là **client library SDK**, **REST API**, **Document Intelligence Studio**. Mồi: **"a prebuilt model"** (là loại model, không phải cách gọi).
- **P6-18 — Phân tích ảnh kệ hàng: vị trí sản phẩm + mức tồn kho.** Đúng là **Content Understanding**. Mồi: **train Custom Vision** (tốn công, không hơn) · Vision prebuilt (chỉ bounding box) · GPT model.
- **P4-20 — Content Understanding phải tính lại tổng và đối chiếu với từng dòng.** Đúng là **agentic mode** (`config.workflow="agentic"`, API `2026-06-01-preview`): lập luận nhiều bước, tính lại, kiểm tra chéo, không chỉ trích field. Đã kiểm chứng trên Microsoft Learn. Tên cũ gần giống là **pro mode** (`2025-05-01-preview`, đã retire, mạnh ở **nhiều tài liệu + reference data**), xem 5.12.

## 7. Tình huống → chọn gì

| Chủ đề | Tình huống | Chọn gì | Vì sao |
|---|---|---|---|
| DI · Chọn model | Công ty có kho ảnh và PDF scan, chỉ cần lấy chữ ra với chi phí thấp nhất. | Dùng DI `begin_analyze_document(model_id="prebuilt-read")`. | Read là model rẻ nhất và đọc được cả chữ in lẫn chữ viết tay. Không chọn layout vì layout đắt hơn mà bảng, checkbox ở đây không cần. |
| DI · Chọn model | Nhóm làm chatbot RAG cần đưa tài liệu vào search mà vẫn giữ bảng, heading và checkbox để chia chunk đúng ý. | Dùng DI `begin_analyze_document(model_id="prebuilt-layout", output_content_format=DocumentContentFormat.MARKDOWN)`. | Layout trả bảng, checkbox, heading, section; markdown giữ cấu trúc đó để chia chunk theo heading. Read không trả bảng/checkbox và không có output markdown. |
| DI · Chọn model | Phòng kế toán nhận hoá đơn, biên lai, giấy tờ tuỳ thân hoặc form thuế Mỹ theo mẫu chuẩn và muốn lấy field mà không train. | Dùng DI prebuilt đúng loại: `model_id="prebuilt-invoice"`, `"prebuilt-receipt"`, `"prebuilt-idDocument"` hoặc `"prebuilt-tax.us"`. | Prebuilt trả sẵn field chuẩn (vd `VendorName`, `InvoiceTotal`) nên không cần gán nhãn hay train. Chỉ chuyển sang custom khi thiếu field riêng của công ty. |
| DI · Chọn model | Cần trích số hoá đơn, ngày đến hạn, tổng tiền; hỏi 2 bước cần làm. | **Tạo resource Document Intelligence** + dùng **prebuilt invoice**. | Prebuilt đã có sẵn field này nên custom model và gán nhãn tay là thừa. |
| DI · Chọn model | Đề nhắc model **General Document** để trích key-value từ tài liệu. | Dùng **Layout** (`prebuilt-layout` + `keyValuePairs`). | General Document đã deprecated. |
| DI · Định dạng | Hỏi `prebuilt-read` nhận những định dạng nào. | **PDF, ảnh, Word, Excel, PowerPoint, HTML**. | Không nhận TXT, JSON, XML. |
| DI · Cách gọi | Gọi Layout để trích bảng từ ảnh JPEG/PNG/TIFF, không train. | **SDK**, **REST API** hoặc **Document Intelligence Studio**. | "Prebuilt model" là loại model, không phải cách gọi. |
| DI · Add-on | Model đang dùng (layout hoặc prebuilt) đã ổn nhưng còn thiếu 2–3 field lẻ, và công ty không muốn train model mới. | Trong `begin_analyze_document`, bật `features=[DocumentAnalysisFeature.QUERY_FIELDS]` **và** truyền `query_fields=["TenField", ...]`. Cách thay thế: CU custom analyzer mô tả field bằng lời. | `queryFields` thêm field mà không cần train; phải có cả feature lẫn danh sách tên field thì mới có kết quả. Lưu ý: nó tính tiền riêng và **không** dùng được với tax models. |
| DI · Batch | Công ty có hàng nghìn file nằm sẵn trên Blob Storage và muốn xử lý hết vào ban đêm, kết quả ghi lại vào Blob. | Dùng DI **batch analyze**: đọc từ container Blob nguồn và ghi kết quả ra container Blob đích. | Batch xử lý cả container trong một lần gọi, không phải tự lặp gọi analyze từng file. Hợp với việc chạy định kỳ, không cần kết quả ngay. |
| DI · Custom model | Sở thuế có một mẫu tờ khai nội bộ, mọi bản đều cùng bố cục cố định, và muốn train nhanh, rẻ. | Train DI custom **template**: `begin_build_document_model(BuildDocumentModelRequest(build_mode=DocumentBuildMode.TEMPLATE))`. | Template train trong vài phút và miễn phí, rất hợp với bố cục không đổi. Nếu bố cục thay đổi giữa các bản thì template sẽ trích sai. |
| DI · Custom model | Phòng mua hàng nhận cùng một loại tài liệu (vd hoá đơn) từ nhiều nhà cung cấp, mỗi bên một bố cục khác nhau. | Nếu field chuẩn của prebuilt đã đủ thì dùng prebuilt (vd `prebuilt-invoice`). Nếu cần field riêng thì train DI custom **neural**: `build_mode=DocumentBuildMode.NEURAL`. | Neural chịu được bố cục đa dạng; template thì không. Neural có 10 giờ train miễn phí mỗi tháng, sau đó tính phí. |
| DI · Classifier/Compose | Công ty bảo hiểm đã có nhiều custom model và muốn **một endpoint** nhận mọi loại giấy tờ, tự nhận loại rồi trích đúng field. | Train DI **classifier** (`begin_build_classifier`), rồi tạo **composed model** bằng `begin_compose_model(ComposeDocumentModelRequest(classifier_id=..., doc_types={...}))`. | Ở v4.0, composed model bắt buộc có classifier để route; chỉ liệt kê danh sách model như Form Recognizer 3.x là sai. Đặt `confidence_threshold` để tránh route sai. |
| DI · Classifier/Compose | Một PDF scan gộp nhiều hồ sơ dài ngắn khác nhau; hoặc một PDF mà mỗi trang là một biên lai riêng. | Dùng `begin_classify_document(..., split=SplitMode.AUTO)` cho file gộp nhiều hồ sơ dài ngắn khác nhau. Dùng `split=SplitMode.PER_PAGE` khi chắc chắn mỗi trang là một hồ sơ. | `auto` để service tự tìm ranh giới giữa các hồ sơ. `perPage` cắt mỗi trang thành một hồ sơ, nên dùng nó cho hồ sơ nhiều trang sẽ cắt vụn hồ sơ. |
| DI · Copy | Đội ML train xong model ở resource dev và muốn chuyển sang resource prod hoặc region khác. | Gọi `target_client.authorize_model_copy(...)` ở resource **đích** trước, rồi gọi `source_client.begin_copy_model_to(model_id, authorization)` ở resource **nguồn**. | Phải có authorization do resource đích cấp thì nguồn mới copy được. Gọi copy từ nguồn trước là đáp án gây nhiễu. |
| CU · Config | Ngân hàng ở EU bị ràng buộc compliance: dữ liệu khách hàng không được xử lý ngoài khu vực. | Với CU, truyền `processing_location=ProcessingLocation.GEOGRAPHY` (hoặc `DATA_ZONE`) khi gọi analyze. Với DI, chọn region của resource nằm trong khu vực đó. | CU mặc định là `global`, tức có thể xử lý ở bất kỳ đâu, nên để mặc định là vi phạm compliance. DI không có tham số này; dữ liệu được xử lý theo region của resource. |
| CU · Field schema | Cần một field không có nguyên văn trong tài liệu (vd tóm tắt, đếm số dòng hàng), hoặc cần xếp tài liệu vào một nhóm cố định. | Trong `fieldSchema`, đặt `method="generate"` cho field cần suy luận/tóm tắt; đặt `method="classify"` kèm `enum` cho field phân loại. | `extract` chỉ lấy giá trị có nguyên văn trong tài liệu. `generate` để LLM tự tạo giá trị; `classify` luôn trả 1 giá trị trong `enum`. |
| CU · Ảnh | Phân tích ảnh kệ hàng để biết vị trí sản phẩm và mức tồn kho. | **Content Understanding**. | CU trích dữ liệu có cấu trúc từ ảnh; Custom Vision tốn công train, Vision prebuilt chỉ ra bounding box. |
| CU · Audio/Video | Tổng đài cần phân tích ghi âm cuộc gọi; đội RAG cần ingest audio, hoặc chia video thành từng cảnh. | Dùng CU: `prebuilt-callCenter` cho phân tích cuộc gọi; `prebuilt-audioSearch` / `prebuilt-videoSearch` để ingest audio/video cho RAG (video được chia cảnh). | DI chỉ xử lý tài liệu (PDF, ảnh, Office), không xử lý audio/video. Các analyzer này dùng LLM nên resource phải map model deployment trước. |
| CU · Category | Một luồng nhận nhiều loại tài liệu, nhưng đội dự án không muốn gán nhãn hay train classifier. | Dùng CU `config.contentCategories`: mô tả mỗi category bằng lời, có thể gắn `analyzerId` để route; thêm category `"other"`. | Category mô tả bằng lời (LLM) nên không cần train, khác với DI classifier phải có ≥ 2 loại × ≥ 5 mẫu. Thiếu `"other"` thì tài liệu lạ bị ép vào category sai. |
| CU · Category | Một PDF gộp nhiều hồ sơ khác loại; hoặc một PDF mà mỗi trang là một hồ sơ riêng — và đang dùng CU. | Đặt `config.enableSegment=true` cho file gộp nhiều hồ sơ. Đặt thêm `config.segmentPerPage=true` khi mỗi trang là một hồ sơ. | `enableSegment` tương đương DI `split=auto`; `segmentPerPage` tương đương DI `perPage`. `segmentPerPage` chỉ có tác dụng khi `enableSegment` cũng bật. |
| CU · Copy | Đội dev đã tạo xong custom analyzer ở một resource và muốn đưa sang resource hoặc region khác. | Gọi `grant_copy_authorization(analyzer_id, target_azure_resource_id=)` ở resource **nguồn**, rồi gọi `begin_copy_analyzer(analyzer_id, source_analyzer_id=, source_azure_resource_id=, source_region=)` ở resource **đích**. | CU cấp phép ở nguồn, rồi đích kéo analyzer về: **ngược với DI** (DI cấp phép ở đích, rồi copy từ nguồn). Copy trong cùng resource thì chỉ cần `begin_copy_analyzer`. |
| AI Search · Skillset | Đội search muốn mọi tài liệu mới được tự động OCR, tách cấu trúc và đưa vào index trong pipeline, không phải tự viết code gọi DI. | Dùng Azure AI Search **indexer + skillset** có **Document Layout skill** (dựa trên DI layout) hoặc **OCR skill**. Nếu cần RAG agentic thì dùng **Foundry IQ** (chạy trên Azure AI Search). | Skillset chạy tự động mỗi lần indexer chạy, nên không cần code riêng. Tự gọi DI rồi đẩy vào index chỉ cần khi muốn kiểm soát từng bước. |
| Vision · OCR | Ứng dụng chỉ cần đọc chữ trên một ảnh đơn lẻ (vd biển hiệu, ảnh chụp ít chữ) và muốn nhận kết quả ngay bằng một lệnh gọi đồng bộ. | Dùng Azure AI **Vision** Image Analysis với feature **Read** (OCR). | Vision Read trả kết quả đồng bộ, hợp với ảnh lẻ. DI dùng lệnh gọi bất đồng bộ (poller), hợp với tài liệu nhiều trang. ⚠ Cả **3** đều OCR được: Vision Read, DI `prebuilt-read`, CU `prebuilt-read`. Nhưng DI và CU **đều dùng poller**, nên đề có từ khoá "ảnh lẻ + đồng bộ/ngay" thì chỉ Vision đúng. Đề nói "nhiều trang / PDF scan / searchable PDF" → DI. Đề nói "đã dùng CU, cần thêm field/tóm tắt" → CU. |

**DI vs CU tóm gọn:** Document Intelligence (DI) chỉ xử lý tài liệu (PDF, ảnh, Office); muốn field riêng thì phải train bằng mẫu đã gán nhãn, và đổi lại kết quả rất ổn định, có confidence. Content Understanding (CU) xử lý được cả tài liệu, ảnh, audio và video; field được mô tả bằng lời và do LLM trích ra, nên không cần train, nhưng phải map model deployment cho resource trước. CU cũng trả confidence, nhưng **phải bật** `config.estimateFieldSourceAndConfidence` (mặc định tắt); DI thì luôn có sẵn. Hai bên đều có prebuilt theo ngành trùng tên (invoice, receipt, idDocument, tax…); điểm khác là engine, không phải độ đa dạng.

## 8. Lab advanced nào học gì

Chạy: `uv run 08_information_extraction/advanced_labs/<file>.py` (đứng ở thư mục gốc repo).

| File | Chủ đề |
|---|---|
| `advanced_labs/01_di_model_id_read_layout_prebuilt.py` | So sánh read / layout / invoice / idDocument, liệt kê model |
| `advanced_labs/02_di_analysis_features_add_ons.py` | Các add-on features, queryFields, chi phí |
| `advanced_labs/03_di_input_pages_locale_index_format.py` | Cách gửi input, chọn trang, locale, text vs markdown |
| `advanced_labs/04_di_output_pdf_figures_result_lifecycle.py` | Searchable PDF, cắt figures, vòng đời kết quả |
| `advanced_labs/05_di_custom_model_template_vs_neural.py` | Train custom template vs neural, confidence |
| `advanced_labs/06_di_custom_classifier_split_modes.py` | Train classifier, 3 chế độ split |
| `advanced_labs/07_di_compose_and_copy_models.py` | Composed model + copy model sang resource khác |
| `advanced_labs/08_cu_analyze_inputs_location_deployments.py` | CU analyze, processing location, model deployments |
| `advanced_labs/09_cu_document_analyzer_config_options.py` | Config analyzer document (table format, figure…) |
| `advanced_labs/10_cu_field_schema_types_methods.py` | Field schema: extract / generate / classify |
| `advanced_labs/11_cu_audio_video_locales_segments.py` | CU audio/video, locales, segment, làm mờ mặt |
| `advanced_labs/12_combo_di_layout_markdown_rag_chunks.py` | Combo: layout + markdown → chunk RAG |
| `advanced_labs/13_combo_cu_classify_route_to_prebuilt.py` | Combo: CU content categories → route sang prebuilt |

Biến `.env` cho lab 05–07: xem `.env.example` (container SAS train/classifier, file test, endpoint đích để copy).

Chương: [◀ 07](../07_vision_language_and_speech/_REVIEW.md) [09 ▶](../09_observability_and_tracing/_REVIEW.md)

> Tài liệu ôn tập — không phải nguồn chính thức; luôn đối chiếu Microsoft Learn 2026 (analyzer id/SDK CU còn đổi).
