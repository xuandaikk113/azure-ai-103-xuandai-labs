"""
====================================================================
LAB 06/01b · Tạo index vector + embed file local + PUSH lên Azure AI Search
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search + Azure OpenAI (embedding)
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_API_KEY, AZURE_SEARCH_INDEX,
               AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, AZURE_OPENAI_EMBEDDING_DEPLOYMENT
               (tuỳ chọn) RAG_DOCS_DIR = thư mục chứa file .txt/.md cần nạp
SDK tiền nhiệm: Azure Cognitive Search -> Azure AI Search (azure-search-documents).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/01b_rag_create_index_and_embed_local_files.py
Trọng tâm    : Đây là bước NẠP DỮ LIỆU kiểu PUSH (tự embed + tự upload), bổ sung cho lab 06/01
               (chỉ TRUY VẤN index có sẵn). Khác lab 06/03 là kiểu PULL (indexer tự kéo từ blob).
               Luồng: đọc file local -> embedding (text->vector) -> tạo index có vector field
               -> upload_documents (mỗi file 1 document: content + contentVector).
Lưu ý        : Ví dụ này embed MỖI FILE thành 1 document cho gọn. File dài thực tế nên CHIA CHUNK
               trước khi embed (xem index projections ở lab 06/03) để truy hồi chính xác hơn.
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os
import re
import sys
from pathlib import Path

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
from azure.search.documents.indexes import SearchIndexClient
# Các class cấu hình index + vector search (control plane).
from azure.search.documents.indexes.models import (
    SearchIndex, SimpleField, SearchableField, SearchField, SearchFieldDataType,
    VectorSearch, HnswAlgorithmConfiguration, VectorSearchProfile,
)
from openai import OpenAI   # tạo embedding (client v1 khuyến nghị)

VECTOR_PROFILE_NAME = "vector-profile"   # tên profile vector gắn vào field + thuật toán HNSW


def require_env(*names: str) -> dict:
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        (values.__setitem__(name, value) if value else missing.append(name))
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


def make_document_key(path: Path, order: int) -> str:
    """Sinh key hợp lệ cho document (Search chỉ cho chữ/số/_/-/= và dấu chấm).

    Dùng tên file đã làm sạch + số thứ tự để tránh trùng key.
    """
    safe_stem = re.sub(r"[^A-Za-z0-9_\-]", "-", path.stem)
    return f"{safe_stem}-{order}"


def collect_local_files(docs_dir: str) -> list[Path]:
    """Lấy danh sách file .txt/.md trong 1 THƯ MỤC local.

    Muốn nạp 1 DANH SÁCH file cụ thể thì thay hàm này bằng:
        source_paths = [Path("a.txt"), Path("b.md")]
    """
    base = Path(docs_dir)
    if not base.is_dir():
        sys.exit(f"[THIẾU DỮ LIỆU] Không thấy thư mục '{docs_dir}'. Tạo thư mục và bỏ vài file .txt/.md vào.")
    paths = sorted([*base.glob("*.txt"), *base.glob("*.md")])
    if not paths:
        sys.exit(f"[THIẾU DỮ LIỆU] Thư mục '{docs_dir}' không có file .txt/.md nào.")
    return paths


def main() -> None:
    cfg = require_env(
        "AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_API_KEY", "AZURE_SEARCH_INDEX",
        "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY", "AZURE_OPENAI_EMBEDDING_DEPLOYMENT",
    )
    docs_dir = os.getenv("RAG_DOCS_DIR", "assets/rag_docs")
    index_name = cfg["AZURE_SEARCH_INDEX"]

    # 1) ĐỌC file local -> (key, tên file, nội dung text)
    source_paths = collect_local_files(docs_dir)
    documents = []
    for order, path in enumerate(source_paths):
        text = path.read_text(encoding="utf-8").strip()
        if text:
            documents.append({
                "id": make_document_key(path, order),
                "title": path.name,
                "content": text,
            })
    print(f"Đã đọc {len(documents)} file từ '{docs_dir}'.")

    # 2) EMBED toàn bộ nội dung trong 1 lần gọi (text -> vector)
    openai_client = OpenAI(
        base_url=cfg["AZURE_OPENAI_ENDPOINT"].rstrip("/") + "/openai/v1/",
        api_key=cfg["AZURE_OPENAI_API_KEY"],
    )
    embedding_response = openai_client.embeddings.create(
        model=cfg["AZURE_OPENAI_EMBEDDING_DEPLOYMENT"],
        input=[doc["content"] for doc in documents],
    )
    for doc, item in zip(documents, embedding_response.data):
        doc["contentVector"] = item.embedding
    # Số chiều vector LẤY TỪ chính embedding (khỏi hardcode; khác nhau theo model:
    # text-embedding-3-small=1536, 3-large=3072, ada-002=1536).
    vector_dimensions = len(documents[0]["contentVector"])
    print(f"Đã tạo embedding {vector_dimensions} chiều cho {len(documents)} document.")

    # 3) TẠO INDEX có field vector + cấu hình vector search (HNSW)
    index_client = SearchIndexClient(
        endpoint=cfg["AZURE_SEARCH_ENDPOINT"],
        credential=AzureKeyCredential(cfg["AZURE_SEARCH_API_KEY"]),
    )
    index_client.create_or_update_index(SearchIndex(
        name=index_name,
        fields=[
            SimpleField(name="id", type=SearchFieldDataType.String, key=True),
            SearchableField(name="title", type=SearchFieldDataType.String),
            SearchableField(name="content", type=SearchFieldDataType.String),
            # Field vector: Collection(Single) + searchable + số chiều + trỏ tới vector profile.
            SearchField(
                name="contentVector",
                type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                searchable=True,
                vector_search_dimensions=vector_dimensions,
                vector_search_profile_name=VECTOR_PROFILE_NAME,
            ),
        ],
        vector_search=VectorSearch(
            algorithms=[HnswAlgorithmConfiguration(name="hnsw-config")],       # thuật toán ANN
            profiles=[VectorSearchProfile(                                     # profile nối field -> thuật toán
                name=VECTOR_PROFILE_NAME, algorithm_configuration_name="hnsw-config",
            )],
        ),
    ))
    print(f"Index '{index_name}' (có vector field) sẵn sàng.")

    # 4) PUSH document (có sẵn vector) lên index — upsert theo key 'id'
    search_client = SearchClient(
        endpoint=cfg["AZURE_SEARCH_ENDPOINT"],
        index_name=index_name,
        credential=AzureKeyCredential(cfg["AZURE_SEARCH_API_KEY"]),
    )
    result = search_client.upload_documents(documents=documents)
    succeeded = sum(1 for r in result if r.succeeded)
    print(f"Đã upload {succeeded}/{len(documents)} document. Giờ chạy 06/01 để truy vấn vector/hybrid.")

    # ── Alternative KEYLESS (Entra ID, khuyến nghị production) — thay cho AzureKeyCredential ──
    #   from azure.identity import DefaultAzureCredential, get_bearer_token_provider
    #   credential = DefaultAzureCredential()
    #   index_client  = SearchIndexClient(endpoint=..., credential=credential)
    #   search_client = SearchClient(endpoint=..., index_name=..., credential=credential)
    #   # Embedding keyless: openai_client dùng token provider thay api_key
    #   token_provider = get_bearer_token_provider(credential, "https://ai.azure.com/.default")
    #   openai_client = OpenAI(base_url=..., api_key=token_provider)
    #   (keyless cần RBAC: Search Index Data Contributor (ghi index) + Cognitive Services OpenAI User (embedding))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 06_rag_and_foundry_iq_grounding/01b_rag_create_index_and_embed_local_files.py
# Đã đọc 2 file từ 'assets/rag_docs'.
# Đã tạo embedding 1536 chiều cho 2 document.
# Index 'ai103-index' (có vector field) sẵn sàng.
# Đã upload 2/2 document. Giờ chạy 06/01 để truy vấn vector/hybrid.
#
# ── Đọc output ──
# - 1536 là số chiều của text-embedding-3-small. Dùng 3-large thì thành 3072.
# - 2/2 = số document lưu thành công / số document gửi. Nếu số đầu nhỏ hơn thì có document bị lỗi.
# - Dòng 'Đã đọc 2 file' không cần Azure: assets/rag_docs có đúng 2 file .md. Tên index lấy từ AZURE_SEARCH_INDEX.
