"""
====================================================================
LAB 07/04 · CLU (intent/entity) + Summarization (extractive & abstractive)
--------------------------------------------------------------------
Dịch vụ      : Azure AI Language (CLU + Text Analytics summarization)
Biến .env    : LANGUAGE_ENDPOINT, LANGUAGE_API_KEY, CLU_PROJECT_NAME, CLU_DEPLOYMENT_NAME
SDK tiền nhiệm: LUIS -> CLU (Conversational Language Understanding).
Chạy         : uv run 07_vision_language_and_speech/04_language_clu_intent_and_summarization.py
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

# ── SDK ─────────────────────────────────────────────────────────
# ConversationAnalysisClient: gọi mô hình CLU (intent + entity).
from azure.ai.language.conversations import ConversationAnalysisClient
# TextAnalyticsClient: tóm tắt văn bản (extractive/abstractive).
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
    cfg = require_env(
        "LANGUAGE_ENDPOINT", "LANGUAGE_API_KEY",
        "CLU_PROJECT_NAME", "CLU_DEPLOYMENT_NAME",
    )
    credential = AzureKeyCredential(cfg["LANGUAGE_API_KEY"])
    # ── Alternative KEYLESS (Entra ID, khuyến nghị production) — thay cho AzureKeyCredential ──
    #   from azure.identity import DefaultAzureCredential
    #   credential = DefaultAzureCredential()
    #   clu = ConversationAnalysisClient(cfg["LANGUAGE_ENDPOINT"], credential)
    #   ta = TextAnalyticsClient(cfg["LANGUAGE_ENDPOINT"], credential)
    #   (keyless chạy được khi principal có đúng RBAC data-plane role cho service này —
    #    vd Cognitive Services User trên resource Language; xem lab 00/04)

    # 1) CLU: phân tích intent + entity của 1 câu người dùng
    clu = ConversationAnalysisClient(cfg["LANGUAGE_ENDPOINT"], credential)
    result = clu.analyze_conversation(task={
        "kind": "Conversation",
        "analysisInput": {"conversationItem": {
            "id": "1", "participantId": "user", "text": "Đặt vé bay đi Đà Nẵng ngày mai",
        }},
        "parameters": {
            "projectName": cfg["CLU_PROJECT_NAME"],
            "deploymentName": cfg["CLU_DEPLOYMENT_NAME"],
        },
    })
    prediction = result["result"]["prediction"]
    # topIntent kèm điểm tin cậy của intent đó; mỗi entity cũng có confidenceScore.
    top_intent = prediction["topIntent"]
    intent_scores = {intent["category"]: intent["confidenceScore"] for intent in prediction["intents"]}
    print(f"Top intent: {top_intent} (conf={intent_scores.get(top_intent):.2f})")
    for entity in prediction["entities"]:
        print(f"  entity: {entity['category']} = '{entity['text']}' (conf={entity['confidenceScore']:.2f})")

    # 2) Summarization: 2 kiểu (extractive = trích câu, abstractive = viết lại)
    ta = TextAnalyticsClient(cfg["LANGUAGE_ENDPOINT"], credential)
    docs = ["Azure AI Language cung cấp NER, PII, phân tích cảm xúc, tóm tắt và CLU. "
            "Nó giúp xây dựng ứng dụng hiểu ngôn ngữ tự nhiên nhanh chóng."]

    # Extractive: chọn NGUYÊN các câu quan trọng (mỗi câu có rank_score).
    for doc in ta.begin_extract_summary(docs).result():
        if doc.is_error:   # mỗi document trong batch có thể lỗi riêng
            print(f"\nExtractive [lỗi] {doc.error.code}: {doc.error.message}")
            continue
        print("\nExtractive:", " ".join(sentence.text for sentence in doc.sentences))

    # Abstractive: VIẾT LẠI ngắn gọn bằng từ mới (doc.summaries).
    for doc in ta.begin_abstract_summary(docs).result():
        if doc.is_error:
            print(f"Abstractive [lỗi] {doc.error.code}: {doc.error.message}")
            continue
        print("Abstractive:", " ".join(summary.text for summary in doc.summaries))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/04_language_clu_intent_and_summarization.py
# Top intent: BookFlight (conf=0.96)
#   entity: Destination = 'Đà Nẵng' (conf=0.98)
#   entity: TravelDate = 'ngày mai' (conf=0.95)
#
# Extractive: Azure AI Language cung cấp NER, PII, phân tích cảm xúc, tóm tắt và CLU. Nó giúp xây dựng ứng dụng hiểu ngôn ngữ tự nhiên nhanh chóng.
# Abstractive: Azure AI Language provides NER, PII detection, sentiment analysis, summarization and CLU to help build natural language applications quickly.
#
# ── Dữ liệu thô (rút gọn) ──
# {"result": {"prediction": {
#   "topIntent": "BookFlight", "projectKind": "Conversation",
#   "intents": [{"category": "BookFlight", "confidenceScore": 0.9642},
#               {"category": "CancelFlight", "confidenceScore": 0.0213},
#               {"category": "None", "confidenceScore": 0.0145}],
#   "entities": [{"category": "Destination", "text": "Đà Nẵng", "offset": 14, "length": 7, "confidenceScore": 0.98},
#                {"category": "TravelDate", "text": "ngày mai", "offset": 22, "length": 8, "confidenceScore": 0.95}]}}}
#
# ── Đọc output ──
# - BookFlight, Destination, TravelDate do bạn tự đặt khi train CLU; project của bạn sẽ ra tên khác.
# - Bài chỉ có 2 câu nên extractive (mặc định tối đa 3 câu) có thể lấy nguyên cả 2. Abstractive thì viết lại bằng lời mới.
# - Lab không truyền language nên SDK gửi 'en' cho văn bản tiếng Việt: bản tóm tắt có thể ra tiếng Anh hoặc kém chất lượng.

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Tạo project CLU (intent/entity) + summarization trên Language Studio / New Foundry.
#
# Trước tiên: Language Studio tại language.cognitive.azure.com — các tính năng đã có đầy đủ trong New
# Foundry; Language Studio sẽ migrate sang Foundry 20/03/2027.
#
# Mục tiêu: Vòng đời CLU: build schema → label → train → deploy; + thử summarization.
#
# Chuẩn bị:
#   - Foundry resource + project (CLU cần Foundry resource).
#   - Dữ liệu utterance mẫu.
#
# Các bước trên Portal:
#   1. Tạo CLU project
#      Language Studio/Foundry → Conversational Language Understanding → Create project.
#   2. Build schema + label
#      Định nghĩa intent + entity → gán nhãn các utterance mẫu.
#   3. Train + deploy
#      Train model → xem evaluation → Deploy.
#   4. Test + Summarization
#      Test prediction; thử Summarization (extractive/abstractive).
#
# Nghiệm thu: Model CLU deploy được + trả top intent/entity.
#
# Lưu ý thi: CLU thay LUIS; vòng đời schema→label→train→deploy→predict. 2 kiểu summarization. CLU
# retire 31/03/2029.
#
# Tham khảo:
#   - CLU quickstart
#     https://learn.microsoft.com/azure/ai-services/language-service/conversational-language-understanding/quickstart
#   - Language Studio → Foundry migration
#     https://learn.microsoft.com/azure/ai-services/language-service/migration-studio-to-foundry
