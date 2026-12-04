"""
====================================================================
LAB 06/03b · Ingestion pipeline: Blob -> ContentUnderstandingSkill (text + ẢNH) -> Index projections + Knowledge store
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search (indexer + skillset + index projections)
               + Microsoft Foundry resource (skill gọi Azure Content Understanding — TÍNH PHÍ ngay từ doc đầu,
                 KHÔNG có 20 doc miễn phí như skill khác; mô tả ảnh tốn thêm phí LLM trên cùng resource).
               + Azure Blob Storage (nguồn 'documents' + knowledge store 'extracted-images' chứa ảnh cắt ra).
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_API_KEY, BLOB_CONNECTION_STRING,
               CONTENT_UNDERSTANDING_ENDPOINT (https://<foundry>.services.ai.azure.com — resource ở region có CU),
               CU_IMAGE_DESCRIPTION_MODEL      (tên model chat, phải nằm trong "Supported generative models"
                                                của Content Understanding service limits, vd gpt-4.1-mini),
               CU_IMAGE_DESCRIPTION_DEPLOYMENT (tên deployment của model đó TRONG CHÍNH Foundry resource ở trên)
SDK tiền nhiệm: Azure Cognitive Search -> Azure AI Search (azure-search-documents >= 12.1, REST 2026-10-01).
               Form Recognizer -> Document Intelligence -> (thế hệ mới, đa phương thức) Content Understanding.
Chạy         : uv run 06_rag_and_foundry_iq_grounding/03b_rag_indexer_content_understanding_skill.py
So với 03    : Lab 03 cần 3 skill: OcrSkill -> MergeSkill -> SplitSkill (+ image_action=generateNormalizedImages).
               Lab này chỉ cần 1 skill: ContentUnderstandingSkill tự OCR + hiểu layout + ra Markdown + chunk.
Trọng tâm    : @odata.type           #Microsoft.Skills.Util.ContentUnderstandingSkill
               Input                 file_data (FILE GỐC, không phải text) -> indexer bật allow_skillset_to_read_file_data
               Output                text_sections [{id, content (Markdown), locationMetadata, imagePath}]
                                     normalized_images (chỉ khi extraction_options có "images")
               extraction_options    ["images"], ["locationMetadata"], hoặc cả hai
               chunking_properties   method fixedSize (unit characters, 300-50000, mặc định 500, có overlap)
                                     method semantic  (unit tokens, 100-8000, overlap = 0)
               model_name + model_deployment  (đi cặp) -> sinh MÔ TẢ ẢNH bằng chat model trong Foundry resource
               cognitive_services_account     gắn Foundry resource (ví dụ Learn dùng managed identity)
XỬ LÝ ẢNH    : 3 công tắc ĐỘC LẬP (bật cái này KHÔNG tự bật cái kia):
               1) extraction_options có "images"      -> cắt ảnh/figure ra output normalized_images
               2) model_name + model_deployment       -> mô tả ảnh chèn INLINE vào Markdown của chunk
                                                         (dạng ![mô tả](figures/3)) -> ảnh tìm được bằng chữ
               3) knowledge_store file projection     -> lưu file ảnh vào blob 'extracted-images'
               Field image_path của chunk (từ text_sections/*/imagePath) = đường dẫn TƯƠNG ĐỐI của ảnh trong
               knowledge store (nhiều ảnh -> cách nhau ';'). KHÔNG phải URL tải được: app tự ghép
               https://<storage>.blob.core.windows.net/extracted-images/<image_path> và tự lo quyền đọc.
Các skill "gọi engine thẳng" trong AI Search (nhớ cho thi):
               - OcrSkill / ImageAnalysisSkill        -> Azure AI Vision (lab 03)
               - DocumentIntelligenceLayoutSkill      -> Document Intelligence layout model
                                                         (xem advanced_labs/14_chunking_structure_aware_document_layout_skill.py)
               - ContentUnderstandingSkill            -> Content Understanding (lab NÀY)
               - AzureOpenAIEmbeddingSkill / ChatCompletionSkill (GenAI prompt) -> model trong Foundry
               - EntityRecognition / KeyPhrase / Language / Sentiment / PII -> Azure AI Language
CU vs DI Layout (theo Learn): CU ra bảng/figure Markdown, nhận bảng KÉO DÀI qua nhiều trang, chunk được
               vượt ranh giới trang, có semantic chunking + mô tả ảnh; nhận thêm TXT/MD/RTF/EML.
               KHÔNG dùng được qua endpoint APIM.
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường
import sys                      # thoát khi lỗi cấu hình
import time                     # poll trạng thái indexer

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp .env vào os.environ (tiện cho local dev).
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
# AzureKeyCredential: admin key của Search (keyless: DefaultAzureCredential + RBAC, xem lab 00/04).
from azure.core.credentials import AzureKeyCredential

# ── SDK Azure AI Search (tiền nhiệm: Azure Cognitive Search) ────
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient, SearchIndexerClient
from azure.search.documents.indexes.models import (
    # Index + field
    SearchIndex, SimpleField, SearchableField, SearchFieldDataType,
    # Data source
    SearchIndexerDataSourceConnection, SearchIndexerDataContainer,
    # Skillset + skill Content Understanding
    SearchIndexerSkillset, InputFieldMappingEntry, OutputFieldMappingEntry,
    ContentUnderstandingSkill, ContentUnderstandingSkillExtractionOptions,
    ContentUnderstandingSkillChunkingProperties, ContentUnderstandingSkillChunkingMethod,
    ContentUnderstandingSkillChunkingUnit,
    # Gắn Foundry resource vào skillset bằng managed identity của Search (= AIServicesByIdentity)
    AIServicesAccountIdentity,
    # Knowledge store: lưu ảnh cắt ra vào blob (file projection)
    SearchIndexerKnowledgeStore, SearchIndexerKnowledgeStoreProjection,
    SearchIndexerKnowledgeStoreFileProjectionSelector,
    # Index projections (1 chunk -> 1 document con)
    SearchIndexerIndexProjection, SearchIndexerIndexProjectionSelector,
    SearchIndexerIndexProjectionsParameters, IndexProjectionMode,
    # Indexer
    SearchIndexer, IndexingParameters, IndexingParametersConfiguration,
)

# ── Azure Blob Storage: liệt kê ảnh trong knowledge store để kiểm tra ──
# azure-storage-blob v12 (tiền nhiệm: azure-storage legacy).
from azure.storage.blob import BlobServiceClient

# Tên riêng cho lab này -> không đụng pipeline 'ai103-*' của lab 03.
INDEX_NAME = "ai103-cu-index"
DATA_SOURCE_NAME = "ai103-cu-datasource"
SKILLSET_NAME = "ai103-cu-skillset"
INDEXER_NAME = "ai103-cu-indexer"
IMAGE_CONTAINER_NAME = "extracted-images"   # knowledge store tự tạo container nếu chưa có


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


def wait_for_indexer(indexer_client: SearchIndexerClient, timeout_seconds: int = 600) -> None:
    """Poll lần chạy gần nhất của indexer; in lỗi/cảnh báo nếu có.
    CU phân tích mỗi file tối đa ~8 phút -> timeout để rộng."""
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        last_result = indexer_client.get_indexer_status(INDEXER_NAME).last_result
        if last_result and last_result.status in ("success", "transientFailure"):
            print(f"Indexer xong: {last_result.status}, "
                  f"{last_result.item_count} file, {last_result.failed_item_count} lỗi.")
            for error in last_result.errors or []:
                print(f"   [indexer lỗi] {error.error_message}")
            return
        time.sleep(10)
    print("[CẢNH BÁO] Hết thời gian chờ indexer — xem tiếp trên portal.")


def main() -> None:
    config = require_env(
        "AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_API_KEY",
        "BLOB_CONNECTION_STRING", "CONTENT_UNDERSTANDING_ENDPOINT",
        "CU_IMAGE_DESCRIPTION_MODEL", "CU_IMAGE_DESCRIPTION_DEPLOYMENT",
    )
    endpoint = config["AZURE_SEARCH_ENDPOINT"]
    credential = AzureKeyCredential(config["AZURE_SEARCH_API_KEY"])

    # 1) INDEX theo CHUNK. page_from/page_to (từ locationMetadata) -> citation "trang 3-4";
    #    image_path -> chunk này có ảnh nào (trỏ vào knowledge store).
    index_client = SearchIndexClient(endpoint, credential)
    index_client.create_or_update_index(SearchIndex(
        name=INDEX_NAME,
        fields=[
            SearchableField(name="chunk_id", key=True, analyzer_name="keyword"),
            SimpleField(name="parent_id", type=SearchFieldDataType.STRING, filterable=True),
            SearchableField(name="title"),
            SearchableField(name="content"),   # Markdown: heading, bảng, figure + MÔ TẢ ẢNH inline
            SimpleField(name="page_from", type=SearchFieldDataType.INT32, filterable=True),
            SimpleField(name="page_to", type=SearchFieldDataType.INT32, filterable=True),
            SimpleField(name="image_path", type=SearchFieldDataType.STRING, filterable=True),
        ],
    ))
    print(f"Index '{INDEX_NAME}' sẵn sàng.")

    indexer_client = SearchIndexerClient(endpoint, credential)

    # 2) DATA SOURCE: dùng chung container blob 'documents' với lab 03.
    indexer_client.create_or_update_data_source_connection(SearchIndexerDataSourceConnection(
        name=DATA_SOURCE_NAME,
        type="azureblob",
        connection_string=config["BLOB_CONNECTION_STRING"],
        container=SearchIndexerDataContainer(name="documents"),
    ))

    # 3) SKILLSET: chỉ 1 skill. Nó nhận FILE GỐC, gửi sang Content Understanding, nhận lại chunk Markdown + ảnh.
    content_understanding_skill = ContentUnderstandingSkill(
        context="/document",
        extraction_options=[
            ContentUnderstandingSkillExtractionOptions.IMAGES,             # (1) cắt ảnh -> normalized_images
            ContentUnderstandingSkillExtractionOptions.LOCATION_METADATA,  # số trang cho chunk VÀ ảnh
        ],
        # (2) Mô tả ảnh bằng chat model — 2 tham số BẮT BUỘC đi cặp; bỏ cả 2 = không mô tả.
        model_name=config["CU_IMAGE_DESCRIPTION_MODEL"],
        model_deployment=config["CU_IMAGE_DESCRIPTION_DEPLOYMENT"],
        chunking_properties=ContentUnderstandingSkillChunkingProperties(
            method=ContentUnderstandingSkillChunkingMethod.FIXED_SIZE,
            unit=ContentUnderstandingSkillChunkingUnit.CHARACTERS,
            maximum_length=2000, overlap_length=200,       # overlap phải < maximum_length/2
        ),
        # Muốn chunk theo NGHĨA: method=SEMANTIC, unit=TOKENS, maximum_length 100-8000, bỏ overlap.
        inputs=[InputFieldMappingEntry(name="file_data", source="/document/file_data")],
        outputs=[
            OutputFieldMappingEntry(name="text_sections", target_name="text_sections"),
            # Chỉ có khi extraction_options có "images": [{id, data (base64), imagePath, locationMetadata}]
            OutputFieldMappingEntry(name="normalized_images", target_name="normalized_images"),
        ],
    )
    index_projection = SearchIndexerIndexProjection(
        selectors=[SearchIndexerIndexProjectionSelector(
            target_index_name=INDEX_NAME,
            parent_key_field_name="parent_id",
            source_context="/document/text_sections/*",     # mỗi chunk CU trả về = 1 document con
            mappings=[
                InputFieldMappingEntry(name="content", source="/document/text_sections/*/content"),
                InputFieldMappingEntry(name="title", source="/document/metadata_storage_name"),
                InputFieldMappingEntry(name="page_from",
                                       source="/document/text_sections/*/locationMetadata/pageNumberFrom"),
                InputFieldMappingEntry(name="page_to",
                                       source="/document/text_sections/*/locationMetadata/pageNumberTo"),
                InputFieldMappingEntry(name="image_path", source="/document/text_sections/*/imagePath"),
            ],
        )],
        parameters=SearchIndexerIndexProjectionsParameters(
            projection_mode=IndexProjectionMode.SKIP_INDEXING_PARENT_DOCUMENTS),
    )
    indexer_client.create_or_update_skillset(SearchIndexerSkillset(
        name=SKILLSET_NAME,
        skills=[content_understanding_skill],
        # CU tính phí qua Foundry resource -> BẮT BUỘC gắn. identity=None = dùng system managed identity
        # của Search. Cần: bật identity trên Search + gán role "Cognitive Services User" trên Foundry resource.
        cognitive_services_account=AIServicesAccountIdentity(
            identity=None,
            subdomain_url=config["CONTENT_UNDERSTANDING_ENDPOINT"],
        ),
        index_projection=index_projection,
        # (3) Knowledge store: mỗi phần tử normalized_images thành 1 file ảnh trong blob.
        #     KHÔNG lưu base64 ảnh vào index (phình index); index chỉ giữ image_path.
        knowledge_store=SearchIndexerKnowledgeStore(
            storage_connection_string=config["BLOB_CONNECTION_STRING"],
            projections=[SearchIndexerKnowledgeStoreProjection(files=[
                SearchIndexerKnowledgeStoreFileProjectionSelector(
                    storage_container=IMAGE_CONTAINER_NAME,
                    source="/document/normalized_images/*",
                ),
            ])],
        ),
        description="ContentUnderstandingSkill -> chunk Markdown + mô tả ảnh -> project chunks + lưu ảnh",
    ))

    # 4) INDEXER: KHÔNG cần image_action như lab 03; nhưng PHẢI cho skill đọc file gốc.
    indexer_client.create_or_update_indexer(SearchIndexer(
        name=INDEXER_NAME,
        data_source_name=DATA_SOURCE_NAME,
        target_index_name=INDEX_NAME,
        skillset_name=SKILLSET_NAME,
        parameters=IndexingParameters(configuration=IndexingParametersConfiguration(
            allow_skillset_to_read_file_data=True,         # sinh /document/file_data (thiếu -> skill lỗi input)
        )),
    ))
    print("Đã tạo indexer, đang chờ chạy xong...")
    wait_for_indexer(indexer_client)

    # 5) Xem thử vài chunk CÓ ẢNH: content chứa mô tả ảnh inline, image_path trỏ vào knowledge store.
    search_client = SearchClient(endpoint, INDEX_NAME, credential)
    print("\nChunk có ảnh:")
    for document in search_client.search("*", filter="image_path ne null", top=3,
                                         select=["title", "page_from", "page_to", "image_path", "content"]):
        preview = (document["content"] or "").replace("\n", " ")[:200]
        print(f"- {document['title']} (trang {document['page_from']}-{document['page_to']})")
        print(f"  image_path: {document['image_path']}")
        print(f"  content   : {preview}...")

    # 6) Ảnh đã lưu trong knowledge store (tên blob = image_path ở trên).
    blob_service_client = BlobServiceClient.from_connection_string(config["BLOB_CONNECTION_STRING"])
    container_client = blob_service_client.get_container_client(IMAGE_CONTAINER_NAME)
    print(f"\nẢnh trong container '{IMAGE_CONTAINER_NAME}':")
    for blob in list(container_client.list_blobs())[:5]:
        print(f"- {blob.name} ({blob.size} bytes) -> {container_client.url}/{blob.name}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── DỌN DẸP (pipeline giữ lại để học; xoá khi xong để khỏi tốn phí chạy lại) ──
#   Portal Search service: xoá indexer 'ai103-cu-indexer', skillset 'ai103-cu-skillset',
#   data source 'ai103-cu-datasource', index 'ai103-cu-index'.
#   Storage account: xoá container 'extracted-images' (ảnh knowledge store KHÔNG tự xoá theo indexer).
#   Lưu ý: chạy lại / reset indexer = CU phân tích lại = TÍNH PHÍ lại.

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 06_rag_and_foundry_iq_grounding/03b_rag_indexer_content_understanding_skill.py
# Index 'ai103-cu-index' sẵn sàng.
# Đã tạo indexer, đang chờ chạy xong...
# Indexer xong: success, 6 file, 0 lỗi.
#
# Chunk có ảnh:
# - Las Vegas.pdf (trang 1-1)
#   image_path: Las Vegas.pdf/figures/1
#   content   : # Las Vegas  ... ![Photo of the Las Vegas Strip at night with neon-lit hotels](figures/1) ...
#
# Ảnh trong container 'extracted-images':
# - Las Vegas.pdf/figures/1 (48213 bytes) -> https://<storage>.blob.core.windows.net/extracted-images/...
#
# ── Đọc output ──
# - content là MARKDOWN (có '#', bảng '|'): khác lab 03 chỉ ra text thô.
# - page_from/page_to khác nhau -> chunk vượt ranh giới trang (DI Layout skill không làm được).
# - '![...](figures/N)': mô tả ảnh do chat model viết, nằm NGAY TRONG chunk -> query "ảnh đường phố về đêm"
#   tìm ra chunk này dù tài liệu gốc không có chữ đó. Không thấy mô tả -> kiểm tra model_name/deployment.
# - Dạng chính xác của image_path / tên blob có thể khác ví dụ; điểm cần nhớ: 2 giá trị này KHỚP nhau.
# - Lỗi "identity"/403: Search chưa bật managed identity hoặc chưa có role trên Foundry resource.

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Trước tiên: ℹ️ Đây là Azure Portal (portal.azure.com), KHÔNG phải Foundry portal.
#
# Chuẩn bị:
#   - Blob container 'documents' có PDF (xem "HƯỚNG DẪN STORAGE" cuối lab 03).
#   - Microsoft Foundry resource ở region hỗ trợ Content Understanding (nên cùng region với Search).
#   - Trong Foundry resource đó: deploy 1 chat model (vd gpt-4.1-mini) để mô tả ảnh.
#
# Các bước:
#   1. Bật identity cho Search
#      Search service → Settings → Identity → System assigned: On → Save.
#   2. Cấp quyền gọi Foundry
#      Foundry resource → Access control (IAM) → Add role assignment → "Cognitive Services User"
#      → Managed identity → chọn Search service → Review + assign.
#   3. Tạo pipeline
#      Search service → Skillsets → Add skillset → dán JSON (mẫu JSON ở link Learn đầu tiên bên dưới,
#      '@odata.type': '#Microsoft.Skills.Util.ContentUnderstandingSkill'). Sau đó tạo index + indexer
#      (nhớ tick/điền allowSkillsetToReadFileData = true trong JSON indexer).
#   4. Kiểm tra
#      Indexers → 'ai103-cu-indexer' → xem Execution history; Search explorer: query '*'.
#
# Nghiệm thu: Indexer Success; mỗi chunk là 1 document, content dạng Markdown, có số trang.
#
# Lưu ý thi:
#   - "Ít skill nhất để OCR + layout + chunk"  -> ContentUnderstandingSkill (hoặc DocumentIntelligenceLayoutSkill).
#   - Skill nhận file gốc (file_data) -> nhớ allowSkillsetToReadFileData = true.
#   - Skill tính phí -> skillset phải gắn Foundry/AI Services resource (cognitiveServices).
#   - "Ảnh trong tài liệu phải tìm được bằng chữ" -> extractionOptions "images" + modelName/modelDeployment.
#   - "Lưu ảnh cắt ra để hiển thị kèm câu trả lời" -> knowledgeStore file projection (normalized_images/*).
#   - Chỉ bật "images" mà không có model -> có ảnh nhưng KHÔNG có mô tả (3 công tắc độc lập).
#
# Tham khảo:
#   - https://learn.microsoft.com/azure/search/cognitive-search-skill-content-understanding
#   - https://learn.microsoft.com/azure/search/search-how-to-semantic-chunking-content-understanding
#   - https://learn.microsoft.com/azure/ai-services/content-understanding/service-limits#supported-generative-models
#   - https://learn.microsoft.com/azure/search/cognitive-search-skill-document-intelligence-layout
#   - https://learn.microsoft.com/azure/search/cognitive-search-predefined-skills
