"""
====================================================================
LAB 06/02 · Azure AI Search: Semantic Ranker (rerank + captions/answers)
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_API_KEY, AZURE_SEARCH_INDEX, AZURE_SEARCH_SEMANTIC_CONFIG
SDK tiền nhiệm: Azure Cognitive Search -> Azure AI Search.
Chạy         : uv run 06_rag_and_foundry_iq_grounding/02_rag_ai_search_semantic_ranker.py
Giả định     : index đã cấu hình 1 semantic configuration (tên lưu ở AZURE_SEARCH_SEMANTIC_CONFIG).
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
from azure.search.documents import SearchClient
# QueryType = bật tầng L2 semantic ranker; QueryCaptionType/QueryAnswerType = bật caption & answer.
# AI Search chỉ hỗ trợ EXTRACTIVE (cắt nguyên văn) hoặc NONE (tắt) — KHÔNG có ABSTRACTIVE.
# (extractive vs abstractive là của dịch vụ khác: Azure AI Language - Text Summarization.)
from azure.search.documents.models import QueryType, QueryCaptionType, QueryAnswerType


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
        "AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_API_KEY",
        "AZURE_SEARCH_INDEX", "AZURE_SEARCH_SEMANTIC_CONFIG",
    )
    search_client = SearchClient(
        endpoint=cfg["AZURE_SEARCH_ENDPOINT"],
        index_name=cfg["AZURE_SEARCH_INDEX"],
        credential=AzureKeyCredential(cfg["AZURE_SEARCH_API_KEY"]),
    )
    # ── Alternative KEYLESS (Entra ID, khuyến nghị production) — thay cho AzureKeyCredential ──
    #   from azure.identity import DefaultAzureCredential
    #   search_client = SearchClient(
    #       endpoint=cfg["AZURE_SEARCH_ENDPOINT"],
    #       index_name=cfg["AZURE_SEARCH_INDEX"],
    #       credential=DefaultAzureCredential(),
    #   )
    #   (keyless chạy được khi principal có đúng RBAC data-plane role cho Search —
    #    vd Search Index Data Reader (đọc) / Search Index Data Contributor (ghi); xem lab 00/04)

    # ── TÌM KIẾM 2 TẦNG (L1 -> L2) ────────────────────────────────
    # L1 (retrieval, nhanh/thô): BM25 keyword + vector lấy ~50 ứng viên, cho điểm @search.score.
    # L2 (semantic ranker): một MÔ HÌNH NGÔN NGỮ đọc lại top ứng viên, HIỂU NGỮ NGHĨA câu hỏi vs
    #    nội dung rồi XẾP HẠNG LẠI, cho điểm @search.reranker_score (thang 0-4) + captions + answers.
    #    L1 chỉ match từ khoá/độ gần vector; L2 mới thật sự "đọc hiểu" doc nào TRẢ LỜI ĐÚNG Ý.
    results = search_client.search(
        search_text="Làm sao để đổi trả hàng?",
        # Công tắc BẬT tầng L2. Không có -> chỉ xếp theo điểm BM25/vector thô, không rerank.
        query_type=QueryType.SEMANTIC,
        # BẮT BUỘC khi bật SEMANTIC: trỏ tới semantic configuration đã khai trên index —
        # nó cho reranker biết field nào là title / content / keywords để đọc. Thiếu -> lỗi.
        semantic_configuration_name=cfg["AZURE_SEARCH_SEMANTIC_CONFIG"],
        # CAPTION = với MỖI kết quả, trích 1 đoạn nổi bật "vì sao doc này liên quan"
        #           (như dòng mô tả xám dưới mỗi link Google). Đọc ở doc["@search.captions"].
        # EXTRACTIVE = CẮT NGUYÊN VĂN đoạn có sẵn trong doc (không bịa chữ) — an toàn cho RAG.
        #              Đây là lựa chọn DUY NHẤT (ngoài NONE); AI Search không có mode abstractive.
        query_caption=QueryCaptionType.EXTRACTIVE,
        # ANSWER = với CẢ câu hỏi, rút 1 câu trả lời trực tiếp từ (các) doc tốt nhất, nếu đủ tự tin
        #          (như hộp "Featured snippet" trên cùng Google). Có thể RỖNG. Đọc ở get_answers().
        query_answer=QueryAnswerType.EXTRACTIVE,
        top=3,  # trả 3 kết quả cuối cùng
    )

    # ── ANSWER: câu trả lời trực tiếp cho CẢ truy vấn (1 cái cho toàn query; có thể rỗng) ──
    for answer in results.get_answers() or []:
        print(f"[ANSWER score={answer.score:.3f}] {answer.text}")

    # ── Kết quả đã rerank: reranker_score (L2, 0-4 — KHÁC @search.score của BM25) + caption RIÊNG của mỗi doc ──
    for doc in results:
        print(f"[reranker={doc['@search.reranker_score']:.3f}] {doc.get('content', '')[:60]}")
        for caption in doc.get("@search.captions", []) or []:
            print(f"    caption: {caption.text}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 06_rag_and_foundry_iq_grounding/02_rag_ai_search_semantic_ranker.py
# [ANSWER score=0.872] Khách hàng được đổi hoặc trả sản phẩm trong vòng 30 ngày kể từ ngày nhận hàng,
# với điều kiện sản phẩm còn nguyên tem, nhãn và hóa đơn mua hàng.
# [reranker=2.847] # Chính sách đổi trả hàng
#
# Khách hàng được đổi hoặc trả sản
#     caption: # Chính sách đổi trả hàng
#
# Khách hàng được đổi hoặc trả sản phẩm trong vòng 30 ngày kể từ ngày nhận hàng,
# với điều kiện sản phẩm còn nguyên tem, nhãn và hóa đơn mua hàng.
#
# - Sản phẩm lỗi do nhà sản xuất: đổi mới miễn phí, phí vận chuyển do công ty chịu.
# - Đổi vì lý do cá nhân (sai size, đổi ý): khách chịu phí vận chuyển chiều về.
# - Hàng khuyến mãi, hàng thanh lý: không áp dụng đổi trả.
#
# Để yêu cầu đổi trả, liên hệ tổng đài hoặc tạo phiếu trên trang Tài khoản của tôi.
# [reranker=1.102] # Chính sách bảo hành sản phẩm
#
# Thời gian bảo hành tiêu chuẩ
#     caption: # Chính sách bảo hành sản phẩm
# ... (còn 9 dòng caption: nguyên văn phần còn lại của file bảo hành)
#
# ── Đọc output ──
# - Giả định: index có 2 document của 06/01b VÀ đã có semantic configuration.
# - reranker chạy từ 0 đến 4. Gần 4 là rất liên quan; khoảng 1 là liên quan ít.
# - ANSWER là một đáp án cho cả câu hỏi, điểm 0-1 (khác thang với reranker). Có thể không có dòng nào nếu không đủ chắc.
# - caption là của từng document. Cả hai đều cắt nguyên văn, không viết lại câu.

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Bật semantic ranker + semantic configuration trên Azure AI Search.
#
# Trước tiên: ℹ️ Đây là Azure Portal (portal.azure.com), KHÔNG phải Foundry portal — không có nút
# toggle "New Foundry". Làm theo điều hướng Azure Portal bên dưới.
#
# Mục tiêu: Bật semantic ranker và tạo semantic configuration để rerank (L2) + lấy captions/answers.
#
# Chuẩn bị:
#   - Search service Basic+ và Semantic ranker đã enable trên service.
#   - Đã có 1 index.
#
# Các bước trên Portal:
#   1. Enable semantic ranker
#      search service → Settings → Semantic ranker → chọn gói (Free/Standard).
#   2. Tạo semantic configuration
#      Khi tạo index qua 'Import data (new)' bật semantic ranking, HOẶC sửa index thêm
#      semanticConfiguration (chọn title/content/keywords fields).
#   3. Thử trong Search Explorer
#      Search Explorer → Query type = Semantic → nhập query → xem reranker score + captions.
#
# Nghiệm thu: Kết quả có @search.reranker_score và captions.
#
# Lưu ý thi: Semantic ranker là rerank L2 (sau BM25/vector). Cần enable trên service + semantic
# configuration trên index.
#
# Tham khảo:
#   - Import and vectorize data wizard
#     https://learn.microsoft.com/azure/search/search-get-started-portal-import-vectors
