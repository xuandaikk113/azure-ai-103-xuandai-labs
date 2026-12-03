"""
====================================================================
LAB 07/ADV-06 · Summarization: extractive (max_sentence_count, order_by Rank/Offset)
                vs abstractive (sentence_count)
--------------------------------------------------------------------
Dịch vụ       : Azure AI Language - Summarization (document)
Biến .env     : LANGUAGE_ENDPOINT, LANGUAGE_API_KEY
SDK tiền nhiệm: azure-cognitiveservices-language-textanalytics (chưa có summarization)
                -> azure-ai-textanalytics 5.3+ (begin_extract_summary / begin_abstract_summary).
Chạy          : uv run 07_vision_language_and_speech/advanced_labs/06_language_summarization_extractive_vs_abstractive_options.py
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
# azure-core: AzureKeyCredential (API key).
from azure.core.credentials import AzureKeyCredential

# ── SDK Azure AI Language ───────────────────────────────────────
# azure-ai-textanalytics (tiền nhiệm: azure-cognitiveservices-language-textanalytics).
from azure.ai.textanalytics import TextAnalyticsClient

ARTICLE = [
    "Contoso announced a new electric bike on Monday. The bike has a range of 120 kilometers. "
    "It will be sold in Vietnam and Thailand starting in March. The price is expected to be 1,200 dollars. "
    "Analysts say the main competitor is Fabrikam, which launched a similar bike last year. "
    "Contoso also plans to open 50 battery-swap stations in Ho Chi Minh City. "
    "The company CEO said sustainability is the top priority for the next five years."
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

    # ── EXTRACTIVE: trích NGUYÊN VĂN câu quan trọng ─────────────
    # max_sentence_count: số câu tối đa (mặc định 3, tối đa 20).
    # order_by:
    #   'Offset' (MẶC ĐỊNH) -> giữ thứ tự xuất hiện trong bài => đọc mạch lạc (bản tin, biên bản họp).
    #   'Rank'              -> câu quan trọng nhất lên đầu => highlight / "top điểm chính".
    # Mỗi câu có rank_score (0..1) + offset/length -> dùng để TÔ SÁNG trong văn bản gốc.
    # ⚠ Bẫy: extractive KHÔNG viết câu mới; cần câu văn hoàn toàn mới -> abstractive.
    for max_sentence_count, order_by, scenario in [
        (None, None, "Mặc định: 3 câu, theo thứ tự bài"),
        (2, "Offset", "Tóm tắt 2 câu đọc trôi chảy cho bản tin"),
        (2, "Rank", "Lấy 2 ý QUAN TRỌNG NHẤT để làm highlight"),
    ]:
        print(f"\n== extractive max_sentence_count={max_sentence_count} order_by={order_by} | {scenario}")
        poller = client.begin_extract_summary(
            ARTICLE, language="en", max_sentence_count=max_sentence_count, order_by=order_by,
        )
        for document in poller.result():
            if document.is_error:
                print(f"  lỗi: {document.error.code}")
                continue
            for sentence in document.sentences:
                print(f"  [rank={sentence.rank_score:.2f} offset={sentence.offset}] {sentence.text}")

    # ── ABSTRACTIVE: VIẾT LẠI bằng câu mới ──────────────────────
    # sentence_count: số câu MONG MUỐN (xấp xỉ, service không đảm bảo chính xác). Mặc định do service quyết.
    # Kết quả: document.summaries[].text + contexts (đoạn gốc được dùng để sinh).
    # ⚠ Bẫy: abstractive dùng model sinh -> có thể diễn đạt khác văn gốc; cần trích dẫn nguyên văn
    #   (pháp lý) thì chọn extractive.
    for sentence_count in (None, 1, 3):
        print(f"\n== abstractive sentence_count={sentence_count}")
        poller = client.begin_abstract_summary(ARTICLE, language="en", sentence_count=sentence_count)
        for document in poller.result():
            if document.is_error:
                print(f"  lỗi: {document.error.code}")
                continue
            for summary in document.summaries:
                print(f"  {summary.text}")

    # Ghi chú: conversation summarization (tóm tắt hội thoại CSKH: issue/resolution, chapterTitle,
    # narrative) KHÔNG nằm trong TextAnalyticsClient mà ở ConversationAnalysisClient.begin_conversation_analysis
    # (task kind 'ConversationalSummarizationTask', summaryAspects: issue | resolution | chapterTitle | narrative).


if __name__ == "__main__":
    # Bắt lỗi để khi học thấy thông báo thân thiện thay vì traceback dài.
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/advanced_labs/06_language_summarization_extractive_vs_abstractive_options.py
#
# == extractive max_sentence_count=None order_by=None | Mặc định: 3 câu, theo thứ tự bài
#   [rank=0.78 offset=0] Contoso announced a new electric bike on Monday.
#   [rank=0.52 offset=89] It will be sold in Vietnam and Thailand starting in March.
#   [rank=0.91 offset=278] Contoso also plans to open 50 battery-swap stations in Ho Chi Minh City.
#
# == extractive max_sentence_count=2 order_by=Offset | Tóm tắt 2 câu đọc trôi chảy cho bản tin
#   [rank=0.78 offset=0] Contoso announced a new electric bike on Monday.
#   [rank=0.91 offset=278] Contoso also plans to open 50 battery-swap stations in Ho Chi Minh City.
#
# == extractive max_sentence_count=2 order_by=Rank | Lấy 2 ý QUAN TRỌNG NHẤT để làm highlight
#   [rank=0.91 offset=278] Contoso also plans to open 50 battery-swap stations in Ho Chi Minh City.
#   [rank=0.78 offset=0] Contoso announced a new electric bike on Monday.
#
# == abstractive sentence_count=None
#   Contoso unveiled an electric bike with a 120 km range, to be sold in Vietnam and Thailand from March for about $1,200. It will compete with Fabrikam, and Contoso plans 50 battery-swap stations in Ho Chi Minh City.
#
# == abstractive sentence_count=1
#   Contoso is launching a $1,200 electric bike in Vietnam and Thailand in March, backed by 50 battery-swap stations.
#
# == abstractive sentence_count=3
#   Contoso announced a new electric bike with a 120 km range. It goes on sale in Vietnam and Thailand in March at about $1,200. The company also plans 50 battery-swap stations and names sustainability as its top priority.
#
# ── Đọc output ──
# - rank: 0 đến 1, càng cao câu càng quan trọng. offset: vị trí ký tự bắt đầu câu trong bài gốc.
# - Offset và Rank chọn CÙNG 2 câu, chỉ khác thứ tự in: Offset theo bài, Rank theo điểm.
# - Extractive chép nguyên văn câu gốc. Abstractive viết câu mới (vd "120 km", "$1,200" không có trong bài).
# - sentence_count chỉ là mong muốn, model có thể trả lệch số câu.
