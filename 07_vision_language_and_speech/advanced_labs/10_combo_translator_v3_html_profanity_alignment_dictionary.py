"""
====================================================================
LAB 07/ADV-10 · COMBO Translator REST v3.0: textType=html + profanityAction/Marker
                + includeAlignment + includeSentenceLength + suggestedFrom + category
                + toScript + dynamic dictionary + /detect + /breaksentence + /dictionary/lookup
--------------------------------------------------------------------
Dịch vụ       : Azure AI Translator - Text translation REST API v3.0
Biến .env     : TRANSLATOR_ENDPOINT (global: https://api.cognitive.microsofttranslator.com/),
                TRANSLATOR_API_KEY, TRANSLATOR_REGION
                (tuỳ chọn) TRANSLATOR_CUSTOM_CATEGORY_ID
SDK tiền nhiệm: Translator v2 (Bing/Microsoft Translator API, XML) -> v3.0 REST (JSON).
Chạy          : uv run 07_vision_language_and_speech/advanced_labs/10_combo_translator_v3_html_profanity_alignment_dictionary.py
====================================================================
Vì sao REST? SDK azure-ai-translation-text 2.0 trỏ API 2026-06-06 và đã BỎ các tham số v3.0 mà
đề thi vẫn hay hỏi (includeAlignment, includeSentenceLength, suggestedFrom, category, dictionary
lookup, breaksentence). v3.0 vẫn đang chạy (Microsoft Learn cập nhật 2026) -> gọi bằng urllib (stdlib).
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường
import sys                      # thoát chương trình khi thiếu cấu hình
import json                     # dựng/đọc body JSON
import uuid                     # X-ClientTraceId để truy vết request khi cần support
import urllib.parse             # dựng query string (tham số lặp 'to' nhiều lần)
import urllib.request           # gọi REST — không thêm dependency
import urllib.error             # bắt lỗi HTTP

# Windows: console mặc định cp1252 không in được tiếng Việt -> ép stdout sang UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp file .env vào os.environ.
from dotenv import load_dotenv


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


def call_translator(config: dict, path: str, query: list, texts: list) -> list:
    """POST tới Translator v3.0. query là list (key, value) để lặp được 'to'."""
    query_string = urllib.parse.urlencode([("api-version", "3.0")] + query)
    url = f"{config['TRANSLATOR_ENDPOINT'].rstrip('/')}{path}?{query_string}"
    request = urllib.request.Request(
        url,
        data=json.dumps([{"Text": text} for text in texts]).encode("utf-8"),
        headers={
            "Ocp-Apim-Subscription-Key": config["TRANSLATOR_API_KEY"],
            "Ocp-Apim-Subscription-Region": config["TRANSLATOR_REGION"],   # bắt buộc với resource regional
            "Content-Type": "application/json; charset=UTF-8",
            "X-ClientTraceId": str(uuid.uuid4()),
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read())


def main() -> None:
    config = require_env("TRANSLATOR_ENDPOINT", "TRANSLATOR_API_KEY", "TRANSLATOR_REGION")
    if "cognitiveservices" in config["TRANSLATOR_ENDPOINT"]:
        print("⚠ Lab này dùng endpoint GLOBAL (api.cognitive.microsofttranslator.com) cho đường dẫn /translate.")

    # ── COMBO 1: trang web bán hàng (HTML) dịch sang 2 ngôn ngữ ──
    #   textType=html          : giữ tag, bỏ qua class="notranslate".
    #   profanityAction=Marked + profanityMarker=Tag : review của khách có từ tục -> bọc <profanity> để UI tự xử lý.
    #   includeSentenceLength  : trả độ dài từng câu nguồn/đích (srcSentLen/transSentLen) -> căn phụ đề/chia dòng.
    #   to (lặp)               : nhiều ngôn ngữ đích trong 1 request.
    #   ⚠ includeAlignment KHÔNG hỗ trợ khi textType=html -> tách sang COMBO 2.
    print("== COMBO 1: html + profanity Tag + includeSentenceLength + 2 đích ==")
    html_review = ('<div class="notranslate">Contoso X1</div>'
                   '<p>This damn phone is great. The battery lasts two days.</p>')
    try:
        results = call_translator(config, "/translate", [
            ("from", "en"), ("to", "vi"), ("to", "fr"),
            ("textType", "html"),
            ("profanityAction", "Marked"), ("profanityMarker", "Tag"),
            ("includeSentenceLength", "true"),
        ], [html_review])
        for translation in results[0]["translations"]:
            print(f"  [{translation['to']}] {translation['text']}")
            print(f"        sentLen={translation.get('sentLen')}")
    except urllib.error.HTTPError as error:
        print(f"  LỖI HTTP {error.code}: {error.read()[:300]!r}")

    # ── COMBO 2: phụ đề song ngữ (plain) ────────────────────────
    #   includeAlignment=true : ánh xạ vị trí từ nguồn->đích 'srcStart:srcEnd-tgtStart:tgtEnd' -> tô sáng từ tương ứng
    #                           khi hover (chỉ 1 số cặp ngôn ngữ, chủ yếu có tiếng Anh; không dùng với html).
    #   suggestedFrom=en      : KHÔNG truyền 'from' (để auto-detect), nhưng nếu detect thất bại thì coi là 'en'.
    #   toScript=Latn         : kèm bản phiên âm Latinh (transliteration) của bản dịch tiếng Nhật.
    #   profanityAction=Deleted: phụ đề cho trẻ em.
    print("\n== COMBO 2: plain + includeAlignment + suggestedFrom + toScript + profanity Deleted ==")
    try:
        results = call_translator(config, "/translate", [
            ("to", "ja"), ("suggestedFrom", "en"), ("toScript", "Latn"),
            ("includeAlignment", "true"), ("profanityAction", "Deleted"),
        ], ["The damn answer lies in machine translation."])
        result = results[0]
        print(f"  detectedLanguage={result.get('detectedLanguage')}")
        for translation in result["translations"]:
            print(f"  [{translation['to']}] {translation['text']}")
            print(f"        transliteration={translation.get('transliteration')}")
            print(f"        alignment={translation.get('alignment')}")
    except urllib.error.HTTPError as error:
        print(f"  LỖI HTTP {error.code}: {error.read()[:300]!r}")

    # ── COMBO 3: thuật ngữ thương hiệu ──────────────────────────
    #   Dynamic dictionary <mstrans:dictionary translation="..">..</mstrans:dictionary>: ép dịch 1 cụm cố định
    #     (tên riêng/sản phẩm). BẮT BUỘC có 'from' (không auto-detect); phân biệt hoa thường.
    #   category=<Custom Translator category id>: dùng model NMT tự train theo ngành (mặc định 'general').
    #   allowFallback=false: không có model custom cho cặp ngôn ngữ -> lỗi 400 thay vì âm thầm dùng general.
    #   (Nhiều thuật ngữ/ngữ cảnh -> Custom Translator tốt hơn dynamic dictionary.)
    print("\n== COMBO 3: dynamic dictionary (+ category nếu có) ==")
    query = [("from", "en"), ("to", "vi")]
    custom_category = os.getenv("TRANSLATOR_CUSTOM_CATEGORY_ID")
    if custom_category:
        query += [("category", custom_category), ("allowFallback", "false")]
    try:
        results = call_translator(config, "/translate", query, [
            'Install <mstrans:dictionary translation="Contoso Cloud Shield">Contoso Cloud Shield</mstrans:dictionary> on every server.'
        ])
        print(f"  {results[0]['translations'][0]['text']}  (category={'custom' if custom_category else 'general'})")
    except urllib.error.HTTPError as error:
        print(f"  LỖI HTTP {error.code}: {error.read()[:300]!r}")

    # ── Các API v3.0 khác (đề hay hỏi "dùng operation nào") ──────
    #   /detect          : chỉ nhận diện ngôn ngữ (+ isTranslationSupported, alternatives).
    #   /breaksentence   : tách câu, trả sentLen (không dịch).
    #   /dictionary/lookup: từ điển song ngữ — các nghĩa thay thế của 1 TỪ (posTag, confidence, backTranslations).
    #   /dictionary/examples: câu ví dụ cho 1 cặp (từ nguồn, bản dịch) lấy từ lookup.
    print("\n== /detect, /breaksentence, /dictionary/lookup ==")
    try:
        detected = call_translator(config, "/detect", [], ["Bonjour tout le monde"])[0]
        print(f"  detect: {detected['language']} score={detected['score']} isTranslationSupported={detected['isTranslationSupported']}")
        sentences = call_translator(config, "/breaksentence", [("language", "en")], ["Hello there. How are you? Fine."])[0]
        print(f"  breaksentence sentLen={sentences['sentLen']}")
        lookup = call_translator(config, "/dictionary/lookup", [("from", "en"), ("to", "vi")], ["bank"])[0]
        print("  dictionary/lookup 'bank': " + ", ".join(
            f"{item['displayTarget']}({item['posTag']}, {item['confidence']:.2f})" for item in lookup["translations"][:5]))
    except urllib.error.HTTPError as error:
        print(f"  LỖI HTTP {error.code}: {error.read()[:300]!r}")


if __name__ == "__main__":
    # Bắt lỗi để khi học thấy thông báo thân thiện thay vì traceback dài.
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")
