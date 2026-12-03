"""
====================================================================
LAB 06/ADV-01 · query_type: SIMPLE vs FULL vs SEMANTIC — cùng 1 câu, 3 cách hiểu
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search (tự tạo index TẠM rồi xoá ở cuối)
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_API_KEY (admin key: cần quyền tạo/xoá index)
SDK tiền nhiệm: Azure Cognitive Search -> Azure AI Search (azure-search-documents 12.x).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/advanced_labs/01_query_type_simple_full_semantic.py
Trọng tâm    : QueryType có ĐÚNG 3 giá trị (SDK 12.1.0):
               - SIMPLE   ('simple', MẶC ĐỊNH): cú pháp đơn giản  + - | * "..." ( ) — không fuzzy/regex/field:
               - FULL     ('full')            : Lucene đầy đủ  field:  ~ (fuzzy/proximity)  ^ (boost)  /regex/
               - SEMANTIC ('semantic')        : L1 dùng cú pháp SIMPLE + L2 semantic ranker (cần semantic config)
               ⚠ Bẫy đề: "vector"/"hybrid" KHÔNG phải QueryType — vector đi qua vector_queries=[...].
               ⚠ Bẫy đề: query_type=SEMANTIC KHÔNG hiểu cú pháp Lucene (title:..., ~, ^) -> coi như chữ thường.
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường
import sys                      # thoát chương trình khi lỗi cấu hình
import time                     # chờ index cập nhật sau khi upload
import uuid                     # sinh hậu tố ngẫu nhiên cho tên index tạm

# Windows: console mặc định cp1252 không in được tiếng Việt -> ép stdout sang UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp file .env vào os.environ (tiện cho local dev, không phải SDK Azure).
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
# AzureKeyCredential: xác thực bằng API key (admin key mới tạo/xoá được index).
# Keyless thay thế: azure.identity.DefaultAzureCredential + RBAC Search Service Contributor.
from azure.core.credentials import AzureKeyCredential

# ── SDK Azure AI Search (tiền nhiệm: Azure Cognitive Search, cùng gói azure-search-documents) ──
# SearchClient: data plane — upload document + truy vấn trên 1 index.
from azure.search.documents import SearchClient
# SearchIndexClient: control plane — tạo/xoá index.
from azure.search.documents.indexes import SearchIndexClient
# Các class định nghĩa schema index + semantic configuration.
from azure.search.documents.indexes.models import (
    SearchIndex, SimpleField, SearchableField, SearchFieldDataType,
    SemanticSearch, SemanticConfiguration, SemanticPrioritizedFields, SemanticField,
)
# QueryType: enum chọn "bộ phân tích cú pháp" cho search_text.
from azure.search.documents.models import QueryType

SEMANTIC_CONFIGURATION_NAME = "products-semantic"

# Dữ liệu mẫu: catalog sản phẩm + chính sách (dùng chung ý tưởng cho mọi advanced lab).
SAMPLE_DOCUMENTS = [
    {"id": "1", "title": "Gaming Laptop X15", "category": "Laptop",
     "content": "Powerful gaming laptop with RTX graphics, 16GB RAM and fast wifi 6E."},
    {"id": "2", "title": "Business Ultrabook Air", "category": "Laptop",
     "content": "Lightweight business laptop with long battery life, ideal for travel."},
    {"id": "3", "title": "Wireless Noise Cancelling Headphones", "category": "Audio",
     "content": "Over-ear headphones with active noise cancelling, perfect for noisy offices and flights."},
    {"id": "4", "title": "Bluetooth Speaker Mini", "category": "Audio",
     "content": "Waterproof portable speaker for outdoor trips. Battery lasts 12 hours."},
    {"id": "5", "title": "Mechanical Keyboard Pro", "category": "Accessory",
     "content": "Mechanical keyboard with RGB lighting and hot-swappable switches for gamers."},
    {"id": "6", "title": "Return and Refund Policy", "category": "Policy",
     "content": "You can return any product within 30 days for a full refund. Laptops must be unopened."},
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
    """Index tạm: 3 field text searchable + semantic configuration (để thử QueryType.SEMANTIC)."""
    return SearchIndex(
        name=index_name,
        fields=[
            SimpleField(name="id", type=SearchFieldDataType.STRING, key=True),
            SearchableField(name="title"),
            SearchableField(name="content"),
            SearchableField(name="category", filterable=True, facetable=True),
        ],
        semantic_search=SemanticSearch(
            # default_configuration_name: đặt thì query SEMANTIC không cần truyền semantic_configuration_name.
            default_configuration_name=SEMANTIC_CONFIGURATION_NAME,
            configurations=[SemanticConfiguration(
                name=SEMANTIC_CONFIGURATION_NAME,
                prioritized_fields=SemanticPrioritizedFields(
                    title_field=SemanticField(field_name="title"),
                    content_fields=[SemanticField(field_name="content")],
                ),
            )],
        ),
    )


def wait_until_indexed(search_client: SearchClient, expected_count: int) -> None:
    """Upload là bất đồng bộ phía service -> chờ tối đa ~15s cho đủ document."""
    for _ in range(15):
        if search_client.get_document_count() >= expected_count:
            return
        time.sleep(1)


def run_query(search_client: SearchClient, label: str, search_text: str, **search_options) -> None:
    """Chạy 1 truy vấn và in tiêu đề + điểm; lỗi (vd semantic chưa bật) thì in lỗi rồi đi tiếp."""
    print(f"\n── {label}\n   search_text={search_text!r} options={ {k: str(v) for k, v in search_options.items()} }")
    try:
        results = search_client.search(search_text=search_text, top=3, **search_options)
        found_any = False
        for document in results:
            found_any = True
            reranker_score = document.get("@search.reranker_score")
            reranker_text = f" reranker={reranker_score:.2f}" if reranker_score is not None else ""
            print(f"   [score={document['@search.score']:.3f}{reranker_text}] {document['title']}")
        if not found_any:
            print("   (không có kết quả)")
    except Exception as error:
        print(f"   [LỖI] {type(error).__name__}: {str(error)[:200]}")


def main() -> None:
    config = require_env("AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_API_KEY")
    credential = AzureKeyCredential(config["AZURE_SEARCH_API_KEY"])
    index_name = f"ai103-adv01-{uuid.uuid4().hex[:8]}"   # tên tạm, tránh đụng index thật

    index_client = SearchIndexClient(endpoint=config["AZURE_SEARCH_ENDPOINT"], credential=credential)
    index_client.create_index(build_index(index_name))
    print(f"Đã tạo index tạm '{index_name}'.")
    try:
        search_client = SearchClient(config["AZURE_SEARCH_ENDPOINT"], index_name, credential)
        search_client.upload_documents(documents=SAMPLE_DOCUMENTS)
        wait_until_indexed(search_client, len(SAMPLE_DOCUMENTS))

        # ── CA 1: gõ sai chính tả "laptp" (khách hàng gõ vội trên mobile) ─────────────
        # SIMPLE: '~' KHÔNG có nghĩa fuzzy -> không tìm thấy gì.
        run_query(search_client, "SIMPLE + 'laptp~1' (fuzzy KHÔNG được hỗ trợ)", "laptp~1",
                  query_type=QueryType.SIMPLE)
        # FULL: 'laptp~1' = fuzzy, cho phép lệch 1 ký tự (edit distance) -> ra laptop.
        run_query(search_client, "FULL + 'laptp~1' (fuzzy Lucene)", "laptp~1",
                  query_type=QueryType.FULL)

        # ── CA 2: tìm theo field cụ thể — admin muốn 'laptop' CHỈ trong title ──────────
        # SIMPLE: 'title:laptop' bị coi là chữ thường -> khớp mọi nơi có 'title'/'laptop'.
        run_query(search_client, "SIMPLE + 'title:laptop' (không hiểu fielded search)", "title:laptop",
                  query_type=QueryType.SIMPLE)
        # FULL: fielded search — chỉ khớp trong field title.
        run_query(search_client, "FULL + 'title:laptop' (fielded search)", "title:laptop",
                  query_type=QueryType.FULL)

        # ── CA 3: câu hỏi tự nhiên (chatbot RAG) — người dùng không biết từ khoá chính xác ─
        natural_question = "which device helps me focus in a loud open office?"
        # SIMPLE: chỉ BM25 từ khoá -> phụ thuộc trùng chữ ('office').
        run_query(search_client, "SIMPLE + câu hỏi tự nhiên (BM25 thuần)", natural_question,
                  query_type=QueryType.SIMPLE)
        # SEMANTIC: L1 BM25 lấy ứng viên -> L2 mô hình đọc hiểu xếp lại (tai nghe chống ồn lên đầu).
        # Không cần semantic_configuration_name vì index đã có default_configuration_name.
        run_query(search_client, "SEMANTIC + câu hỏi tự nhiên (L2 rerank)", natural_question,
                  query_type=QueryType.SEMANTIC)

        # ── CA 4: không truyền query_type -> mặc định là SIMPLE ────────────────────────
        run_query(search_client, "Không truyền query_type (= SIMPLE mặc định)", "laptp~1")
    finally:
        # Dọn dẹp: luôn xoá index tạm, kể cả khi lỗi giữa chừng.
        index_client.delete_index(index_name)
        print(f"\nĐã xoá index tạm '{index_name}'.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 06_rag_and_foundry_iq_grounding/advanced_labs/01_query_type_simple_full_semantic.py
# Đã tạo index tạm 'ai103-adv01-1a2b3c4d'.
#
# ── SIMPLE + 'laptp~1' (fuzzy KHÔNG được hỗ trợ)
#    search_text='laptp~1' options={'query_type': 'QueryType.SIMPLE'}
#    (không có kết quả)
#
# ── FULL + 'laptp~1' (fuzzy Lucene)
#    search_text='laptp~1' options={'query_type': 'QueryType.FULL'}
#    [score=2.932] Gaming Laptop X15
#    [score=1.708] Business Ultrabook Air
#
# ── SIMPLE + 'title:laptop' (không hiểu fielded search)
#    search_text='title:laptop' options={'query_type': 'QueryType.SIMPLE'}
#    [score=3.665] Gaming Laptop X15
#    [score=2.135] Business Ultrabook Air
#
# ── FULL + 'title:laptop' (fielded search)
#    search_text='title:laptop' options={'query_type': 'QueryType.FULL'}
#    [score=1.606] Gaming Laptop X15
#
# ── SIMPLE + câu hỏi tự nhiên (BM25 thuần)
#    search_text='which device helps me focus in a loud open office?' options={'query_type': 'QueryType.SIMPLE'}
#    [score=1.356] Return and Refund Policy
#
# ── SEMANTIC + câu hỏi tự nhiên (L2 rerank)
#    search_text='which device helps me focus in a loud open office?' options={'query_type': 'QueryType.SEMANTIC'}
#    [score=1.356 reranker=0.58] Return and Refund Policy
#
# ── Không truyền query_type (= SIMPLE mặc định)
#    search_text='laptp~1' options={}
#    (không có kết quả)
#
# Đã xoá index tạm 'ai103-adv01-1a2b3c4d'.
#
# ── Đọc output ──
# - score là điểm BM25 (không có trần trên). reranker là điểm L2, thang 0-4, chỉ có khi dùng SEMANTIC.
# - CA 1: cùng 'laptp~1', SIMPLE ra 0 kết quả, FULL ra 2. Không truyền query_type thì giống hệt SIMPLE.
# - CA 2: FULL 'title:laptop' chỉ ra document có 'laptop' trong title. Dòng SIMPLE là ý định của lab; tuỳ cách tách dấu ':' có thể ra 0.
# - CA 3: L1 chỉ khớp document 6, nhờ chữ 'a'. Tai nghe không trùng từ nào ('office' khác 'offices'), nên L2 không có nó để xếp lên. L2 không tự thêm ứng viên.
