"""
====================================================================
LAB 06/ADV-02 · search_mode ANY vs ALL + toán tử cú pháp SIMPLE + search_fields
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search (tự tạo index TẠM rồi xoá ở cuối)
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_API_KEY (admin key)
SDK tiền nhiệm: Azure Cognitive Search -> Azure AI Search (azure-search-documents 12.x).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/advanced_labs/02_search_mode_any_all_simple_syntax.py
Trọng tâm    : SearchMode có 2 giá trị:
               - ANY ('any', MẶC ĐỊNH): khớp ÍT NHẤT 1 từ  -> recall cao, nhiều kết quả (OR ngầm)
               - ALL ('all')          : phải khớp TẤT CẢ từ -> precision cao, ít kết quả (AND ngầm)
               ⚠ Bẫy đề: với ANY, "wireless -bluetooth" = "wireless" OR (NOT bluetooth) -> ra GẦN NHƯ MỌI doc!
                 Muốn loại trừ chính xác thì dùng search_mode=ALL (hoặc viết "+wireless -bluetooth").
               Toán tử SIMPLE: + (bắt buộc)  - (loại trừ)  | (hoặc)  * (tiền tố)  "..." (cụm từ)  ( ) (nhóm)
               search_fields: giới hạn field được tìm full-text (vd chỉ 'title').
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường
import sys                      # thoát chương trình khi lỗi cấu hình
import time                     # chờ index cập nhật sau upload
import uuid                     # hậu tố ngẫu nhiên cho tên index tạm

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp .env vào os.environ (tiện cho local dev).
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
# AzureKeyCredential: API key (admin) — keyless thay thế bằng DefaultAzureCredential + RBAC.
from azure.core.credentials import AzureKeyCredential

# ── SDK Azure AI Search (tiền nhiệm: Azure Cognitive Search) ────
# SearchClient: upload + truy vấn; SearchIndexClient: tạo/xoá index.
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    SearchIndex, SimpleField, SearchableField, SearchFieldDataType,
)
# SearchMode: ANY/ALL; QueryType: dùng SIMPLE (mặc định) để thử toán tử cú pháp đơn giản.
from azure.search.documents.models import SearchMode, QueryType

SAMPLE_DOCUMENTS = [
    {"id": "1", "title": "Wireless Noise Cancelling Headphones",
     "content": "Over-ear wireless headphones with active noise cancelling for noisy offices."},
    {"id": "2", "title": "Bluetooth Speaker Mini",
     "content": "Wireless bluetooth speaker, waterproof, for outdoor trips."},
    {"id": "3", "title": "Wired Studio Headphones",
     "content": "Wired headphones for studio mixing, no battery needed."},
    {"id": "4", "title": "Wireless Gaming Mouse",
     "content": "Low latency wireless mouse for gamers with RGB lighting."},
    {"id": "5", "title": "Mechanical Keyboard Pro",
     "content": "Mechanical keyboard with hot-swappable switches. Works with any laptop."},
    {"id": "6", "title": "USB-C Charger 65W",
     "content": "Fast charger for laptops and phones."},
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


def wait_until_indexed(search_client: SearchClient, expected_count: int) -> None:
    """Chờ tối đa ~15s cho service index xong document vừa upload."""
    for _ in range(15):
        if search_client.get_document_count() >= expected_count:
            return
        time.sleep(1)


def run_query(search_client: SearchClient, label: str, search_text: str, **search_options) -> None:
    """In danh sách title khớp (đủ để so sánh số lượng kết quả giữa các option)."""
    try:
        titles = [document["title"] for document in
                  search_client.search(search_text=search_text, top=10, **search_options)]
        print(f"\n── {label}\n   {search_text!r} {search_options} -> {len(titles)} kết quả")
        for title in titles:
            print(f"     • {title}")
    except Exception as error:
        print(f"\n── {label}\n   [LỖI] {type(error).__name__}: {str(error)[:200]}")


def main() -> None:
    config = require_env("AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_API_KEY")
    credential = AzureKeyCredential(config["AZURE_SEARCH_API_KEY"])
    index_name = f"ai103-adv02-{uuid.uuid4().hex[:8]}"
    index_client = SearchIndexClient(endpoint=config["AZURE_SEARCH_ENDPOINT"], credential=credential)
    index_client.create_index(SearchIndex(name=index_name, fields=[
        SimpleField(name="id", type=SearchFieldDataType.STRING, key=True),
        SearchableField(name="title"),
        SearchableField(name="content"),
    ]))
    print(f"Đã tạo index tạm '{index_name}'.")
    try:
        search_client = SearchClient(config["AZURE_SEARCH_ENDPOINT"], index_name, credential)
        search_client.upload_documents(documents=SAMPLE_DOCUMENTS)
        wait_until_indexed(search_client, len(SAMPLE_DOCUMENTS))

        # ── 1) ANY vs ALL với nhiều từ ─────────────────────────────────────────────
        # Tình huống ANY: ô search trang thương mại điện tử — thà nhiều kết quả còn hơn trang trắng.
        run_query(search_client, "ANY (mặc định): wireless headphones", "wireless headphones",
                  search_mode=SearchMode.ANY)
        # Tình huống ALL: tra cứu chính xác (catalog kỹ thuật, pháp lý) — mọi từ đều phải có.
        run_query(search_client, "ALL: wireless headphones", "wireless headphones",
                  search_mode=SearchMode.ALL)

        # ── 2) BẪY toán tử loại trừ '-' ────────────────────────────────────────────
        # ANY: "wireless -bluetooth" = wireless OR NOT(bluetooth) -> gần như tất cả doc.
        run_query(search_client, "ANY + loại trừ (BẪY: ra gần hết)", "wireless -bluetooth",
                  search_mode=SearchMode.ANY)
        # ALL: = wireless AND NOT(bluetooth) -> đúng ý "đồ không dây nhưng không phải bluetooth".
        run_query(search_client, "ALL + loại trừ (đúng ý)", "wireless -bluetooth",
                  search_mode=SearchMode.ALL)
        # Hoặc giữ ANY nhưng thêm '+' cho từ bắt buộc.
        run_query(search_client, "ANY + '+wireless -bluetooth'", "+wireless -bluetooth",
                  search_mode=SearchMode.ANY)

        # ── 3) Các toán tử khác của cú pháp SIMPLE (query_type=SIMPLE) ─────────────
        run_query(search_client, "'|' = OR tường minh", "mouse | keyboard", query_type=QueryType.SIMPLE)
        run_query(search_client, "'*' = tiền tố (autocomplete kiểu thô)", "head*", query_type=QueryType.SIMPLE)
        run_query(search_client, "'\"...\"' = cụm từ chính xác", '"noise cancelling"', query_type=QueryType.SIMPLE)
        run_query(search_client, "'( )' = nhóm điều kiện", "wireless + (mouse | speaker)",
                  query_type=QueryType.SIMPLE, search_mode=SearchMode.ALL)

        # ── 4) search_fields: chỉ tìm trong title ─────────────────────────────────
        # Tình huống: 'laptop' xuất hiện trong mô tả phụ kiện ("works with any laptop") gây nhiễu;
        # giới hạn search_fields=["title"] để chỉ lấy sản phẩm có tên chứa từ khoá.
        run_query(search_client, "Mọi field searchable", "laptop")
        run_query(search_client, "search_fields=['title']", "laptop", search_fields=["title"])
    finally:
        index_client.delete_index(index_name)
        print(f"\nĐã xoá index tạm '{index_name}'.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 06_rag_and_foundry_iq_grounding/advanced_labs/02_search_mode_any_all_simple_syntax.py
# Đã tạo index tạm 'ai103-adv02-1a2b3c4d'.
#
# ── ANY (mặc định): wireless headphones
#    'wireless headphones' {'search_mode': <SearchMode.ANY: 'any'>} -> 4 kết quả
#      • Wireless Noise Cancelling Headphones
#      • Wired Studio Headphones
#      • Wireless Gaming Mouse
#      • Bluetooth Speaker Mini
#
# ── ALL: wireless headphones
#    'wireless headphones' {'search_mode': <SearchMode.ALL: 'all'>} -> 1 kết quả
#      • Wireless Noise Cancelling Headphones
#
# ── ANY + loại trừ (BẪY: ra gần hết)
#    'wireless -bluetooth' {'search_mode': <SearchMode.ANY: 'any'>} -> 6 kết quả
#      • Wireless Gaming Mouse
#      • Wireless Noise Cancelling Headphones
#      • Wired Studio Headphones
#      • Mechanical Keyboard Pro
#      • USB-C Charger 65W
#      • Bluetooth Speaker Mini
#
# ── ALL + loại trừ (đúng ý)
#    'wireless -bluetooth' {'search_mode': <SearchMode.ALL: 'all'>} -> 2 kết quả
#      • Wireless Gaming Mouse
#      • Wireless Noise Cancelling Headphones
#
# ── ANY + '+wireless -bluetooth'
#    '+wireless -bluetooth' {'search_mode': <SearchMode.ANY: 'any'>} -> 2 kết quả
#      • Wireless Gaming Mouse
#      • Wireless Noise Cancelling Headphones
#
# ── '|' = OR tường minh
#    'mouse | keyboard' {'query_type': <QueryType.SIMPLE: 'simple'>} -> 2 kết quả
#      • Wireless Gaming Mouse
#      • Mechanical Keyboard Pro
#
# ── '*' = tiền tố (autocomplete kiểu thô)
#    'head*' {'query_type': <QueryType.SIMPLE: 'simple'>} -> 2 kết quả
#      • Wireless Noise Cancelling Headphones
#      • Wired Studio Headphones
#
# ── '"..."' = cụm từ chính xác
#    '"noise cancelling"' {'query_type': <QueryType.SIMPLE: 'simple'>} -> 1 kết quả
#      • Wireless Noise Cancelling Headphones
#
# ── '( )' = nhóm điều kiện
#    'wireless + (mouse | speaker)' {'query_type': <QueryType.SIMPLE: 'simple'>, 'search_mode': <SearchMode.ALL: 'all'>} -> 2 kết quả
#      • Wireless Gaming Mouse
#      • Bluetooth Speaker Mini
#
# ── Mọi field searchable
#    'laptop' {} -> 1 kết quả
#      • Mechanical Keyboard Pro
#
# ── search_fields=['title']
#    'laptop' {'search_fields': ['title']} -> 0 kết quả
#
# Đã xoá index tạm 'ai103-adv02-1a2b3c4d'.
#
# ── Đọc output ──
# - Con số sau '->' là số document khớp. Thứ tự các dòng xếp theo điểm BM25, có thể khác khi chạy thật.
# - ANY ra 4, ALL ra 1 với cùng câu 'wireless headphones'.
# - 'wireless -bluetooth': ANY ra cả 6 document, ALL chỉ còn 2. Đây là bẫy hay gặp.
# - 'laptop' không khớp 'laptops', vì analyzer mặc định không đưa từ về dạng gốc. Tìm riêng ở title thì ra 0.
