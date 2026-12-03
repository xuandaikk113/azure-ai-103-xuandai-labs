"""
====================================================================
LAB 06/ADV-04 · filter (OData) + facets + order_by + select + top/skip + include_total_count
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search (tự tạo index TẠM rồi xoá ở cuối)
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_API_KEY (admin key)
SDK tiền nhiệm: Azure Cognitive Search -> Azure AI Search (azure-search-documents 12.x).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/advanced_labs/04_filter_facets_orderby_select_paging.py
Trọng tâm    : Thuộc tính field QUYẾT ĐỊNH tham số query nào dùng được:
               filter   -> field phải filterable      order_by -> sortable (và KHÔNG phải collection)
               facets   -> facetable                  select   -> retrievable (hidden=False)
               search_text -> searchable              highlight -> searchable
               ⚠ Bẫy đề: filter trên field 'searchable' nhưng không 'filterable' -> LỖI 400.
               ⚠ Bẫy đề: filter so khớp NGUYÊN chuỗi (không tách từ): category eq 'laptop' KHÁC 'Laptop'.
               ⚠ Bẫy đề: skip tối đa 100.000; include_total_count là số GẦN ĐÚNG và tốn thêm chi phí.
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

# Toạ độ trung tâm TP.HCM (kinh độ trước, vĩ độ sau — đúng chuẩn GeoJSON/OData).
CUSTOMER_LOCATION = "geography'POINT(106.70 10.77)'"

SAMPLE_DOCUMENTS = [
    {"id": "1", "title": "Gaming Laptop X15", "category": "Laptop", "price": 1500.0, "rating": 4.6,
     "in_stock": True, "tags": ["gaming", "rgb"], "released": "2026-03-01T00:00:00Z",
     "store_location": {"type": "Point", "coordinates": [106.70, 10.78]}},   # Q1 HCM
    {"id": "2", "title": "Business Ultrabook Air", "category": "Laptop", "price": 1100.0, "rating": 4.3,
     "in_stock": False, "tags": ["business", "lightweight"], "released": "2025-06-15T00:00:00Z",
     "store_location": {"type": "Point", "coordinates": [105.85, 21.03]}},   # Hà Nội
    {"id": "3", "title": "Wireless Noise Cancelling Headphones", "category": "Audio", "price": 300.0,
     "rating": 4.8, "in_stock": True, "tags": ["wireless", "noise-cancelling"],
     "released": "2026-01-10T00:00:00Z", "store_location": {"type": "Point", "coordinates": [106.66, 10.76]}},
    {"id": "4", "title": "Bluetooth Speaker Mini", "category": "Audio", "price": 60.0, "rating": 4.0,
     "in_stock": True, "tags": ["wireless", "outdoor"], "released": "2024-11-20T00:00:00Z",
     "store_location": {"type": "Point", "coordinates": [108.22, 16.05]}},   # Đà Nẵng
    {"id": "5", "title": "Mechanical Keyboard Pro", "category": "Accessory", "price": 120.0, "rating": 4.7,
     "in_stock": True, "tags": ["gaming", "rgb"], "released": "2025-09-01T00:00:00Z",
     "store_location": {"type": "Point", "coordinates": [106.72, 10.80]}},
    {"id": "6", "title": "Refurbished Gaming Mouse", "category": "Accessory", "price": 25.0, "rating": None,
     "in_stock": True, "tags": ["gaming", "refurbished"], "released": "2023-02-01T00:00:00Z",
     "store_location": {"type": "Point", "coordinates": [105.85, 21.02]}},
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
    """Mỗi field bật ĐÚNG thuộc tính cần cho thao tác nó tham gia."""
    return SearchIndex(name=index_name, fields=[
        SimpleField(name="id", type=SearchFieldDataType.STRING, key=True),
        SearchableField(name="title"),                                        # full-text
        SimpleField(name="category", type=SearchFieldDataType.STRING,
                    filterable=True, facetable=True, sortable=True),           # lọc/đếm/sắp xếp nguyên chuỗi
        SimpleField(name="price", type=SearchFieldDataType.DOUBLE,
                    filterable=True, sortable=True, facetable=True),
        SimpleField(name="rating", type=SearchFieldDataType.DOUBLE, filterable=True, sortable=True),
        SimpleField(name="in_stock", type=SearchFieldDataType.BOOLEAN, filterable=True, facetable=True),
        # Collection(Edm.String): lọc bằng any()/all(); facet được; KHÔNG sortable (đa giá trị).
        SimpleField(name="tags", type=SearchFieldDataType.Collection(SearchFieldDataType.STRING),
                    filterable=True, facetable=True),
        SimpleField(name="released", type=SearchFieldDataType.DATE_TIME_OFFSET,
                    filterable=True, sortable=True, facetable=True),
        # GeographyPoint: filter/sort bằng geo.distance; KHÔNG facetable được.
        SimpleField(name="store_location", type=SearchFieldDataType.GEOGRAPHY_POINT,
                    filterable=True, sortable=True),
        # hidden=True (= retrievable False): dùng nội bộ được nhưng KHÔNG trả về client.
        SimpleField(name="cost_price", type=SearchFieldDataType.DOUBLE, filterable=True, hidden=True),
    ])


def wait_until_indexed(search_client: SearchClient, expected_count: int) -> None:
    """Chờ tối đa ~15s cho service index xong document vừa upload."""
    for _ in range(15):
        if search_client.get_document_count() >= expected_count:
            return
        time.sleep(1)


def show(search_client: SearchClient, scenario: str, **search_options) -> None:
    """Chạy search('*' mặc định) và in title + vài cột quan trọng."""
    print(f"\n── {scenario}\n   {search_options}")
    try:
        results = search_client.search(search_text=search_options.pop("search_text", "*"), **search_options)
        for document in results:
            print(f"   • {document.get('title')} | {document.get('category')} | "
                  f"price={document.get('price')} | rating={document.get('rating')}")
        if search_options.get("include_total_count"):
            print(f"   get_count() = {results.get_count()}  (tổng số khớp, GẦN ĐÚNG)")
        facets = results.get_facets()
        if facets:
            for facet_name, buckets in facets.items():
                print(f"   facet[{facet_name}]: {buckets}")
    except Exception as error:
        print(f"   [LỖI] {type(error).__name__}: {str(error)[:200]}")


def main() -> None:
    config = require_env("AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_API_KEY")
    credential = AzureKeyCredential(config["AZURE_SEARCH_API_KEY"])
    index_name = f"ai103-adv04-{uuid.uuid4().hex[:8]}"
    index_client = SearchIndexClient(endpoint=config["AZURE_SEARCH_ENDPOINT"], credential=credential)
    index_client.create_index(build_index(index_name))
    print(f"Đã tạo index tạm '{index_name}'.")
    try:
        search_client = SearchClient(config["AZURE_SEARCH_ENDPOINT"], index_name, credential)
        # cost_price chỉ để lọc nội bộ (margin) — không hiển thị cho khách.
        search_client.upload_documents(documents=[
            {**document, "cost_price": (document["price"] or 0) * 0.7} for document in SAMPLE_DOCUMENTS
        ])
        wait_until_indexed(search_client, len(SAMPLE_DOCUMENTS))

        # ═══ FILTER (OData $filter) ═══════════════════════════════════════════════
        show(search_client, "So sánh eq/ne/gt/ge/lt/le + and/or: laptop dưới 1200$",
             filter="category eq 'Laptop' and price lt 1200")
        show(search_client, "not + boolean: hàng HẾT hàng",
             filter="not in_stock")
        show(search_client, "search.in: nhiều giá trị (nhanh hơn chuỗi 'or' dài)",
             filter="search.in(category, 'Audio,Accessory')")
        show(search_client, "search.in với delimiter tuỳ chọn ('|')",
             filter="search.in(category, 'Audio|Laptop', '|')")
        show(search_client, "Collection any(): sản phẩm có tag 'gaming'",
             filter="tags/any(tag: tag eq 'gaming')")
        show(search_client, "Collection all(): KHÔNG có tag nào là 'refurbished'",
             filter="tags/all(tag: tag ne 'refurbished')")
        show(search_client, "DateTimeOffset: hàng ra mắt từ 2026",
             filter="released ge 2026-01-01T00:00:00Z")
        show(search_client, "null: sản phẩm CHƯA có đánh giá",
             filter="rating eq null")
        show(search_client, "geo.distance (km): cửa hàng trong bán kính 10km quanh khách",
             filter=f"geo.distance(store_location, {CUSTOMER_LOCATION}) le 10")
        show(search_client, "search.ismatch: full-text BÊN TRONG filter (kết hợp or với điều kiện khác)",
             filter="search.ismatch('wireless', 'title') or price lt 50")
        # (Đưa 'cost_price' vào select sẽ lỗi 400 vì field không retrievable.)
        show(search_client, "Field hidden vẫn LỌC được (margin nội bộ) nhưng không trả về",
             filter="cost_price lt 100")

        # ═══ FACETS ══════════════════════════════════════════════════════════════
        # Cú pháp: "field[,count:N][,sort:count|-count|value|-value][,interval:X][,values:a|b|c]"
        show(search_client, "Facet đơn giản (mặc định top 10, sort theo count)",
             facets=["category", "tags"], top=0)
        show(search_client, "Facet count + sort theo giá trị",
             facets=["tags,count:3,sort:value"], top=0)
        show(search_client, "Facet số: interval (khoảng giá 500$)",
             facets=["price,interval:500"], top=0)
        show(search_client, "Facet số: values (mốc tuỳ chọn 100|500|1000)",
             facets=["price,values:100|500|1000"], top=0)
        show(search_client, "Facet ngày: interval:year",
             facets=["released,interval:year"], top=0)

        # ═══ ORDER BY (tối đa 32 mệnh đề; mặc định sort theo @search.score desc) ═════════
        show(search_client, "Sắp theo giá tăng dần", order_by=["price asc"], select=["title", "price"])
        show(search_client, "Nhiều khoá: rating giảm dần rồi giá tăng dần",
             order_by=["rating desc", "price asc"], select=["title", "rating", "price"])
        show(search_client, "Theo khoảng cách tới khách (gần nhất trước)",
             order_by=[f"geo.distance(store_location, {CUSTOMER_LOCATION}) asc"], select=["title"])
        show(search_client, "search.score() rồi tie-break theo giá",
             search_text="gaming", order_by=["search.score() desc", "price asc"])

        # ═══ SELECT + PAGING + COUNT ═══════════════════════════════════════════════
        show(search_client, "select: chỉ trả 2 field (payload nhỏ cho UI mobile)",
             select=["title", "price"], top=3)
        show(search_client, "Trang 1: top=2 skip=0 + include_total_count",
             order_by=["price desc"], top=2, skip=0, include_total_count=True)
        show(search_client, "Trang 2: top=2 skip=2", order_by=["price desc"], top=2, skip=2)

        # ═══ BẪY: filter trên field KHÔNG filterable ═══════════════════════════════
        show(search_client, "BẪY: filter trên 'title' (searchable, không filterable) -> lỗi 400",
             filter="title eq 'Gaming Laptop X15'")
    finally:
        index_client.delete_index(index_name)
        print(f"\nĐã xoá index tạm '{index_name}'.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 06_rag_and_foundry_iq_grounding/advanced_labs/04_filter_facets_orderby_select_paging.py
# Đã tạo index tạm 'ai103-adv04-1a2b3c4d'.
#
# ── So sánh eq/ne/gt/ge/lt/le + and/or: laptop dưới 1200$
#    {'filter': "category eq 'Laptop' and price lt 1200"}
#    • Business Ultrabook Air | Laptop | price=1100.0 | rating=4.3
#
# ── not + boolean: hàng HẾT hàng
#    {'filter': 'not in_stock'}
#    • Business Ultrabook Air | Laptop | price=1100.0 | rating=4.3
#
# ── search.in: nhiều giá trị (nhanh hơn chuỗi 'or' dài)
#    {'filter': "search.in(category, 'Audio,Accessory')"}
#    • Wireless Noise Cancelling Headphones | Audio | price=300.0 | rating=4.8
#    • Bluetooth Speaker Mini | Audio | price=60.0 | rating=4.0
#    • Mechanical Keyboard Pro | Accessory | price=120.0 | rating=4.7
#    • Refurbished Gaming Mouse | Accessory | price=25.0 | rating=None
#
# ── search.in với delimiter tuỳ chọn ('|')
#    {'filter': "search.in(category, 'Audio|Laptop', '|')"}
#    • Gaming Laptop X15 | Laptop | price=1500.0 | rating=4.6
#    • Business Ultrabook Air | Laptop | price=1100.0 | rating=4.3
#    • Wireless Noise Cancelling Headphones | Audio | price=300.0 | rating=4.8
#    • Bluetooth Speaker Mini | Audio | price=60.0 | rating=4.0
#
# ── Collection any(): sản phẩm có tag 'gaming'
#    {'filter': "tags/any(tag: tag eq 'gaming')"}
#    • Gaming Laptop X15 | Laptop | price=1500.0 | rating=4.6
#    • Mechanical Keyboard Pro | Accessory | price=120.0 | rating=4.7
#    • Refurbished Gaming Mouse | Accessory | price=25.0 | rating=None
#
# ── Collection all(): KHÔNG có tag nào là 'refurbished'
#    {'filter': "tags/all(tag: tag ne 'refurbished')"}
#    • Gaming Laptop X15 | Laptop | price=1500.0 | rating=4.6
#    • Business Ultrabook Air | Laptop | price=1100.0 | rating=4.3
#    • Wireless Noise Cancelling Headphones | Audio | price=300.0 | rating=4.8
# ... (còn 2 dòng tương tự)
#
# ── DateTimeOffset: hàng ra mắt từ 2026
#    {'filter': 'released ge 2026-01-01T00:00:00Z'}
#    • Gaming Laptop X15 | Laptop | price=1500.0 | rating=4.6
#    • Wireless Noise Cancelling Headphones | Audio | price=300.0 | rating=4.8
#
# ── null: sản phẩm CHƯA có đánh giá
#    {'filter': 'rating eq null'}
#    • Refurbished Gaming Mouse | Accessory | price=25.0 | rating=None
#
# ── geo.distance (km): cửa hàng trong bán kính 10km quanh khách
#    {'filter': "geo.distance(store_location, geography'POINT(106.70 10.77)') le 10"}
#    • Gaming Laptop X15 | Laptop | price=1500.0 | rating=4.6
#    • Wireless Noise Cancelling Headphones | Audio | price=300.0 | rating=4.8
#    • Mechanical Keyboard Pro | Accessory | price=120.0 | rating=4.7
#
# ── search.ismatch: full-text BÊN TRONG filter (kết hợp or với điều kiện khác)
#    {'filter': "search.ismatch('wireless', 'title') or price lt 50"}
#    • Wireless Noise Cancelling Headphones | Audio | price=300.0 | rating=4.8
#    • Refurbished Gaming Mouse | Accessory | price=25.0 | rating=None
#
# ── Field hidden vẫn LỌC được (margin nội bộ) nhưng không trả về
#    {'filter': 'cost_price lt 100'}
#    • Bluetooth Speaker Mini | Audio | price=60.0 | rating=4.0
#    • Mechanical Keyboard Pro | Accessory | price=120.0 | rating=4.7
#    • Refurbished Gaming Mouse | Accessory | price=25.0 | rating=None
#
# ── Facet đơn giản (mặc định top 10, sort theo count)
#    {'facets': ['category', 'tags'], 'top': 0}
#    facet[category]: [{'count': 2, 'value': 'Accessory'}, {'count': 2, 'value': 'Audio'}, {'count': 2, 'value': 'Laptop'}]
#    facet[tags]: [{'count': 3, 'value': 'gaming'}, {'count': 2, 'value': 'rgb'}, {'count': 2, 'value': 'wireless'}, {'count': 1, 'value': 'business'}, {'count': 1, 'value': 'lightweight'}, {'count': 1, 'value': 'noise-cancelling'}, {'count': 1, 'value': 'outdoor'}, {'count': 1, 'value': 'refurbished'}]
#
# ── Facet count + sort theo giá trị
#    {'facets': ['tags,count:3,sort:value'], 'top': 0}
#    facet[tags]: [{'count': 1, 'value': 'business'}, {'count': 3, 'value': 'gaming'}, {'count': 1, 'value': 'lightweight'}]
#
# ── Facet số: interval (khoảng giá 500$)
#    {'facets': ['price,interval:500'], 'top': 0}
#    facet[price]: [{'count': 4, 'value': 0.0}, {'count': 1, 'value': 1000.0}, {'count': 1, 'value': 1500.0}]
#
# ── Facet số: values (mốc tuỳ chọn 100|500|1000)
#    {'facets': ['price,values:100|500|1000'], 'top': 0}
#    facet[price]: [{'count': 2, 'to': 100.0}, {'count': 2, 'from': 100.0, 'to': 500.0}, {'count': 0, 'from': 500.0, 'to': 1000.0}, {'count': 2, 'from': 1000.0}]
#
# ── Facet ngày: interval:year
#    {'facets': ['released,interval:year'], 'top': 0}
#    facet[released]: [{'count': 1, 'value': '2023-01-01T00:00:00Z'}, {'count': 1, 'value': '2024-01-01T00:00:00Z'}, {'count': 2, 'value': '2025-01-01T00:00:00Z'}, {'count': 2, 'value': '2026-01-01T00:00:00Z'}]
#
# ── Sắp theo giá tăng dần
#    {'order_by': ['price asc'], 'select': ['title', 'price']}
#    • Refurbished Gaming Mouse | None | price=25.0 | rating=None
#    • Bluetooth Speaker Mini | None | price=60.0 | rating=None
#    • Mechanical Keyboard Pro | None | price=120.0 | rating=None
# ... (còn 3 dòng tương tự)
#
# ── Nhiều khoá: rating giảm dần rồi giá tăng dần
#    {'order_by': ['rating desc', 'price asc'], 'select': ['title', 'rating', 'price']}
#    • Wireless Noise Cancelling Headphones | None | price=300.0 | rating=4.8
#    • Mechanical Keyboard Pro | None | price=120.0 | rating=4.7
#    • Gaming Laptop X15 | None | price=1500.0 | rating=4.6
#    • Business Ultrabook Air | None | price=1100.0 | rating=4.3
#    • Bluetooth Speaker Mini | None | price=60.0 | rating=4.0
#    • Refurbished Gaming Mouse | None | price=25.0 | rating=None
#
# ── Theo khoảng cách tới khách (gần nhất trước)
#    {'order_by': ["geo.distance(store_location, geography'POINT(106.70 10.77)') asc"], 'select': ['title']}
#    • Gaming Laptop X15 | None | price=None | rating=None
#    • Mechanical Keyboard Pro | None | price=None | rating=None
#    • Wireless Noise Cancelling Headphones | None | price=None | rating=None
#    • Bluetooth Speaker Mini | None | price=None | rating=None
#    • Refurbished Gaming Mouse | None | price=None | rating=None
#    • Business Ultrabook Air | None | price=None | rating=None
#
# ── search.score() rồi tie-break theo giá
#    {'search_text': 'gaming', 'order_by': ['search.score() desc', 'price asc']}
#    • Refurbished Gaming Mouse | Accessory | price=25.0 | rating=None
#    • Gaming Laptop X15 | Laptop | price=1500.0 | rating=4.6
#
# ── select: chỉ trả 2 field (payload nhỏ cho UI mobile)
#    {'select': ['title', 'price'], 'top': 3}
#    • Gaming Laptop X15 | None | price=1500.0 | rating=None
#    • Business Ultrabook Air | None | price=1100.0 | rating=None
#    • Wireless Noise Cancelling Headphones | None | price=300.0 | rating=None
#
# ── Trang 1: top=2 skip=0 + include_total_count
#    {'order_by': ['price desc'], 'top': 2, 'skip': 0, 'include_total_count': True}
#    • Gaming Laptop X15 | Laptop | price=1500.0 | rating=4.6
#    • Business Ultrabook Air | Laptop | price=1100.0 | rating=4.3
#    get_count() = 6  (tổng số khớp, GẦN ĐÚNG)
#
# ── Trang 2: top=2 skip=2
#    {'order_by': ['price desc'], 'top': 2, 'skip': 2}
#    • Wireless Noise Cancelling Headphones | Audio | price=300.0 | rating=4.8
#    • Mechanical Keyboard Pro | Accessory | price=120.0 | rating=4.7
#
# ── BẪY: filter trên 'title' (searchable, không filterable) -> lỗi 400
#    {'filter': "title eq 'Gaming Laptop X15'"}
#    [LỖI] HttpResponseError: (InvalidRequestParameter) Invalid expression: 'title' is not a filterable field. Only filterable fields can be used in filter expressions.
# Parameter name: $filter
# Code: InvalidRequestParameter
# Messag
#
# Đã xoá index tạm 'ai103-adv04-1a2b3c4d'.
#
# ── Đọc output ──
# - filter chỉ chọn document, không chấm điểm. Không có order_by thì thứ tự các dòng có thể khác.
# - None ở category / rating trong phần select nghĩa là field không được trả về, không phải dữ liệu bị thiếu. Riêng chuột Refurbished thật sự có rating=None.
# - Facet: count là số document trong nhóm. Với interval, value là mốc đầu khoảng: 500.0 không có document nên mẫu này bỏ qua. 'to' không gồm mốc cuối, 'from' gồm mốc đầu.
# - get_count() = 6 là tổng khớp, không phải số dòng của trang (top=2). Dòng lỗi bị cắt ở 200 ký tự nên kết thúc giữa từ.
