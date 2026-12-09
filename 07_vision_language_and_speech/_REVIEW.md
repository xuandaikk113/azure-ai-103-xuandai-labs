# 07 · Vision, Language & Speech — Ôn tập

> Image Analysis 4.0, Language (NER/PII/sentiment/CLU/summarization), Translator (text vs document), Speech (STT/TTS/SSML/Voice Live), sinh ảnh & video. Ôn nhanh + bẫy thi.

`Vision` `Language` `Translator` `Speech`

> Từ viết tắt: xem bảng chung ở [GLOSSARY.md › Từ viết tắt](../GLOSSARY.md#từ-viết-tắt).

## 1. Tóm tắt

- **Image Analysis 4.0** (cũ: *Computer Vision 3.x*) = 1 call nhiều `VisualFeatures`: CAPTION/DENSE_CAPTIONS, TAGS, **READ** (OCR — Optical Character Recognition, đọc chữ trong ảnh), OBJECTS, PEOPLE, SMART_CROPS. SDK `azure-ai-vision-imageanalysis`.
- **Language service** (cũ: *Text Analytics*): NER (Named Entity Recognition, `recognize_entities`), **PII (Personally Identifiable Information) + redaction** (`recognize_pii_entities` → `redacted_text`), sentiment + **opinion mining** (`analyze_sentiment(show_opinion_mining=True)`).
- **CLU** (Conversational Language Understanding, cũ: *LUIS*) = intent + entity; cần project + deployment. **Summarization**: extractive (chọn câu gốc) vs abstractive (viết lại) — đều long-running (`begin_*`).
- **Translator**: text (nhanh, đồng bộ) vs **document translation** (dịch file, giữ layout). Document có 2 kiểu: **batch** (async, blob nguồn→đích, cần cấp quyền blob, vd SAS — Shared Access Signature) và **single** (1 file, đồng bộ, không cần blob).
- **Speech**: STT (Speech-to-Text, `SpeechRecognizer`), TTS (Text-to-Speech, `SpeechSynthesizer`), **SSML** (Speech Synthesis Markup Language) chỉnh rate/pitch/break/voice. **Voice Live** = realtime speech-to-speech, SDK **async-only** (websocket), gộp STT + LLM (Large Language Model) + TTS.
- **Sinh ảnh/video** qua OpenAI `images.generate`/`images.edit` — **khác hẳn** phân tích ảnh; video generation (**Sora**) là **async job**. **Sora vẫn có trong đề thi** → học kỹ tham số (§4.12). Ghi chú: `sora-2` trên Foundry đã retire ngày 02/11/2026, nên lab không chạy được nữa.

## 2. Cú pháp cần nhớ

### 2.1 Image Analysis 4.0 — 1 call nhiều feature

```python
from azure.ai.vision.imageanalysis import ImageAnalysisClient
from azure.ai.vision.imageanalysis.models import VisualFeatures
result = client.analyze(image_data=data, visual_features=[
    VisualFeatures.CAPTION, VisualFeatures.TAGS,
    VisualFeatures.READ,
    VisualFeatures.OBJECTS, VisualFeatures.PEOPLE, VisualFeatures.SMART_CROPS])
```

- `VisualFeatures.READ` = **OCR** (thay OCR cũ).

### 2.2 Language — NER / PII redaction / sentiment + opinion

```python
client.recognize_entities(docs)
for doc in client.recognize_pii_entities(docs):
    print(doc.redacted_text)
client.analyze_sentiment(docs, show_opinion_mining=True)
```

- `doc.redacted_text`: text đã **che PII**.

### 2.3 CLU (intent/entity) + summarization 2 kiểu

```python
clu.analyze_conversation(task={...})
ta.begin_extract_summary(docs)
ta.begin_abstract_summary(docs)
```

- `analyze_conversation`: trả **top intent + entities** (cần project + deployment).
- `begin_extract_summary`: **extractive**, chọn câu gốc.
- `begin_abstract_summary`: **abstractive**, viết lại.

### 2.4 Translator — text (sync) vs document (batch async / single sync)

```python
from azure.ai.translation.text import TextTranslationClient
client.translate(...)
client.transliterate(body=["東京"], language="ja", from_script="Jpan", to_script="Latn")
TranslationTarget(language="ja", script="Latn")
DocumentTranslationClient
SingleDocumentTranslationClient
```

- `translate(...)`: **DỊCH** nghĩa sang ngôn ngữ khác.
- `transliterate(...)`: **CHỈ đổi hệ chữ, KHÔNG dịch** (`"東京"` → `"tōkyō"`, vẫn là tiếng Nhật).
- `TranslationTarget(language=..., script=...)`: **dịch + đổi hệ chữ** trong 1 bước.
- `DocumentTranslationClient`: **batch, async**, qua blob nguồn/đích (vd SAS).
- `SingleDocumentTranslationClient`: **1 file, đồng bộ**, không cần blob.

### 2.5 Speech — TTS + STT; Voice Live realtime ASYNC-ONLY

```python
synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config)
recognizer  = speechsdk.SpeechRecognizer(speech_config=speech_config, audio_config=audio_config)
result = recognizer.recognize_once()
```

- `SpeechSynthesizer`: **TTS** (nhận được SSML).
- `recognize_once()`: **STT**.
- **Voice Live**: chỉ có **async** — `async with ...` (asyncio + websocket), stream audio in/out.

### 2.6 Image generation (khác phân tích ảnh)

```python
client.images.generate(model=deployment, prompt="...")
client.images.edit(model=deployment, image=..., mask=...)
```

- `images.generate`: **text-to-image**.
- `images.edit` (có `mask`): **inpainting**.

### 2.7 Image Analysis 4.0 — field kết quả & tọa độ

Mỗi `VisualFeatures` ghi kết quả vào 1 field riêng của `ImageAnalysisResult`. Chỉ một số feature trả **tọa độ**, và có **2 kiểu tọa độ khác nhau**:

| VisualFeature | Field kết quả | Tọa độ? |
|---|---|---|
| CAPTION | `caption` → {text, confidence} | ❌ không — mô tả TOÀN ẢNH (1 câu) |
| TAGS | `tags.list[]` → {name, confidence} | ❌ không — nhãn mức ảnh |
| DENSE_CAPTIONS | `dense_captions.list[]` → {text, confidence, **bounding_box**} | ✅ **bounding_box** (x, y, width, height) |
| OBJECTS | `objects.list[]` → {tags, **bounding_box**} | ✅ **bounding_box** |
| PEOPLE | `people.list[]` → {confidence, **bounding_box**} | ✅ **bounding_box** |
| SMART_CROPS | `smart_crops.list[]` → {aspect_ratio, **bounding_box**} | ✅ **bounding_box** (vùng crop đề xuất) |
| READ (OCR) | `read.blocks[].lines[].words[]` | ✅ **bounding_polygon** — KHÁC box! |

**Bẫy tọa độ:** `bounding_box` = hình chữ nhật thẳng (x, y, width, height). `bounding_polygon` = danh sách **điểm** (`ImagePoint` x/y, thường 4 điểm) → ôm được chữ **nghiêng/xoay**, nên READ dùng polygon chứ không dùng box. READ có tọa độ ở **CẢ lines và words** (mỗi từ 1 polygon + confidence riêng).

**SMART_CROPS hiểu đúng:** **không** dùng prompt, **không** gắn nhãn. Nó chạy model **saliency** (đoán vùng thu hút thị giác: mặt người, chủ thể chính) rồi với **mỗi tỉ lệ bạn gửi** trả 1 `bounding_box` cắt sao cho chủ thể không bị chặt. Gửi **nhiều `aspect_ratio`** (rộng/cao, hợp lệ 0.75–1.8) vì **1 ảnh gốc phục vụ nhiều khung**: 1.0 = thumbnail vuông, 1.78 = banner 16:9, 0.75 = card dọc mobile. Service chỉ **trả tọa độ** — bạn tự cắt (vd Pillow `image.crop((x, y, x+width, y+height))`). Cần cắt theo *một vật chỉ định bằng chữ* → đó là việc của **OBJECTS** (có nhãn), không phải SMART_CROPS.

```python
# Hình dạng response (giá trị minh hoạ):
result.caption              = {text:"người ngồi ở bàn với laptop", confidence:0.87}       # KHÔNG tọa độ
result.objects.list         = [{tags:[{name:"Laptop"}], bounding_box:{x:118, y:88, width:305, height:205}}]  # box
result.read.blocks[0].lines = [{text:"HÓA ĐƠN", bounding_polygon:[{x:50,y:20}, ...],                  # polygon DÒNG
                                words:[{text:"HÓA", confidence:0.99, bounding_polygon:[...]}, ...]}]  # polygon TỪ
```

## 3. Dễ nhầm

| Cặp dễ nhầm | Phân biệt |
|---|---|
| Image Analysis vs Image generation | Analysis = **hiểu** ảnh có sẵn (caption/tag/OCR/object) qua `azure-ai-vision-imageanalysis`. Generation = **tạo** ảnh từ text qua OpenAI `images.generate`. Đề "mô tả/đọc chữ trong ảnh" → Analysis; "vẽ ảnh từ prompt" → generation. |
| CLU vs LUIS | CLU là bản mới trong Language service; LUIS đã nghỉ hưu. Đề nhắc LUIS = đáp án cũ → chọn CLU. |
| Extractive vs Abstractive summary | Extractive = lấy nguyên câu quan trọng (`begin_extract_summary`). Abstractive = **viết lại** ngắn gọn bằng từ mới (`begin_abstract_summary`). |
| Translator text vs document | Text = chuỗi ngắn, đồng bộ, nhiều target cùng lúc. Document = file (giữ layout/format). Nhiều file → **batch**, async qua blob. Một file cần kết quả ngay → **single**, đồng bộ, không cần blob. |
| Content Safety vs Image/Text Analysis | Content Safety = kiểm duyệt an toàn (Hate/SelfHarm/Sexual/Violence, severity). Image/Text Analysis = trích thông tin (caption/entity). Đề "lọc nội dung độc hại" → Content Safety (lab 01). |
| Voice Live vs STT+TTS rời | Voice Live = 1 SDK realtime gộp STT+LLM+TTS (speech-to-speech), **async-only**. STT+TTS rời = tự ghép từng bước. Đề "hội thoại giọng nói realtime low-latency" → Voice Live. |

## 4. Từng chủ đề

> Cột **Source** = chỗ tuỳ chọn đó nằm trong code Python (class · method · param), đúng tên như trong lab.
> Ghi `REST` / `Speech Studio` / `Language Studio` khi tuỳ chọn không có trong Python SDK.

### 4.1 Tổng quan các option

Đề AI-103 ít hỏi "gọi hàm nào", mà hỏi **"tình huống này chọn dịch vụ / tính năng / phương án nào"**. Nắm được **variant + use case** của từng mục dưới đây là đủ.

| Dịch vụ / class | Dùng để làm gì | Khi nào chọn |
|---|---|---|
| **Azure AI Vision – Image Analysis 4.0** | Phân tích ảnh: tag, caption, vật thể, OCR, smart crop, người | Hiểu nội dung 1 ảnh (đồng bộ, 1 call) |
| **Language – Text Analytics** | NER, PII, sentiment, key phrases, healthcare, tóm tắt | Phân tích văn bản có sẵn |
| **Language – CLU** | Intent + entity từ câu người dùng (thay LUIS) | Bot hiểu ý định người dùng |
| **Translator – Text** | Dịch đoạn text / HTML, transliterate | Chuỗi ngắn, realtime |
| **Translator – Document** | Dịch nguyên file Word/PDF giữ layout | Tài liệu, cả thư mục |
| **Speech – STT** (`SpeechRecognizer`) | Giọng nói → chữ | Lệnh giọng nói, phụ đề, transcript |
| **Speech – Diarization** (`ConversationTranscriber`) | Transcript + phân biệt người nói | Cuộc họp, cuộc gọi |
| **Speech – TTS** (`SpeechSynthesizer`) | Chữ → giọng nói (+ SSML) | IVR (Interactive Voice Response, tổng đài tự động), đọc nội dung, avatar |
| **Voice Live** | Voice bot realtime (speech-to-speech + LLM/agent) | Trợ lý giọng nói hội thoại tự nhiên |
| **Azure OpenAI – images / videos** | Sinh/sửa ảnh (gpt-image, dall-e); sinh video (Sora — vẫn ra đề, model đã retire 02/11/2026) | Tạo nội dung hình ảnh từ prompt |

### 4.2 Image Analysis — visual features & smart crops

Chọn 1 hoặc nhiều visual feature trong 1 call.

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `ImageAnalysisClient.analyze(visual_features=[VisualFeatures.TAGS], language=)` | `TAGS` | Một công ty có thư viện hàng nghìn ảnh sản phẩm và muốn gắn nhãn tự động ("bicycle", "street", "food") để nhân viên gõ từ khoá là tìm ra ảnh. | Tags hỗ trợ nhiều ngôn ngữ qua tham số `language` (vd `es`, `ja`). Tags không có toạ độ, nên không dùng được khi cần biết vật nằm ở đâu trong ảnh. |
| `ImageAnalysisClient.analyze(visual_features=[VisualFeatures.CAPTION], gender_neutral_caption=)` | `CAPTION` | Trang web bán hàng cần alt-text 1 câu cho mỗi ảnh để trình đọc màn hình đọc cho người khiếm thị nghe. | Caption chỉ là 1 câu cho cả ảnh, không có toạ độ. **Chỉ tiếng Anh** (`language="es"` → lỗi 400) và **chỉ ở một số region**. Đặt `gender_neutral_caption=True` để caption ghi "person" thay vì "man/woman" khi chính sách Responsible AI không cho đoán giới tính. |
| `ImageAnalysisClient.analyze(visual_features=[VisualFeatures.DENSE_CAPTIONS])` | `DENSE_CAPTIONS` | App hỗ trợ người khiếm thị cần mô tả chi tiết từng vùng trong ảnh ("người đang đạp xe ở bên trái", "quầy đồ ăn phía sau"). | Mỗi vùng có câu mô tả riêng kèm bounding box (tối đa khoảng 10 vùng). Giới hạn ngôn ngữ/region giống CAPTION. |
| `ImageAnalysisClient.analyze(visual_features=[VisualFeatures.OBJECTS])` | `OBJECTS` | Siêu thị chụp ảnh kệ hàng và muốn đếm có bao nhiêu chai nước, nằm ở vị trí nào trên kệ. | Mỗi vật có bounding box nên đếm và định vị được. Nhưng Objects **không** nhận ra logo hay thương hiệu (cần 3.2 Brands hoặc Custom Vision). Ảnh kệ hàng cần **vị trí sản phẩm + mức tồn kho** dạng dữ liệu có cấu trúc → **Content Understanding** (xem [chương 08](../08_information_extraction/_REVIEW.md)). |
| `ImageAnalysisClient.analyze(visual_features=[VisualFeatures.READ])` | `READ` | App chụp ảnh biển hiệu, nhãn chai thuốc hay biển số xe rồi đọc chữ trên đó ngay trong 1 call. | Read trả cả chữ lẫn toạ độ (polygon theo dòng và theo từ), tự nhận ngôn ngữ chữ trong ảnh nên không cần `language`. Tài liệu nhiều trang (PDF, hoá đơn) thì dùng Document Intelligence, không dùng Read của Image Analysis. |
| `ImageAnalysisClient.analyze(visual_features=[VisualFeatures.SMART_CROPS], smart_crops_aspect_ratios=)` | `SMART_CROPS` | Trang tin tức có 1 ảnh gốc nhưng cần nhiều khung thumbnail (vuông, 4:3, 16:9) mà vẫn giữ người hoặc vật chính ở giữa. | Service chỉ trả toạ độ vùng cắt, app phải tự cắt ảnh (vd bằng Pillow). Tỉ lệ = width/height, mỗi giá trị phải trong [0.75, 1.8]; không truyền thì service tự chọn 1 tỉ lệ. Truyền tỉ lệ mà quên `SMART_CROPS` trong `visual_features` thì tham số bị bỏ qua, không có crop nào. |
| `ImageAnalysisClient.analyze(visual_features=[VisualFeatures.PEOPLE])` | `PEOPLE` | Cửa hàng muốn đếm số người đi vào qua camera ở cửa ra vào. | Chỉ trả vị trí người kèm độ tin cậy (nên lọc confidence > 0.5). **Không** cho biết tuổi, giới tính hay danh tính, nên câu hỏi "nhận diện ai" thì không chọn feature này. |

4.0 **không có** Brands, Faces, Celebrities/Landmarks, Adult content… (phải dùng 3.2, xem §4.13).
Custom models / Product Recognition / Background removal **đã retire** → dùng Custom Vision.
Ảnh local dùng `analyze(image_data=bytes)`; ảnh có URL public/SAS dùng `analyze_from_url(image_url=)` (cùng bộ tham số).
Image Analysis (cả 3.2 và 4.0) **retire ngày 25/09/2028**.

### 4.3 Spatial Analysis — người trong video từ camera

**Spatial Analysis** là tính năng của Azure Vision phân tích **video trực tiếp từ camera**: có người không, đếm người, người đi qua vùng hay đường kẻ, giữ khoảng cách. Chạy dạng container ở edge.

| Đề nói | Chọn |
|---|---|
| Phát hiện **người** trong **video feed** (camera) | **Spatial Analysis**. |
| Mô tả, tag, vật thể trong **ảnh tĩnh** | Image Analysis. |
| Khuôn mặt trong ảnh | Face detection. |
| Đọc chữ | OCR (Read). |
| Phân tích video **đã upload** (transcript, cảnh, khuôn mặt, ngôn ngữ) | Video Indexer. |

### 4.4 Language — Text Analytics

Mỗi document được phân tích riêng (có thể lỗi riêng). Luôn đặt rõ `language` (mặc định `en`).

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `TextAnalyticsClient.recognize_entities()` / `recognize_linked_entities()` | **NER** | Hệ thống đọc tin tức và muốn tự rút ra tên người, địa điểm, tổ chức, ngày giờ để gắn thẻ bài viết. | NER chỉ cho biết loại entity (Person, Location, Organization, DateTime…). Khi cần phân biệt nghĩa (vd "Mars" là hành tinh hay thanh kẹo) thì dùng entity linking `recognize_linked_entities`, vì nó liên kết entity tới Wikipedia (url, data source). |
| `TextAnalyticsClient.recognize_pii_entities(categories_filter=, domain_filter=)` | **PII** | Trung tâm CSKH (chăm sóc khách hàng) muốn che số điện thoại, email, tên khách trong transcript trước khi lưu vào data lake. | `categories_filter` chỉ che đúng các loại đã chọn, phần còn lại giữ nguyên (vd che SĐT + email nhưng giữ mã đơn hàng). `domain_filter="phi"` chỉ trả PHI (Protected Health Information — thông tin sức khoẻ, chuẩn HIPAA). SDK luôn che bằng dấu `*`; các kiểu che khác (entityMask, syntheticReplacement…) chỉ có ở REST preview `redactionPolicies`. |
| `TextAnalyticsClient.analyze_sentiment()` | **Sentiment** | Khách sạn có hàng nghìn review và muốn biết bao nhiêu phần trăm là tích cực hay tiêu cực để vẽ dashboard. | Kết quả có ở cấp document và cấp câu, kèm confidence score. Nhãn `mixed` chỉ xuất hiện ở cấp document (khi bài vừa khen vừa chê), cấp câu không có `mixed`. |
| `TextAnalyticsClient.analyze_sentiment(show_opinion_mining=True)` | **Opinion mining** | Khách sạn không chỉ muốn biết review tiêu cực, mà muốn biết khách chê **cái gì** (bữa sáng nguội, nhân viên thô lỗ) để báo đúng bộ phận. | Phải bật `show_opinion_mining=True` (mặc định False). Khi bật, mỗi câu có `mined_opinions` gồm target (vd "breakfast") và assessment (vd "cold"). Quên bật thì chỉ có sentiment chung. |
| `TextAnalyticsClient.begin_analyze_healthcare_entities()` | **Healthcare** | Bệnh viện muốn trích tên thuốc, liều dùng, chẩn đoán từ ghi chú bệnh án để đưa vào hệ thống. | Trả entity y khoa, relation (vd liều thuộc thuốc nào) và **assertion**: phủ định ("denies chest pain" → negative), giả định ("possible pneumonia"), và của người khác ("Mother has diabetes" → không phải bệnh nhân). Health **không** che PII; muốn che thì dùng thêm PII `domain_filter="phi"`. |
| `TextAnalyticsClient.begin_extract_summary(max_sentence_count=, order_by=)` | **Extractive summary** | Phòng pháp chế cần tóm tắt hợp đồng mà phải giữ đúng câu chữ gốc, không được diễn đạt lại. | Lấy nguyên văn câu quan trọng (mặc định 3 câu, tối đa 20). `order_by="Offset"` (mặc định) giữ thứ tự trong bài để đọc mạch lạc; `order_by="Rank"` đưa câu quan trọng nhất lên đầu để làm highlight. |
| `TextAnalyticsClient.begin_abstract_summary(sentence_count=)` | **Abstractive summary** | Trang tin muốn có đoạn tóm tắt ngắn, tự nhiên, viết lại bằng câu mới cho người đọc lướt. | Model viết câu mới, không nguyên văn, nên có thể diễn đạt khác bài gốc. `sentence_count` chỉ là số câu mong muốn (xấp xỉ). Cần trích dẫn chính xác thì chọn extractive. |
| `ConversationAnalysisClient.begin_conversation_analysis(task={"kind": "ConversationalSummarizationTask"})` | **Conversation summarization** | Tổng đài muốn tự động tóm tắt mỗi cuộc gọi CSKH thành "vấn đề của khách" và "cách đã giải quyết". | Không nằm trong `TextAnalyticsClient` mà ở `ConversationAnalysisClient`. Chọn khía cạnh qua `summaryAspects`: issue, resolution, chapterTitle, narrative. |
| `TextAnalyticsClient.begin_analyze_actions(actions=[RecognizePiiEntitiesAction(), AnalyzeSentimentAction(), …])` | **analyze_actions** | Pipeline xử lý ticket CSKH cần cùng lúc: che PII, phân tích cảm xúc, rút từ khoá, tóm tắt — mà chỉ muốn gửi 1 job. | Kết quả mỗi document là 1 list theo đúng thứ tự `actions`. Các action chạy song song trên text **gốc**, nên sentiment không nhìn thấy bản đã che PII. Mỗi action có thể lỗi riêng mà action khác vẫn chạy được. |
| `TextAnalyticsClient.begin_recognize_custom_entities()` / `begin_single_label_classify()` / `begin_multi_label_classify()` | Custom NER / custom classification | Công ty luật cần trích các trường riêng trong hợp đồng (bên A, ngày hiệu lực), hoặc tự phân loại email vào 1 nhãn hay nhiều nhãn. | Phải tự tạo project, gán nhãn dữ liệu, train và deploy (truyền `project_name` + `deployment_name`) rồi mới gọi được. Single-label = mỗi văn bản đúng 1 nhãn; multi-label = 1 văn bản có thể có nhiều nhãn. |

Tham số chung: `disable_service_logs=True` → Microsoft không log input (mặc định True với PII & Health).
`country_hint` (vd `"VN"`, `"none"` để tắt) giúp `detect_language` đoán đúng câu ngắn; `string_index_type` chọn đơn vị offset
(`UnicodeCodePoint` khớp Python, `Utf16CodeUnit` khớp JS/.NET) để highlight không bị lệch khi có emoji.

### 4.5 CLU (Conversational Language Understanding)

LUIS → **CLU** (LUIS retire 2025-10-01); QnA Maker → **custom question answering**; gộp cả hai → **orchestration workflow**.
Python SDK `azure-ai-language-conversations` không có model class: task là dict JSON camelCase giống REST.

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `ConversationAnalysisClient.analyze_conversation(task={"kind": "Conversation", "parameters": {"projectName", "deploymentName"}})` | Conversation project | Bot đặt vé máy bay cần hiểu câu "Đặt 2 vé bay đi Đà Nẵng ngày mai" là intent BookFlight, kèm entity số vé, điểm đến, ngày. | Project phải được train **và deploy** rồi mới gọi runtime được; `deploymentName` chọn đúng model đã deploy. Chưa deploy thì gọi sẽ lỗi. |
| `analyze_conversation(task=…)` với orchestration project + `parameters.directTarget` | Orchestration workflow | Bot vừa phải xử lý lệnh (CLU) vừa phải trả lời câu hỏi FAQ (custom question answering), cần 1 "router" đứng trước chọn đúng nơi xử lý. | Router tự chọn project con theo intent; kết quả có `targetProjectKind` (Conversation hoặc QuestionAnswering). `directTarget` ép gửi thẳng tới 1 project con, bỏ qua bước router. |
| `Language Studio` / authoring REST | Entity types | Khi thiết kế project CLU, cần chọn cách định nghĩa từng entity: học từ ví dụ, danh sách cố định, có sẵn (số, ngày), hay theo mẫu (mã đơn hàng). | Có 4 loại cần thuộc: learned (học từ ví dụ gán nhãn), list (danh sách từ và đồng nghĩa), prebuilt (số, ngày giờ… có sẵn), regex (theo mẫu ký tự). |
| `Language Studio` / authoring REST | Train mode | Đội làm bot tiếng Anh muốn train thử nhanh, miễn phí; đội khác cần bot đa ngôn ngữ chất lượng cao. | Chỉ có 2 chế độ: **Standard** (miễn phí, nhanh, chỉ tiếng Anh) và **Advanced** (đa ngôn ngữ, chất lượng tốt hơn nhưng tốn phí và lâu hơn). Không có chế độ "deterministic". |
| `analyze_conversation(task={"parameters": {"verbose": True}})` | `verbose=True` | Bot lấy entity "ngày mai" và "2" để gọi API đặt vé thật, nên cần giá trị đã chuẩn hoá (ngày cụ thể, số 2) chứ không phải chữ. | `verbose=True` trả thêm `resolutions`/extraInformation. Mặc định chỉ có category, text, offset, confidence — đủ để route intent nhưng không đủ để gọi API. |
| `analyze_conversation(task={"parameters": {"isLoggingEnabled": True}})` | `isLoggingEnabled=True` | Giai đoạn pilot, đội bot muốn gom câu nói thật của người dùng để gán nhãn thêm và train lại cho chính xác hơn. | Câu nói được lưu ở service để xem lại trong Language Studio (mặc định False). Cân nhắc PII: không bật nếu câu chứa thông tin cá nhân chưa che. |

**Đo chất lượng model CLU** (đề hay hỏi tên metric):

| Metric | Công thức bằng lời | Nhớ nhanh |
|---|---|---|
| **Precision** | Số đoán đúng / **tất cả cái model đoán là positive**. | "Identified / predicted positives" → precision. |
| **Recall** | Số đoán đúng / **tất cả cái thật sự là positive**. | "Actual positives" → recall. |
| **F1 score** | Kết hợp precision và recall (trung bình điều hoà). | Cần cân bằng cả hai. |
| BLEU | Không phải metric của CLU. | Dùng cho **dịch máy** (xem §4.6). |

Evaluator precision/recall/F1/BLEU cho app GenAI: xem [chương 09](../09_observability_and_tracing/_REVIEW.md).

### 4.6 Translator — text vs document, profanity, custom

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `TextTranslationClient.translate(body=[TranslateInputItem(text_type=TextType.HTML, targets=[TranslationTarget(language=)])])` | **Text translation** | Shop online muốn dịch tin nhắn chat hoặc trang HTML mô tả sản phẩm sang nhiều ngôn ngữ ngay lập tức. | Không truyền ngôn ngữ nguồn thì service tự nhận (auto-detect). Với HTML phải đặt `text_type=TextType.HTML` để giữ tag; đoạn bọc `class="notranslate"` (vd tên sản phẩm) sẽ không bị dịch. |
| `TextTranslationClient.transliterate(language=, from_script=, to_script=)` | **Transliterate** | Hãng bay cần in tên khách Nhật (viết bằng chữ Kanji) lên vé bằng chữ Latinh. | Chỉ đổi hệ chữ, **không dịch** nghĩa. Bắt buộc có đủ `language`, `from_script`, `to_script`. Muốn vừa dịch vừa đổi chữ thì dùng `TranslationTarget(script="Latn")`. |
| `DocumentTranslationClient.begin_translation([DocumentTranslationInput(source_url=, targets=[TranslationTarget(target_url=, glossaries=)])])` | **Document translation – batch** | Công ty cần dịch cả thư mục hợp đồng Word/PDF sang tiếng Việt mà vẫn giữ nguyên bố cục, bảng biểu. | Chạy bất đồng bộ (LRO — Long-Running Operation) trên Blob: SAS nguồn cần quyền Read + List, SAS đích cần Write + List. Hỗ trợ glossary (TSV/CSV/XLIFF), lọc `prefix`/`suffix`. Endpoint phải là **custom domain** `https://<tên>.cognitiveservices.azure.com/`, không phải endpoint global của text translation. |
| `SingleDocumentTranslationClient.translate(body=DocumentTranslateContent(document=), target_language=)` | **Document translation – single** | Người dùng upload 1 file nhỏ trong app và muốn nhận bản dịch ngay trong cùng request. | Đồng bộ, gửi file trong body và nhận file dịch trong response, không cần Blob Storage. Hợp với 1 file nhỏ; nhiều file hoặc file lớn thì dùng batch. |
| `TranslationTarget(profanity_action=ProfanityAction.MARKED, profanity_marker=ProfanityMarker.TAG)` | Profanity `NoAction` / `Marked` / `Deleted` | NoAction cho tài liệu pháp lý cần nguyên văn; Marked cho chat game công khai; Deleted cho nội dung trẻ em hay biển quảng cáo. | Mặc định là NoAction (giữ nguyên từ tục). Marker `Asterisk` (`***`) hoặc `Tag` (bọc `<profanity>`) **chỉ có tác dụng khi** action là `Marked`. |
| `TranslationTarget(deployment_name="<category id>", allow_fallback=False)` | **Custom Translator** (category / `deployment_name`) | Công ty dược dịch tài liệu có rất nhiều thuật ngữ chuyên ngành mà model chung dịch sai. | Model tự train theo ngành, gọi qua category id. Đặt `allow_fallback=False` để báo lỗi khi không có model custom, thay vì lặng lẽ dùng model general và dịch sai thuật ngữ. Chất lượng model đo bằng **BLEU (BiLingual Evaluation Understudy) thang 0–100** (0 = không khớp bản tham chiếu, 100 = giống hệt; **40–60 = dịch tốt**, không cần đạt 100). Mồi: thang 0–1 (đó là evaluator BLEU trong Foundry SDK) · low/medium/high. |
| `REST v3 /translate` + `<mstrans:dictionary translation="…">` | Dynamic dictionary | Cần ép 1 tên sản phẩm (vd "Contoso Cloud Shield") luôn được dịch theo đúng 1 cách. | Bắt buộc khai báo ngôn ngữ nguồn (`from`), không auto-detect được, và phân biệt hoa thường. Chỉ hợp cho vài cụm từ; nhiều thuật ngữ thì dùng Custom Translator. |
| `TranslationTarget(deployment_name="<LLM deployment>", tone=TranslationTone.FORMAL, gender=TranslationGender.FEMALE)` | LLM deployment + `tone`/`gender` | Công ty gửi thư cho khách Nhật cần văn phong trang trọng; app chat bạn bè cần giọng thân mật. | `tone` và `gender` **chỉ** áp dụng khi dịch bằng LLM deployment (vd gpt-4o-mini gắn vào Translator). Dịch bằng NMT (Neural Machine Translation) `general` thì các tham số này không có tác dụng. |
| `REST v3 /translate?includeAlignment=true` | REST v3 `includeAlignment` | App phụ đề song ngữ muốn khi rê chuột vào 1 từ thì tô sáng từ tương ứng ở bản dịch. | Chỉ có ở REST v3.0 (SDK 2.0 đã bỏ). Chỉ dùng với plain text, không dùng với `textType=html`, và chỉ hỗ trợ một số cặp ngôn ngữ (chủ yếu có tiếng Anh). |

REST v3 còn có: `/detect` (chỉ nhận diện ngôn ngữ), `/breaksentence` (tách câu), `/dictionary/lookup` (các nghĩa của 1 từ).

### 4.7 Speech-to-Text — modes, language detection, base vs phrase list vs custom

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `SpeechRecognizer.recognize_once()` | `recognize_once` (single-shot) | Nhà thông minh nhận lệnh giọng nói ngắn như "bật đèn phòng khách". | Dừng sau câu đầu tiên (khi gặp im lặng, tối đa khoảng 15–30 giây). Dùng cho audio dài thì chỉ nhận được câu đầu, phần còn lại bị bỏ. |
| `SpeechRecognizer.start_continuous_recognition()` + sự kiện `recognizing` / `recognized` | Continuous recognition | Ghi transcript cả cuộc gọi dài hoặc làm phụ đề trực tiếp cho buổi livestream. | Nghe tới khi gọi stop hoặc hết stream. Sự kiện `recognizing` cho kết quả tạm (đang nói), `recognized` cho kết quả cuối của mỗi câu. |
| `KeywordRecognizer` + `KeywordRecognitionModel` (không có trong lab) | Keyword recognition | Loa thông minh chỉ bắt đầu nghe khi người dùng nói wake word "Hey Contoso". | Chạy on-device, nên không gửi audio lên cloud liên tục, tiết kiệm và riêng tư hơn. |
| `AutoDetectSourceLanguageConfig(languages=)` + `set_property(PropertyId.SpeechServiceConnection_LanguageIdMode, "AtStart")` | Auto language detection – `AtStart` | Tổng đài quốc tế không biết trước khách gọi nói tiếng Việt hay tiếng Anh, nhưng mỗi cuộc gọi chỉ dùng 1 ngôn ngữ. | Là chế độ mặc định: đoán ngôn ngữ trong khoảng 5 giây đầu rồi giữ cố định (tối đa 4 ngôn ngữ ứng viên). |
| `set_property(PropertyId.SpeechServiceConnection_LanguageIdMode, "Continuous")` | Auto language detection – `Continuous` | Người nói chuyển qua lại giữa tiếng Việt và tiếng Anh trong cùng cuộc gọi. | Đoán lại liên tục (tối đa 10 ứng viên). Khi dùng auto-detect thì **không** đặt `speech_recognition_language`, nếu không sẽ xung đột với cấu hình nhận diện ngôn ngữ. |
| `SpeechConfig.output_format = OutputFormat.Detailed` | `OutputFormat.Detailed` | App cần biết độ tin cậy của từng kết quả, hoặc cần cả dạng chữ thô (Lexical) lẫn dạng đã chuẩn hoá số/ngày (ITN — Inverse Text Normalization). | Mặc định là Simple, chỉ có text hiển thị. Detailed trả JSON có NBest gồm Lexical, ITN, MaskedITN, Display và Confidence. |
| `SpeechConfig.set_profanity(ProfanityOption.Masked)` | Profanity `Masked` / `Removed` / `Raw` | Masked cho phụ đề TV công khai; Removed cho transcript đưa vào chatbot/NLP; Raw cho lưu trữ pháp lý hay kiểm duyệt nội dung. | Mặc định là Masked (`****`), nên người đọc vẫn biết có từ tục ở đó. Cần nguyên văn để làm bằng chứng thì phải chọn Raw. |
| `SpeechConfig.request_word_level_timestamps()` | Word-level timestamps | App karaoke tô sáng từng từ đang hát, hoặc app học tiếng cho phép bấm vào 1 từ để nhảy tới đúng đoạn audio. | Offset và Duration của từng từ tính bằng tick 100 nanosecond (chia 10.000.000 để ra giây). Thường dùng chung với `OutputFormat.Detailed` để đọc được mảng Words. |
| `REST` (Batch transcription / Fast transcription API) | Batch / Fast transcription | Batch: công ty có hàng nghìn file ghi âm cuộc gọi cần chép lời qua đêm. Fast: app cần chép lời 1 file ghi âm và nhận kết quả đồng bộ, nhanh. | Batch là REST bất đồng bộ, không realtime, hợp xử lý offline số lượng lớn. File audio của batch nằm ở **Azure Storage (Blob)** — đáp án "ít công phát triển nhất" (không phải Cosmos DB, SQL Database hay Data Lake Storage). Fast transcription là API đồng bộ cho file, không cần stream realtime. |

**Base vs Phrase list vs Custom Speech** (rất hay ra đề):

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `SpeechConfig(subscription=, region=)` + `speech_recognition_language` (không đặt `endpoint_id`) | **Base model** | Văn phòng yên tĩnh ghi lại cuộc nói chuyện bằng từ ngữ phổ thông. | Là mặc định, không cần train hay deploy gì. Quên đặt `speech_recognition_language` thì service mặc định nhận dạng tiếng Anh `en-US`. |
| `PhraseListGrammar.from_recognizer(recognizer).addPhrase()` / `setWeight()` | **Phrase list** | Kho hàng có vài mã sản phẩm và tên riêng (vd "Contoso XQ-900", "Zephyrine") mà base model hay nghe sai. | Áp dụng lúc runtime, **không cần train**, gắn vào **recognizer** chứ không gắn vào `SpeechConfig`. `setWeight` trong [0.0, 2.0] (mặc định 1.0, 0 = tắt). Chỉ gợi ý từ vựng, **không** giải quyết được tiếng ồn. |
| `Speech Studio` (upload dataset, train, deploy) → `SpeechConfig.endpoint_id` | **Custom Speech – text** (plain/structured) | Bệnh viện hay văn phòng luật có rất nhiều thuật ngữ chuyên ngành mà base model không biết. | Thích nghi về ngôn ngữ (từ vựng, câu mẫu của ngành). Phải train rồi deploy endpoint, sau đó dùng `endpoint_id`. |
| `Speech Studio` (dataset audio + transcript) → `SpeechConfig.endpoint_id` | **Custom Speech – audio + transcript** | Nhà máy, xe cứu thương ồn ào, micro đặc thù, kênh điện thoại 8kHz hay giọng địa phương làm nhận dạng kém. | Thích nghi về âm học, là đáp án cho môi trường ồn. Audio phải thu **tại đúng môi trường đó** và có transcript gán nhãn tay; base model chỉ được train trên dữ liệu sạch/chung nên không biết tiếng ồn của bạn. |
| `Speech Studio` (dataset pronunciation) → `SpeechConfig.endpoint_id` | Custom Speech – pronunciation file | Từ viết tắt đọc khác cách viết, vd "IEEE" đọc là "I triple E", nên model chép sai. | File pronunciation dạy model cách đọc đặc biệt của từ. Vẫn phải train và deploy như các loại Custom Speech khác. |
| `Speech Studio` (dataset audio, không transcript) | Audio không transcript | Đội phát triển muốn đo xem model custom tốt hơn base model bao nhiêu trên audio thật. | Chỉ dùng để **test** (đo WER — Word Error Rate), không dùng để train được vì không có nhãn đúng để model học. |

Custom model → deploy endpoint → dùng `endpoint_id`; endpoint custom tính phí hosting; base model dùng để train có ngày hết hạn (phải train lại).
Có thể kết hợp Custom Speech + phrase list trên cùng recognizer.

### 4.8 Diarization

`ConversationTranscriber` = transcript + **ai nói câu nào** trên audio 1 kênh. Nhãn chỉ ẩn danh `Guest-1`, `Guest-2`…
**Speaker Recognition (định danh người nói) đã retire 2025-09-30.**

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `transcription.ConversationTranscriber.start_transcribing_async()` + `PropertyId.SpeechServiceResponse_DiarizeIntermediateResults` | Realtime diarization | Ghi biên bản cuộc họp trực tiếp, hiện lên màn hình "Guest-1: …", "Guest-2: …" ngay khi mọi người đang nói. | Mặc định chỉ kết quả cuối (`transcribed`) có `speaker_id`. Đặt `DiarizeIntermediateResults="true"` để cả kết quả tạm (`transcribing`) cũng có, giúp phụ đề live hiện người nói ngay. |
| `REST` Batch transcription (`diarization.enabled` + `maxSpeakers`) | Batch transcription + diarization | Công ty có kho file ghi âm cuộc gọi CSKH cần chép lời và tách agent/khách để phân tích sau. | Xử lý offline qua REST, không cần stream realtime. Vẫn chỉ cho nhãn ẩn danh; muốn biết tên thì app tự map Guest-N sang người thật. |

### 4.9 Text-to-Speech — voices, SSML, output format

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `SpeechConfig.speech_synthesis_voice_name` + `SpeechSynthesizer.speak_text_async()` | Prebuilt neural / HD voice | App đọc tin tức hoặc đọc thông báo cho người dùng bằng giọng tự nhiên, dùng ngay không cần train. | Chọn bằng tên voice (vd `vi-VN-HoaiMyNeural`; HD/đa ngữ như `en-US-AvaMultilingualNeural`). Chỉ đặt language mà không đặt voice thì service tự chọn giọng mặc định của locale. Trong SSML, `<voice name>` thắng cấu hình của `SpeechConfig`. |
| `Speech Studio` (train) → `SpeechConfig.endpoint_id` + tên voice | **Custom Neural Voice (Pro)** | Ngân hàng muốn có giọng thương hiệu riêng cho tổng đài và quảng cáo, không trùng với ai. | Phải đăng ký Limited Access, có consent statement của voice talent và khoảng 300–2000 câu thu âm chất lượng studio. Không đủ điều kiện đó thì không làm được Custom Neural Voice Pro. |
| SSML `<mstts:ttsembedding speakerProfileId=>` + voice `DragonLatestNeural` | **Personal voice** | App cho người dùng tạo giọng của chính mình (vd người sắp mất giọng nói) từ vài chục giây ghi âm. | Cần consent của chính người đó. Dùng cho trải nghiệm cá nhân hoá, không phải giọng thương hiệu (giọng thương hiệu là Custom Neural Voice Pro). |
| `Speech Studio` / avatar API (không có trong lab) | TTS Avatar | Công ty làm video đào tạo có "người dẫn" ảo nói theo kịch bản, không cần quay phim người thật. | Avatar kết hợp TTS với hình người nói; khẩu hình đồng bộ theo giọng (sự kiện `viseme_received` cung cấp khẩu hình cho avatar 2D/3D). |
| SSML `<prosody rate= pitch= volume=>` / `<break time=>` | SSML `prosody` / `break` | App đọc điều khoản cần đọc chậm lại, hoặc IVR cần ngắt nghỉ giữa các lựa chọn cho người nghe kịp hiểu. | `prosody` chỉnh tốc độ, cao độ, âm lượng (vd `rate="-20%"`). `break` chèn khoảng dừng bằng `time="500ms"` hoặc `strength`. |
| SSML `<say-as interpret-as="telephone">` (date, characters…) | SSML `say-as` | Tổng đài đọc số điện thoại, ngày giao hàng, mã đơn "A12" cho khách nghe đúng. | Không dùng `say-as` thì số điện thoại có thể bị đọc thành một số rất lớn, ngày bị đọc sai thứ tự. `interpret-as` cho biết kiểu dữ liệu: cardinal, ordinal, characters, date, time, telephone, currency… |
| SSML `<phoneme alphabet="ipa" ph=>` vs `<lexicon uri=>` | SSML `phoneme` vs `lexicon` | Giọng đọc phát âm sai tên CEO "Nguyen" hoặc sai cả danh sách tên sản phẩm của công ty. | `phoneme` sửa cách đọc cho 1 từ ngay trong SSML. `lexicon` trỏ tới file từ điển phát âm, hợp khi có nhiều từ cần sửa và dùng lại nhiều nơi. |
| SSML `<mstts:express-as style= styledegree=>` | SSML `mstts:express-as` | Bot CSKH cần giọng vui vẻ khi chào khách, app tin tức cần giọng nghiêm túc kiểu phát thanh viên. | Voice phải hỗ trợ style đó (xem `style_list` qua `get_voices_async`). Thẻ `<speak>` phải khai báo `xmlns:mstts`, thiếu là lỗi SSML. `styledegree` 0.01–2 chỉnh độ đậm cảm xúc. |
| `SpeechConfig.set_speech_synthesis_output_format(SpeechSynthesisOutputFormat.Riff8Khz8BitMonoMULaw)` | Output format theo kênh | Tổng đài điện thoại 8kHz cần MULaw/ALaw; trang web/podcast cần MP3; app mobile mạng yếu cần Opus. | Chọn theo nơi phát, không chọn "chất lượng cao nhất". Tổng đài PSTN (mạng điện thoại công cộng) chỉ hiểu G.711 8kHz (μ-law Bắc Mỹ/Nhật, A-law châu Âu/VN), gửi WAV 24kHz vào sẽ không phát đúng. |

### 4.10 Voice Live

Voice bot realtime trên Foundry: nghe → LLM/agent → nói, trong 1 phiên WebSocket. Có thể gắn **agent Foundry** thay cho model.
Cấu hình qua `connection.session.update(session=RequestSession(...))` của gói `azure-ai-voicelive` (async).

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `RequestSession(turn_detection=ServerVad(threshold=, silence_duration_ms=))` | `server_vad` | Voice bot đơn giản, xác định khách nói xong dựa vào khoảng im lặng. | VAD (Voice Activity Detection) mặc định, dựa vào năng lượng âm thanh (`threshold` mặc định 0.5). Môi trường ồn thì **tăng** `threshold` để tiếng ồn không bị coi là giọng nói. |
| `RequestSession(turn_detection=AzureSemanticVadMultilingual(remove_filler_words=True, end_of_utterance_detection=AzureSemanticDetection()))` | `azure_semantic_vad` (+ multilingual) | Tổng đài CSKH tiếng Việt: khách hay ngập ngừng "ờ… à…" và bị bot cắt lời giữa câu. | Semantic VAD dựa vào ngữ nghĩa để biết khách đã nói xong ý chưa. Thêm `remove_filler_words=True` để bỏ qua "ờ, à" và end-of-utterance detection để chờ hết câu. Bản `AzureSemanticVad` chủ yếu cho tiếng Anh; tiếng Việt dùng bản multilingual. |
| `RequestSession(input_audio_noise_reduction=AudioNoiseReduction(type="azure_deep_noise_suppression"))` | Noise reduction | Kiosk đặt ở sảnh đông người hoặc nhân viên dùng headset trong văn phòng ồn. | Khử ồn phía server trước khi nhận dạng. Đây là xử lý tín hiệu, không thay thế việc train Custom Speech khi model vẫn nghe sai. |
| `RequestSession(input_audio_echo_cancellation=AudioEchoCancellation())` | Echo cancellation | Kiosk dùng loa ngoài: giọng bot phát ra loa lọt lại vào micro, bot tự nghe chính mình rồi tự trả lời. | Bật khử vọng để micro bỏ giọng của bot. Dùng headset thì thường không cần vì không có tiếng vọng từ loa. |
| `RequestSession(input_audio_format=InputAudioFormat.PCM16, input_audio_sampling_rate=)` / `g711_ulaw` / `g711_alaw` | Audio format `pcm16` vs `g711_*` | `pcm16` 24kHz cho app web/mobile; `g711_ulaw`/`g711_alaw` 8kHz cho tổng đài SIP/PSTN. | Chốt ở lần `session.update` đầu tiên; định dạng, sampling rate và nguồn echo reference **không đổi được giữa phiên**. |
| `RequestSession(input_audio_transcription=AudioInputTranscriptionOptions(model="azure-speech", phrase_list=))` | Transcription + phrase list / custom speech | Voice bot cần nghe đúng tên sản phẩm (phrase list) hoặc chạy ở môi trường ồn đặc thù (custom speech). | Giống STT: phrase list cho ít từ, custom speech cho ồn/âm học. Chỉ model `azure-speech` hỗ trợ phrase list và custom speech. |
| `RequestSession(voice=OpenAIVoice(name=) / AzureStandardVoice(name=) / AzureCustomVoice(name=, endpoint_id=) / AzurePersonalVoice(name=))` | Voices: OpenAI / Azure standard / custom / personal | Bot dùng giọng mặc định cho nhanh, hoặc ngân hàng muốn bot nói bằng giọng thương hiệu riêng. | `OpenAIVoice` chỉ hợp lệ với model gpt-realtime. Giọng thương hiệu → `AzureCustomVoice` (Custom Neural Voice). `AzureStandardVoice` chỉnh được `rate` 0.5–1.5. |
| `RequestSession(modalities=[Modality.TEXT, Modality.AUDIO])` | Modalities `text` + `audio` | Client stream micro, phát giọng bot ra loa, **và** xử lý conversation event (transcript, text). | `modalities` = bot **trả lời bằng gì**. `["text"]`: chỉ chữ, bot **không nói**. **`["text", "audio"]`**: nói chuyện bằng giọng, có audio để phát **và** text cho conversation event; là đáp án mặc định khi đề có giọng nói. **Audio only** là bẫy: mất event dạng text mà client cần xử lý. |
| `RequestSession(modalities=[Modality.AVATAR])` / `Modality.ANIMATION` | Avatar / animation | Trợ lý ảo có khuôn mặt trên màn hình kiosk hay website, nói và cử động khẩu hình theo giọng. | Modality gồm text, audio, animation, avatar. Avatar/animation chỉ là phần hình, vẫn cần audio để nói. |

**Audio handling: mỗi triệu chứng một setting** (đề gộp nhiều triệu chứng thì cần **đủ** các setting tương ứng, xem §6):

| Triệu chứng | Setting |
|---|---|
| Nhiều ngôn ngữ, cần biết khi nào người nói xong | **Multilingual semantic VAD** (`azure_semantic_vad_multilingual`). |
| Loa phát ra bị micro thu lại (speaker feedback) | **Echo cancellation**. |
| Tiếng ồn xung quanh | Noise reduction. |

### 4.11 Azure Speech MCP Server

Gắn Speech vào agent qua MCP (Model Context Protocol) để chép lời hoặc dịch file audio nằm trong Blob.

| Ô cấu hình | Chọn | Mồi |
|---|---|---|
| Tool authentication / Foundry resource | **Key của Foundry resource**; ô "Foundry resource" điền **tên Foundry resource** (vd `Foundry1`). | Azure CLI token, storage connection string, tên container, tên agent/deployment, endpoint URL. |
| Container URL | **Container SAS URL quyền read/write** (Speech đọc file vào + ghi kết quả ra). | Container chỉ read · connection string của cả storage account. |
| File audio người dùng gửi | **File SAS chỉ read**. | File SAS có write. |

SAS = link có quyền hạn chế và có hạn dùng. Least privilege = **container: read/write, file: read**.

### 4.12 Sinh ảnh & video (Azure OpenAI)

Dùng `OpenAI(base_url="https://<res>.openai.azure.com/openai/v1/")` (SDK OpenAI, không cần `api_version`).

| Source (class · method · param) | Variant | Use case thực tế | Cần nhớ |
|---|---|---|---|
| `client.images.generate(model=, size=, quality=, n=)` | gpt-image `generate` | Phòng marketing cần nhanh vài phương án banner, poster hay hình minh hoạ từ 1 câu prompt. | `quality` low (nháp nhanh, rẻ) / medium / high (in ấn). gpt-image luôn trả base64 (`b64_json`), không trả URL. Tính phí theo token, quality cao thì tốn nhiều token hơn. |
| `client.images.generate(background="transparent", output_format="png")` | `background="transparent"` + png/webp | Designer cần logo hoặc sticker nền trong suốt để dán lên nhiều nền khác nhau. | Nền trong suốt chỉ có với `png` hoặc `webp`; chọn `jpeg` thì không có alpha nên mất nền trong suốt. |
| `client.images.generate(model=<dall-e-3>, style="vivid" hoặc "natural", n=1)` | dall-e-3 | Cần ảnh theo phong cách kịch tính (vivid) hoặc chân thực (natural). | `n` chỉ được bằng 1; `style` và `response_format` chỉ có ở dall-e (gpt-image không có). dall-e-3 tự viết lại prompt, xem trong `revised_prompt`. |
| `client.images.edit(image=, mask=, input_fidelity="high")` | `images.edit` + mask | Sửa đúng 1 vùng trong ảnh có sẵn (vd thêm cái mũ) mà giữ nguyên phần còn lại. | Mask là PNG cùng kích thước; vùng **trong suốt** (alpha = 0) của mask là vùng được vẽ lại. `input_fidelity="high"` giữ sát chi tiết khuôn mặt/logo của ảnh gốc (tốn token hơn). |
| `client.videos.create(model=, seconds="4", size="720x1280")` | Sora `videos.create` | Video dọc ngắn cho Reels/TikTok từ 1 câu prompt. | `seconds` là chuỗi "4"/"8"/"12"; dọc là `720x1280`; job bất đồng bộ → poll rồi `download_content`. |
| `client.videos.remix(video_id, prompt=)` | Sora `remix` | Đã có video ưng ý, chỉ muốn đổi chi tiết (vd thêm mưa). | Dựa trên id video cũ, giữ bố cục, rẻ hơn tạo mới; cũng là job bất đồng bộ. |

### 4.13 Kiến thức kiểu AI-102 vẫn có thể ra: Custom Vision, container, Image Analysis 3.2

**a) Custom Vision** — có thông báo retire, Microsoft hỗ trợ đầy đủ tới **25/09/2028**.

