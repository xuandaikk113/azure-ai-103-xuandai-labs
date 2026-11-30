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
