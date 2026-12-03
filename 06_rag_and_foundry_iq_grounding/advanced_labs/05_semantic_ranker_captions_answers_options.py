"""
====================================================================
LAB 06/ADV-05 · Semantic ranker: MỌI tuỳ chọn caption / answer / semantic_query / error mode
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search + semantic ranker (phải BẬT trên service: Free/Standard plan)
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_API_KEY (admin key)
SDK tiền nhiệm: Azure Cognitive Search ("semantic search" preview) -> Azure AI Search "semantic ranker" (GA).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/advanced_labs/05_semantic_ranker_captions_answers_options.py
Trọng tâm    : Mọi tham số dưới đây CHỈ có tác dụng khi query_type=QueryType.SEMANTIC:
               semantic_configuration_name  (bỏ được nếu index có SemanticSearch.default_configuration_name)
               query_caption       NONE | EXTRACTIVE    (+ query_caption_highlight_enabled, mặc định True)
               query_answer        NONE | EXTRACTIVE    (+ query_answer_count mặc định 1, query_answer_threshold mặc định 0.7)
               semantic_query      câu RIÊNG cho tầng L2 (L1 vẫn dùng search_text)
               semantic_error_mode FAIL (mặc định: lỗi cả request) | PARTIAL (trả kết quả L1 nếu L2 lỗi/quá giờ)
               semantic_max_wait_in_milliseconds  (≥ 700ms) — trần thời gian chờ L2
               debug=QueryDebugMode.SEMANTIC — xem field nào reranker đã dùng
               ⚠ Bẫy đề: KHÔNG có ABSTRACTIVE (sinh câu mới) — AI Search chỉ cắt nguyên văn (extractive).
               ⚠ Bẫy đề: L2 chỉ rerank TOP 50 ứng viên của L1; @search.reranker_score thang 0-4 (khác @search.score).
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường
import sys                      # thoát khi lỗi cấu hình
import time                     # chờ index cập nhật
import uuid                     # tên index tạm

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp .env vào os.environ (tiện cho local dev).
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
# AzureKeyCredential: API key admin (keyless: DefaultAzureCredential + RBAC).
from azure.core.credentials import AzureKeyCredential

# ── SDK Azure AI Search (tiền nhiệm: Azure Cognitive Search) ────
from azure.search.documents import SearchClient                 # upload + truy vấn
from azure.search.documents.indexes import SearchIndexClient    # tạo/xoá index
from azure.search.documents.indexes.models import (
    SearchIndex, SimpleField, SearchableField, SearchFieldDataType,
    SemanticSearch, SemanticConfiguration, SemanticPrioritizedFields, SemanticField,
)
# Enum semantic: QueryType, caption, answer, error mode, debug.
from azure.search.documents.models import (
    QueryType, QueryCaptionType, QueryAnswerType, SemanticErrorMode, QueryDebugMode,
)

SAMPLE_DOCUMENTS = [
    {"id": "1", "title": "Return and Refund Policy", "keywords": ["return", "refund"],
     "content": "Customers can return any product within 30 days of delivery for a full refund. "
                "Laptops must be returned unopened. Refunds are processed within 5 business days."},
    {"id": "2", "title": "Warranty Policy", "keywords": ["warranty", "repair"],
     "content": "All electronics include a 12 month warranty covering hardware defects. "
                "Accidental damage such as water or drops is not covered."},
    {"id": "3", "title": "Shipping Information", "keywords": ["shipping", "delivery"],
     "content": "Standard delivery takes 3 to 5 days. Express delivery arrives next day in Hanoi and HCMC."},
    {"id": "4", "title": "Wireless Noise Cancelling Headphones", "keywords": ["audio", "headphones"],
     "content": "Over-ear headphones with active noise cancelling, ideal for noisy open offices and flights."},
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


def build_index(index_name: str) -> SearchIndex:
    """2 semantic configuration để thấy semantic_configuration_name đổi kết quả thế nào."""
    return SearchIndex(
        name=index_name,
        fields=[
            SimpleField(name="id", type=SearchFieldDataType.STRING, key=True),
            SearchableField(name="title"),
            SearchableField(name="content"),
            SearchableField(name="keywords", collection=True),   # Collection(Edm.String)
        ],
        semantic_search=SemanticSearch(
            default_configuration_name="full-config",
            configurations=[
                # full-config: đủ 3 vai trò. Thứ tự content_fields = độ ưu tiên (field sau có thể bị cắt nếu dài).
                SemanticConfiguration(
                    name="full-config",
                    prioritized_fields=SemanticPrioritizedFields(
                        title_field=SemanticField(field_name="title"),
                        content_fields=[SemanticField(field_name="content")],
                        keywords_fields=[SemanticField(field_name="keywords")],
                    ),
                ),
                # title-only: reranker chỉ đọc title -> caption/answer nghèo nàn (thấy rõ khi so sánh).
                SemanticConfiguration(
                    name="title-only",
                    prioritized_fields=SemanticPrioritizedFields(
                        title_field=SemanticField(field_name="title"),
                    ),
                ),
            ],
        ),
    )


def wait_until_indexed(search_client: SearchClient, expected_count: int) -> None:
    """Chờ tối đa ~15s cho service index xong document vừa upload."""
    for _ in range(15):
        if search_client.get_document_count() >= expected_count:
            return
        time.sleep(1)


def run_semantic(search_client: SearchClient, scenario: str, search_text: str, **semantic_options) -> None:
    """Luôn query_type=SEMANTIC; in answers, reranker score, captions (text + highlights)."""
    print(f"\n── {scenario}\n   search_text={search_text!r} {semantic_options}")
    try:
        results = search_client.search(search_text=search_text, query_type=QueryType.SEMANTIC,
                                       top=3, **semantic_options)
        for answer in results.get_answers() or []:
            print(f"   [ANSWER score={answer.score:.2f} key={answer.key}] {answer.text}")
        for document in results:
            print(f"   [reranker={document.get('@search.reranker_score')}] {document['title']}")
            for caption in document.get("@search.captions") or []:
                print(f"       caption.text      : {caption.text}")
                print(f"       caption.highlights: {caption.highlights}")
            debug_info = document.get("@search.document_debug_info")
            if debug_info:
                print(f"       debug: {str(debug_info)[:200]}")
    except Exception as error:
        print(f"   [LỖI] {type(error).__name__}: {str(error)[:200]}")


def main() -> None:
    config = require_env("AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_API_KEY")
    credential = AzureKeyCredential(config["AZURE_SEARCH_API_KEY"])
    index_name = f"ai103-adv05-{uuid.uuid4().hex[:8]}"
    index_client = SearchIndexClient(endpoint=config["AZURE_SEARCH_ENDPOINT"], credential=credential)
    index_client.create_index(build_index(index_name))
    print(f"Đã tạo index tạm '{index_name}'.")
    try:
        search_client = SearchClient(config["AZURE_SEARCH_ENDPOINT"], index_name, credential)
        search_client.upload_documents(documents=SAMPLE_DOCUMENTS)
        wait_until_indexed(search_client, len(SAMPLE_DOCUMENTS))
        question = "how many days do I have to send back a laptop?"

        # 1) Caption NONE vs EXTRACTIVE — trang kết quả có cần đoạn mô tả không?
        run_semantic(search_client, "query_caption=NONE (chỉ rerank, không caption — rẻ & nhanh nhất)",
                     question, query_caption=QueryCaptionType.NONE)
        run_semantic(search_client, "query_caption=EXTRACTIVE (đoạn trích cho UI / grounding)",
                     question, query_caption=QueryCaptionType.EXTRACTIVE)
        # Highlight tắt: caption trả text thuần (gửi thẳng vào prompt LLM, không lẫn thẻ <em>).
        run_semantic(search_client, "caption EXTRACTIVE + highlight tắt (cho prompt LLM)",
                     question, query_caption=QueryCaptionType.EXTRACTIVE,
                     query_caption_highlight_enabled=False)

        # 2) Answer NONE vs EXTRACTIVE + count + threshold — FAQ bot muốn "featured snippet".
        run_semantic(search_client, "query_answer=EXTRACTIVE (mặc định count=1, threshold=0.7)",
                     question, query_answer=QueryAnswerType.EXTRACTIVE)
        # count=3: muốn vài đáp án ứng viên; threshold=0.9: chỉ nhận đáp án RẤT chắc (có thể rỗng).
        run_semantic(search_client, "answer count=3, threshold=0.9 (khắt khe — có thể KHÔNG có answer)",
                     question, query_answer=QueryAnswerType.EXTRACTIVE,
                     query_answer_count=3, query_answer_threshold=0.9)
        run_semantic(search_client, "answer threshold=0.3 (dễ dãi — luôn muốn có gợi ý)",
                     question, query_answer=QueryAnswerType.EXTRACTIVE, query_answer_threshold=0.3)

        # 3) semantic_configuration_name: config khác -> chất lượng khác.
        run_semantic(search_client, "Dùng default_configuration_name (không truyền tên)", question,
                     query_caption=QueryCaptionType.EXTRACTIVE)
        run_semantic(search_client, "semantic_configuration_name='title-only' (reranker chỉ đọc title)",
                     question, semantic_configuration_name="title-only",
                     query_caption=QueryCaptionType.EXTRACTIVE)

        # 4) semantic_query: L1 dùng từ khoá ngắn (recall), L2 dùng câu hỏi đầy đủ (hiểu ý).
        #    Tình huống: app gửi từ khoá đã trích ("laptop return") + giữ câu gốc của user cho rerank.
        run_semantic(search_client, "semantic_query tách khỏi search_text", "laptop return",
                     semantic_query=question, query_answer=QueryAnswerType.EXTRACTIVE)

        # 5) semantic_error_mode + max wait — SLA chặt (chatbot phải trả lời < 1s).
        run_semantic(search_client, "error_mode=PARTIAL + max_wait=700ms (quá giờ -> trả kết quả L1)",
                     question, semantic_error_mode=SemanticErrorMode.PARTIAL,
                     semantic_max_wait_in_milliseconds=700)
        run_semantic(search_client, "error_mode=FAIL (mặc định: L2 lỗi -> cả request lỗi)",
                     question, semantic_error_mode=SemanticErrorMode.FAIL)

        # 6) debug: xem reranker dùng field/nội dung nào (khi caption lạ, cần chẩn đoán config).
        run_semantic(search_client, "debug=QueryDebugMode.SEMANTIC", question, debug=QueryDebugMode.SEMANTIC)
    finally:
        index_client.delete_index(index_name)
        print(f"\nĐã xoá index tạm '{index_name}'.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 06_rag_and_foundry_iq_grounding/advanced_labs/05_semantic_ranker_captions_answers_options.py
# Đã tạo index tạm 'ai103-adv05-1a2b3c4d'.
#
# ── query_caption=NONE (chỉ rerank, không caption — rẻ & nhanh nhất)
#    search_text='how many days do I have to send back a laptop?' {'query_caption': <QueryCaptionType.NONE: 'none'>}
#    [reranker=2.6224489212036133] Return and Refund Policy
#    [reranker=1.3877551555633545] Warranty Policy
#    [reranker=1.1836734771728517] Shipping Information
#
# ── query_caption=EXTRACTIVE (đoạn trích cho UI / grounding)
#    search_text='how many days do I have to send back a laptop?' {'query_caption': <QueryCaptionType.EXTRACTIVE: 'extractive'>}
#    [reranker=2.6224489212036133] Return and Refund Policy
#        caption.text      : Customers can return any product within 30 days of delivery for a full refund. Laptops must be returned unopened. Refunds are processed within 5 business days.
#        caption.highlights: Customers can return any product <em>within 30 days</em> of delivery for a full refund. Laptops must be returned unopened. Refunds are processed within 5 business days.
#    [reranker=1.3877551555633545] Warranty Policy
#        caption.text      : All electronics include a 12 month warranty covering hardware defects. Accidental damage such as water or drops is not covered.
#        caption.highlights:
#    [reranker=1.1836734771728517] Shipping Information
#        caption.text      : Standard delivery takes 3 to 5 days. Express delivery arrives next day in Hanoi and HCMC.
#        caption.highlights:
#
# ── caption EXTRACTIVE + highlight tắt (cho prompt LLM)
#    search_text='how many days do I have to send back a laptop?' {'query_caption': <QueryCaptionType.EXTRACTIVE: 'extractive'>, 'query_caption_highlight_enabled': False}
#    [reranker=2.6224489212036133] Return and Refund Policy
#        caption.text      : Customers can return any product within 30 days of delivery for a full refund. Laptops must be returned unopened. Refunds are processed within 5 business days.
#        caption.highlights: None
# ... (còn 6 dòng tương tự)
#
# ── query_answer=EXTRACTIVE (mặc định count=1, threshold=0.7)
#    search_text='how many days do I have to send back a laptop?' {'query_answer': <QueryAnswerType.EXTRACTIVE: 'extractive'>}
#    [ANSWER score=0.84 key=1] Customers can return any product within 30 days of delivery for a full refund. Laptops must be returned unopened. Refunds are processed within 5 business days.
#    [reranker=2.6224489212036133] Return and Refund Policy
# ... (còn 2 dòng tương tự)
#
# ── answer count=3, threshold=0.9 (khắt khe — có thể KHÔNG có answer)
#    search_text='how many days do I have to send back a laptop?' {'query_answer': <QueryAnswerType.EXTRACTIVE: 'extractive'>, 'query_answer_count': 3, 'query_answer_threshold': 0.9}
#    [reranker=2.6224489212036133] Return and Refund Policy
# ... (còn 2 dòng tương tự)
#
# ── answer threshold=0.3 (dễ dãi — luôn muốn có gợi ý)
#    search_text='how many days do I have to send back a laptop?' {'query_answer': <QueryAnswerType.EXTRACTIVE: 'extractive'>, 'query_answer_threshold': 0.3}
#    [ANSWER score=0.84 key=1] Customers can return any product within 30 days of delivery for a full refund. Laptops must be returned unopened. Refunds are processed within 5 business days.
#    [reranker=2.6224489212036133] Return and Refund Policy
# ... (còn 2 dòng tương tự)
#
# ── Dùng default_configuration_name (không truyền tên)
#    search_text='how many days do I have to send back a laptop?' {'query_caption': <QueryCaptionType.EXTRACTIVE: 'extractive'>}
#    [reranker=2.6224489212036133] Return and Refund Policy
#        caption.text      : Customers can return any product within 30 days of delivery for a full refund. Laptops must be returned unopened. Refunds are processed within 5 business days.
#        caption.highlights: Customers can return any product <em>within 30 days</em> of delivery for a full refund. Laptops must be returned unopened. Refunds are processed within 5 business days.
# ... (còn 6 dòng tương tự)
#
# ── semantic_configuration_name='title-only' (reranker chỉ đọc title)
#    search_text='how many days do I have to send back a laptop?' {'semantic_configuration_name': 'title-only', 'query_caption': <QueryCaptionType.EXTRACTIVE: 'extractive'>}
#    [reranker=1.8163265228271484] Return and Refund Policy
#        caption.text      : Return and Refund Policy
#        caption.highlights:
# ... (còn 6 dòng tương tự)
#
# ── semantic_query tách khỏi search_text
#    search_text='laptop return' {'semantic_query': 'how many days do I have to send back a laptop?', 'query_answer': <QueryAnswerType.EXTRACTIVE: 'extractive'>}
#    [ANSWER score=0.84 key=1] Customers can return any product within 30 days of delivery for a full refund. Laptops must be returned unopened. Refunds are processed within 5 business days.
#    [reranker=2.6224489212036133] Return and Refund Policy
#
# ── error_mode=PARTIAL + max_wait=700ms (quá giờ -> trả kết quả L1)
#    search_text='how many days do I have to send back a laptop?' {'semantic_error_mode': <SemanticErrorMode.PARTIAL: 'partial'>, 'semantic_max_wait_in_milliseconds': 700}
#    [reranker=2.6224489212036133] Return and Refund Policy
#    [reranker=1.3877551555633545] Warranty Policy
#    [reranker=1.1836734771728517] Shipping Information
#
# ── error_mode=FAIL (mặc định: L2 lỗi -> cả request lỗi)
#    search_text='how many days do I have to send back a laptop?' {'semantic_error_mode': <SemanticErrorMode.FAIL: 'fail'>}
#    [reranker=2.6224489212036133] Return and Refund Policy
# ... (còn 2 dòng tương tự)
#
# ── debug=QueryDebugMode.SEMANTIC
#    search_text='how many days do I have to send back a laptop?' {'debug': <QueryDebugMode.SEMANTIC: 'semantic'>}
#    [reranker=2.6224489212036133] Return and Refund Policy
#        debug: {'semantic': {'titleField': {'name': 'title', 'state': 'used'}, 'contentFields': [{'name': 'content', 'state': 'used'}], 'keywordFields': [{'name': 'keywords', 'state': 'used'}], 'rerankerInput': {'ti
# ... (còn 4 dòng tương tự)
#
# Đã xoá index tạm 'ai103-adv05-1a2b3c4d'.
#
# ── Đọc output ──
# - reranker thang 0-4. score của ANSWER thang 0-1; threshold lọc theo điểm này. 0.84 qua mốc 0.7 nhưng trượt mốc 0.9.
# - caption.text là chữ thuần. highlights có thẻ <em>; rỗng khi không có gì để nhấn, mẫu này là None khi tắt highlight.
# - Config 'title-only' làm điểm thấp hơn và caption nghèo hơn, vì reranker không đọc content.
# - Chỉ có 3 document vì L1 không tìm thấy tai nghe. 'laptop return' chỉ còn 1. PARTIAL mà quá giờ thì reranker=None. Chỗ in debug bị cắt ở 200 ký tự.
