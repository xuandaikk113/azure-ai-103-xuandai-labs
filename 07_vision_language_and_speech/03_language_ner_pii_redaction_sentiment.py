"""
====================================================================
LAB 07/03 · Language: NER + PII redaction + Sentiment (opinion mining)
--------------------------------------------------------------------
Dịch vụ      : Azure AI Language (Text Analytics)
Biến .env    : LANGUAGE_ENDPOINT, LANGUAGE_API_KEY
SDK tiền nhiệm: azure-cognitiveservices-language-textanalytics (cũ) -> azure-ai-textanalytics.
Chạy         : uv run 07_vision_language_and_speech/03_language_ner_pii_redaction_sentiment.py
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
from azure.core.credentials import AzureKeyCredential

# ── SDK Text Analytics ──────────────────────────────────────────
from azure.ai.textanalytics import TextAnalyticsClient


def require_env(*names: str) -> dict:
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        (values.__setitem__(name, value) if value else missing.append(name))
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


def main() -> None:
    cfg = require_env("LANGUAGE_ENDPOINT", "LANGUAGE_API_KEY")
    client = TextAnalyticsClient(cfg["LANGUAGE_ENDPOINT"], AzureKeyCredential(cfg["LANGUAGE_API_KEY"]))
    # ── Alternative KEYLESS (Entra ID, khuyến nghị production) — thay cho AzureKeyCredential ──
    #   from azure.identity import DefaultAzureCredential
    #   client = TextAnalyticsClient(cfg["LANGUAGE_ENDPOINT"], DefaultAzureCredential())
    #   (keyless chạy được khi principal có đúng RBAC data-plane role cho service này —
    #    vd Cognitive Services User trên resource Language; xem lab 00/04)

    docs = ["Ông Nam gọi số 0901234567, email nam@example.com, dịch vụ rất tuyệt vời."]
    # language: nên truyền RÕ RÀNG mã ngôn ngữ. Mặc định SDK coi là 'en' -> với tiếng Việt
    # (nhất là PII và sentiment) dễ lỗi "không hỗ trợ" hoặc kết quả sai. Đặt 'vi' cho chắc.
    language = "vi"

    # 1) NER: nhận diện thực thể (người, địa điểm, tổ chức...)
    print("== NER ==")
    for doc in client.recognize_entities(docs, language=language):
        if doc.is_error:   # mỗi document trong batch có thể lỗi RIÊNG -> phải kiểm tra trước khi đọc
            print(f"  [lỗi] {doc.error.code}: {doc.error.message}")
            continue
        for entity in doc.entities:
            print(f"  - {entity.text} ({entity.category})")

    # 2) PII: phát hiện + CHE thông tin nhạy cảm; redacted_text đã bị che
    print("\n== PII redaction ==")
    for doc in client.recognize_pii_entities(docs, language=language):
        if doc.is_error:
            print(f"  [lỗi] {doc.error.code}: {doc.error.message}")
            continue
        print("  Redacted:", doc.redacted_text)

    # 3) Sentiment + opinion mining (cảm xúc theo câu + khía cạnh)
    print("\n== Sentiment ==")
    for doc in client.analyze_sentiment(docs, language=language, show_opinion_mining=True):   # show_opinion_mining: mặc định False
        if doc.is_error:
            print(f"  [lỗi] {doc.error.code}: {doc.error.message}")
            continue
        print(f"  Tổng thể: {doc.sentiment}")
        for sentence in doc.sentences:
            print(f"    câu: {sentence.sentiment} ({sentence.text})")
            # Opinion mining: mỗi 'opinion' gồm target (khía cạnh được nói tới) + assessments (các từ đánh giá).
            # Lưu ý: SDK 5.x dùng .target/.assessments (bản preview cũ là .aspect/.opinions).
            for opinion in sentence.mined_opinions:
                print(f"      • khía cạnh '{opinion.target.text}' -> {opinion.target.sentiment}")
                for assessment in opinion.assessments:
                    print(f"          đánh giá: '{assessment.text}' ({assessment.sentiment})")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/03_language_ner_pii_redaction_sentiment.py
# == NER ==
#   - Nam (Person)
#   - 0901234567 (PhoneNumber)
#   - nam@example.com (Email)
#
# == PII redaction ==
#   Redacted: Ông *** gọi số **********, email ***************, dịch vụ rất tuyệt vời.
#
# == Sentiment ==
#   Tổng thể: positive
#     câu: positive (Ông Nam gọi số 0901234567, email nam@example.com, dịch vụ rất tuyệt vời.)
#       • khía cạnh 'dịch vụ' -> positive
#           đánh giá: 'tuyệt vời' (positive)
#
# ── Đọc output ──
# - NER chỉ gọi tên loại (Person, Email...). PII thì che: mỗi ký tự thành một dấu '*', nên độ dài câu không đổi.
# - sentiment của câu là positive / neutral / negative; cả văn bản có thêm 'mixed'.
# - Opinion mining cho biết khen/chê cái gì: 'dịch vụ' là khía cạnh (target), 'tuyệt vời' là lời đánh giá (assessment).

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Thử NER, ẩn PII, sentiment trên Language Studio / New Foundry.
#
# Trước tiên: Language Studio tại language.cognitive.azure.com — các tính năng đã có đầy đủ trong New
# Foundry; Language Studio sẽ migrate sang Foundry 20/03/2027.
#
# Mục tiêu: Thử nhận diện thực thể, che PII, phân tích cảm xúc (opinion mining).
#
# Chuẩn bị:
#   - 1 Language / Foundry resource.
#
# Các bước trên Portal:
#   1. Mở Language Studio
#      language.cognitive.azure.com (hoặc New Foundry) → chọn resource.
#   2. Chọn tính năng
#      'Extract PII', 'Recognize entities (NER)', 'Analyze sentiment'.
#   3. Nhập văn bản
#      Dán text → Run → xem entities / redacted text / sentiment + opinion.
#
# Nghiệm thu: Entities + redacted text + sentiment hiển thị.
#
# Lưu ý thi: PII trả text đã che; sentiment theo câu + opinion mining.
#
# Tham khảo:
#   - Language Studio → Foundry migration
#     https://learn.microsoft.com/azure/ai-services/language-service/migration-studio-to-foundry
