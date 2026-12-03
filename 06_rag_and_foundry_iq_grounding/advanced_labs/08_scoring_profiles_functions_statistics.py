"""
====================================================================
LAB 06/ADV-08 · Scoring profile: text weights + 4 hàm (magnitude/freshness/distance/tag)
               × 4 interpolation × 6 aggregation + scoring_parameters + scoring_statistics + session_id
               + BM25 similarity (k1, b) + semantic ranking_order (BoostedRerankerScore)
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search (tự tạo index TẠM rồi xoá ở cuối)
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_API_KEY (admin key)
SDK tiền nhiệm: Azure Cognitive Search -> Azure AI Search (azure-search-documents 12.x).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/advanced_labs/08_scoring_profiles_functions_statistics.py
Trọng tâm    : Scoring profile chỉnh @search.score của phần FULL-TEXT (BM25) — gắn lên index, chọn lúc query
               bằng scoring_profile="tên" (hoặc default_scoring_profile trên index).
               4 hàm:  magnitude (số: rating, lượt bán) | freshness (DateTimeOffset: tin mới)
                       distance (GeographyPoint: gần tôi) | tag (string/collection: khớp sở thích user)
               interpolation: linear (mặc định) | constant | quadratic | logarithmic
               function_aggregation: sum (mặc định) | average | minimum | maximum | firstMatching | product
               ⚠ Bẫy đề: boost phải > 0 và ≠ 1.0. Field dùng trong hàm phải FILTERABLE.
               ⚠ Bẫy đề: scoring_parameters định dạng "tên-giá trị": "mylocation--122.2,44.8", "mytags-gaming,rgb".
               ⚠ Bẫy đề: scoring profile KHÔNG đổi điểm vector thuần; semantic chỉ dùng nó khi ranking_order=BoostedRerankerScore.
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường
import sys                      # thoát khi lỗi cấu hình
import time                     # chờ index cập nhật
import uuid                     # tên index tạm
from datetime import datetime, timedelta, timezone   # tạo ngày "mới/cũ" + thời hạn freshness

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
    # Scoring profile + 4 loại hàm + tham số của từng hàm
    ScoringProfile, TextWeights,
    MagnitudeScoringFunction, MagnitudeScoringParameters,
    FreshnessScoringFunction, FreshnessScoringParameters,
    DistanceScoringFunction, DistanceScoringParameters,
    TagScoringFunction, TagScoringParameters,
    ScoringFunctionInterpolation, ScoringFunctionAggregation,
    # Thuật toán tương đồng BM25 (chỉ đặt lúc TẠO index)
    BM25SimilarityAlgorithm,
    # Semantic config có ranking_order
    SemanticSearch, SemanticConfiguration, SemanticPrioritizedFields, SemanticField, RankingOrder,
)
from azure.search.documents.models import ScoringStatistics, QueryType

NOW = datetime.now(timezone.utc)
SAMPLE_DOCUMENTS = [
    {"id": "1", "title": "Laptop review: Gaming X15", "content": "Laptop with great gaming performance.",
     "rating": 4.9, "published": (NOW - timedelta(days=400)).isoformat(), "tags": ["gaming"],
     "store_location": {"type": "Point", "coordinates": [105.85, 21.03]}},   # Hà Nội
    {"id": "2", "title": "Laptop review: Business Air", "content": "Laptop for office work and travel.",
     "rating": 3.1, "published": (NOW - timedelta(days=2)).isoformat(), "tags": ["business"],
     "store_location": {"type": "Point", "coordinates": [106.70, 10.78]}},   # TP.HCM
    {"id": "3", "title": "Laptop deals this week", "content": "Discounted laptop bundles with keyboard.",
     "rating": 4.0, "published": (NOW - timedelta(days=10)).isoformat(), "tags": ["gaming", "rgb"],
     "store_location": {"type": "Point", "coordinates": [108.22, 16.05]}},   # Đà Nẵng
    {"id": "4", "title": "Keyboard guide", "content": "How to pair a laptop with a mechanical keyboard.",
     "rating": 4.5, "published": (NOW - timedelta(days=60)).isoformat(), "tags": ["rgb"],
     "store_location": {"type": "Point", "coordinates": [106.66, 10.76]}},   # TP.HCM
]
CUSTOMER_IN_HCMC = "mylocation--106.70,10.77"   # "tên-giá trị": tên tham số + '-' + "kinh độ,vĩ độ"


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


def magnitude_function(interpolation: ScoringFunctionInterpolation) -> MagnitudeScoringFunction:
    """Rating 0 -> 5 được boost tăng dần (x3) theo kiểu nội suy truyền vào."""
    return MagnitudeScoringFunction(
        field_name="rating", boost=3.0, interpolation=interpolation,
        parameters=MagnitudeScoringParameters(
            boosting_range_start=0, boosting_range_end=5,
            should_boost_beyond_range_by_constant=False,   # giá trị vượt range_end KHÔNG được boost thêm
        ),
    )


def freshness_function() -> FreshnessScoringFunction:
    """Bài đăng trong 30 ngày gần đây được boost (x5), càng mới càng cao."""
    return FreshnessScoringFunction(
        field_name="published", boost=5.0, interpolation=ScoringFunctionInterpolation.QUADRATIC,
        parameters=FreshnessScoringParameters(boosting_duration=timedelta(days=30)),
    )


def build_scoring_profiles() -> list:
    """Tạo nhiều profile để so sánh từng hàm/interpolation/aggregation."""
    profiles = [
        # TextWeights: khớp ở title quan trọng gấp 5 lần content.
        ScoringProfile(name="title-boost", text_weights=TextWeights(weights={"title": 5.0, "content": 1.0})),
        ScoringProfile(name="fresh", functions=[freshness_function()]),
        ScoringProfile(name="nearby", functions=[DistanceScoringFunction(
            field_name="store_location", boost=4.0,
            parameters=DistanceScoringParameters(reference_point_parameter="mylocation", boosting_distance=20),
        )]),
        ScoringProfile(name="my-tags", functions=[TagScoringFunction(
            field_name="tags", boost=4.0, parameters=TagScoringParameters(tags_parameter="mytags"),
        )]),
    ]
    # Mỗi interpolation 1 profile magnitude -> thấy hình dạng đường boost khác nhau.
    for interpolation in ScoringFunctionInterpolation:
        profiles.append(ScoringProfile(name=f"popular-{interpolation.value}",
                                       functions=[magnitude_function(interpolation)]))
    # Mỗi aggregation 1 profile 2 hàm (rating + freshness) -> thấy cách gộp điểm các hàm.
    for aggregation in ScoringFunctionAggregation:
        profiles.append(ScoringProfile(
            name=f"combo-{aggregation.value.lower()}",
            functions=[magnitude_function(ScoringFunctionInterpolation.LINEAR), freshness_function()],
            function_aggregation=aggregation,
        ))
    return profiles


def build_index(index_name: str) -> SearchIndex:
    return SearchIndex(
        name=index_name,
        fields=[
            SimpleField(name="id", type=SearchFieldDataType.STRING, key=True),
            SearchableField(name="title"),
            SearchableField(name="content"),
            # Field dùng cho hàm scoring phải filterable.
            SimpleField(name="rating", type=SearchFieldDataType.DOUBLE, filterable=True, sortable=True),
            SimpleField(name="published", type=SearchFieldDataType.DATE_TIME_OFFSET, filterable=True),
            SimpleField(name="tags", type=SearchFieldDataType.Collection(SearchFieldDataType.STRING),
                        filterable=True),
            SimpleField(name="store_location", type=SearchFieldDataType.GEOGRAPHY_POINT, filterable=True),
        ],
        scoring_profiles=build_scoring_profiles(),
        default_scoring_profile=None,   # đặt tên profile ở đây -> mọi query KHÔNG truyền scoring_profile sẽ dùng nó
        # BM25: k1 (mặc định 1.2) = độ bão hoà tần suất từ; b (mặc định 0.75) = chuẩn hoá theo độ dài doc.
        # b=0 -> doc dài không bị phạt (văn bản pháp lý dài vẫn lên top). Chỉ đặt được khi TẠO index.
        similarity=BM25SimilarityAlgorithm(k1=1.2, b=0.75),
        semantic_search=SemanticSearch(configurations=[SemanticConfiguration(
            name="boosted-semantic",
            prioritized_fields=SemanticPrioritizedFields(
                title_field=SemanticField(field_name="title"),
                content_fields=[SemanticField(field_name="content")],
            ),
            # BOOSTED_RERANKER_SCORE: semantic xếp theo reranker score ĐÃ nhân với scoring profile.
            # RERANKER_SCORE (mặc định): bỏ qua scoring profile ở bước xếp hạng cuối.
            ranking_order=RankingOrder.BOOSTED_RERANKER_SCORE,
        )]),
    )


def wait_until_indexed(search_client: SearchClient, expected_count: int) -> None:
    """Chờ tối đa ~15s cho service index xong document vừa upload."""
    for _ in range(15):
        if search_client.get_document_count() >= expected_count:
            return
        time.sleep(1)


def run(search_client: SearchClient, scenario: str, **search_options) -> None:
    """Luôn tìm 'laptop' để chỉ khác nhau ở cách chấm điểm."""
    print(f"\n── {scenario}")
    try:
        for document in search_client.search(search_text="laptop", top=4, **search_options):
            boosted = document.get("@search.reranker_boosted_score")
            boosted_text = f" boosted_reranker={boosted:.2f}" if boosted is not None else ""
            print(f"   [score={document['@search.score']:.3f}{boosted_text}] {document['title']} "
                  f"(rating={document['rating']}, published={document['published'][:10]}, tags={document['tags']})")
    except Exception as error:
        print(f"   [LỖI] {type(error).__name__}: {str(error)[:220]}")


def main() -> None:
    config = require_env("AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_API_KEY")
    credential = AzureKeyCredential(config["AZURE_SEARCH_API_KEY"])
    index_name = f"ai103-adv08-{uuid.uuid4().hex[:8]}"
    index_client = SearchIndexClient(endpoint=config["AZURE_SEARCH_ENDPOINT"], credential=credential)
    index_client.create_index(build_index(index_name))
    print(f"Đã tạo index tạm '{index_name}'.")
    try:
        search_client = SearchClient(config["AZURE_SEARCH_ENDPOINT"], index_name, credential)
        search_client.upload_documents(documents=SAMPLE_DOCUMENTS)
        wait_until_indexed(search_client, len(SAMPLE_DOCUMENTS))

        run(search_client, "Không profile (BM25 thuần)")
        run(search_client, "title-boost: khớp ở title x5 (tin tức: tiêu đề quan trọng hơn thân bài)",
            scoring_profile="title-boost")
        run(search_client, "fresh: bài trong 30 ngày được ưu tiên (trang tin/khuyến mãi)",
            scoring_profile="fresh")
        run(search_client, "nearby + scoring_parameters vị trí khách (tìm cửa hàng gần tôi)",
            scoring_profile="nearby", scoring_parameters=[CUSTOMER_IN_HCMC])
        run(search_client, "my-tags + scoring_parameters sở thích user (cá nhân hoá)",
            scoring_profile="my-tags", scoring_parameters=["mytags-gaming,rgb"])

        for interpolation in ScoringFunctionInterpolation:
            run(search_client, f"magnitude rating, interpolation={interpolation.value}",
                scoring_profile=f"popular-{interpolation.value}")
        for aggregation in ScoringFunctionAggregation:
            run(search_client, f"rating + freshness, function_aggregation={aggregation.value}",
                scoring_profile=f"combo-{aggregation.value.lower()}")

        # scoring_statistics: LOCAL (mặc định, nhanh) vs GLOBAL (thống kê IDF trên mọi shard — điểm ổn định hơn).
        # session_id: dính 1 replica -> kết quả nhất quán giữa các lần phân trang của CÙNG user.
        run(search_client, "scoring_statistics=LOCAL", scoring_statistics=ScoringStatistics.LOCAL)
        run(search_client, "scoring_statistics=GLOBAL + session_id",
            scoring_statistics=ScoringStatistics.GLOBAL, session_id="user-42-session")

        # Semantic + profile: ranking_order=BoostedRerankerScore -> có @search.reranker_boosted_score.
        run(search_client, "SEMANTIC + scoring_profile (ranking_order=BoostedRerankerScore)",
            query_type=QueryType.SEMANTIC, semantic_configuration_name="boosted-semantic",
            scoring_profile="fresh")
    finally:
        index_client.delete_index(index_name)
        print(f"\nĐã xoá index tạm '{index_name}'.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 06_rag_and_foundry_iq_grounding/advanced_labs/08_scoring_profiles_functions_statistics.py
# Đã tạo index tạm 'ai103-adv08-1a2b3c4d'.
#
# ── Không profile (BM25 thuần)
#    [score=0.452] Laptop review: Gaming X15 (rating=4.9, published=2025-10-29, tags=['gaming'])
#    [score=0.452] Laptop deals this week (rating=4.0, published=2026-11-23, tags=['gaming', 'rgb'])
#    [score=0.444] Laptop review: Business Air (rating=3.1, published=2026-12-01, tags=['business'])
#    [score=0.089] Keyboard guide (rating=4.5, published=2026-10-04, tags=['rgb'])
#
# ── title-boost: khớp ở title x5 (tin tức: tiêu đề quan trọng hơn thân bài)
#    [score=1.800] Laptop review: Gaming X15 (rating=4.9, published=2025-10-29, tags=['gaming'])
#    [score=1.800] Laptop deals this week (rating=4.0, published=2026-11-23, tags=['gaming', 'rgb'])
#    [score=1.792] Laptop review: Business Air (rating=3.1, published=2026-12-01, tags=['business'])
#    [score=0.089] Keyboard guide (rating=4.5, published=2026-10-04, tags=['rgb'])
#
# ── fresh: bài trong 30 ngày được ưu tiên (trang tin/khuyến mãi)
#    [score=2.213] Laptop review: Business Air (rating=3.1, published=2026-12-01, tags=['business'])
#    [score=2.058] Laptop deals this week (rating=4.0, published=2026-11-23, tags=['gaming', 'rgb'])
#    [score=0.452] Laptop review: Gaming X15 (rating=4.9, published=2025-10-29, tags=['gaming'])
#    [score=0.089] Keyboard guide (rating=4.5, published=2026-10-04, tags=['rgb'])
#
# ── nearby + scoring_parameters vị trí khách (tìm cửa hàng gần tôi)
#    [score=1.702] Laptop review: Business Air (rating=3.1, published=2026-12-01, tags=['business'])
#    [score=0.452] Laptop review: Gaming X15 (rating=4.9, published=2025-10-29, tags=['gaming'])
#    [score=0.452] Laptop deals this week (rating=4.0, published=2026-11-23, tags=['gaming', 'rgb'])
#    [score=0.297] Keyboard guide (rating=4.5, published=2026-10-04, tags=['rgb'])
#
# ── my-tags + scoring_parameters sở thích user (cá nhân hoá)
#    [score=1.807] Laptop deals this week (rating=4.0, published=2026-11-23, tags=['gaming', 'rgb'])
#    [score=1.129] Laptop review: Gaming X15 (rating=4.9, published=2025-10-29, tags=['gaming'])
#    [score=0.444] Laptop review: Business Air (rating=3.1, published=2026-12-01, tags=['business'])
#    [score=0.223] Keyboard guide (rating=4.5, published=2026-10-04, tags=['rgb'])
#
# ── magnitude rating, interpolation=linear
#    [score=1.337] Laptop review: Gaming X15 (rating=4.9, published=2025-10-29, tags=['gaming'])
#    [score=1.174] Laptop deals this week (rating=4.0, published=2026-11-23, tags=['gaming', 'rgb'])
#    [score=0.995] Laptop review: Business Air (rating=3.1, published=2026-12-01, tags=['business'])
#    [score=0.250] Keyboard guide (rating=4.5, published=2026-10-04, tags=['rgb'])
#
# ── magnitude rating, interpolation=constant
#    [score=1.355] Laptop review: Gaming X15 (rating=4.9, published=2025-10-29, tags=['gaming'])
#    [score=1.355] Laptop deals this week (rating=4.0, published=2026-11-23, tags=['gaming', 'rgb'])
# ... (còn 2 dòng tương tự)
#
# ── magnitude rating, interpolation=quadratic
#    [score=1.355] Laptop review: Gaming X15 (rating=4.9, published=2025-10-29, tags=['gaming'])
#    [score=1.319] Laptop deals this week (rating=4.0, published=2026-11-23, tags=['gaming', 'rgb'])
# ... (còn 2 dòng tương tự)
#
# ── magnitude rating, interpolation=logarithmic
#    [score=1.327] Laptop review: Gaming X15 (rating=4.9, published=2025-10-29, tags=['gaming'])
#    [score=1.096] Laptop deals this week (rating=4.0, published=2026-11-23, tags=['gaming', 'rgb'])
# ... (còn 2 dòng tương tự)
#
# ── rating + freshness, function_aggregation=sum
#    [score=3.232] Laptop deals this week (rating=4.0, published=2026-11-23, tags=['gaming', 'rgb'])
#    [score=3.207] Laptop review: Business Air (rating=3.1, published=2026-12-01, tags=['business'])
#    [score=1.789] Laptop review: Gaming X15 (rating=4.9, published=2025-10-29, tags=['gaming'])
#    [score=0.339] Keyboard guide (rating=4.5, published=2026-10-04, tags=['rgb'])
#
# ── rating + freshness, function_aggregation=average
#    [score=1.616] Laptop deals this week (rating=4.0, published=2026-11-23, tags=['gaming', 'rgb'])
#    [score=1.604] Laptop review: Business Air (rating=3.1, published=2026-12-01, tags=['business'])
# ... (còn 2 dòng tương tự)
#
# ── rating + freshness, function_aggregation=minimum
#    [score=1.174] Laptop deals this week (rating=4.0, published=2026-11-23, tags=['gaming', 'rgb'])
#    [score=0.995] Laptop review: Business Air (rating=3.1, published=2026-12-01, tags=['business'])
# ... (còn 2 dòng tương tự)
#
# ── rating + freshness, function_aggregation=maximum
#    [score=2.213] Laptop review: Business Air (rating=3.1, published=2026-12-01, tags=['business'])
#    [score=2.058] Laptop deals this week (rating=4.0, published=2026-11-23, tags=['gaming', 'rgb'])
# ... (còn 2 dòng tương tự)
#
# ── rating + freshness, function_aggregation=firstMatching
#    [score=1.337] Laptop review: Gaming X15 (rating=4.9, published=2025-10-29, tags=['gaming'])
#    [score=1.174] Laptop deals this week (rating=4.0, published=2026-11-23, tags=['gaming', 'rgb'])
# ... (còn 2 dòng tương tự)
#
# ── rating + freshness, function_aggregation=product
#    [score=5.350] Laptop deals this week (rating=4.0, published=2026-11-23, tags=['gaming', 'rgb'])
#    [score=4.956] Laptop review: Business Air (rating=3.1, published=2026-12-01, tags=['business'])
#    [score=1.337] Laptop review: Gaming X15 (rating=4.9, published=2025-10-29, tags=['gaming'])
#    [score=0.250] Keyboard guide (rating=4.5, published=2026-10-04, tags=['rgb'])
#
# ── scoring_statistics=LOCAL
#    [score=0.452] Laptop review: Gaming X15 (rating=4.9, published=2025-10-29, tags=['gaming'])
#    [score=0.452] Laptop deals this week (rating=4.0, published=2026-11-23, tags=['gaming', 'rgb'])
# ... (còn 2 dòng tương tự)
#
# ── scoring_statistics=GLOBAL + session_id
#    [score=0.452] Laptop review: Gaming X15 (rating=4.9, published=2025-10-29, tags=['gaming'])
# ... (còn 3 dòng tương tự)
#
# ── SEMANTIC + scoring_profile (ranking_order=BoostedRerankerScore)
#    [score=2.213 boosted_reranker=9.37] Laptop review: Business Air (rating=3.1, published=2026-12-01, tags=['business'])
#    [score=2.058 boosted_reranker=7.79] Laptop deals this week (rating=4.0, published=2026-11-23, tags=['gaming', 'rgb'])
#    [score=0.452 boosted_reranker=1.92] Laptop review: Gaming X15 (rating=4.9, published=2025-10-29, tags=['gaming'])
#    [score=0.089 boosted_reranker=1.63] Keyboard guide (rating=4.5, published=2026-10-04, tags=['rgb'])
#
# Đã xoá index tạm 'ai103-adv08-1a2b3c4d'.
#
# ── Đọc output ──
# - published tính theo ngày chạy (mẫu: 2026-12-03). Thứ tự giữa các mục mới là điều cần nhìn; con số của hàm boost chỉ là ước tính.
# - fresh đẩy bài mới 2 ngày lên đầu. nearby chỉ tăng điểm 2 cửa hàng ở TP.HCM (Keyboard guide từ 0.089 lên 0.297 nhưng vẫn cuối). my-tags đẩy bài có cả 2 tag.
# - sum / average / product cộng, lấy trung bình, nhân điểm các hàm. minimum cần cả hai hàm cùng cao; maximum chỉ cần một hàm cao; firstMatching chỉ dùng hàm đầu tiên khớp (rating).
# - LOCAL và GLOBAL giống nhau vì dữ liệu quá nhỏ. boosted_reranker là điểm reranker sau khi nhân profile, nên có thể vượt 4.
