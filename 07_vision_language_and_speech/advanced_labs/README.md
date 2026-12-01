# 07 · Advanced labs — Vision / Language / Translator / Speech / Voice Live / Generation (bản tóm tắt ôn thi)

Chạy 1 lab: `uv run 07_vision_language_and_speech/advanced_labs/<file>.py`

---

## 1. Chương này đề thi hỏi gì

Đề AI-103 ít hỏi "gọi hàm nào", mà hỏi **"tình huống này chọn dịch vụ / tính năng / phương án nào"**:
feature nào của Image Analysis, khi nào extractive hay abstractive, khi nào phrase list hay Custom Speech,
text translation hay document translation. Nắm được **variant + use case** của từng mục dưới đây là đủ.

---

## 2. Bản đồ khái niệm

| Dịch vụ / class | Dùng để làm gì | Khi nào chọn |
|---|---|---|
| **Azure AI Vision – Image Analysis 4.0** | Phân tích ảnh: tag, caption, vật thể, OCR, smart crop, người | Hiểu nội dung 1 ảnh (đồng bộ, 1 call) |
| **Language – Text Analytics** | NER, PII, sentiment, key phrases, healthcare, tóm tắt | Phân tích văn bản có sẵn |
| **Language – CLU** | Intent + entity từ câu người dùng (thay LUIS) | Bot hiểu ý định người dùng |
| **Translator – Text** | Dịch đoạn text / HTML, transliterate | Chuỗi ngắn, realtime |
| **Translator – Document** | Dịch nguyên file Word/PDF giữ layout | Tài liệu, cả thư mục |
| **Speech – STT** (`SpeechRecognizer`) | Giọng nói → chữ | Lệnh giọng nói, phụ đề, transcript |
| **Speech – Diarization** (`ConversationTranscriber`) | Transcript + phân biệt người nói | Cuộc họp, cuộc gọi |
| **Speech – TTS** (`SpeechSynthesizer`) | Chữ → giọng nói (+ SSML) | IVR, đọc nội dung, avatar |
| **Voice Live** | Voice bot realtime (speech-to-speech + LLM/agent) | Trợ lý giọng nói hội thoại tự nhiên |
| **Azure OpenAI – images / videos** | Sinh/sửa ảnh (gpt-image, dall-e), sinh video (sora) | Tạo nội dung hình ảnh/video từ prompt |

---

## 3. Từng chủ đề

### 3.1 Image Analysis — visual features & smart crops

Chọn 1 hoặc nhiều visual feature trong 1 call. **Image Analysis 4.0 đã deprecated (retire 2028-09-25)**;
Caption/Dense captions **chỉ có ở một số region** và **chỉ tiếng Anh**.

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| `TAGS` | Gắn nhãn thư viện ảnh để tìm kiếm | Đa ngôn ngữ được |
| `CAPTION` | Alt-text 1 câu cho cả ảnh | Không có toạ độ; chỉ `en`; `gender_neutral_caption=True` → "person" thay "man/woman" |
| `DENSE_CAPTIONS` | Mô tả từng vùng cho người khiếm thị | Có toạ độ từng vùng |
| `OBJECTS` | Đếm/định vị sản phẩm trên kệ | Có toạ độ; **không** nhận logo/brand |
| `READ` | OCR biển hiệu, nhãn chai | Có toạ độ chữ; tài liệu nhiều trang → Document Intelligence |
| `SMART_CROPS` | Thumbnail giữ chủ thể | Chỉ trả toạ độ (app tự cắt); tỉ lệ = width/height, mỗi giá trị trong [0.75, 1.8] |
| `PEOPLE` | Đếm người | **Không** tuổi/giới/danh tính |

4.0 **không có** Brands, Faces, Celebrities/Landmarks, Adult content… (phải dùng 3.2).
Custom models / Product Recognition / Background removal **đã retire** → dùng Custom Vision.

### 3.2 Language — Text Analytics

