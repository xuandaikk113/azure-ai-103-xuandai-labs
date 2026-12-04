"""
====================================================================
LAB 06/01 · Azure AI Search: vector + hybrid query
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search + Azure OpenAI (embedding)
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_API_KEY, AZURE_SEARCH_INDEX,
               AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, AZURE_OPENAI_EMBEDDING_DEPLOYMENT (v1: bỏ api_version)
SDK tiền nhiệm: Azure Cognitive Search -> Azure AI Search (azure-search-documents).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/01_rag_ai_search_vector_and_hybrid_query.py
Giả định     : index đã có field 'contentVector' (vector) và 'content' (text).
               Chưa có index/dữ liệu? Chạy 06/01b trước (tạo index vector + embed file local + push).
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
# VectorizedQuery: truy vấn bằng vector đã tính sẵn (ta tự tạo embedding).
from azure.search.documents.models import VectorizedQuery
from openai import OpenAI   # tạo embedding cho câu truy vấn (client v1 khuyến nghị)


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
        "AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_API_KEY", "AZURE_SEARCH_INDEX",
        "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY",
        "AZURE_OPENAI_EMBEDDING_DEPLOYMENT",
    )
    query = "Chính sách đổi trả hàng thế nào?"

    # 1) Tạo embedding cho câu truy vấn (text -> vector)
    aoai = OpenAI(
        base_url=cfg["AZURE_OPENAI_ENDPOINT"].rstrip("/") + "/openai/v1/",
        api_key=cfg["AZURE_OPENAI_API_KEY"],
    )
    embedding = aoai.embeddings.create(
        model=cfg["AZURE_OPENAI_EMBEDDING_DEPLOYMENT"], input=query,
    ).data[0].embedding

    # 2) HYBRID = search_text (BM25 từ khoá) + vector_queries (ngữ nghĩa) cùng lúc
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
    vector_query = VectorizedQuery(
        vector=embedding, k_nearest_neighbors=3, fields="contentVector",
    )
    results = search_client.search(
        search_text=query,                 # phần keyword (BM25)
        vector_queries=[vector_query],     # phần vector (ngữ nghĩa)
        top=3,
    )

    # 3) In kết quả + điểm số
    for doc in results:
        print(f"[score={doc['@search.score']:.3f}] {doc.get('content', '')[:80]}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 06_rag_and_foundry_iq_grounding/01_rag_ai_search_vector_and_hybrid_query.py
# [score=0.033] # Chính sách đổi trả hàng
#
# Khách hàng được đổi hoặc trả sản phẩm trong vòng 30 n
# [score=0.033] # Chính sách bảo hành sản phẩm
#
# Thời gian bảo hành tiêu chuẩn là 12 tháng kể từ
#
# ── Đọc output ──
# - Giả định: index do 06/01b tạo, chỉ có 2 document. Vì vậy top=3 vẫn chỉ ra 2 kết quả.
# - score là điểm RRF (gộp thứ hạng BM25 và vector), nên rất nhỏ. Đừng so với điểm BM25 hay cosine.
# - Hạng 1 ở cả hai danh sách ≈ 2/60 = 0.0333; hạng 2 ≈ 2/61 = 0.0328. Làm tròn 3 số lẻ thì cùng thành 0.033.
# - Nội dung bị cắt ở 80 ký tự và có xuống dòng thật bên trong, nên mỗi kết quả chiếm 3 dòng.

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Dựng index có vector rồi truy vấn trên Azure Portal (search service).
#
# Trước tiên: ℹ️ Đây là Azure Portal (portal.azure.com), KHÔNG phải Foundry portal — không có nút
# toggle "New Foundry". Làm theo điều hướng Azure Portal bên dưới.
#
# Mục tiêu: Dựng 1 index có field vector (integrated vectorization) rồi thử hybrid (keyword + vector)
# bằng Search Explorer.
#
# Chuẩn bị:
#   - 1 search service (Basic+).
#   - 1 Azure OpenAI embedding deployment (text-embedding-3-large) cùng region.
#
# Luồng tổng quan:
#   Search service → Import data (new) → Chọn embedding model → Index + field vector → Search
#   Explorer: hybrid
#
# Các bước trên Portal:
#   1. Mở wizard
#      portal.azure.com → search service → Import data (new) (trước đây 'Import and vectorize data').
#   2. Chọn nguồn + vector hoá
#      Chọn data source (vd Blob) → chọn embedding model — wizard tự chunk + tạo vector.
#   3. Tạo index
#      Đặt tên index → chạy → index có field text + vector.
#   4. Thử hybrid
#      Search Explorer → nhập query → kết hợp keyword + vector để thấy hybrid.
#
# Nghiệm thu: Search Explorer trả kết quả có @search.score; index có field vector.
#
# Lưu ý thi: Hybrid = BM25 (keyword) + vector (ngữ nghĩa). Integrated vectorization tự tạo embedding
# khi index và khi query.
#
# Tham khảo:
#   - Import and vectorize data wizard
#     https://learn.microsoft.com/azure/search/search-get-started-portal-import-vectors