| Chủ đề | Cần nhớ |
|---|---|
| Classification | **Multiclass** = mỗi ảnh đúng 1 tag. **Multilabel** = 0 tới nhiều tag. Chỉ trả nhãn, **không** trả vị trí. |
| Object Detection | Gán nhãn phải **vẽ khung** quanh từng vật; đếm/định vị được. Có domain **Logo** và **Products on shelves**. |
| Số ảnh tối thiểu | Classification ≥ **5** ảnh/tag; object detection ≥ **15** ảnh/tag; khuyên ≥ **50**, cân bằng giữa các tag. |
| Training vs Prediction | 2 resource, 2 key. Train bằng training key → phải **Publish** iteration sang prediction resource → app gọi bằng **prediction key** + `publish_name`. |
| Quick vs Advanced training | Advanced (`reserved_budget_in_hours`) cho ảnh khó, tính tiền theo giờ. |
| Retrain | Model **không tự học**: gán nhãn ảnh ở tab Predictions → train ra iteration mới → publish. Smart Labeler gợi ý tag. |
| Export (offline/edge) | **Chỉ domain compact** export được (đang General → đổi compact + **train lại**). Platform: TensorFlow (Android), CoreML (iOS), ONNX (Windows ML), **DockerFile** (Linux/Windows/ARM), OpenVino, VAIDK. Container export từ Custom Vision chứa sẵn model → **không cần** `Eula`/`Billing`/`ApiKey`. |