Mỗi document được phân tích riêng (có thể lỗi riêng). Luôn đặt rõ `language` (mặc định `en`).

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| **NER** (`recognize_entities`) | Lấy Person, Location, Organization, DateTime… | Entity linking (`recognize_linked_entities`) để phân biệt nghĩa ("Mars" hành tinh vs kẹo) |
| **PII** (`recognize_pii_entities`) | Che SĐT/email trước khi lưu | `categories_filter` = chỉ che loại chọn; `domain_filter="phi"` = PII y tế (HIPAA); SDK che bằng `*` |
| **Sentiment** | Review khách hàng | Cấp doc có `mixed`; cấp câu không có |
| **Opinion mining** | Biết khách chê **khía cạnh nào** | `show_opinion_mining=True` (mặc định False) |
| **Healthcare** | Trích thuốc/liều/chẩn đoán từ bệnh án | Có **assertion** (phủ định "denies chest pain", giả định, của người khác "Mother has diabetes") + relations |
| **Extractive summary** | Trích nguyên văn câu quan trọng | `order_by` Offset (thứ tự bài, mặc định) / Rank (quan trọng nhất) |
| **Abstractive summary** | Viết lại ngắn gọn | Câu mới, không nguyên văn |
| **Conversation summarization** | Tóm tắt cuộc gọi CSKH theo issue/resolution | Dùng `ConversationAnalysisClient` |
| **analyze_actions** | Nhiều phân tích trong 1 job | Các action chạy song song trên text **gốc** |
| Custom NER / custom classification | Hợp đồng, hoá đơn; phân loại 1 nhãn / nhiều nhãn | Cần project + deployment riêng |

`disable_service_logs=True` → Microsoft không log input (mặc định True với PII & Health).

### 3.3 CLU (Conversational Language Understanding)

LUIS → **CLU** (LUIS retire 2025-10-01); QnA Maker → **custom question answering**; gộp cả hai → **orchestration workflow**.

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| Conversation project | Bot nhận intent + entity | Phải **deploy** mới gọi runtime |
| Orchestration workflow | Router giữa CLU và FAQ | `directTarget` ép route tới 1 project con |
| Entity types | learned / list / prebuilt / regex | 4 loại cần thuộc |
| Train mode | standard vs advanced | Standard: miễn phí, nhanh, chỉ tiếng Anh; Advanced: đa ngôn ngữ, tốn phí |
| `verbose=True` | Cần ngày/số chuẩn hoá | Trả `resolutions` |
| `isLoggingEnabled=True` | Gom câu thật để retrain | Cân nhắc PII |

### 3.4 Translator — text vs document, profanity, custom

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| **Text translation** | Dịch chuỗi, chat, trang HTML | Không truyền nguồn = auto-detect; HTML + `class="notranslate"` để giữ nguyên tên SP |
| **Transliterate** | Tên tiếng Nhật in bằng chữ Latinh | Chỉ đổi hệ chữ, **không dịch** |
| **Document translation – batch** | Dịch cả thư mục Word/PDF giữ layout | Blob nguồn (SAS Read+List) → đích (Write+List); hỗ trợ glossary; endpoint **custom domain** |
| **Document translation – single** | 1 file upload, cần kết quả ngay | Đồng bộ, không cần blob |
| Profanity `NoAction` / `Marked` / `Deleted` | Pháp lý / chat công khai / nội dung trẻ em | Marker `Asterisk` hoặc `Tag` (chỉ khi Marked) |
| **Custom Translator** (category / `deployment_name`) | Nhiều thuật ngữ ngành | `allow_fallback=False` → lỗi thay vì lặng lẽ dùng model general |
| Dynamic dictionary | Ép dịch 1 tên riêng | Bắt buộc khai báo ngôn ngữ nguồn |
| LLM deployment + `tone`/`gender` | Văn phong trang trọng | `tone`/`gender` chỉ với LLM |
| REST v3 `includeAlignment` | Highlight từ tương ứng song ngữ | Chỉ plain text, không html |

