"""
====================================================================
LAB 07/ADV-07 · COMBO: begin_analyze_actions — 1 job chạy NHIỀU action trên CÙNG batch:
                PII (che SĐT/email) + Sentiment (opinion mining) + Key phrases
                + Entities + Extractive summary
--------------------------------------------------------------------
Dịch vụ       : Azure AI Language (analyze-text jobs, LRO)
Biến .env     : LANGUAGE_ENDPOINT, LANGUAGE_API_KEY
SDK tiền nhiệm: azure-cognitiveservices-language-textanalytics (phải gọi từng API riêng)
                -> azure-ai-textanalytics 5.x begin_analyze_actions (gộp nhiều task 1 job).
Chạy          : uv run 07_vision_language_and_speech/advanced_labs/07_combo_language_analyze_actions_pii_sentiment_key_phrases.py
====================================================================
Tình huống: pipeline xử lý ticket CSKH — mỗi ticket cần (1) che PII trước khi lưu, (2) biết
khách chê khía cạnh nào, (3) rút từ khoá để route, (4) tóm tắt cho agent. Gọi 4 API riêng
= 4 round-trip; begin_analyze_actions = 1 job bất đồng bộ.

Quy tắc kết quả: poller.result() trả, cho MỖI document, 1 LIST kết quả theo ĐÚNG THỨ TỰ list actions.
Tham số riêng của từng action (categories_filter, show_opinion_mining, max_sentence_count...) đặt trong
object *Action; tham số chung (language, show_stats, display_name, polling_interval) đặt ở begin_analyze_actions.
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
# azure-core: AzureKeyCredential (API key).
from azure.core.credentials import AzureKeyCredential

# ── SDK Azure AI Language ───────────────────────────────────────
# azure-ai-textanalytics (tiền nhiệm: azure-cognitiveservices-language-textanalytics).
# Các *Action: mô tả 1 task trong job. Có 11 loại: RecognizeEntities, RecognizeLinkedEntities,
# RecognizePiiEntities, ExtractKeyPhrases, AnalyzeSentiment, RecognizeCustomEntities,
# SingleLabelClassify, MultiLabelClassify, AnalyzeHealthcareEntities, ExtractiveSummary, AbstractiveSummary.
from azure.ai.textanalytics import (
    TextAnalyticsClient,
    RecognizePiiEntitiesAction,
    AnalyzeSentimentAction,
    ExtractKeyPhrasesAction,
    RecognizeEntitiesAction,
    ExtractiveSummaryAction,
    PiiEntityCategory,
)

TICKETS = [
    "Hi, I'm Linda Chen. My order #5521 arrived late and the box was damaged. "
    "The delivery driver was polite, but customer support never answered my email linda@contoso.com. "
    "Please call me back at 206-555-0147.",
    "The new app update is fantastic. Checkout is much faster now, but the search is still slow.",
]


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
    client = TextAnalyticsClient(config["LANGUAGE_ENDPOINT"], AzureKeyCredential(config["LANGUAGE_API_KEY"]))

    actions = [
        # [0] PII: chỉ che liên hệ (SĐT + email + tên), giữ số đơn hàng để CSKH tra cứu.
        RecognizePiiEntitiesAction(
            categories_filter=[PiiEntityCategory.PHONE_NUMBER, PiiEntityCategory.EMAIL, PiiEntityCategory.PERSON],
        ),
        # [1] Sentiment + opinion mining: biết khía cạnh nào bị chê (delivery, box, support...).
        AnalyzeSentimentAction(show_opinion_mining=True),
        # [2] Key phrases: từ khoá để route ticket.
        ExtractKeyPhrasesAction(),
        # [3] NER: lấy Product/Organization/DateTime.
        RecognizeEntitiesAction(),
        # [4] Extractive summary: 1 câu cho agent đọc nhanh, câu quan trọng nhất trước.
        ExtractiveSummaryAction(max_sentence_count=1, order_by="Rank"),
    ]

    poller = client.begin_analyze_actions(
        TICKETS,
        actions,
        language="en",                    # chung cho cả batch (hoặc TextDocumentInput từng doc)
        display_name="adv07-ticket-pipeline",   # tên job -> thấy trong trạng thái job/log
        show_stats=True,
        polling_interval=2,               # giây giữa các lần poll (mặc định 5)
    )
    print(f"Job id={poller.details['id']} đang chạy... (poller.details: id, display_name, created_on, ...)")

    # Mỗi phần tử = kết quả của 1 document; bên trong là list theo thứ tự actions ở trên.
    for ticket_index, action_results in enumerate(poller.result()):
        print(f"\n========== Ticket {ticket_index + 1} ==========")
        pii_result, sentiment_result, key_phrase_result, entity_result, summary_result = action_results
        if not pii_result.is_error:
            print(f"[PII] {pii_result.redacted_text}")
        if not sentiment_result.is_error:
            print(f"[Sentiment] {sentiment_result.sentiment}")
            for sentence in sentiment_result.sentences:
                for opinion in sentence.mined_opinions:
                    print(f"    - {opinion.target.text}: {opinion.target.sentiment} "
                          f"({', '.join(assessment.text for assessment in opinion.assessments)})")
        if not key_phrase_result.is_error:
            print(f"[Key phrases] {key_phrase_result.key_phrases}")
        if not entity_result.is_error:
            print(f"[Entities] {[(entity.text, entity.category) for entity in entity_result.entities]}")
        if not summary_result.is_error:
            print(f"[Summary] {' '.join(sentence.text for sentence in summary_result.sentences)}")
        # Mỗi action có thể lỗi RIÊNG (vd ngôn ngữ chưa hỗ trợ summary) mà action khác vẫn OK.
        for action_result in action_results:
            if action_result.is_error:
                print(f"[LỖI action] "
                      f"{action_result.error.code}: {action_result.error.message}")

    # ⚠ Bẫy đề thi:
    #  - Muốn che PII rồi mới phân tích sentiment trên text ĐÃ che? analyze_actions chạy các action SONG
    #    SONG trên text GỐC -> phải gọi 2 bước (PII trước, rồi đưa redacted_text vào sentiment).
    #  - Kết quả job lưu 24 giờ; có thể lấy lại bằng continuation_token.


if __name__ == "__main__":
    # Bắt lỗi để khi học thấy thông báo thân thiện thay vì traceback dài.
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/advanced_labs/07_combo_language_analyze_actions_pii_sentiment_key_phrases.py
# Job id=00000000-0000-0000-0000-000000000000 đang chạy... (poller.details: id, display_name, created_on, ...)
#
# ========== Ticket 1 ==========
# [PII] Hi, I'm **********. My order #5521 arrived late and the box was damaged. The delivery driver was polite, but customer support never answered my email *****************. Please call me back at ************.
# [Sentiment] negative
#     - order: negative (late)
#     - box: negative (damaged)
#     - delivery driver: positive (polite)
# [Key phrases] ['Linda Chen', 'delivery driver', 'customer support', 'order', 'box', 'email']
# [Entities] [('Linda Chen', 'Person'), ('5521', 'Quantity'), ('delivery driver', 'PersonType'), ('linda@contoso.com', 'Email'), ('206-555-0147', 'PhoneNumber')]
# [Summary] The delivery driver was polite, but customer support never answered my email linda@contoso.com.
#
# ========== Ticket 2 ==========
# [PII] The new app update is fantastic. Checkout is much faster now, but the search is still slow.
# [Sentiment] mixed
#     - app update: positive (fantastic)
#     - Checkout: positive (faster)
#     - search: negative (slow)
# [Key phrases] ['new app update', 'Checkout', 'search']
# [Entities] [('now', 'DateTime')]
# [Summary] Checkout is much faster now, but the search is still slow.
#
# ── Đọc output ──
# - PII che mỗi ký tự bằng 1 dấu *, số sao = độ dài chữ gốc. "5521" còn nguyên vì không nằm trong categories_filter.
# - Summary VẪN lộ email: các action chạy song song trên text GỐC, không dùng text đã che.
# - Sentiment của cả ticket là negative, nhưng từng khía cạnh (target) có thể khác: tài xế được khen.
# - mixed = ticket có cả câu khen lẫn câu chê.