**b) Container AI service** (chạy chính service Azure AI trong Docker)

| Chủ đề | Cần nhớ |
|---|---|
| Connected container (mặc định) | `docker run ... Eula=accept Billing=<ENDPOINT> ApiKey=<KEY>` — **thiếu 1 trong 3 là không khởi động**. `Billing` = endpoint resource **cùng loại**. Dữ liệu ở lại máy; chỉ gửi số liệu billing, nên **vẫn cần internet định kỳ**. |
| Disconnected container | Cho nơi **hoàn toàn không có internet**: nộp form xin duyệt + mua **commitment tier**; lần đầu `DownloadLicense=True`, sau đó chạy với `Mounts:License=` + `Mounts:Output=`. |
| Service có container | Language, Speech, Translator, Document Intelligence, Vision Read, Content Safety. Azure OpenAI **không** có container. |
| Gọi container | Cùng API như cloud, app chỉ đổi endpoint (`http://localhost:5000/...`). Image lấy từ MCR (Microsoft Container Registry). |

**c) Image Analysis 3.2 (REST cũ)**

| Chủ đề | Cần nhớ |
|---|---|
| `visualFeatures` | `Categories`, `Tags`, `Description`, `Faces`, `ImageType`, `Color`, `Adult`, `Objects`, `Brands` (phẩy ngăn cách). `details=Celebrities,Landmarks` là tham số **riêng**. Header `Ocp-Apim-Subscription-Key`. |
| `Brands` | Nhận logo thương hiệu, **chỉ tiếng Anh**. 4.0 không có (logo riêng → Custom Vision domain Logo). |
| `Adult` | `isAdultContent`/`isRacyContent`/`isGoryContent`. Hệ thống mới dùng **Content Safety**. |
| `language=` | Mặc định `en`, có `es`, `ja`, `pt`, `zh`… |