### 3.5 Speech-to-Text — modes, language detection, base vs phrase list vs custom

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| `recognize_once` (single-shot) | Lệnh giọng nói ngắn | Dừng sau câu đầu |
| Continuous recognition | Transcript dài, phụ đề | Sự kiện `recognizing` (tạm) / `recognized` (cuối) |
| Keyword recognition | Wake word "Hey Contoso" | On-device |
| Auto language detection – `AtStart` | Không biết trước ngôn ngữ người gọi | Mặc định; nhận diện ~5s đầu |
| Auto language detection – `Continuous` | Người nói đổi ngôn ngữ giữa chừng | Khi dùng auto-detect thì **không** đặt `speech_recognition_language` |
| `OutputFormat.Detailed` | Cần Lexical/ITN/confidence/NBest | Mặc định là Simple |
| Profanity `Masked` / `Removed` / `Raw` | Phụ đề công khai / đưa vào NLP / lưu pháp lý | Mặc định Masked |
| Word-level timestamps | Karaoke, seek | Đơn vị tick 100ns |
| Batch / Fast transcription | File audio lớn / file cần kết quả đồng bộ | Batch là REST, không realtime |

**Base vs Phrase list vs Custom Speech** (rất hay ra đề):

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| **Base model** | Audio sạch, từ phổ thông | Mặc định, không cần làm gì |
| **Phrase list** | Vài tên riêng/SKU bị nghe sai | Runtime, **không train**; gắn vào **recognizer** |
| **Custom Speech – text** (plain/structured) | Nhiều thuật ngữ ngành | Cần train + deploy |
| **Custom Speech – audio + transcript** | Môi trường ồn, micro đặc thù, điện thoại 8kHz, giọng địa phương | Audio thu **tại đúng môi trường đó** + transcript gán nhãn |
| Custom Speech – pronunciation file | Từ đọc khác viết | — |
| Audio không transcript | Chỉ để **test** (WER) | Không dùng để train |

Custom model → deploy endpoint → dùng `endpoint_id`; endpoint custom tính phí hosting.

### 3.6 Diarization

`ConversationTranscriber` = transcript + **ai nói câu nào** trên audio 1 kênh. Nhãn chỉ ẩn danh `Guest-1`, `Guest-2`…
**Speaker Recognition (định danh người nói) đã retire 2025-09-30.**

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| Realtime diarization | Biên bản họp trực tiếp | Có thể bật speaker id ở cả kết quả tạm |
| Batch transcription + diarization | File ghi âm cuộc gọi | REST, xử lý offline |

### 3.7 Text-to-Speech — voices, SSML, output format

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| Prebuilt neural / HD voice | Đọc nội dung thông thường | Chọn bằng tên voice (vd `vi-VN-HoaiMyNeural`) |
| **Custom Neural Voice (Pro)** | Giọng thương hiệu riêng | Limited Access + consent, cần dữ liệu studio |
| **Personal voice** | Giọng cá nhân hoá từ vài chục giây audio | Cần consent |
| TTS Avatar | Video người nói | — |
| SSML `prosody` / `break` | Đọc chậm, ngắt nghỉ | — |
| SSML `say-as` | Đọc đúng SĐT/ngày/số | — |
| SSML `phoneme` vs `lexicon` | Tên riêng phát âm sai | `phoneme` cho 1 từ; `lexicon` cho nhiều từ |
| SSML `mstts:express-as` | Giọng vui vẻ, CSKH, tin tức | Voice phải hỗ trợ style; cần `xmlns:mstts` |
| Output format theo kênh | Tổng đài 8kHz → MULaw/ALaw; web → MP3; mobile → Opus | Chọn theo nơi phát, không chọn "chất lượng cao nhất" |

### 3.8 Voice Live

