"""
====================================================================
LAB 07/ADV-03 · Language: tham số CHUNG của mọi hàm Text Analytics
                (language / country_hint / default_*, show_stats, model_version,
                 string_index_type, disable_service_logs) + detect_language,
                 key phrases, linked entities
--------------------------------------------------------------------
Dịch vụ       : Azure AI Language (Text Analytics API 2023-04-01, SDK 5.4.0)
Biến .env     : LANGUAGE_ENDPOINT, LANGUAGE_API_KEY
SDK tiền nhiệm: azure-cognitiveservices-language-textanalytics (Text Analytics v2/v3.0)
                -> azure-ai-textanalytics 5.x (Azure AI Language).
Chạy          : uv run 07_vision_language_and_speech/advanced_labs/03_language_common_options_hints_stats_string_index.py
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường
import sys                      # thoát chương trình khi thiếu cấu hình

# Windows: console mặc định cp1252 không in được tiếng Việt -> ép stdout sang UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp file .env vào os.environ.
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
# azure-core: AzureKeyCredential (API key) + HttpResponseError (lỗi HTTP).
from azure.core.credentials import AzureKeyCredential
from azure.core.exceptions import HttpResponseError

# ── SDK Azure AI Language ───────────────────────────────────────
# azure-ai-textanalytics: TextAnalyticsClient (tiền nhiệm: TextAnalyticsClient của
# azure-cognitiveservices-language-textanalytics, API v2/v3.0).
# DetectLanguageInput / TextDocumentInput: input dạng object để đặt hint RIÊNG cho từng document.
from azure.ai.textanalytics import TextAnalyticsClient, DetectLanguageInput, TextDocumentInput


def require_env(*names: str) -> dict:
    """Nạp .env rồi đọc các biến BẮT BUỘC; thiếu biến nào thì báo rõ và thoát."""
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        (values.__setitem__(name, value) if value else missing.append(name))
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


def main() -> None:
    config = require_env("LANGUAGE_ENDPOINT", "LANGUAGE_API_KEY")
    # default_language / default_country_hint: giá trị mặc định cho MỌI call của client này.
    #   - SDK mặc định default_language='en', default_country_hint='US'.
    #   - Đặt ở client khi cả app xử lý 1 thị trường (vd app CSKH Việt Nam -> 'vi' / 'VN').
    # api_version: '2023-04-01' (mặc định, mới nhất của SDK 5.4) | '2022-05-01' | 'v3.1' | 'v3.0'.
    #   Hạ về 'v3.0' -> các tham số string_index_type/disable_service_logs/show_opinion_mining không dùng được.
    client = TextAnalyticsClient(
        config["LANGUAGE_ENDPOINT"],
        AzureKeyCredential(config["LANGUAGE_API_KEY"]),
        default_language="vi",
        default_country_hint="VN",
    )

    # ── 1) detect_language + country_hint ───────────────────────
    # Câu ngắn/mơ hồ ("Hello", tên riêng) dễ đoán sai -> country_hint giúp phân xử.
    #   country_hint='US' (mặc định SDK) | mã quốc gia ISO 3166 (vd 'VN','FR') | 'none' = TẮT hint.
    # ⚠ Bẫy: detect_language KHÔNG có tham số 'language' (vì chính nó đi đoán ngôn ngữ).
    print("== 1) detect_language + country_hint ==")
    ambiguous_text = ["Ciao"]   # tiếng Ý, nhưng ở vài nơi cũng dùng như lời chào chung
    for country_hint in ("US", "IT", "none"):
        for document in client.detect_language(ambiguous_text, country_hint=country_hint):
            if not document.is_error:
                language = document.primary_language
                print(f"  country_hint={country_hint:<4} -> {language.name} ({language.iso6391_name}) score={language.confidence_score:.2f}")
    # Hint RIÊNG từng document: dùng DetectLanguageInput (ưu tiên hơn hint cấp batch).
    per_document_inputs = [
        DetectLanguageInput(id="vn-shop", text="Giao hàng nhanh", country_hint="VN"),
        DetectLanguageInput(id="fr-shop", text="Livraison rapide", country_hint="FR"),
    ]
    for document in client.detect_language(per_document_inputs):
        if not document.is_error:
            print(f"  [{document.id}] -> {document.primary_language.iso6391_name}")

    # ── 2) language riêng từng document (batch đa ngôn ngữ) ──────
    # Batch có tiếng Việt + tiếng Anh -> TextDocumentInput(language=...) cho từng document.
    print("\n== 2) extract_key_phrases + recognize_linked_entities, language theo document ==")
    mixed_documents = [
        TextDocumentInput(id="1", text="Microsoft Foundry giúp xây dựng agent AI trên Azure.", language="vi"),
        TextDocumentInput(id="2", text="Satya Nadella announced new Azure AI features in Seattle.", language="en"),
    ]
    for document in client.extract_key_phrases(mixed_documents):
        if not document.is_error:
            print(f"  key phrases [{document.id}]: {document.key_phrases}")
    # Linked entities = NER + liên kết tới Wikipedia (url, data_source) -> phân biệt "Mars" hành tinh vs thanh kẹo.
    for document in client.recognize_linked_entities(mixed_documents):
        if document.is_error:
            print(f"  linked [{document.id}] lỗi: {document.error.code} (vd ngôn ngữ chưa hỗ trợ entity linking)")
            continue
        for entity in document.entities:
            print(f"  linked [{document.id}]: {entity.name} -> {entity.url}")

    # ── 3) show_stats ───────────────────────────────────────────
    # True -> trả thống kê: số ký tự, số transaction tính tiền, số doc hợp lệ/lỗi.
    # Dùng khi cần ƯỚC LƯỢNG CHI PHÍ hoặc debug batch lớn. Mặc định False.
    print("\n== 3) show_stats ==")
    # Thống kê CẤP BATCH + model_version thật nằm trên raw response -> lấy qua raw_response_hook.
    def print_batch_statistics(response) -> None:
        print(f"  batch statistics: {getattr(response, 'statistics', None)} | model_version={getattr(response, 'model_version', None)}")

    results = client.recognize_entities(
        ["Hà Nội là thủ đô của Việt Nam."], show_stats=True, raw_response_hook=print_batch_statistics,
    )
    print(f"  document statistics: {results[0].statistics}")

    # ── 4) string_index_type với emoji ──────────────────────────
    # offset/length của entity tính theo đơn vị nào?
    #   'UnicodeCodePoint' (mặc định Python SDK) -> khớp len()/slice của str Python.
    #   'Utf16CodeUnit'  -> khớp JavaScript/.NET/Java (emoji = 2 đơn vị).
    #   'TextElement_v8' -> grapheme cluster (emoji ghép 👨‍👩‍👧 = 1 phần tử) — UI hiển thị con trỏ.
    # Chọn SAI -> highlight lệch vị trí khi text có emoji/ký tự ngoài BMP.
    print("\n== 4) string_index_type (text có emoji) ==")
    emoji_text = ["👨‍👩‍👧 Gia đình tôi sống ở Đà Nẵng."]
    for string_index_type in ("UnicodeCodePoint", "Utf16CodeUnit", "TextElement_v8"):
        for document in client.recognize_entities(emoji_text, string_index_type=string_index_type):
            if not document.is_error:
                for entity in document.entities:
                    python_slice = emoji_text[0][entity.offset: entity.offset + entity.length]
                    print(f"  {string_index_type:<16} '{entity.text}' offset={entity.offset} "
                          f"-> slice Python='{python_slice}' {'(khớp)' if python_slice == entity.text else '(LỆCH với str Python)'}")

    # ── 5) model_version ────────────────────────────────────────
    # 'latest' (mặc định) | ngày cụ thể (vd '2023-09-01'). Ghim version để kết quả không đổi khi
    # Microsoft cập nhật model (audit, so sánh A/B). Version không tồn tại -> document lỗi.
    print("\n== 5) model_version ==")
    for model_version in ("latest", "1999-01-01"):
        try:
            results = client.recognize_entities(["Azure"], model_version=model_version)
            print(f"  model_version={model_version}: "
                  + (f"lỗi doc: {results[0].error.code}" if results[0].is_error else "OK"))
        except HttpResponseError as error:
            print(f"  model_version={model_version}: LỖI {error.message}")

    # ── 6) disable_service_logs ─────────────────────────────────
    # True -> Microsoft KHÔNG lưu log text input (kể cả cho troubleshooting) — yêu cầu tuân thủ/bảo mật.
    # Mặc định: False cho hầu hết hàm, NHƯNG = True sẵn cho recognize_pii_entities và
    # begin_analyze_healthcare_entities (dữ liệu nhạy cảm).
    print("\n== 6) disable_service_logs ==")
    results = client.analyze_sentiment(["Dữ liệu nội bộ bí mật."], disable_service_logs=True)
    print(f"  sentiment (không log phía service): {results[0].sentiment if not results[0].is_error else results[0].error.code}")


if __name__ == "__main__":
    # Bắt lỗi để khi học thấy thông báo thân thiện thay vì traceback dài.
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/advanced_labs/03_language_common_options_hints_stats_string_index.py
# == 1) detect_language + country_hint ==
#   country_hint=US   -> Italian (it) score=0.82
#   country_hint=IT   -> Italian (it) score=1.00
#   country_hint=none -> Italian (it) score=0.85
#   [vn-shop] -> vi
#   [fr-shop] -> fr
#
# == 2) extract_key_phrases + recognize_linked_entities, language theo document ==
#   key phrases [1]: ['Microsoft Foundry', 'agent AI', 'Azure']
#   key phrases [2]: ['Satya Nadella', 'new Azure AI features', 'Seattle']
#   linked [1] lỗi: UnsupportedLanguageCode (vd ngôn ngữ chưa hỗ trợ entity linking)
#   linked [2]: Satya Nadella -> https://en.wikipedia.org/wiki/Satya_Nadella
#   linked [2]: Microsoft Azure -> https://en.wikipedia.org/wiki/Microsoft_Azure
#   linked [2]: Seattle -> https://en.wikipedia.org/wiki/Seattle
#
# == 3) show_stats ==
#   batch statistics: {'document_count': 1, 'valid_document_count': 1, 'erroneous_document_count': 0, 'transaction_count': 1} | model_version=2023-09-01
#   document statistics: {'character_count': 30, 'transaction_count': 1}
#
# == 4) string_index_type (text có emoji) ==
#   batch statistics: None | model_version=2023-09-01
#   UnicodeCodePoint 'Đà Nẵng' offset=26 -> slice Python='Đà Nẵng' (khớp)
#   batch statistics: None | model_version=2023-09-01
#   Utf16CodeUnit    'Đà Nẵng' offset=29 -> slice Python='Nẵng.' (LỆCH với str Python)
#   batch statistics: None | model_version=2023-09-01
#   TextElement_v8   'Đà Nẵng' offset=22 -> slice Python='g ở Đà ' (LỆCH với str Python)
#
# == 5) model_version ==
#   batch statistics: None | model_version=2023-09-01
#   model_version=latest: OK
#   batch statistics: None | model_version=None
#   model_version=1999-01-01: LỖI (InvalidParameterValue) Job task parameter value 1999-01-01 is not supported for model-version parameter for job task type EntityRecognition. Supported values latest,2021-01-15,2021-06-01,2023-09-01.
# Code: InvalidParameterValue
# Message: Job task parameter value 1999-01-01 is not supported for model-version parameter for job task type EntityRecognition. Supported values latest,2021-01-15,2021-06-01,2023-09-01.
#
# == 6) disable_service_logs ==
#   batch statistics: None | model_version=2023-09-01
#   sentiment (không log phía service): neutral
#
# ── Đọc output ──
# - Emoji gia đình = 5 code point, 8 đơn vị UTF-16, 1 ký tự nhìn thấy. Vì vậy cùng 'Đà Nẵng' mà offset là 26, 29 hoặc 22. Chỉ UnicodeCodePoint (26) khớp Python.
# - show_stats: transaction là đơn vị tính tiền. 1 transaction = tối đa 1000 ký tự của 1 văn bản; câu 30 ký tự vẫn tính 1.
# - Phần 4-6 vẫn in 'batch statistics: None': SDK giữ lại raw_response_hook cho mọi lần gọi sau. None vì các lần đó không bật show_stats.
# - Phần 2: văn bản tiếng Việt bị lỗi riêng, văn bản tiếng Anh trong cùng batch vẫn chạy.