### 4.14 Video Indexer

**Ngôn ngữ nguồn (`sourceLanguage`)**: video có **nhiều** ngôn ngữ → **multi-language detection** (giá trị API `multi`); **một** ngôn ngữ chưa biết → language detection (`auto`). "multi-lingual detection" là tên không tồn tại.

**Custom language model** học **xác suất các tổ hợp từ** để chép lời đúng hơn.

| Nên làm | Tránh |
|---|---|
| **Mỗi dòng một câu**. | **Lặp một câu nhiều lần** (làm model bị lệch). |
| **Nhiều ví dụ câu nói thật** (spoken sentences). | Ký tự lạ `~ # @ % &`: ký tự bị bỏ, **cả câu chứa nó cũng bị bỏ**. |
| **Nhiều lựa chọn adaptation**. | Dữ liệu quá lớn (vd "ít nhất 500.000 câu"): làm loãng hiệu quả boosting. |

## 5. ⚠️ Bẫy đề thi

### 5.1 Chọn cách làm

- **Đọc chữ trong ảnh/scan, kể cả chữ viết tay** → **OCR** = Image Analysis `VisualFeatures.READ`. Đáp án chung chung "Image Analysis" là tên nhóm tính năng, không phải tính năng đọc chữ.
- **Che PII rồi phải khôi phục.** `redacted_text` thay mỗi ký tự bằng `*` nên **không khôi phục được**. Nếu phải gửi text cho LLM rồi hiện lại giá trị thật cho người dùng: thay PII bằng placeholder có nhãn (vd `[DOC_1_PERSON_1]`), giữ bảng map ở server, rồi thay ngược lại sau khi LLM trả lời (lab 07/03b).
- **Ý kiến về từng khía cạnh** (món ăn/dịch vụ…) → sentiment + **opinion mining** (`show_opinion_mining=True`).
- **Hiểu ý định + trích entity trong hội thoại** → **CLU** (không LUIS).
- **CLU đa ngôn ngữ, ít công sức** → **1 project**; ngôn ngữ nào kém thì **thêm utterance** của ngôn ngữ đó. Tách project theo ngôn ngữ là tốn công.
- **Khi nào dùng pattern matching thay CLU**: chỉ khi cần **khớp đúng nguyên văn** câu người dùng nói. Prebuilt entity, machine-learned entity, quản lý trên web → là thế mạnh của CLU.
- **Trợ lý giọng nói realtime** → **Voice Live**, code **async** (asyncio/websocket), không có bản sync.
- **Chỉnh tốc độ/cao độ/giọng đọc TTS** → **SSML** (rate/pitch/break/voice), chọn neural voice.
- **Cần toạ độ từng vùng → DENSE_CAPTIONS, không phải CAPTION.** CAPTION chỉ 1 câu cho cả ảnh, không toạ độ. Bảng toạ độ đầy đủ: §2.7.
- **Logo/brand không phải OBJECTS.** OBJECTS chỉ biết "chai", "người". Đúng là Image Analysis 3.2 Brands hoặc Custom Vision.
- **PHI domain không trích thuốc/chẩn đoán.** PII `domain_filter="phi"` chỉ **che**. Trích thuốc, liều, chẩn đoán → Text Analytics for **Health**; ngược lại Health cũng không che PII.
- **Sentiment trên text đã che PII phải làm 2 bước.** Các action trong `begin_analyze_actions` chạy song song trên text **gốc**. Đúng: gọi PII trước, rồi đưa `redacted_text` vào sentiment.
- **Chọn đúng kiểu tóm tắt.** Giữ nguyên câu gốc (pháp lý, trích dẫn) → extractive; viết lại ngắn gọn → abstractive; tóm tắt cuộc gọi CSKH theo vấn đề/cách giải quyết → conversation summarization (`ConversationAnalysisClient`).
- **Giữ layout Word/PDF → Document Translation**, không phải text translation (chỉ nhận chuỗi, mất định dạng).
- **Transliterate không dịch.** In tên Kanji bằng chữ Latinh → `transliterate(language="ja", from_script="Jpan", to_script="Latn")`, bắt buộc đủ 3 tham số. `translate` sang tiếng Anh là mồi (đổi **nghĩa**, tên người có thể bị dịch sai).
- **Nhiều thuật ngữ ngành → Custom Translator** (kèm `allow_fallback=False`), không phải dynamic dictionary (chỉ hợp vài cụm từ, bắt buộc khai báo ngôn ngữ nguồn).
- **Môi trường ồn → Custom Speech train bằng audio + transcript gán nhãn thu tại chính môi trường đó.** Mồi: base model, phrase list (chỉ gợi ý từ vựng), Custom Speech chỉ với text (chỉ dạy ngôn ngữ).
- **Diarization không cho biết danh tính.** `ConversationTranscriber` chỉ cho `Guest-1`, `Guest-2`; Speaker Recognition đã retire 2025-09-30. Muốn có tên thì app tự map.
- **Classification không trả vị trí.** Cần biết sản phẩm **ở đâu** hoặc đếm từng cái → Custom Vision **object detection** (≥ 15 ảnh/tag, phải vẽ khung).
- **Container và internet.** "Dữ liệu không được rời mạng nội bộ" → connected container là đủ (chỉ gửi số liệu billing). "**Hoàn toàn không có internet**" → **disconnected container** (xin duyệt + commitment tier).