Voice bot realtime trên Foundry: nghe → LLM/agent → nói, trong 1 phiên WebSocket. Có thể gắn **agent Foundry** thay cho model.

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| `server_vad` | Turn detection cơ bản theo im lặng | Ồn → tăng `threshold` |
| `azure_semantic_vad` (+ multilingual) | Khách ngập ngừng bị cắt lời | + `remove_filler_words` + end-of-utterance detection |
| Noise reduction | Sảnh ồn, headset | `input_audio_noise_reduction` |
| Echo cancellation | Loa ngoài, bot tự nghe lại mình | `input_audio_echo_cancellation` |
| Audio format `pcm16` vs `g711_*` | Web/mobile vs tổng đài SIP 8kHz | Không đổi format giữa phiên |
| Transcription + phrase list / custom speech | Thuật ngữ / môi trường ồn | Giống STT: phrase list cho ít từ, custom speech cho ồn |
| Voices: OpenAI / Azure standard / custom / personal | Giọng mặc định vs giọng thương hiệu | Giọng thương hiệu → Custom voice |
| Avatar / animation | Trợ lý có hình | — |

### 3.9 Sinh ảnh & video (Azure OpenAI)

| Variant | Use case thực tế | Cần nhớ |
|---|---|---|
| gpt-image `generate` | Banner, poster, minh hoạ | `quality` low/medium/high; luôn trả base64 |
| `background="transparent"` + png/webp | Logo, sticker | Nền trong suốt → png/webp |
| dall-e-3 | Ảnh phong cách vivid/natural | `n` chỉ = 1; `style` chỉ dall-e-3 |
| `images.edit` + mask | Sửa 1 vùng ảnh | Vùng **trong suốt** của mask = vẽ lại; `input_fidelity=high` giữ mặt/logo |
| Sora `videos.create` | Video ngắn mạng xã hội | `seconds` = "4"/"8"/"12"; dọc `720x1280`; job bất đồng bộ (poll) |
| `remix` | Sửa video đã tạo | Dựa trên video id cũ |

---

## 4. ⚠️ Bẫy đề thi

- Cần **toạ độ + mô tả từng vùng** → DENSE_CAPTIONS, không phải CAPTION.
- Caption tiếng Pháp → không trực tiếp; caption `en` rồi dịch bằng Translator.
- Caption lỗi vì resource ở region không hỗ trợ → tạo resource ở region hỗ trợ (hoặc dùng 3.2).
- Logo/brand → Image Analysis 3.2 Brands / Custom Vision, **không** phải OBJECTS 4.0.
- Câu ngắn ("Hello") bị nhận sai ngôn ngữ → `country_hint`.
- PHI domain chỉ che PII y tế; **trích thuốc/chẩn đoán** là Text Analytics for **Health**.
- Sentiment trên text đã che PII → phải làm **2 bước** (analyze_actions chạy trên text gốc).
- "Giữ nguyên câu gốc" = extractive; "viết lại" = abstractive; cuộc gọi CSKH = conversation summarization.
- Giữ layout Word/PDF → **Document Translation**, không phải text translation.
- Nhiều thuật ngữ ngành → Custom Translator, không phải dynamic dictionary.
- Quên `speech_recognition_language` → nhận dạng mặc định tiếng Anh (`en-US`).
- Phrase list gắn vào **recognizer**, không phải `SpeechConfig`; không cần train.
- Môi trường ồn → Custom Speech train bằng **audio** (không phải chỉ text, không phải phrase list).
- Audio không có transcript chỉ dùng để **test**, không train được.
- Diarization chỉ cho nhãn `Guest-N`; định danh người nói (Speaker Recognition) đã retire.

---

## 5. Tình huống → chọn gì

