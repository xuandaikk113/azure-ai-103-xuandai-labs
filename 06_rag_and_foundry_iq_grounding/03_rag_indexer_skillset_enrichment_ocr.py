"""
====================================================================
LAB 06/03 · Ingestion pipeline: Blob -> Skillset (OCR+Merge+Split) -> Index projections
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search (indexer + skillset + index projections)
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_API_KEY, AZURE_SEARCH_INDEX, BLOB_CONNECTION_STRING
SDK tiền nhiệm: Azure Cognitive Search -> Azure AI Search (azure-search-documents).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/03_rag_indexer_skillset_enrichment_ocr.py
Trọng tâm    : Dựng pipeline ingest ĐÚNG & CHẠY ĐƯỢC end-to-end:
               1) image_action = generateNormalizedImages  -> OCR MỚI có ảnh để đọc (bẫy hay gặp).
               2) OcrSkill (ảnh->text) -> MergeSkill (ghép text gốc + OCR) -> SplitSkill (chia chunk).
               3) INDEX PROJECTIONS: mỗi chunk thành 1 document con trong index (pattern RAG hiện đại),
                  thay vì chỉ output_field_mappings cho 1 doc/file.
Ghi chú      : Chạy 1 lần để dựng pipeline; indexer tự chạy và ingest từ container blob 'documents'.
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

# ── SDK (management plane của Search: tạo index/indexer/skillset) ─
from azure.search.documents.indexes import SearchIndexClient, SearchIndexerClient
from azure.search.documents.indexes.models import (
    # Index + field
    SearchIndex, SimpleField, SearchableField, SearchFieldDataType,
    # Data source
    SearchIndexerDataSourceConnection, SearchIndexerDataContainer,
    # Skillset + skills
    SearchIndexerSkillset, OcrSkill, MergeSkill, SplitSkill,
    InputFieldMappingEntry, OutputFieldMappingEntry,
    # Index projections (1 chunk -> 1 document con)
    SearchIndexerIndexProjection, SearchIndexerIndexProjectionSelector,
    SearchIndexerIndexProjectionsParameters, IndexProjectionMode,
    # Indexer + tham số đọc ảnh
    SearchIndexer, IndexingParameters, IndexingParametersConfiguration,
    BlobIndexerImageAction,
)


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
        "AZURE_SEARCH_INDEX", "BLOB_CONNECTION_STRING",
    )
    endpoint = cfg["AZURE_SEARCH_ENDPOINT"]
    credential = AzureKeyCredential(cfg["AZURE_SEARCH_API_KEY"])
    index_name = cfg["AZURE_SEARCH_INDEX"]
    # ── Alternative KEYLESS (Entra ID, khuyến nghị production) — thay cho AzureKeyCredential ──
    #   from azure.identity import DefaultAzureCredential
    #   credential = DefaultAzureCredential()
    #   (keyless chạy khi principal có RBAC data-plane cho Search —
    #    tạo index/indexer/skillset cần Search Service Contributor + Search Index Data Contributor; xem lab 00/04)

    # 1) INDEX đích theo CHUNK: mỗi chunk là 1 document con.
    #    - chunk_id: key, analyzer 'keyword' (projection TỰ sinh key cho từng chunk).
    #    - parent_id: trỏ về file gốc (để gộp/trace nguồn).
    index_client = SearchIndexClient(endpoint, credential)
    index_client.create_or_update_index(SearchIndex(
        name=index_name,
        fields=[
            SearchableField(name="chunk_id", type=SearchFieldDataType.String,
                            key=True, analyzer_name="keyword"),
            SimpleField(name="parent_id", type=SearchFieldDataType.String, filterable=True),
            SearchableField(name="title", type=SearchFieldDataType.String),
            SearchableField(name="content", type=SearchFieldDataType.String),
        ],
    ))
    print(f"Index '{index_name}' (chunk-level) sẵn sàng.")

    indexer_client = SearchIndexerClient(endpoint, credential)

    # 2) DATA SOURCE: trỏ tới container blob 'documents'
    indexer_client.create_or_update_data_source_connection(
        SearchIndexerDataSourceConnection(
            name="ai103-datasource",
            type="azureblob",
            connection_string=cfg["BLOB_CONNECTION_STRING"],
            container=SearchIndexerDataContainer(name="documents"),
        )
    )

    # 3) SKILLSET: OCR -> Merge -> Split, rồi projection mỗi chunk thành 1 document.
    # OCR: đọc chữ từ ẢNH đã chuẩn hoá (cần image_action ở bước indexer, xem dưới).
    ocr = OcrSkill(
        context="/document/normalized_images/*",
        inputs=[InputFieldMappingEntry(name="image", source="/document/normalized_images/*")],
        outputs=[OutputFieldMappingEntry(name="text", target_name="ocrText")],
    )
    # Merge: chèn text OCR vào đúng vị trí trong nội dung gốc -> 1 trường 'mergedText' đầy đủ.
    merge = MergeSkill(
        inputs=[
            InputFieldMappingEntry(name="text", source="/document/content"),
            InputFieldMappingEntry(name="itemsToInsert", source="/document/normalized_images/*/ocrText"),
            InputFieldMappingEntry(name="offsets", source="/document/normalized_images/*/contentOffset"),
        ],
        outputs=[OutputFieldMappingEntry(name="mergedText", target_name="mergedText")],
    )
    # Split: chia 'mergedText' thành các chunk (có overlap để giữ ngữ cảnh ở ranh giới).
    # Đây là chunking FIXED-SIZE theo ký tự. Các kiểu khác (theo token, structure-aware bằng
    # DocumentIntelligenceLayoutSkill, semantic, recursive, parent-child) -> xem
    # advanced_labs/README.md mục "Chunking strategies" và các lab chunking trong advanced_labs/.
    split = SplitSkill(
        text_split_mode="pages", maximum_page_length=2000, page_overlap_length=200,
        inputs=[InputFieldMappingEntry(name="text", source="/document/mergedText")],
        outputs=[OutputFieldMappingEntry(name="textItems", target_name="chunks")],
    )
    # Index projection: ánh xạ MỖI phần tử /document/chunks/* thành 1 document trong index.
    index_projection = SearchIndexerIndexProjection(
        selectors=[
            SearchIndexerIndexProjectionSelector(
                target_index_name=index_name,
                parent_key_field_name="parent_id",       # liên kết chunk -> file gốc
                source_context="/document/chunks/*",      # lặp theo từng chunk
                mappings=[
                    InputFieldMappingEntry(name="content", source="/document/chunks/*"),
                    InputFieldMappingEntry(name="title", source="/document/metadata_storage_name"),
                ],
            )
        ],
        # SKIP_INDEXING_PARENT_DOCUMENTS: chỉ index chunk con, không index cả file cha.
        parameters=SearchIndexerIndexProjectionsParameters(
            projection_mode=IndexProjectionMode.SKIP_INDEXING_PARENT_DOCUMENTS,
        ),
    )
    indexer_client.create_or_update_skillset(SearchIndexerSkillset(
        name="ai103-skillset",
        skills=[ocr, merge, split],
        index_projection=index_projection,
        description="OCR -> merge -> split -> project chunks",
    ))

    # 4) INDEXER: bật image_action để SINH normalized_images cho OCR (nếu không, OCR rỗng!).
    indexer_client.create_or_update_indexer(SearchIndexer(
        name="ai103-indexer",
        data_source_name="ai103-datasource",
        target_index_name=index_name,
        skillset_name="ai103-skillset",
        parameters=IndexingParameters(
            configuration=IndexingParametersConfiguration(
                image_action=BlobIndexerImageAction.GENERATE_NORMALIZED_IMAGES,
                parsing_mode="default",
                data_to_extract="contentAndMetadata",
            )
        ),
    ))
    print("Đã tạo indexer. Search tự chạy: OCR+merge+split -> mỗi chunk là 1 document trong index.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 06_rag_and_foundry_iq_grounding/03_rag_indexer_skillset_enrichment_ocr.py
# Index 'ai103-index' (chunk-level) sẵn sàng.
# Đã tạo indexer. Search tự chạy: OCR+merge+split -> mỗi chunk là 1 document trong index.
#
# ── Đọc output ──
# - Output chỉ báo đã tạo xong. Indexer chạy ngầm, chưa chắc đã nạp xong dữ liệu.
# - Muốn biết kết quả nạp, xem trạng thái indexer 'ai103-indexer' (success / transientFailure) trên portal.
# - Index ở đây có key là chunk_id. Nếu tên index đã dùng cho 06/01b (key là id), lệnh tạo sẽ lỗi; hãy dùng tên khác.