### 5.2 Cấu hình / con số

- **Caption không phải tiếng Anh.** Đặt `language="fr"` cho CAPTION sẽ lỗi vì CAPTION/DENSE_CAPTIONS chỉ hỗ trợ `en`. Cách đúng: lấy caption tiếng Anh rồi dịch bằng **Translator**. `TAGS` thì nhận `language` trực tiếp.
- **Caption lỗi do region.** Code đúng nhưng CAPTION lỗi vì resource ở region không hỗ trợ caption. Sửa code không giúp được. Cách đúng: tạo resource ở region có hỗ trợ (vd East US, West Europe…) hoặc dùng API 3.2.
- **Smart crop thiếu SMART_CROPS thì không có crop.** `smart_crops_aspect_ratios` bị bỏ qua nếu `visual_features` không có `SMART_CROPS`. Tỉ lệ ngoài [0.75, 1.8] → lỗi.
- **Câu ngắn bị nhận sai ngôn ngữ → `country_hint`** (vd `"IT"`). Không cần train hay đổi dịch vụ; `detect_language` không có tham số `language`.
- **Tích cực + trung lập không ra `mixed`.** `mixed` chỉ khi có **cả câu tích cực lẫn câu tiêu cực**. Gộp nhãn cấp document: tích cực + trung lập → `positive`; tiêu cực + trung lập → `negative`; tích cực + tiêu cực → `mixed`; toàn trung lập → `neutral`.
- **Profanity marker chỉ đi với `Marked`.** Đặt `profanity_marker=Tag` mà action là `Deleted`/`NoAction` thì không thấy tag.
- **`includeAlignment` không dùng với HTML.** Chỉ plain text, chỉ REST v3.0 → tách thành request plain text riêng.
- **Quên `speech_recognition_language` → mặc định `en-US`.** App tiếng Việt ra chữ vô nghĩa. Đúng: đặt `"vi-VN"`, hoặc dùng auto-detect (khi đó **không** đặt `speech_recognition_language`).
- **Phrase list gắn vào recognizer, không cần train.** "Thêm phrase list vào `SpeechConfig`" hay "train phrase list" đều sai: dùng `PhraseListGrammar.from_recognizer(recognizer)`, chạy ngay lúc runtime.
- **Audio không transcript chỉ dùng để test** (đo WER), không train Custom Speech được.
- **dall-e-3 chỉ cho `n=1`; gpt-image không có `style`.** `style` và `response_format` chỉ có ở dall-e. Cần nhiều ảnh 1 lần → gpt-image (`n` tới 10).
- **Export Custom Vision cần domain compact.** Nút Export mờ ở domain General → đổi sang **compact** rồi **train lại**; train thêm ảnh hay publish không giúp gì.
- **Custom Vision train xong chưa gọi được** → chưa **Publish** iteration sang prediction resource, hoặc dùng nhầm training key thay vì prediction key + `publish_name`.
- **Container thiếu `Eula=accept`, `Billing` hoặc `ApiKey`** → không chạy.

