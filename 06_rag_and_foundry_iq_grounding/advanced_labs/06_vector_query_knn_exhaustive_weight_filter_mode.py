"""
====================================================================
LAB 06/ADV-06 · Vector query: k_nearest_neighbors, fields, exhaustive, weight, oversampling,
               vector_filter_mode PRE/POST + cấu hình index HNSW / exhaustive KNN / compression
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search (tự tạo index TẠM rồi xoá ở cuối) — KHÔNG cần Azure OpenAI
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_API_KEY (admin key)
SDK tiền nhiệm: Azure Cognitive Search (vector preview, class 'Vector') -> Azure AI Search
               (azure-search-documents 12.x: VectorizedQuery / VectorizableTextQuery).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/advanced_labs/06_vector_query_knn_exhaustive_weight_filter_mode.py
Ý tưởng      : Dùng vector "đồ chơi" 4 chiều tự đặt nghĩa [gaming, audio, office, outdoor] để kết quả
               DỄ ĐOÁN, không phụ thuộc model embedding. Thực tế: vector 1536/3072 chiều từ text-embedding-3.
Trọng tâm    : VectorizedQuery(vector=..., k_nearest_neighbors=K, fields="f1,f2", exhaustive=bool,
                               weight=float>0 (mặc định 1.0), oversampling=float≥1 (chỉ field có compression))
               search(..., vector_filter_mode=PRE_FILTER (mặc định) | POST_FILTER)
               ⚠ Bẫy đề: POST_FILTER lọc SAU khi lấy K láng giềng -> có thể trả ÍT hơn K (thậm chí 0).
               ⚠ Bẫy đề: 'fields' là CHUỖI phân cách dấu phẩy, không phải list.
               ⚠ Bẫy đề: oversampling chỉ hợp lệ khi field có compression + rescoring bật.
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
# Cấu hình vector search phía index: thuật toán (HNSW / exhaustive KNN), profile, compression.
from azure.search.documents.indexes.models import (
    SearchIndex, SimpleField, SearchableField, SearchField, SearchFieldDataType,
    VectorSearch, VectorSearchProfile, VectorSearchAlgorithmMetric,
    HnswAlgorithmConfiguration, HnswParameters,
    ExhaustiveKnnAlgorithmConfiguration, ExhaustiveKnnParameters,
    ScalarQuantizationCompression, RescoringOptions, VectorSearchCompressionRescoreStorageMethod,
)
# VectorizedQuery: truy vấn bằng vector có sẵn; VectorFilterMode: thứ tự lọc so với tìm vector.
from azure.search.documents.models import VectorizedQuery, VectorFilterMode

VECTOR_DIMENSIONS = 4   # [gaming, audio, office, outdoor]

SAMPLE_DOCUMENTS = [
    {"id": "1", "title": "Gaming Laptop X15", "price": 1500.0, "vector": [0.9, 0.1, 0.2, 0.0]},
    {"id": "2", "title": "Business Ultrabook Air", "price": 1100.0, "vector": [0.1, 0.0, 0.9, 0.1]},
    {"id": "3", "title": "Noise Cancelling Headphones", "price": 300.0, "vector": [0.1, 0.9, 0.6, 0.1]},
    {"id": "4", "title": "Bluetooth Speaker Mini", "price": 60.0, "vector": [0.0, 0.8, 0.0, 0.9]},
    {"id": "5", "title": "Mechanical Keyboard Pro", "price": 120.0, "vector": [0.8, 0.0, 0.3, 0.0]},
    {"id": "6", "title": "Gaming Headset 7.1", "price": 90.0, "vector": [0.8, 0.7, 0.0, 0.0]},
    {"id": "7", "title": "Hiking GPS Watch", "price": 250.0, "vector": [0.0, 0.1, 0.0, 1.0]},
    {"id": "8", "title": "Office Monitor 27", "price": 400.0, "vector": [0.1, 0.0, 0.9, 0.0]},
]
GAMING_AUDIO_QUERY = [0.7, 0.8, 0.0, 0.0]    # "tai nghe/loa để chơi game"
OUTDOOR_QUERY = [0.0, 0.2, 0.0, 1.0]          # "đồ đi dã ngoại"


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


def vector_field(name: str, profile_name: str) -> SearchField:
    """Field vector = Collection(Edm.Single) + searchable + số chiều + trỏ tới profile."""
    return SearchField(
        name=name,
        type=SearchFieldDataType.Collection(SearchFieldDataType.SINGLE),
        searchable=True,
        vector_search_dimensions=VECTOR_DIMENSIONS,
        vector_search_profile_name=profile_name,
    )


def build_index(index_name: str) -> SearchIndex:
    """3 field vector cùng dữ liệu, mỗi field 1 profile khác nhau để so sánh."""
    return SearchIndex(
        name=index_name,
        fields=[
            SimpleField(name="id", type=SearchFieldDataType.STRING, key=True),
            SearchableField(name="title"),
            SimpleField(name="price", type=SearchFieldDataType.DOUBLE, filterable=True, sortable=True),
            vector_field("vector_hnsw", "hnsw-profile"),              # ANN nhanh (mặc định thực tế)
            vector_field("vector_exhaustive", "exhaustive-profile"),  # brute-force chính xác 100%
            vector_field("vector_compressed", "compressed-profile"),  # HNSW + nén int8 + rescoring
        ],
        vector_search=VectorSearch(
            algorithms=[
                # HNSW: m (4-10, mặc định 4), ef_construction (100-1000, mặc định 400),
                #       ef_search (100-1000, mặc định 500), metric (mặc định cosine).
                HnswAlgorithmConfiguration(name="hnsw-config", parameters=HnswParameters(
                    m=4, ef_construction=400, ef_search=500, metric=VectorSearchAlgorithmMetric.COSINE,
                )),
                # Exhaustive KNN: quét TOÀN BỘ vector — chính xác tuyệt đối nhưng chậm với dữ liệu lớn.
                ExhaustiveKnnAlgorithmConfiguration(name="exhaustive-config", parameters=ExhaustiveKnnParameters(
                    metric=VectorSearchAlgorithmMetric.COSINE,
                )),
            ],
            compressions=[
                # Scalar quantization: float32 -> int8 (giảm ~4x bộ nhớ). Rescoring bật để bù độ chính xác.
                # ⚠ SDK 12.1.0: tham số tên là 'compression_name' (không phải 'name').
                ScalarQuantizationCompression(
                    compression_name="scalar-int8",
                    rescoring_options=RescoringOptions(
                        enable_rescoring=True,
                        default_oversampling=2.0,   # mặc định lấy gấp 2 ứng viên rồi chấm lại bằng vector gốc
                        rescore_storage_method=VectorSearchCompressionRescoreStorageMethod.PRESERVE_ORIGINALS,
                    ),
                ),
            ],
            profiles=[
                VectorSearchProfile(name="hnsw-profile", algorithm_configuration_name="hnsw-config"),
                VectorSearchProfile(name="exhaustive-profile", algorithm_configuration_name="exhaustive-config"),
                VectorSearchProfile(name="compressed-profile", algorithm_configuration_name="hnsw-config",
                                    compression_name="scalar-int8"),
            ],
        ),
    )


def wait_until_indexed(search_client: SearchClient, expected_count: int) -> None:
    """Chờ tối đa ~15s cho service index xong document vừa upload."""
    for _ in range(15):
        if search_client.get_document_count() >= expected_count:
            return
        time.sleep(1)


def run_vector(search_client: SearchClient, scenario: str, vector_queries: list, **search_options) -> None:
    """search_text=None -> truy vấn VECTOR THUẦN (không BM25)."""
    print(f"\n── {scenario}")
    try:
        results = search_client.search(search_text=None, vector_queries=vector_queries,
                                       select=["title", "price"], top=10, **search_options)
        titles = [f"{document['title']} (${document['price']:.0f}, score={document['@search.score']:.3f})"
                  for document in results]
        print(f"   -> {len(titles)} kết quả")
        for title in titles:
            print(f"     • {title}")
    except Exception as error:
        print(f"   [LỖI] {type(error).__name__}: {str(error)[:220]}")


def main() -> None:
    config = require_env("AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_API_KEY")
    credential = AzureKeyCredential(config["AZURE_SEARCH_API_KEY"])
    index_name = f"ai103-adv06-{uuid.uuid4().hex[:8]}"
    index_client = SearchIndexClient(endpoint=config["AZURE_SEARCH_ENDPOINT"], credential=credential)
    index_client.create_index(build_index(index_name))
    print(f"Đã tạo index tạm '{index_name}'.")
    try:
        search_client = SearchClient(config["AZURE_SEARCH_ENDPOINT"], index_name, credential)
        search_client.upload_documents(documents=[
            {"id": document["id"], "title": document["title"], "price": document["price"],
             "vector_hnsw": document["vector"], "vector_exhaustive": document["vector"],
             "vector_compressed": document["vector"]}
            for document in SAMPLE_DOCUMENTS
        ])
        wait_until_indexed(search_client, len(SAMPLE_DOCUMENTS))

        # 1) k_nearest_neighbors: số láng giềng vector trả về (top chỉ cắt SAU đó).
        for k_value in (1, 3, 8):
            run_vector(search_client, f"k_nearest_neighbors={k_value} (top=10 nhưng chỉ có K hit vector)",
                       [VectorizedQuery(vector=GAMING_AUDIO_QUERY, k_nearest_neighbors=k_value,
                                        fields="vector_hnsw")])

        # 2) exhaustive: ép brute-force trên field HNSW — dùng làm "ground truth" để đo recall của ANN.
        run_vector(search_client, "exhaustive=False (ANN HNSW, mặc định)",
                   [VectorizedQuery(vector=GAMING_AUDIO_QUERY, k_nearest_neighbors=3,
                                    fields="vector_hnsw", exhaustive=False)])
        run_vector(search_client, "exhaustive=True (quét toàn bộ, chính xác 100%, chậm hơn)",
                   [VectorizedQuery(vector=GAMING_AUDIO_QUERY, k_nearest_neighbors=3,
                                    fields="vector_hnsw", exhaustive=True)])
        run_vector(search_client, "Field dùng thuật toán exhaustiveKnn (luôn brute-force)",
                   [VectorizedQuery(vector=GAMING_AUDIO_QUERY, k_nearest_neighbors=3,
                                    fields="vector_exhaustive")])

        # 3) fields nhiều field: 1 vector tìm trên nhiều field cùng số chiều (vd title_vector + content_vector).
        run_vector(search_client, "fields='vector_hnsw,vector_exhaustive' (chuỗi phân cách dấu phẩy)",
                   [VectorizedQuery(vector=GAMING_AUDIO_QUERY, k_nearest_neighbors=3,
                                    fields="vector_hnsw,vector_exhaustive")])

        # 4) Nhiều vector query + weight: gộp bằng RRF; weight cao -> ảnh hưởng thứ hạng nhiều hơn.
        #    Tình huống: khách thích đồ gaming là chính, dã ngoại là phụ.
        run_vector(search_client, "2 vector query: gaming weight=2.0 + outdoor weight=0.5", [
            VectorizedQuery(vector=GAMING_AUDIO_QUERY, k_nearest_neighbors=4, fields="vector_hnsw", weight=2.0),
            VectorizedQuery(vector=OUTDOOR_QUERY, k_nearest_neighbors=4, fields="vector_hnsw", weight=0.5),
        ])
        run_vector(search_client, "Đảo trọng số: gaming weight=0.5 + outdoor weight=2.0", [
            VectorizedQuery(vector=GAMING_AUDIO_QUERY, k_nearest_neighbors=4, fields="vector_hnsw", weight=0.5),
            VectorizedQuery(vector=OUTDOOR_QUERY, k_nearest_neighbors=4, fields="vector_hnsw", weight=2.0),
        ])

        # 5) vector_filter_mode: lọc 'price lt 100' với k=2.
        cheap_gaming_query = [VectorizedQuery(vector=GAMING_AUDIO_QUERY, k_nearest_neighbors=2,
                                              fields="vector_hnsw")]
        # PRE_FILTER (mặc định): lọc TRƯỚC -> tìm 2 láng giềng TRONG tập giá < 100 -> luôn đủ K nếu có.
        run_vector(search_client, "PRE_FILTER + price lt 100 (luôn đủ K, chính xác, mặc định)",
                   cheap_gaming_query, filter="price lt 100", vector_filter_mode=VectorFilterMode.PRE_FILTER)
        # POST_FILTER: lấy 2 láng giềng gần nhất TRÊN TOÀN BỘ rồi mới lọc -> có thể còn < K.
        run_vector(search_client, "POST_FILTER + price lt 100 (nhanh hơn khi filter ít loại bỏ, nhưng THIẾU kết quả)",
                   cheap_gaming_query, filter="price lt 100", vector_filter_mode=VectorFilterMode.POST_FILTER)

        # 6) oversampling: chỉ field có compression + rescoring.
        run_vector(search_client, "oversampling=4.0 trên field NÉN (ghi đè default_oversampling=2.0)",
                   [VectorizedQuery(vector=GAMING_AUDIO_QUERY, k_nearest_neighbors=3,
                                    fields="vector_compressed", oversampling=4.0)])
        run_vector(search_client, "BẪY: oversampling trên field KHÔNG nén -> lỗi 400",
                   [VectorizedQuery(vector=GAMING_AUDIO_QUERY, k_nearest_neighbors=3,
                                    fields="vector_hnsw", oversampling=4.0)])
    finally:
        index_client.delete_index(index_name)
        print(f"\nĐã xoá index tạm '{index_name}'.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 06_rag_and_foundry_iq_grounding/advanced_labs/06_vector_query_knn_exhaustive_weight_filter_mode.py
# Đã tạo index tạm 'ai103-adv06-1a2b3c4d'.
#
# ── k_nearest_neighbors=1 (top=10 nhưng chỉ có K hit vector)
#    -> 1 kết quả
#      • Gaming Headset 7.1 ($90, score=0.991)
#
# ── k_nearest_neighbors=3 (top=10 nhưng chỉ có K hit vector)
#    -> 3 kết quả
#      • Gaming Headset 7.1 ($90, score=0.991)
#      • Gaming Laptop X15 ($1500, score=0.781)
#      • Noise Cancelling Headphones ($300, score=0.758)
#
# ── k_nearest_neighbors=8 (top=10 nhưng chỉ có K hit vector)
#    -> 8 kết quả
#      • Gaming Headset 7.1 ($90, score=0.991)
#      • Gaming Laptop X15 ($1500, score=0.781)
#      • Noise Cancelling Headphones ($300, score=0.758)
#      • Mechanical Keyboard Pro ($120, score=0.723)
#      • Bluetooth Speaker Mini ($60, score=0.667)
#      • Hiking GPS Watch ($250, score=0.519)
#      • Office Monitor 27 ($400, score=0.519)
#      • Business Ultrabook Air ($1100, score=0.519)
#
# ── exhaustive=False (ANN HNSW, mặc định)
#    -> 3 kết quả
#      • Gaming Headset 7.1 ($90, score=0.991)
#      • Gaming Laptop X15 ($1500, score=0.781)
#      • Noise Cancelling Headphones ($300, score=0.758)
#
# ── exhaustive=True (quét toàn bộ, chính xác 100%, chậm hơn)
#    -> 3 kết quả
#      • Gaming Headset 7.1 ($90, score=0.991)
#      • Gaming Laptop X15 ($1500, score=0.781)
#      • Noise Cancelling Headphones ($300, score=0.758)
#
# ── Field dùng thuật toán exhaustiveKnn (luôn brute-force)
#    -> 3 kết quả
#      • Gaming Headset 7.1 ($90, score=0.991)
#      • Gaming Laptop X15 ($1500, score=0.781)
#      • Noise Cancelling Headphones ($300, score=0.758)
#
# ── fields='vector_hnsw,vector_exhaustive' (chuỗi phân cách dấu phẩy)
#    -> 3 kết quả
#      • Gaming Headset 7.1 ($90, score=0.033)
#      • Gaming Laptop X15 ($1500, score=0.033)
#      • Noise Cancelling Headphones ($300, score=0.032)
#
# ── 2 vector query: gaming weight=2.0 + outdoor weight=0.5
#    -> 6 kết quả
#      • Gaming Headset 7.1 ($90, score=0.041)
#      • Noise Cancelling Headphones ($300, score=0.040)
#      • Gaming Laptop X15 ($1500, score=0.033)
#      • Mechanical Keyboard Pro ($120, score=0.032)
#      • Hiking GPS Watch ($250, score=0.008)
#      • Bluetooth Speaker Mini ($60, score=0.008)
#
# ── Đảo trọng số: gaming weight=0.5 + outdoor weight=2.0
#    -> 6 kết quả
#      • Noise Cancelling Headphones ($300, score=0.040)
#      • Gaming Headset 7.1 ($90, score=0.040)
#      • Hiking GPS Watch ($250, score=0.033)
#      • Bluetooth Speaker Mini ($60, score=0.033)
#      • Gaming Laptop X15 ($1500, score=0.008)
#      • Mechanical Keyboard Pro ($120, score=0.008)
#
# ── PRE_FILTER + price lt 100 (luôn đủ K, chính xác, mặc định)
#    -> 2 kết quả
#      • Gaming Headset 7.1 ($90, score=0.991)
#      • Bluetooth Speaker Mini ($60, score=0.667)
#
# ── POST_FILTER + price lt 100 (nhanh hơn khi filter ít loại bỏ, nhưng THIẾU kết quả)
#    -> 1 kết quả
#      • Gaming Headset 7.1 ($90, score=0.991)
#
# ── oversampling=4.0 trên field NÉN (ghi đè default_oversampling=2.0)
#    -> 3 kết quả
#      • Gaming Headset 7.1 ($90, score=0.991)
#      • Gaming Laptop X15 ($1500, score=0.781)
#      • Noise Cancelling Headphones ($300, score=0.758)
#
# ── BẪY: oversampling trên field KHÔNG nén -> lỗi 400
#    [LỖI] HttpResponseError: (InvalidRequestParameter) The 'oversampling' parameter cannot be used with vector field 'vector_hnsw' because no compression with rescoring is configured for this field.
# Code: InvalidRequestParameter
# Message: The 'oversa
#
# Đã xoá index tạm 'ai103-adv06-1a2b3c4d'.
#
# ── Đọc output ──
# - score vector = 1 / (2 - cosine). Càng gần 1 càng giống. Các điểm này tính từ vector đồ chơi trong code.
# - Một vector trên nhiều field, hoặc nhiều vector: điểm đổi thành RRF (khoảng 0.01-0.05). Đừng so với 0.991.
# - PRE_FILTER đủ 2 kết quả. POST_FILTER còn 1, vì laptop $1500 đã chiếm một chỗ trong K=2 rồi mới bị lọc.
# - Dữ liệu chỉ có 8 vector nên HNSW và exhaustive cho kết quả giống nhau. Lỗi 400 ở cuối là mong đợi, câu chữ thật có thể khác; các dòng sau là phần còn lại của thông báo.
