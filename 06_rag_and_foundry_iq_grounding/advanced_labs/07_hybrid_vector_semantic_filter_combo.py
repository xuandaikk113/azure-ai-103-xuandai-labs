"""
====================================================================
LAB 06/ADV-07 · COMBO: keyword vs vector vs HYBRID (RRF) + weight + semantic rerank
               + captions + answers + filter + select + top + include_total_count
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search + semantic ranker (tự tạo index TẠM rồi xoá) — KHÔNG cần Azure OpenAI
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_API_KEY (admin key)
SDK tiền nhiệm: Azure Cognitive Search -> Azure AI Search (azure-search-documents 12.x).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/advanced_labs/07_hybrid_vector_semantic_filter_combo.py
Trọng tâm    : HYBRID = search_text (BM25) + vector_queries trong CÙNG 1 request -> gộp bằng
               Reciprocal Rank Fusion (RRF). VectorizedQuery.weight điều chỉnh độ nặng của vector so
               với phần text (text luôn weight 1.0). Thêm query_type=SEMANTIC -> L2 rerank KẾT QUẢ HYBRID.
               Đây là cấu hình Microsoft khuyến nghị cho RAG: hybrid + semantic ranker.
               ⚠ Bẫy đề: điểm @search.score của hybrid là điểm RRF (rất nhỏ, ~0.01-0.03), KHÔNG so được với BM25.
               ⚠ Bẫy đề: filter áp cho CẢ phần text lẫn vector (vector theo vector_filter_mode).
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
    SearchIndex, SimpleField, SearchableField, SearchField, SearchFieldDataType,
    VectorSearch, VectorSearchProfile, HnswAlgorithmConfiguration,
    SemanticSearch, SemanticConfiguration, SemanticPrioritizedFields, SemanticField,
)
from azure.search.documents.models import (
    VectorizedQuery, VectorFilterMode, QueryType, QueryCaptionType, QueryAnswerType,
)

# Vector đồ chơi 4 chiều [gaming, audio, office, outdoor] — thay cho embedding thật để kết quả dễ đoán.
SAMPLE_DOCUMENTS = [
    {"id": "1", "title": "Gaming Laptop X15", "category": "Laptop", "price": 1500.0,
     "content": "Powerful laptop with RTX graphics for esports titles.", "vector": [0.9, 0.1, 0.2, 0.0]},
    {"id": "2", "title": "Noise Cancelling Headphones", "category": "Audio", "price": 300.0,
     "content": "Blocks chatter in loud open offices so you can focus. Battery lasts 30 hours.",
     "vector": [0.1, 0.9, 0.6, 0.1]},
    {"id": "3", "title": "Gaming Headset 7.1", "category": "Audio", "price": 90.0,
     "content": "Surround sound headset with mic for team chat in online games.", "vector": [0.8, 0.7, 0.0, 0.0]},
    {"id": "4", "title": "Bluetooth Speaker Mini", "category": "Audio", "price": 60.0,
     "content": "Waterproof speaker for camping and beach trips.", "vector": [0.0, 0.8, 0.0, 0.9]},
    {"id": "5", "title": "Office Monitor 27", "category": "Monitor", "price": 400.0,
     "content": "Color accurate monitor for spreadsheets and design work.", "vector": [0.1, 0.0, 0.9, 0.0]},
    {"id": "6", "title": "Headphone Stand", "category": "Accessory", "price": 20.0,
     "content": "Aluminium stand to hang your headphones on the desk.", "vector": [0.1, 0.2, 0.5, 0.0]},
]
USER_QUESTION = "headphones to concentrate in a noisy office"
QUESTION_VECTOR = [0.1, 0.8, 0.7, 0.0]   # giả lập embedding của câu hỏi trên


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
    """Index có cả field text, field vector, field lọc và semantic configuration."""
    return SearchIndex(
        name=index_name,
        fields=[
            SimpleField(name="id", type=SearchFieldDataType.STRING, key=True),
            SearchableField(name="title"),
            SearchableField(name="content"),
            SimpleField(name="category", type=SearchFieldDataType.STRING, filterable=True, facetable=True),
            SimpleField(name="price", type=SearchFieldDataType.DOUBLE, filterable=True, sortable=True),
            SearchField(name="content_vector", type=SearchFieldDataType.Collection(SearchFieldDataType.SINGLE),
                        searchable=True, vector_search_dimensions=4, vector_search_profile_name="hnsw-profile"),
        ],
        vector_search=VectorSearch(
            algorithms=[HnswAlgorithmConfiguration(name="hnsw-config")],
            profiles=[VectorSearchProfile(name="hnsw-profile", algorithm_configuration_name="hnsw-config")],
        ),
        semantic_search=SemanticSearch(
            default_configuration_name="product-semantic",
            configurations=[SemanticConfiguration(
                name="product-semantic",
                prioritized_fields=SemanticPrioritizedFields(
                    title_field=SemanticField(field_name="title"),
                    content_fields=[SemanticField(field_name="content")],
                ),
            )],
        ),
    )


def wait_until_indexed(search_client: SearchClient, expected_count: int) -> None:
    """Chờ tối đa ~15s cho service index xong document vừa upload."""
    for _ in range(15):
        if search_client.get_document_count() >= expected_count:
            return
        time.sleep(1)


def run(search_client: SearchClient, scenario: str, **search_options) -> None:
    """In answers (nếu có), score, reranker score, caption, tổng số (nếu bật)."""
    print(f"\n── {scenario}")
    try:
        results = search_client.search(select=["title", "category", "price"], top=4, **search_options)
        for answer in results.get_answers() or []:
            print(f"   [ANSWER] {answer.text}")
        for document in results:
            reranker_score = document.get("@search.reranker_score")
            reranker_text = f" reranker={reranker_score:.2f}" if reranker_score is not None else ""
            print(f"   [score={document['@search.score']:.4f}{reranker_text}] {document['title']} "
                  f"({document['category']}, ${document['price']:.0f})")
            for caption in document.get("@search.captions") or []:
                print(f"       caption: {caption.text}")
        if search_options.get("include_total_count"):
            print(f"   tổng số khớp ≈ {results.get_count()}")
    except Exception as error:
        print(f"   [LỖI] {type(error).__name__}: {str(error)[:220]}")


def main() -> None:
    config = require_env("AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_API_KEY")
    credential = AzureKeyCredential(config["AZURE_SEARCH_API_KEY"])
    index_name = f"ai103-adv07-{uuid.uuid4().hex[:8]}"
    index_client = SearchIndexClient(endpoint=config["AZURE_SEARCH_ENDPOINT"], credential=credential)
    index_client.create_index(build_index(index_name))
    print(f"Đã tạo index tạm '{index_name}'.")
    try:
        search_client = SearchClient(config["AZURE_SEARCH_ENDPOINT"], index_name, credential)
        search_client.upload_documents(documents=[
            {key: value for key, value in document.items() if key != "vector"} | {"content_vector": document["vector"]}
            for document in SAMPLE_DOCUMENTS
        ])
        wait_until_indexed(search_client, len(SAMPLE_DOCUMENTS))

        def vector_query(weight: float = 1.0) -> VectorizedQuery:
            """Tạo vector query cho câu hỏi; k=50 là mức khuyến nghị khi đi kèm semantic ranker."""
            return VectorizedQuery(vector=QUESTION_VECTOR, k_nearest_neighbors=50,
                                   fields="content_vector", weight=weight)

        # 1) Chỉ keyword (BM25): 'Headphone Stand' lọt top vì trùng chữ 'headphones' dù không đúng ý.
        run(search_client, "KEYWORD only (BM25)", search_text=USER_QUESTION)
        # 2) Chỉ vector: hiểu nghĩa nhưng bỏ lỡ khi user gõ mã/tên riêng chính xác.
        run(search_client, "VECTOR only", search_text=None, vector_queries=[vector_query()])
        # 3) Hybrid: RRF gộp 2 danh sách — cân bằng cả 2 thế mạnh.
        run(search_client, "HYBRID (text + vector, weight=1.0)",
            search_text=USER_QUESTION, vector_queries=[vector_query()])
        # 4) Hybrid nghiêng về vector (câu hỏi tự nhiên dài) vs nghiêng về keyword (mã sản phẩm).
        run(search_client, "HYBRID vector weight=3.0 (ưu tiên ngữ nghĩa)",
            search_text=USER_QUESTION, vector_queries=[vector_query(3.0)])
        run(search_client, "HYBRID vector weight=0.2 (ưu tiên từ khoá)",
            search_text=USER_QUESTION, vector_queries=[vector_query(0.2)])

        # 5) COMBO đầy đủ cho RAG production:
        #    hybrid + semantic rerank + caption + answer + filter (ngân sách) + select + top + count.
        run(
            search_client, "COMBO: hybrid + SEMANTIC + caption + answer + filter + count",
            search_text=USER_QUESTION,
            vector_queries=[vector_query()],
            vector_filter_mode=VectorFilterMode.PRE_FILTER,     # lọc trước để luôn đủ K
            filter="category eq 'Audio' and price le 350",      # chỉ đồ audio trong ngân sách
            query_type=QueryType.SEMANTIC,                       # L2 rerank kết quả hybrid
            semantic_configuration_name="product-semantic",
            query_caption=QueryCaptionType.EXTRACTIVE,
            query_answer=QueryAnswerType.EXTRACTIVE,
            include_total_count=True,
        )
    finally:
        index_client.delete_index(index_name)
        print(f"\nĐã xoá index tạm '{index_name}'.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 06_rag_and_foundry_iq_grounding/advanced_labs/07_hybrid_vector_semantic_filter_combo.py
# Đã tạo index tạm 'ai103-adv07-1a2b3c4d'.
#
# ── KEYWORD only (BM25)
#    [score=3.1487] Headphone Stand (Accessory, $20)
#    [score=2.3667] Noise Cancelling Headphones (Audio, $300)
#    [score=1.5042] Office Monitor 27 (Monitor, $400)
#    [score=0.9671] Gaming Headset 7.1 (Audio, $90)
#
# ── VECTOR only
#    [score=0.9875] Noise Cancelling Headphones (Audio, $300)
#    [score=0.9002] Headphone Stand (Accessory, $20)
#    [score=0.7474] Office Monitor 27 (Monitor, $400)
#    [score=0.6963] Gaming Headset 7.1 (Audio, $90)
#
# ── HYBRID (text + vector, weight=1.0)
#    [score=0.0331] Noise Cancelling Headphones (Audio, $300)
#    [score=0.0331] Headphone Stand (Accessory, $20)
#    [score=0.0323] Office Monitor 27 (Monitor, $400)
#    [score=0.0317] Gaming Headset 7.1 (Audio, $90)
#
# ── HYBRID vector weight=3.0 (ưu tiên ngữ nghĩa)
#    [score=0.0664] Noise Cancelling Headphones (Audio, $300)
#    [score=0.0658] Headphone Stand (Accessory, $20)
#    [score=0.0645] Office Monitor 27 (Monitor, $400)
#    [score=0.0635] Gaming Headset 7.1 (Audio, $90)
#
# ── HYBRID vector weight=0.2 (ưu tiên từ khoá)
#    [score=0.0199] Headphone Stand (Accessory, $20)
#    [score=0.0197] Noise Cancelling Headphones (Audio, $300)
#    [score=0.0194] Office Monitor 27 (Monitor, $400)
#    [score=0.0190] Gaming Headset 7.1 (Audio, $90)
#
# ── COMBO: hybrid + SEMANTIC + caption + answer + filter + count
#    [score=0.0333 reranker=2.71] Noise Cancelling Headphones (Audio, $300)
#        caption: Blocks chatter in loud open offices so you can focus. Battery lasts 30 hours.
#    [score=0.0328 reranker=1.46] Gaming Headset 7.1 (Audio, $90)
#        caption: Surround sound headset with mic for team chat in online games.
#    [score=0.0161 reranker=0.87] Bluetooth Speaker Mini (Audio, $60)
#        caption: Waterproof speaker for camping and beach trips.
#    tổng số khớp ≈ 3
#
# Đã xoá index tạm 'ai103-adv07-1a2b3c4d'.
#
# ── Đọc output ──
# - Ba thang điểm khác nhau: KEYWORD là BM25 (3.1), VECTOR là 1/(2 - cosine) (0.99), HYBRID là RRF (0.03). Chỉ so trong cùng một mục.
# - KEYWORD đưa 'Headphone Stand' lên đầu vì trùng từ. HYBRID đưa tai nghe đúng ý lên đầu (hoà 0.0331 nên thứ tự có thể đổi).
# - weight=3.0 làm vector nặng hơn, tai nghe thắng rõ. weight=0.2 làm từ khoá thắng, 'Headphone Stand' lên đầu.
# - COMBO: filter chỉ giữ 3 document Audio. Câu hỏi là cụm từ, không phải câu hỏi đầy đủ, nên thường không có dòng [ANSWER].
