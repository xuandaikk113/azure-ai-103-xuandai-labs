"""
====================================================================
LAB 06/ADV-10 · Indexer / data source / skillset: MỌI tuỳ chọn cấu hình theo tình huống (OFFLINE)
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search — chỉ DỰNG object SDK rồi in JSON gửi lên REST (KHÔNG gọi Azure, không tốn tiền)
Biến .env    : không cần
SDK tiền nhiệm: Azure Cognitive Search -> Azure AI Search (azure-search-documents 12.x).
               "Cognitive Services account" của skillset -> nay là Foundry / AI Services resource.
Chạy         : uv run 06_rag_and_foundry_iq_grounding/advanced_labs/10_indexer_datasource_skillset_options_offline.py
Trọng tâm    : IndexingParametersConfiguration (parsing_mode, data_to_extract, image_action, pdf rotation,
               file extension include/exclude, fail_on_*), IndexingParameters (batch_size, max_failed_items...),
               IndexingSchedule, FieldMapping + mapping function, change/deletion detection policy,
               OcrSkill (language, orientation, line_ending), MergeSkill tags, AzureOpenAIEmbeddingSkill,
               cognitive_services_account (key / identity), index projection mode.
               Muốn deploy thật: xem lab 06/03 (dùng đúng các object này với SearchIndexerClient).
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import json                     # in JSON đẹp để so sánh cấu hình
import sys                      # thoát khi lỗi
from datetime import timedelta  # khoảng lặp lịch indexer

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── SDK Azure AI Search (tiền nhiệm: Azure Cognitive Search) ────
# Chỉ dùng các class MODEL (control plane) — không tạo client nên không cần .env/credential.
from azure.search.documents.indexes.models import (
    # Indexer + tham số
    SearchIndexer, IndexingParameters, IndexingParametersConfiguration, IndexingSchedule,
    BlobIndexerParsingMode, BlobIndexerDataToExtract, BlobIndexerImageAction,
    BlobIndexerPDFTextRotationAlgorithm, IndexerExecutionEnvironment,
    MarkdownParsingSubmode, MarkdownHeaderDepth,
    FieldMapping, FieldMappingFunction,
    # Data source + phát hiện thay đổi/xoá
    SearchIndexerDataSourceConnection, SearchIndexerDataContainer, SearchIndexerDataSourceType,
    HighWaterMarkChangeDetectionPolicy, SoftDeleteColumnDeletionDetectionPolicy,
    NativeBlobSoftDeleteDeletionDetectionPolicy,
    # Skill + skillset
    SearchIndexerSkillset, OcrSkill, OcrLineEnding, MergeSkill, AzureOpenAIEmbeddingSkill,
    InputFieldMappingEntry, OutputFieldMappingEntry,
    AIServicesAccountKey, AIServicesAccountIdentity,
    IndexProjectionMode,
)


def print_json(title: str, model) -> None:
    """as_dict() = đúng payload JSON (camelCase khi serialize REST) — đọc để hiểu SDK map sang REST thế nào."""
    print(f"\n══ {title}")
    print(json.dumps(model.as_dict(), indent=2, ensure_ascii=False, default=str))


def main() -> None:
    # ═══ 1) parsing_mode theo loại file nguồn ═══════════════════════════════════
    parsing_scenarios = {
        BlobIndexerParsingMode.DEFAULT: "PDF/Office/HTML: trích text + metadata (mặc định)",
        BlobIndexerParsingMode.TEXT: "file .txt/.log thuần: bỏ qua bước trích xuất -> nhanh hơn",
        BlobIndexerParsingMode.DELIMITED_TEXT: "CSV: mỗi DÒNG = 1 document (cần first_line_contains_headers)",
        BlobIndexerParsingMode.JSON: "mỗi blob là 1 object JSON = 1 document",
        BlobIndexerParsingMode.JSON_ARRAY: "mỗi blob là MẢNG JSON -> mỗi phần tử 1 document (document_root)",
        BlobIndexerParsingMode.JSON_LINES: "JSONL: mỗi dòng 1 JSON = 1 document (log/event export)",
        BlobIndexerParsingMode.MARKDOWN: "Markdown: tách theo heading (markdown_parsing_submode/header_depth)",
    }
    for parsing_mode, scenario in parsing_scenarios.items():
        print(f"parsing_mode={parsing_mode.value:<14} -> {scenario}")

    print_json("CSV sản phẩm phân cách '|', dòng đầu là header", IndexingParametersConfiguration(
        parsing_mode=BlobIndexerParsingMode.DELIMITED_TEXT,
        first_line_contains_headers=True,
        delimited_text_delimiter="|",
    ))
    print_json("JSON array lồng trong {'data': {'items': [...]}}", IndexingParametersConfiguration(
        parsing_mode=BlobIndexerParsingMode.JSON_ARRAY,
        document_root="/data/items",
    ))
    print_json("Markdown: oneToMany theo heading tới h3 (mỗi section 1 document)", IndexingParametersConfiguration(
        parsing_mode=BlobIndexerParsingMode.MARKDOWN,
        markdown_parsing_submode=MarkdownParsingSubmode.ONE_TO_MANY,   # ONE_TO_ONE: cả file = 1 doc
        markdown_header_depth=MarkdownHeaderDepth.H3,
    ))

    # ═══ 2) data_to_extract + image_action + pdf rotation ═══════════════════════
    # STORAGE_METADATA: chỉ metadata Blob (tên, size, ngày) — kiểm kê file, cực nhanh.
    # ALL_METADATA    : + metadata nội dung (tác giả, số trang) — không lấy text.
    # CONTENT_AND_METADATA (mặc định): lấy cả text -> dùng cho RAG.
    # image_action: NONE (mặc định) | GENERATE_NORMALIZED_IMAGES (ảnh nhúng -> /document/normalized_images, cho OCR)
    #               | GENERATE_NORMALIZED_IMAGE_PER_PAGE (render MỖI TRANG PDF thành ảnh — PDF scan).
    # ⚠ Bẫy đề: image_action khác NONE BẮT BUỘC indexer có skillset; thiếu image_action thì OcrSkill KHÔNG có ảnh để đọc.
    print_json("PDF scan (giấy tờ chụp): render từng trang + xoay chữ nghiêng", IndexingParametersConfiguration(
        data_to_extract=BlobIndexerDataToExtract.CONTENT_AND_METADATA,
        image_action=BlobIndexerImageAction.GENERATE_NORMALIZED_IMAGE_PER_PAGE,
        pdf_text_rotation_algorithm=BlobIndexerPDFTextRotationAlgorithm.DETECT_ANGLES,
        allow_skillset_to_read_file_data=True,   # cho Layout/Content Understanding skill đọc file gốc (/document/file_data)
    ))
    print_json("Container lẫn lộn file: chỉ lấy Office, bỏ media, không dừng khi gặp file lạ",
               IndexingParametersConfiguration(
                   indexed_file_name_extensions=".docx,.pptx,.pdf",
                   excluded_file_name_extensions=".png,.mp4",
                   fail_on_unsupported_content_type=False,
                   fail_on_unprocessable_document=False,
                   index_storage_metadata_only_for_oversized_documents=True,   # file quá lớn: vẫn index metadata
                   execution_environment=IndexerExecutionEnvironment.PRIVATE,  # chạy trong môi trường private (shared private link)
               ))

    # ═══ 3) IndexingParameters + schedule + field mapping ═══════════════════════
    indexer = SearchIndexer(
        name="docs-indexer",
        data_source_name="docs-datasource",
        target_index_name="docs-index",
        skillset_name="docs-skillset",
        # Lịch chạy: tối thiểu 5 phút; không đặt -> chỉ chạy khi tạo + khi gọi run_indexer().
        schedule=IndexingSchedule(interval=timedelta(hours=2)),
        parameters=IndexingParameters(
            batch_size=10,                    # tài liệu lớn + skill AI: batch nhỏ tránh timeout
            max_failed_items=5,               # cho phép tối đa 5 doc lỗi mà run vẫn 'success' (-1 = vô hạn, mặc định 0)
            max_failed_items_per_batch=2,
            configuration=IndexingParametersConfiguration(parsing_mode=BlobIndexerParsingMode.DEFAULT),
        ),
        # field_mappings: nguồn -> index, chạy TRƯỚC skillset (trường thô).
        # metadata_storage_path chứa '/' ':' không hợp lệ làm key -> base64Encode.
        field_mappings=[FieldMapping(
            source_field_name="metadata_storage_path", target_field_name="id",
            mapping_function=FieldMappingFunction(name="base64Encode"),
        )],
        # output_field_mappings: kết quả skill (/document/...) -> field index, chạy SAU skillset.
        output_field_mappings=[FieldMapping(source_field_name="/document/mergedText", target_field_name="content")],
        is_disabled=False,
    )
    print_json("Indexer có schedule + chịu lỗi + base64Encode key", indexer)

    # ═══ 4) Data source + change/deletion detection ═════════════════════════════
    print("\nCác loại data source:", [source_type.value for source_type in SearchIndexerDataSourceType])
    print_json("Azure SQL: high water mark (cột rowversion) + soft delete column", SearchIndexerDataSourceConnection(
        name="sql-datasource", type=SearchIndexerDataSourceType.AZURE_SQL,
        connection_string="<sql-connection-string>",
        container=SearchIndexerDataContainer(name="dbo.Products"),
        data_change_detection_policy=HighWaterMarkChangeDetectionPolicy(high_water_mark_column_name="RowVersion"),
        data_deletion_detection_policy=SoftDeleteColumnDeletionDetectionPolicy(
            soft_delete_column_name="IsDeleted", soft_delete_marker_value="true"),
    ))
    print_json("Blob: phát hiện xoá bằng native blob soft delete (blob tự có high water mark = LastModified)",
               SearchIndexerDataSourceConnection(
                   name="blob-datasource", type=SearchIndexerDataSourceType.AZURE_BLOB,
                   connection_string="<blob-connection-string>",
                   container=SearchIndexerDataContainer(name="documents", query="contracts/2026"),  # query = thư mục con
                   data_deletion_detection_policy=NativeBlobSoftDeleteDeletionDetectionPolicy(),
               ))

    # ═══ 5) Skill options ═══════════════════════════════════════════════════════
    ocr_skill = OcrSkill(
        context="/document/normalized_images/*",
        default_language_code="vi",              # tài liệu tiếng Việt
        should_detect_orientation=True,          # ảnh chụp xoay ngang/ngược
        line_ending=OcrLineEnding.LINE_FEED,     # SPACE (mặc định) | CARRIAGE_RETURN | LINE_FEED | CARRIAGE_RETURN_LINE_FEED
        inputs=[InputFieldMappingEntry(name="image", source="/document/normalized_images/*")],
        outputs=[OutputFieldMappingEntry(name="text", target_name="ocrText")],
    )
    merge_skill = MergeSkill(
        insert_pre_tag="[OCR] ", insert_post_tag=" [/OCR]",   # đánh dấu đoạn đến từ OCR (mặc định là khoảng trắng)
        inputs=[
            InputFieldMappingEntry(name="text", source="/document/content"),
            InputFieldMappingEntry(name="itemsToInsert", source="/document/normalized_images/*/ocrText"),
            InputFieldMappingEntry(name="offsets", source="/document/normalized_images/*/contentOffset"),
        ],
        outputs=[OutputFieldMappingEntry(name="mergedText", target_name="mergedText")],
    )
    embedding_skill = AzureOpenAIEmbeddingSkill(
        context="/document/pages/*",
        resource_url="https://<aoai>.openai.azure.com",
        deployment_name="text-embedding-3-large",
        model_name="text-embedding-3-large",
        dimensions=1024,   # text-embedding-3 cho phép rút gọn chiều (MRL) — field vector phải KHỚP số này
        inputs=[InputFieldMappingEntry(name="text", source="/document/pages/*")],
        outputs=[OutputFieldMappingEntry(name="embedding", target_name="vector")],
    )
    print_json("Skillset: OCR tiếng Việt + Merge có tag + Embedding 1024 chiều + AI Services bằng managed identity",
               SearchIndexerSkillset(
                   name="docs-skillset",
                   skills=[ocr_skill, merge_skill, embedding_skill],
                   # Skill tính phí (OCR, entity...) cần gắn AI Services resource:
                   #   AIServicesAccountKey(key=..., subdomain_url=...)  -> dùng key
                   #   AIServicesAccountIdentity(subdomain_url=..., identity=None) -> keyless, system MI (khuyến nghị)
                   # Không gắn -> chỉ được 20 document miễn phí/indexer/ngày.
                   cognitive_services_account=AIServicesAccountIdentity(
                       subdomain_url="https://<foundry-resource>.services.ai.azure.com", identity=None),
               ))
    print_json("Phương án KEY cho AI Services (khi chưa cấu hình managed identity)",
               AIServicesAccountKey(key="<ai-services-key>",
                                    subdomain_url="https://<foundry-resource>.services.ai.azure.com"))

    print("\nIndexProjectionMode:", [mode.value for mode in IndexProjectionMode],
          "-> chi tiết ở lab chunking parent-child (17).")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (chạy thật, offline) ──
# $ uv run 06_rag_and_foundry_iq_grounding/advanced_labs/10_indexer_datasource_skillset_options_offline.py
# parsing_mode=default        -> PDF/Office/HTML: trích text + metadata (mặc định)
# parsing_mode=text           -> file .txt/.log thuần: bỏ qua bước trích xuất -> nhanh hơn
# parsing_mode=delimitedText  -> CSV: mỗi DÒNG = 1 document (cần first_line_contains_headers)
# parsing_mode=json           -> mỗi blob là 1 object JSON = 1 document
# parsing_mode=jsonArray      -> mỗi blob là MẢNG JSON -> mỗi phần tử 1 document (document_root)
# parsing_mode=jsonLines      -> JSONL: mỗi dòng 1 JSON = 1 document (log/event export)
# parsing_mode=markdown       -> Markdown: tách theo heading (markdown_parsing_submode/header_depth)
#
# ══ CSV sản phẩm phân cách '|', dòng đầu là header
# {
#   "parsingMode": "delimitedText",
#   "firstLineContainsHeaders": true,
#   "delimitedTextDelimiter": "|"
# }
#
# ══ JSON array lồng trong {'data': {'items': [...]}}
# {
#   "parsingMode": "jsonArray",
#   "documentRoot": "/data/items"
# }
#
# ══ Markdown: oneToMany theo heading tới h3 (mỗi section 1 document)
# {
#   "parsingMode": "markdown",
#   "markdownParsingSubmode": "oneToMany",
#   "markdownHeaderDepth": "h3"
# }
#
# ══ PDF scan (giấy tờ chụp): render từng trang + xoay chữ nghiêng
# {
#   "dataToExtract": "contentAndMetadata",
#   "imageAction": "generateNormalizedImagePerPage",
#   "pdfTextRotationAlgorithm": "detectAngles",
#   "allowSkillsetToReadFileData": true
# }
#
# ══ Container lẫn lộn file: chỉ lấy Office, bỏ media, không dừng khi gặp file lạ
# {
#   "indexedFileNameExtensions": ".docx,.pptx,.pdf",
#   "excludedFileNameExtensions": ".png,.mp4",
#   "failOnUnsupportedContentType": false,
#   "failOnUnprocessableDocument": false,
#   "indexStorageMetadataOnlyForOversizedDocuments": true,
#   "executionEnvironment": "private"
# }
#
# ══ Indexer có schedule + chịu lỗi + base64Encode key
# {
#   "name": "docs-indexer",
#   "dataSourceName": "docs-datasource",
#   "targetIndexName": "docs-index",
#   "skillsetName": "docs-skillset",
#   "schedule": {
#     "interval": "PT02H00M00S"
#   },
#   "parameters": {
#     "batchSize": 10,
#     "maxFailedItems": 5,
#     "maxFailedItemsPerBatch": 2,
#     "configuration": {
#       "parsingMode": "default"
#     }
# ... (còn 18 dòng tương tự: fieldMappings, outputFieldMappings, "disabled": false)
#
# Các loại data source: ['azuresql', 'cosmosdb', 'azureblob', 'azuretable', 'mysql', 'adlsgen2', 'onelake', 'sharepoint']
#
# ══ Azure SQL: high water mark (cột rowversion) + soft delete column
# {
#   "name": "sql-datasource",
#   "type": "azuresql",
#   "container": {
#     "name": "dbo.Products"
#   },
#   "dataChangeDetectionPolicy": {
#     "highWaterMarkColumnName": "RowVersion",
#     "@odata.type": "#Microsoft.Azure.Search.HighWaterMarkChangeDetectionPolicy"
#   },
#   "dataDeletionDetectionPolicy": {
#     "softDeleteColumnName": "IsDeleted",
#     "softDeleteMarkerValue": "true",
#     "@odata.type": "#Microsoft.Azure.Search.SoftDeleteColumnDeletionDetectionPolicy"
#   },
#   "credentials": {
#     "connectionString": "<sql-connection-string>"
#   }
# }
#
# ══ Blob: phát hiện xoá bằng native blob soft delete (blob tự có high water mark = LastModified)
# {
#   "name": "blob-datasource",
#   "type": "azureblob",
#   "container": {
#     "name": "documents",
#     "query": "contracts/2026"
#   },
#   "dataDeletionDetectionPolicy": {
#     "@odata.type": "#Microsoft.Azure.Search.NativeBlobSoftDeleteDeletionDetectionPolicy"
#   },
#   "credentials": {
#     "connectionString": "<blob-connection-string>"
#   }
# }
#
# ══ Skillset: OCR tiếng Việt + Merge có tag + Embedding 1024 chiều + AI Services bằng managed identity
# {
#   "name": "docs-skillset",
#   "skills": [
#     {
#       "context": "/document/normalized_images/*",
#       "defaultLanguageCode": "vi",
#       "detectOrientation": true,
#       "lineEnding": "lineFeed",
#       "inputs": [
#         {
#           "name": "image",
#           "source": "/document/normalized_images/*"
#         }
#       ],
# ... (còn 54 dòng tương tự: MergeSkill, AzureOpenAIEmbeddingSkill)
#   "cognitiveServices": {
#     "subdomainUrl": "https://<foundry-resource>.services.ai.azure.com",
#     "@odata.type": "#Microsoft.Azure.Search.AIServicesByIdentity"
#   }
# }
#
# ══ Phương án KEY cho AI Services (khi chưa cấu hình managed identity)
# {
#   "key": "<ai-services-key>",
#   "subdomainUrl": "https://<foundry-resource>.services.ai.azure.com",
#   "@odata.type": "#Microsoft.Azure.Search.AIServicesByKey"
# }
#
# IndexProjectionMode: ['skipIndexingParentDocuments', 'includeIndexingParentDocuments'] -> chi tiết ở lab chunking parent-child (17).
#
# ── Đọc output ──
# - JSON dùng tên REST (camelCase): batch_size thành batchSize, is_disabled thành disabled.
# - interval PT02H00M00S là 2 giờ theo chuẩn ISO 8601; indexer lịch ngắn nhất là 5 phút.
# - @odata.type cho service biết loại policy/skill. AIServicesByIdentity = keyless, AIServicesByKey = dùng key.
# - Output giữ đúng dòng máy in ra; chỗ '...' là phần được rút gọn.