### 5.3 Khác

- **Alt-text cho biểu đồ.** Ảnh có thông tin → **không** đánh dấu decorative; dùng **alt text ngắn** + **mô tả dài có đủ số liệu**.
- **Translator có:** detect language, **dictionary lookup**, **transliterate**. Entity extraction thuộc Language; intent thuộc CLU.
- **Chứng minh ảnh do AI tạo** → **Content Credentials (C2PA — Coalition for Content Provenance and Authenticity)** gắn sẵn vào ảnh sinh ra. Đổi định dạng, kích thước hay Top P không chứng minh được gì.

## 6. Tình huống → chọn gì

| Chủ đề | Tình huống | Chọn gì | Vì sao |
|---|---|---|---|
| Vision · Spatial Analysis | Camera ở cửa hàng cần phát hiện có người trong video trực tiếp. | **Spatial Analysis** (Azure Vision). | Spatial Analysis phân tích người trong video feed; Image Analysis chỉ cho ảnh tĩnh. |
| Vision · Image Analysis | Website cần alt-text một câu mô tả cả bức ảnh để trình đọc màn hình đọc cho người khiếm thị nghe. | `VisualFeatures.CAPTION`; thêm `gender_neutral_caption=True` nếu chính sách không cho đoán giới tính. | CAPTION trả đúng 1 câu cho cả ảnh. Không chọn DENSE_CAPTIONS vì nó trả nhiều câu theo từng vùng, quá chi tiết cho alt-text. |
| Vision · Image Analysis | Trang tin tức có 1 ảnh gốc nhưng cần nhiều thumbnail (vuông, 4:3, 16:9) mà vẫn giữ người hoặc vật chính trong khung. | `VisualFeatures.SMART_CROPS` trong `visual_features`, kèm `smart_crops_aspect_ratios=[...]` (mỗi tỉ lệ trong [0.75, 1.8]). | Service tìm vùng quan trọng và trả toạ độ cắt cho từng tỉ lệ; app tự cắt ảnh. |
| Vision · Image Analysis | App chụp ảnh biển hiệu hoặc nhãn chai thuốc, cần đọc chữ và biết chữ nằm ở đâu trong ảnh. | `VisualFeatures.READ` của Image Analysis. Nếu là PDF hay hoá đơn nhiều trang thì chuyển sang Document Intelligence. | READ trả chữ kèm polygon theo dòng và theo từ, trong 1 call đồng bộ. Tài liệu nhiều trang là việc của Document Intelligence. |
| Language · PII | Trung tâm CSKH muốn che số điện thoại và email trong transcript, nhưng phải giữ nguyên tên sản phẩm và mã đơn hàng. | `recognize_pii_entities(categories_filter=[...])` chỉ liệt kê loại SĐT và email. | `categories_filter` chỉ che đúng các loại đã chọn. Không lọc thì service che mọi loại PII nó tìm thấy. |
| Language · PII | Bệnh viện muốn che thông tin sức khoẻ cá nhân (PHI) trong bệnh án trước khi chia sẻ, theo chuẩn HIPAA. | `recognize_pii_entities(domain_filter="phi")`. | `domain_filter="phi"` chỉ trả PII thuộc nhóm thông tin sức khoẻ. Nó chỉ **che**, không trích tên thuốc hay chẩn đoán. |
| Language · Health | Bệnh viện cần trích tên thuốc, liều dùng, chẩn đoán từ ghi chú bệnh án, và phải biết câu nào là phủ định (vd "denies chest pain"). | Text Analytics for Health: `begin_analyze_healthcare_entities()`. | Health trả entity y khoa, relation và assertion (phủ định, giả định, của người khác). |
| Language · Sentiment | Khách sạn muốn biết khách chê **cái gì** (bữa sáng nguội, nhân viên thô lỗ). | `analyze_sentiment(show_opinion_mining=True)`. | Opinion mining trả `mined_opinions` gồm target ("breakfast") và assessment ("cold"). Mặc định tắt. |
| Language · Sentiment | Review có một câu khen mạnh, các câu còn lại chỉ mô tả thông số. App cần nhãn của cả văn bản. | `positive`, không phải `mixed`. | `mixed` chỉ có khi văn bản vừa khen vừa chê. |
| Language · Summarization | Cần tóm tắt bài dài thành vài câu nguyên văn quan trọng nhất, câu quan trọng nhất đứng đầu để làm highlight. | Extractive summary: `begin_extract_summary(order_by="Rank")`. | Extractive giữ đúng câu gốc. `order_by="Rank"` xếp theo độ quan trọng; mặc định `"Offset"` giữ thứ tự trong bài. |
| Language · CLU | Bot đặt vé cần hiểu intent và lấy entity (điểm đến, ngày bay). Hệ thống cũ đang dùng LUIS. | CLU: train **và deploy** project, rồi gọi `analyze_conversation(task={"kind": "Conversation", ...})`. | CLU là bản thay thế LUIS (LUIS đã retire 2025-10-01). Chưa deploy thì gọi runtime sẽ lỗi. |
| Language · CLU | Bot vừa phải xử lý lệnh (CLU) vừa phải trả lời FAQ (custom question answering), cần 1 lớp đứng trước để chọn đúng nơi xử lý. | Orchestration workflow project. | Orchestration làm "router": tự chọn project con theo intent và trả `targetProjectKind`. Muốn bỏ qua router thì dùng `directTarget`. |
| Language · CLU | Cần đo model CLU bằng tỉ lệ đoán đúng trên tất cả cái model đoán là positive. | **Precision**. | Chia cho cái **đoán** là positive là precision; chia cho cái **thật** là positive là recall. |
| Translator · Text | Shop online cần dịch trang HTML mô tả sản phẩm, giữ nguyên tag HTML và **không** dịch tên sản phẩm. | Text translation với `text_type=TextType.HTML`, bọc tên sản phẩm trong `class="notranslate"`. | Đặt HTML thì tag được giữ nguyên. Đoạn có `class="notranslate"` được để nguyên văn. |
| Translator · Text | Hãng bay cần in tên khách Nhật/Trung/Nga lên vé bằng chữ Latinh, giữ nguyên cách đọc. | `TextTranslationClient.transliterate(language=, from_script=, to_script="Latn")`. | Transliterate chỉ đổi hệ chữ, không dịch nghĩa. |
| Translator · Text | Dịch phụ đề cho chương trình trẻ em, từ tục phải bị xoá hẳn khỏi bản dịch. | `TranslationTarget(profanity_action=ProfanityAction.DELETED)`. | `Deleted` bỏ hẳn từ tục. `Marked` vẫn để lại dấu; mặc định `NoAction` giữ nguyên. |
| Translator · Custom | Công ty dược dịch tài liệu có **cả bộ** thuật ngữ chuyên ngành mà model chung hay dịch sai. | Custom Translator: `TranslationTarget(deployment_name="<category id>", allow_fallback=False)`; đo bằng BLEU 0–100 (xem §4.6). | Model train riêng theo ngành dịch đúng thuật ngữ. Dynamic dictionary chỉ hợp vài cụm từ. |
| Translator · Document | Công ty cần dịch cả thư mục hợp đồng Word/PDF trên Blob mà vẫn giữ nguyên bố cục, kèm bảng thuật ngữ riêng. | Document Translation batch: `DocumentTranslationClient.begin_translation(...)` với `glossaries=` trong `TranslationTarget`. | Batch chạy bất đồng bộ trên Blob và giữ layout file. |
| Translator · Document | Người dùng upload 1 file nhỏ trong app và muốn nhận bản dịch ngay trong cùng request. | Single document translation: `SingleDocumentTranslationClient.translate(...)`. | Đồng bộ, không cần Blob Storage. |
| Speech · STT | **Nhà máy hoặc xe cứu thương rất ồn, base model nhận dạng kém.** | **Custom Speech train bằng audio + transcript gán nhãn tay, thu tại chính môi trường ồn đó**; deploy rồi dùng `SpeechConfig.endpoint_id`. | Vấn đề là âm học, nên phải dạy model bằng audio thật. Phrase list và Custom Speech chỉ với text chỉ dạy từ vựng. |
| Speech · STT | Audio sạch, nhưng có vài tên riêng hoặc mã sản phẩm hiếm mà base model hay nghe sai. | Phrase list: `PhraseListGrammar.from_recognizer(recognizer).addPhrase(...)`. | Chạy ngay lúc runtime, không cần train. Custom Speech là quá tay khi chỉ có vài từ. |
| Speech · STT | Văn phòng yên tĩnh, người nói dùng từ ngữ phổ thông. | Base model: `SpeechConfig` + `speech_recognition_language` (không đặt `endpoint_id`). | Không cần train hay deploy gì. Quên đặt ngôn ngữ thì mặc định `en-US`. |
| Speech · STT | Người nói chuyển qua lại giữa tiếng Việt và tiếng Anh ngay trong cùng một cuộc gọi. | `AutoDetectSourceLanguageConfig(languages=[...])` + `LanguageIdMode` = `"Continuous"`. | `Continuous` đoán lại liên tục. Mặc định `AtStart` chỉ đoán trong khoảng 5 giây đầu. |
| Speech · STT | Nhà thông minh nhận lệnh giọng nói ngắn như "bật đèn phòng khách". | `SpeechRecognizer.recognize_once()`. | Single-shot: dừng sau câu đầu tiên, vừa đủ cho lệnh ngắn. Audio dài thì dùng continuous recognition. |
| Speech · Diarization | Ghi biên bản cuộc họp: cần transcript và biết câu nào do người nào nói. | `ConversationTranscriber` (transcript kèm `speaker_id`). | Chỉ cho nhãn ẩn danh `Guest-1`, `Guest-2`; muốn tên thật thì app tự map. |
| Speech · TTS | Tổng đài điện thoại 8kHz (PSTN/SIP) cần phát giọng đọc cho khách nghe. | TTS: `set_speech_synthesis_output_format(...)` dạng 8kHz MULaw/ALaw (vd `Riff8Khz8BitMonoMULaw`). Voice Live thì đặt audio format `g711_ulaw` / `g711_alaw`. | Tổng đài chỉ hiểu G.711 8kHz. Gửi WAV 24kHz vào sẽ không phát đúng. |
| Speech · TTS | Tổng đài cần đọc số điện thoại, ngày giao hàng, mã đơn cho khách nghe đúng. | SSML `<say-as interpret-as="telephone">` (hoặc `date`, `characters`...). | Không có `say-as` thì số điện thoại có thể bị đọc thành một số rất lớn. |
| Speech · TTS | Ngân hàng muốn giọng thương hiệu riêng cho tổng đài và quảng cáo. | Custom Neural Voice (Pro): train trong Speech Studio, rồi dùng `endpoint_id` + tên voice. | Cần Limited Access, consent của voice talent và thu âm chất lượng studio. Personal voice là giọng cá nhân, không phải giọng thương hiệu. |
| Voice Live | Voice bot tổng đài tiếng Việt: khách hay ngập ngừng "ờ… à…" và bị bot cắt lời giữa câu. | `turn_detection=AzureSemanticVadMultilingual(remove_filler_words=True, end_of_utterance_detection=AzureSemanticDetection())`. | Semantic VAD dựa vào ngữ nghĩa, thay vì chỉ dựa vào im lặng như `server_vad`. Tiếng Việt cần bản multilingual. |
| Voice Live | Kiosk loa ngoài: client stream micro, phát giọng bot và xử lý conversation event; khách nói nhiều ngôn ngữ; giọng bot lọt lại vào micro. | Modalities **text + audio** + **multilingual semantic VAD** + **echo cancellation** (`AudioEchoCancellation()`). | Audio only mất event dạng text. Thiếu một trong hai xử lý audio là sai; noise reduction không xử lý tiếng vọng. |
| OpenAI · Image | Designer cần logo hoặc sticker có nền trong suốt. | gpt-image: `images.generate(background="transparent", output_format="png")` (hoặc `webp`). | Chỉ png và webp có kênh alpha. |
| OpenAI · Video | Đề hỏi sinh video từ prompt bằng Sora. | `client.videos.create(model=, prompt=, size="720x1280", seconds="4")` → poll trạng thái → `download_content`. | `seconds` là chuỗi; job bất đồng bộ, phải poll rồi mới tải video. |

Nguồn: [Azure AI services documentation — Microsoft Learn](https://learn.microsoft.com/en-us/azure/ai-services/) · [Retired Foundry Models](https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/retired-models)

Chương: [◀ 06](../06_rag_and_foundry_iq_grounding/_REVIEW.md) [08 ▶](../08_information_extraction/_REVIEW.md)

> Tài liệu ôn tập — không phải nguồn chính thức; luôn đối chiếu Microsoft Learn 2026 (tên SDK/feature đổi thường xuyên).
