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