| Tình huống | Chọn |
|---|---|
| Alt-text 1 câu cho ảnh | CAPTION (+ gender neutral nếu cần) |
| Thumbnail nhiều tỉ lệ giữ chủ thể | SMART_CROPS + danh sách aspect ratio |
| Đọc chữ trên ảnh chụp, cần vị trí | READ; PDF nhiều trang → Document Intelligence |
| Che SĐT/email nhưng giữ tên sản phẩm | PII + `categories_filter` |
| Che bệnh án theo HIPAA | PII `domain_filter="phi"` |
| Lấy thuốc/liều + phủ định | Text Analytics for Health |
| Biết khía cạnh bị chê | Opinion mining |
| Top ý quan trọng nhất | Extractive, `order_by="Rank"` |
| Intent + entity (thay LUIS) | CLU |
| Router CLU + FAQ | Orchestration workflow |
| Dịch HTML, không dịch tên SP | Text type HTML + `class="notranslate"` |
| Phụ đề gia đình, xoá từ tục | Profanity `Deleted` |
| Thuật ngữ ngành khi dịch | Custom Translator + `allow_fallback=False` |
| Dịch cả thư mục Word giữ layout | Document Translation batch + glossary |
| Dịch 1 file upload, cần ngay | Single document translation |
| **STT môi trường ồn / thuật ngữ ngành (nhà máy, xe cứu thương)** | **Custom Speech train bằng audio + transcript thu tại môi trường đó** → `endpoint_id` |
| Vài tên riêng/thuật ngữ hiếm bị nghe sai | Phrase list |
| Audio sạch, từ phổ thông | Base model |
| Người nói đổi ngôn ngữ giữa chừng | Auto-detect + LanguageIdMode `Continuous` |
| Lệnh giọng nói ngắn | `recognize_once` |
| Transcript cuộc họp + ai nói | `ConversationTranscriber` |
| IVR tổng đài 8kHz | TTS MULaw/ALaw; Voice Live `g711_*` |
| Đọc SĐT/ngày đúng | SSML `say-as` |
| Giọng thương hiệu riêng | Custom Neural Voice (Pro) |
| Voice bot, khách ngập ngừng bị cắt | Voice Live semantic VAD + remove filler words |
| Voice bot loa ngoài tự nghe lại mình | Echo cancellation |
| Logo nền trong suốt | gpt-image `background="transparent"` + png |
| Video dọc cho mạng xã hội | Sora `720x1280` |

---

## 6. Lab nào học gì

| File | Chủ đề |
|---|---|
| `01_vision_visual_features_language_gender_model_version.py` | 7 visual features, gender-neutral caption, ngôn ngữ caption, region |
| `02_vision_smart_crops_aspect_ratios_and_image_input.py` | Smart crops + giới hạn ảnh đầu vào |
| `03_language_common_options_hints_stats_string_index.py` | Language hint, country hint, key phrases, linked entities, service logs |
| `04_language_pii_categories_phi_domain_redaction_policy.py` | PII: lọc category, PHI domain, kiểu che |
| `05_language_sentiment_opinion_mining_and_healthcare.py` | Sentiment + opinion mining; Text Analytics for Health |
| `06_language_summarization_extractive_vs_abstractive_options.py` | Extractive (Offset/Rank) vs abstractive |
| `07_combo_language_analyze_actions_pii_sentiment_key_phrases.py` | Nhiều action trong 1 job (`begin_analyze_actions`) |
| `08_language_clu_request_parameters.py` | CLU + orchestration |
| `09_translator_sdk_targets_profanity_script_tone.py` | Text translation: profanity, HTML, transliterate, custom/LLM, tone |
| `10_combo_translator_v3_html_profanity_alignment_dictionary.py` | REST v3: alignment, dynamic dictionary, detect, dictionary lookup |
| `11_translator_document_batch_glossary_vs_single_document.py` | Document translation batch + glossary vs single |
| `12_combo_speech_stt_auto_language_detailed_profanity_timestamps.py` | STT: once vs continuous, auto-detect ngôn ngữ, detailed, profanity, timestamps |
| `13_speech_noisy_environment_base_vs_custom_model_vs_phrase_list.py` | Base vs phrase list vs Custom Speech trên audio ồn |
| `14_speech_conversation_transcription_diarization.py` | Diarization với `ConversationTranscriber` |
| `15_speech_tts_output_formats_voices_ssml_elements.py` | TTS: output format theo kênh, voices, SSML |
| `16_voice_live_session_turn_detection_noise_echo_voice.py` | Voice Live: turn detection, noise, echo, voice |
| `17_generation_image_and_video_options.py` | Sinh/sửa ảnh, sinh video |

Biến `.env` cho từng lab: xem `.env.example`.
