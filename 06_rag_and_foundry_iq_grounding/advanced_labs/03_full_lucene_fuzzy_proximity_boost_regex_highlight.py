"""
====================================================================
LAB 06/ADV-03 · COMBO Lucene đầy đủ: fielded + fuzzy + proximity + boost + regex + wildcard
               + search_fields + highlight (pre/post tag)
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search (tự tạo index TẠM rồi xoá ở cuối)
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_API_KEY (admin key)
SDK tiền nhiệm: Azure Cognitive Search -> Azure AI Search (azure-search-documents 12.x).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/advanced_labs/03_full_lucene_fuzzy_proximity_boost_regex_highlight.py
Trọng tâm    : MỌI cú pháp dưới đây CHỈ chạy khi query_type=QueryType.FULL:
               field:term        fielded search (ưu tiên HƠN search_fields)
               term~ / term~1    fuzzy (edit distance tối đa 2, mặc định 2)      -> lỗi chính tả
               "a b"~N           proximity: 2 từ cách nhau ≤ N từ                -> cụm từ "lỏng"
               term^N            boost: tăng trọng số 1 từ                        -> ưu tiên từ quan trọng
               /regex/           regular expression                              -> mã SKU, mẫu số
               te?t / tes*       wildcard ? (1 ký tự) / * (nhiều ký tự)
               AND OR NOT && || !  toán tử boolean (viết HOA)
               highlight_fields + highlight_pre_tag/highlight_post_tag: bọc từ khớp (mặc định <em></em>).
               ⚠ Bẫy đề: highlight_pre_tag và highlight_post_tag phải đặt CẶP; chỉ field SEARCHABLE mới highlight được.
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
)
# QueryType.FULL: bật parser Lucene đầy đủ.
from azure.search.documents.models import QueryType

SAMPLE_DOCUMENTS = [
    {"id": "1", "sku": "lap-x15-2026", "title": "Gaming Laptop X15",
     "content": "Powerful gaming laptop with RTX graphics card and fast wifi."},
    {"id": "2", "sku": "lap-air-2025", "title": "Business Ultrabook Air",
     "content": "Lightweight business laptop, long battery life, travel friendly."},
    {"id": "3", "sku": "aud-nc700", "title": "Wireless Noise Cancelling Headphones",
     "content": "Headphones that cancel noise in a busy open office."},
    {"id": "4", "sku": "key-mech-01", "title": "Mechanical Keyboard Pro",
     "content": "Keyboard for gaming with fast switches. Pairs well with a laptop."},
    {"id": "5", "sku": "pol-ret-30", "title": "Return Policy",
     "content": "Return the laptop within 30 days. The battery must not be damaged."},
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


def run_lucene(search_client: SearchClient, scenario: str, search_text: str, **search_options) -> None:
    """Luôn dùng QueryType.FULL; in điểm + title + đoạn highlight (nếu có)."""
    print(f"\n── {scenario}\n   {search_text!r}")
    try:
        results = search_client.search(search_text=search_text, query_type=QueryType.FULL,
                                       top=5, **search_options)
        for document in results:
            print(f"   [score={document['@search.score']:.3f}] {document['sku']} · {document['title']}")
            # @search.highlights: dict {field: [đoạn có thẻ bọc]} — chỉ có khi truyền highlight_fields.
            for field_name, fragments in (document.get("@search.highlights") or {}).items():
                print(f"       highlight[{field_name}]: {fragments[0]}")
    except Exception as error:
        print(f"   [LỖI] {type(error).__name__}: {str(error)[:200]}")


def main() -> None:
    config = require_env("AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_API_KEY")
    credential = AzureKeyCredential(config["AZURE_SEARCH_API_KEY"])
    index_name = f"ai103-adv03-{uuid.uuid4().hex[:8]}"
    index_client = SearchIndexClient(endpoint=config["AZURE_SEARCH_ENDPOINT"], credential=credential)
    index_client.create_index(SearchIndex(name=index_name, fields=[
        SimpleField(name="id", type=SearchFieldDataType.STRING, key=True),
        # sku dùng analyzer 'keyword': giữ NGUYÊN chuỗi 1 token (không tách theo '-') -> regex/wildcard trên cả mã.
        SearchableField(name="sku", analyzer_name="keyword", filterable=True),
        SearchableField(name="title"),
        SearchableField(name="content"),
    ]))
    print(f"Đã tạo index tạm '{index_name}'.")
    try:
        search_client = SearchClient(config["AZURE_SEARCH_ENDPOINT"], index_name, credential)
        search_client.upload_documents(documents=SAMPLE_DOCUMENTS)
        wait_until_indexed(search_client, len(SAMPLE_DOCUMENTS))

        # 1) Fielded search: nhân viên kho tìm 'laptop' CHỈ trong title.
        run_lucene(search_client, "Fielded search", "title:laptop")

        # 2) Fuzzy: khách gõ sai 'keybord', 'hedphones'.
        run_lucene(search_client, "Fuzzy ~1 (lệch 1 ký tự)", "keybord~1 OR hedphones~1")

        # 3) Proximity: "laptop battery" cách nhau ≤ 5 từ (không cần liền kề như phrase).
        run_lucene(search_client, "Phrase cứng (phải liền kề)", '"laptop battery"')
        run_lucene(search_client, "Proximity ~5 (cách ≤ 5 từ)", '"laptop battery"~5')

        # 4) Boost: tìm 'gaming laptop' nhưng 'gaming' quan trọng gấp 5 lần.
        run_lucene(search_client, "Không boost", "gaming laptop")
        run_lucene(search_client, "Boost gaming^5", "gaming^5 laptop")

        # 5) Regex trên mã SKU: mọi laptop đời 2026 -> lap-xxx-2026.
        #    ponytail: SKU lưu chữ thường để khỏi lo hoa/thường (analyzer 'keyword' KHÔNG lowercase).
        run_lucene(search_client, "Regex trên field sku", "sku:/lap-.*-2026/")

        # 6) Wildcard: 'head*' (tiền tố) và 'lapt?p' (1 ký tự bất kỳ).
        run_lucene(search_client, "Wildcard * và ?", "head* OR lapt?p")

        # 7) Boolean Lucene: laptop NHƯNG không phải gaming.
        run_lucene(search_client, "Boolean AND NOT", "laptop AND NOT gaming")

        # 8) COMBO: search_fields + fielded + fuzzy + boost + highlight thẻ tuỳ biến.
        #    - search_fields=['content'] áp cho phần KHÔNG ghi field; 'title:...' vẫn ưu tiên field ghi rõ.
        #    - highlight_fields: chuỗi phân cách dấu phẩy (KHÔNG phải list) theo chữ ký SDK.
        run_lucene(
            search_client, "COMBO: search_fields + fielded + fuzzy + boost + highlight",
            "title:laptop^3 OR batery~1",
            search_fields=["content"],
            highlight_fields="title,content",
            highlight_pre_tag="<mark>",
            highlight_post_tag="</mark>",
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
# $ uv run 06_rag_and_foundry_iq_grounding/advanced_labs/03_full_lucene_fuzzy_proximity_boost_regex_highlight.py
# Đã tạo index tạm 'ai103-adv03-1a2b3c4d'.
#
# ── Fielded search
#    'title:laptop'
#    [score=1.386] lap-x15-2026 · Gaming Laptop X15
#
# ── Fuzzy ~1 (lệch 1 ký tự)
#    'keybord~1 OR hedphones~1'
#    [score=2.369] aud-nc700 · Wireless Noise Cancelling Headphones
#    [score=2.330] key-mech-01 · Mechanical Keyboard Pro
#
# ── Phrase cứng (phải liền kề)
#    '"laptop battery"'
#
# ── Proximity ~5 (cách ≤ 5 từ)
#    '"laptop battery"~5'
#    [score=0.633] lap-air-2025 · Business Ultrabook Air
#    [score=0.215] pol-ret-30 · Return Policy
#
# ── Không boost
#    'gaming laptop'
#    [score=3.936] lap-x15-2026 · Gaming Laptop X15
#    [score=1.117] key-mech-01 · Mechanical Keyboard Pro
#    [score=0.313] lap-air-2025 · Business Ultrabook Air
#    [score=0.266] pol-ret-30 · Return Policy
#
# ── Boost gaming^5
#    'gaming^5 laptop'
#    [score=12.983] lap-x15-2026 · Gaming Laptop X15
#    [score=4.482] key-mech-01 · Mechanical Keyboard Pro
#    [score=0.313] lap-air-2025 · Business Ultrabook Air
#    [score=0.266] pol-ret-30 · Return Policy
#
# ── Regex trên field sku
#    'sku:/lap-.*-2026/'
#    [score=1.000] lap-x15-2026 · Gaming Laptop X15
#
# ── Wildcard * và ?
#    'head* OR lapt?p'
#    [score=2.000] lap-x15-2026 · Gaming Laptop X15
#    [score=2.000] aud-nc700 · Wireless Noise Cancelling Headphones
#    [score=1.000] lap-air-2025 · Business Ultrabook Air
#    [score=1.000] key-mech-01 · Mechanical Keyboard Pro
#    [score=1.000] pol-ret-30 · Return Policy
#
# ── Boolean AND NOT
#    'laptop AND NOT gaming'
#    [score=0.313] lap-air-2025 · Business Ultrabook Air
#    [score=0.266] pol-ret-30 · Return Policy
#
# ── COMBO: search_fields + fielded + fuzzy + boost + highlight
#    'title:laptop^3 OR batery~1'
#    [score=4.159] lap-x15-2026 · Gaming Laptop X15
#        highlight[title]: Gaming <mark>Laptop</mark> X15
#    [score=0.795] lap-air-2025 · Business Ultrabook Air
#        highlight[content]: Lightweight business laptop, long <mark>battery</mark> life, travel friendly.
#    [score=0.674] pol-ret-30 · Return Policy
#        highlight[content]: Return the laptop within 30 days. The <mark>battery</mark> must not be damaged.
#
# Đã xoá index tạm 'ai103-adv03-1a2b3c4d'.
#
# ── Đọc output ──
# - Cụm từ cứng không in dòng nào vì 'laptop' và 'battery' không đứng liền nhau. Thêm ~5 thì ra 2 document.
# - gaming^5 làm điểm của document có 'gaming' tăng mạnh. Document chỉ có 'laptop' giữ nguyên điểm.
# - Regex và wildcard cho điểm cố định (bội của 1.000), không tính BM25.
# - highlight chỉ hiện ở field có từ khớp, bọc bằng thẻ <mark> do lab chọn.
