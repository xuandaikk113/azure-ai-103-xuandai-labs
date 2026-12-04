"""
====================================================================
LAB 06/ADV-14 · CHUNKING (c) Structure-aware: DocumentIntelligenceLayoutSkill
               output_format MARKDOWN (chunk theo heading h1..h6) vs TEXT (+ chunking_properties)
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search (indexer + skillset + index projections) + Azure Blob Storage
               + Microsoft Foundry / AI Services resource (skill gọi Document Intelligence layout model — TÍNH PHÍ
                 sau 20 doc/indexer/ngày). Tự tạo/xoá mọi tài nguyên tạm.
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_API_KEY, BLOB_CONNECTION_STRING,
               CONTENT_UNDERSTANDING_ENDPOINT, CONTENT_UNDERSTANDING_API_KEY
               (dùng lại resource Foundry/AI Services của lab 08; gắn bằng KEY thì Search và resource phải CÙNG REGION)
SDK tiền nhiệm: Form Recognizer -> Document Intelligence; Azure Cognitive Search -> Azure AI Search.
Chạy         : uv run 06_rag_and_foundry_iq_grounding/advanced_labs/14_chunking_structure_aware_document_layout_skill.py
Tình huống   : Sổ tay nhân viên / tài liệu kỹ thuật có heading rõ ràng. Muốn mỗi chunk = 1 mục, và biết
               chunk thuộc chương/mục nào (header_1/2/3) để hiển thị citation "Chương 2 > Nghỉ phép".
Trọng tâm    : output_mode          ONE_TO_MANY (giá trị DUY NHẤT, mặc định)
               output_format        MARKDOWN (mặc định) -> output 'markdown_document' [{content, sections{h1..}, ordinal_position}]
                                    TEXT               -> output 'text_sections' [{id, content, locationMetadata}]
               markdown_header_depth h1..h6 (mặc định h6) — CHỈ cho MARKDOWN; heading sâu hơn bị gộp lên mức này
               chunking_properties   CHỈ cho TEXT: unit=CHARACTERS (duy nhất), maximum_length 300-50000 (mặc định 500),
                                     overlap_length < maximum_length/2 (mặc định 0)
               extraction_options    ["images"], ["locationMetadata"] (cho multimodal / số trang trong citation)
               Input bắt buộc /document/file_data -> indexer phải bật allow_skillset_to_read_file_data=True.
               File hỗ trợ: PDF, JPEG/JPG, PNG, BMP, TIFF, DOCX, XLSX, PPTX, HTML (KHÔNG .txt/.md).
Ưu điểm      : Chunk theo ranh giới ngữ nghĩa thật (mục/heading), giữ bảng; có metadata heading.
Nhược điểm   : Tính phí; chậm hơn SplitSkill; mục quá dài vẫn cần SplitSkill cắt thêm (xem gợi ý cuối file).
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường
import sys                      # thoát khi lỗi cấu hình
import time                     # poll trạng thái indexer
import uuid                     # hậu tố tên tài nguyên tạm

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp .env vào os.environ (tiện cho local dev).
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
# AzureKeyCredential: admin key của Search (keyless: DefaultAzureCredential + RBAC).
from azure.core.credentials import AzureKeyCredential

# ── Azure Blob Storage: nơi chứa file nguồn ─────────────────────
# azure-storage-blob v12 (tiền nhiệm: azure-storage legacy).
from azure.storage.blob import BlobServiceClient, ContentSettings

# ── SDK Azure AI Search (tiền nhiệm: Azure Cognitive Search) ────
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient, SearchIndexerClient
from azure.search.documents.indexes.models import (
    SearchIndex, SimpleField, SearchableField, SearchFieldDataType,
    SearchIndexerDataSourceConnection, SearchIndexerDataContainer,
    SearchIndexerSkillset, InputFieldMappingEntry, OutputFieldMappingEntry,
    # Document Layout skill (Document Intelligence layout model trong pipeline Search)
    DocumentIntelligenceLayoutSkill, DocumentIntelligenceLayoutSkillOutputMode,
    DocumentIntelligenceLayoutSkillOutputFormat, DocumentIntelligenceLayoutSkillMarkdownHeaderDepth,
    DocumentIntelligenceLayoutSkillChunkingProperties, DocumentIntelligenceLayoutSkillChunkingUnit,
    AIServicesAccountKey,
    SearchIndexerIndexProjection, SearchIndexerIndexProjectionSelector,
    SearchIndexerIndexProjectionsParameters, IndexProjectionMode,
    SearchIndexer, IndexingParameters, IndexingParametersConfiguration,
)

SAMPLE_HTML = """<html><body>
<h1>Employee Handbook</h1>
<p>This handbook explains the rules that apply to every employee of Contoso Vietnam.</p>
<h2>Chapter 1 - Working Hours</h2>
<p>Office hours are 8:30 to 17:30 from Monday to Friday. Lunch break is one hour.</p>
<h3>Remote work</h3>
<p>Employees may work remotely two days per week after approval from their manager.</p>
<h2>Chapter 2 - Leave</h2>
<h3>Annual leave</h3>
<p>Every employee receives 15 days of paid annual leave. Unused days expire on March 31.</p>
<h3>Sick leave</h3>
<p>Sick leave up to 30 days per year is paid when a medical certificate is provided.</p>
<h4>Long illness</h4>
<p>Illness longer than 30 days follows the social insurance law.</p>
<h2>Chapter 3 - Equipment</h2>
<table><tr><th>Role</th><th>Laptop</th><th>Monitor</th></tr>
<tr><td>Engineer</td><td>Gaming X15</td><td>2 x 27 inch</td></tr>
<tr><td>Sales</td><td>Ultrabook Air</td><td>1 x 24 inch</td></tr></table>
</body></html>"""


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


def wait_for_indexer(indexer_client: SearchIndexerClient, indexer_name: str, timeout_seconds: int = 300) -> None:
    """Poll trạng thái lần chạy gần nhất; in lỗi nếu có."""
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        last_result = indexer_client.get_indexer_status(indexer_name).last_result
        if last_result and last_result.status in ("success", "transientFailure"):
            for error in last_result.errors or []:
                print(f"   [indexer lỗi] {error.error_message}")
            return
        time.sleep(5)
    print("   [CẢNH BÁO] Hết thời gian chờ indexer.")


def layout_configurations() -> list:
    """(nhãn, skill, source_context, mappings) cho từng cách cấu hình Layout skill."""
    file_input = [InputFieldMappingEntry(name="file_data", source="/document/file_data")]
    configurations = []
    # A + B) MARKDOWN với 2 độ sâu heading khác nhau.
    for depth in (DocumentIntelligenceLayoutSkillMarkdownHeaderDepth.H3,
                  DocumentIntelligenceLayoutSkillMarkdownHeaderDepth.H1):
        configurations.append((
            f"MARKDOWN, markdown_header_depth={depth.value} (mỗi mục heading = 1 chunk, giữ header_1/2/3)",
            DocumentIntelligenceLayoutSkill(
                context="/document",
                output_mode=DocumentIntelligenceLayoutSkillOutputMode.ONE_TO_MANY,
                output_format=DocumentIntelligenceLayoutSkillOutputFormat.MARKDOWN,
                markdown_header_depth=depth,
                inputs=file_input,
                outputs=[OutputFieldMappingEntry(name="markdown_document", target_name="markdownDocument")],
            ),
            "/document/markdownDocument/*",
            [
                InputFieldMappingEntry(name="chunk", source="/document/markdownDocument/*/content"),
                # sections chỉ có key tới độ sâu đã chọn; key không tồn tại -> field null.
                InputFieldMappingEntry(name="header_1", source="/document/markdownDocument/*/sections/h1"),
                InputFieldMappingEntry(name="header_2", source="/document/markdownDocument/*/sections/h2"),
                InputFieldMappingEntry(name="header_3", source="/document/markdownDocument/*/sections/h3"),
            ],
        ))
    # C) TEXT + chunking_properties: cắt cố định theo ký tự NHƯNG text đã được layout model làm sạch (bảng, thứ tự đọc).
    configurations.append((
        "TEXT + chunking_properties(characters, 300, overlap 30) + locationMetadata",
        DocumentIntelligenceLayoutSkill(
            context="/document",
            output_mode=DocumentIntelligenceLayoutSkillOutputMode.ONE_TO_MANY,
            output_format=DocumentIntelligenceLayoutSkillOutputFormat.TEXT,
            extraction_options=["locationMetadata"],
            chunking_properties=DocumentIntelligenceLayoutSkillChunkingProperties(
                unit=DocumentIntelligenceLayoutSkillChunkingUnit.CHARACTERS,
                maximum_length=300, overlap_length=30,
            ),
            inputs=file_input,
            outputs=[OutputFieldMappingEntry(name="text_sections", target_name="text_sections")],
        ),
        "/document/text_sections/*",
        [InputFieldMappingEntry(name="chunk", source="/document/text_sections/*/content")],
    ))
    return configurations


def run_layout_configuration(config: dict, credential: AzureKeyCredential, data_source_name: str,
                             suffix: str, order: int, label: str, skill, source_context: str, mappings: list) -> None:
    endpoint = config["AZURE_SEARCH_ENDPOINT"]
    index_name = f"ai103-adv14-{suffix}-{order}"
    skillset_name, indexer_name = f"{index_name}-skillset", f"{index_name}-indexer"
    index_client = SearchIndexClient(endpoint, credential)
    indexer_client = SearchIndexerClient(endpoint, credential)
    print(f"\n══ {label}")
    try:
        index_client.create_index(SearchIndex(name=index_name, fields=[
            SearchableField(name="chunk_id", key=True, analyzer_name="keyword"),
            SimpleField(name="parent_id", type=SearchFieldDataType.STRING, filterable=True),
            SearchableField(name="chunk"),
            # header_*: filterable + facetable -> lọc "chỉ Chương 2", hiển thị breadcrumb citation.
            SearchableField(name="header_1", filterable=True, facetable=True),
            SearchableField(name="header_2", filterable=True, facetable=True),
            SearchableField(name="header_3", filterable=True, facetable=True),
        ]))
        indexer_client.create_skillset(SearchIndexerSkillset(
            name=skillset_name,
            skills=[skill],
            # Layout skill là skill tính phí -> gắn Foundry/AI Services resource.
            cognitive_services_account=AIServicesAccountKey(
                key=config["CONTENT_UNDERSTANDING_API_KEY"],
                subdomain_url=config["CONTENT_UNDERSTANDING_ENDPOINT"],
            ),
            index_projection=SearchIndexerIndexProjection(
                selectors=[SearchIndexerIndexProjectionSelector(
                    target_index_name=index_name, parent_key_field_name="parent_id",
                    source_context=source_context, mappings=mappings,
                )],
                parameters=SearchIndexerIndexProjectionsParameters(
                    projection_mode=IndexProjectionMode.SKIP_INDEXING_PARENT_DOCUMENTS),
            ),
        ))
        indexer_client.create_indexer(SearchIndexer(
            name=indexer_name, data_source_name=data_source_name,
            target_index_name=index_name, skillset_name=skillset_name,
            # BẮT BUỘC: tạo /document/file_data cho Layout skill.
            parameters=IndexingParameters(configuration=IndexingParametersConfiguration(
                allow_skillset_to_read_file_data=True)),
        ))
        wait_for_indexer(indexer_client, indexer_name)
        time.sleep(2)
        chunks = list(SearchClient(endpoint, index_name, credential).search(
            search_text="*", select=["chunk", "header_1", "header_2", "header_3"], top=1000))
        print(f"   -> {len(chunks)} chunk")
        for document in chunks:
            breadcrumb = " > ".join(filter(None, [document.get("header_1"), document.get("header_2"),
                                                  document.get("header_3")]))
            print(f"   [{breadcrumb or '-'}] {document['chunk'][:80]!r}")
    finally:
        for delete_action in (lambda: indexer_client.delete_indexer(indexer_name),
                              lambda: indexer_client.delete_skillset(skillset_name),
                              lambda: index_client.delete_index(index_name)):
            try:
                delete_action()
            except Exception:
                pass


def main() -> None:
    config = require_env("AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_API_KEY", "BLOB_CONNECTION_STRING",
                         "CONTENT_UNDERSTANDING_ENDPOINT", "CONTENT_UNDERSTANDING_API_KEY")
    credential = AzureKeyCredential(config["AZURE_SEARCH_API_KEY"])
    suffix = uuid.uuid4().hex[:8]
    container_name, data_source_name = f"ai103-adv14-{suffix}", f"ai103-adv14-{suffix}-datasource"

    container_client = BlobServiceClient.from_connection_string(
        config["BLOB_CONNECTION_STRING"]).create_container(container_name)
    container_client.upload_blob("employee_handbook.html", SAMPLE_HTML.encode("utf-8"),
                                 content_settings=ContentSettings(content_type="text/html"))
    indexer_client = SearchIndexerClient(config["AZURE_SEARCH_ENDPOINT"], credential)
    try:
        indexer_client.create_data_source_connection(SearchIndexerDataSourceConnection(
            name=data_source_name, type="azureblob",
            connection_string=config["BLOB_CONNECTION_STRING"],
            container=SearchIndexerDataContainer(name=container_name),
        ))
        for order, (label, skill, source_context, mappings) in enumerate(layout_configurations()):
            run_layout_configuration(config, credential, data_source_name, suffix, order,
                                     label, skill, source_context, mappings)
        # Gợi ý production: mục heading quá dài -> thêm SplitSkill với context="/document/markdownDocument/*"
        # (input "/document/markdownDocument/*/content") rồi project "/document/markdownDocument/*/pages/*"
        # => vừa structure-aware vừa đảm bảo giới hạn kích thước.
    finally:
        try:
            indexer_client.delete_data_source_connection(data_source_name)
        except Exception:
            pass
        container_client.delete_container()
        print(f"\nĐã xoá datasource '{data_source_name}' và container '{container_name}'.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 06_rag_and_foundry_iq_grounding/advanced_labs/14_chunking_structure_aware_document_layout_skill.py
#
# ══ MARKDOWN, markdown_header_depth=h3 (mỗi mục heading = 1 chunk, giữ header_1/2/3)
#    -> 6 chunk
#    [Employee Handbook] 'This handbook explains the rules that apply to every employee of Contoso Vietnam'
#    [Employee Handbook > Chapter 1 - Working Hours] 'Office hours are 8:30 to 17:30 from Monday to Friday. Lunch break is one hour.'
#    [Employee Handbook > Chapter 1 - Working Hours > Remote work] 'Employees may work remotely two days per week after approval from their manager.'
#    [Employee Handbook > Chapter 2 - Leave > Annual leave] 'Every employee receives 15 days of paid annual leave. Unused days expire on Marc'
#    [Employee Handbook > Chapter 2 - Leave > Sick leave] 'Sick leave up to 30 days per year is paid when a medical certificate is provided'
#    [Employee Handbook > Chapter 3 - Equipment] '<table>\n<tr>\n<th>Role</th>\n<th>Laptop</th>\n<th>Monitor</th>\n</tr>\n<tr>\n<td>Engin'
#
# ══ MARKDOWN, markdown_header_depth=h1 (mỗi mục heading = 1 chunk, giữ header_1/2/3)
#    -> 1 chunk
#    [Employee Handbook] 'This handbook explains the rules that apply to every employee of Contoso Vietnam'
#
# ══ TEXT + chunking_properties(characters, 300, overlap 30) + locationMetadata
#    -> 3 chunk
#    [-] 'Employee Handbook\nThis handbook explains the rules that apply to every employee '
#    [-] 'r approval from their manager.\nChapter 2 - Leave\nAnnual leave\nEvery employee rec'
#    [-] 'dical certificate is provided.\nLong illness\nIllness longer than 30 days follows '
#
# Đã xoá datasource 'ai103-adv14-a1b2c3d4-datasource' và container 'ai103-adv14-a1b2c3d4'.
#
# ── Đọc output ──
# - Phần trong [ ] là đường dẫn heading, dùng làm citation. TEXT không có heading nên in [-].
# - h3: 6 chunk; 'Long illness' (h4) bị gộp vào mục 'Sick leave'. h1: chỉ 1 chunk, các ## nằm trong nội dung.
# - TEXT cắt theo 300 ký tự, overlap 30, có thể cắt giữa từ; bảng thành chữ thường.
# - Tên mục không nằm trong chunk ở MARKDOWN; cách xử lý mục chỉ có heading (Chapter 2) và xuống dòng có thể khác khi chạy thật.

# ── HƯỚNG DẪN STORAGE (làm trên portal.azure.com) ────────
# Chỉ cần có storage account. Lab TỰ tạo container tạm, tải file mẫu lên, rồi xoá container ở cuối.
#
# A. Tạo storage account (bỏ qua nếu đã có)
#   1. Vào portal.azure.com → tìm "Storage accounts" → Create.
#   2. Subscription, Resource group: chọn cùng resource group với service của lab này.
#   3. Storage account name: 3-24 ký tự, chỉ chữ thường và số, không trùng với ai trên thế giới.
#   4. Region: cùng region với Search service.
#   5. Primary service: Azure Blob Storage or Azure Data Lake Storage Gen 2.
#   6. Performance: Standard.
#   7. Redundancy: Locally-redundant storage (LRS): rẻ nhất, đủ để học.
#   8. Review + create → Create.
#
# B. Lấy connection string cho .env
#   1. Storage account → Security + networking → Access keys → Show → copy "Connection string".
#   2. Dán vào .env: BLOB_CONNECTION_STRING=...
#      Đây là mật khẩu của cả storage account: không commit, không gửi cho ai.
#
# Lưu ý thi: muốn bỏ key thì bật managed identity trên Search service, rồi gán "Storage Blob Data
# Reader" cho identity đó. Chỉ khi service phải GHI ra blob (knowledge store, enrichment cache,
# debug session) mới cần "Storage Blob Data Contributor".
#
# Dọn dẹp: xoá storage account (hoặc cả resource group học tập) khi xong để khỏi tốn tiền.
#
# Tham khảo:
#   - https://microsoftlearning.github.io/mslearn-ai-information-extraction/Instructions/Exercises/04-knowledge-mining.html
#   - https://learn.microsoft.com/en-us/azure/search/search-howto-managed-identities-storage
