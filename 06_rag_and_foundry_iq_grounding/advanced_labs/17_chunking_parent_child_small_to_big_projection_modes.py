"""
====================================================================
LAB 06/ADV-17 · CHUNKING (e) Parent-child / "small-to-big" retrieval + IndexProjectionMode
               SKIP_INDEXING_PARENT_DOCUMENTS vs INCLUDE_INDEXING_PARENT_DOCUMENTS
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search (indexer + SplitSkill + index projections) + Azure Blob Storage
               (tự tạo/xoá mọi tài nguyên tạm)
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_API_KEY, BLOB_CONNECTION_STRING
SDK tiền nhiệm: Azure Cognitive Search -> Azure AI Search (azure-search-documents 12.x).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/advanced_labs/17_chunking_parent_child_small_to_big_projection_modes.py
Ý tưởng      : TÌM bằng chunk NHỎ (chính xác, ít nhiễu) -> TRẢ cho LLM chunk LỚN (đủ ngữ cảnh) = văn bản cha.
               Index projection ghi parent_key_field_name (vd 'parent_id') vào MỖI chunk con = key của doc cha.
Trọng tâm    : IndexProjectionMode
                 SKIP_INDEXING_PARENT_DOCUMENTS    : chỉ index chunk con. Muốn lấy cha -> đọc lại nguồn (blob)
                                                    hoặc dùng index/store riêng cho cha.
                 INCLUDE_INDEXING_PARENT_DOCUMENTS : index CẢ doc cha vào cùng index (parent_id = null)
                                                    -> get_document(parent_id) lấy ngay văn bản đầy đủ.
               ⚠ Bẫy đề: field parent_key_field_name phải là string FILTERABLE và KHÔNG phải key.
               ⚠ Bẫy đề: key của index đích phải dùng analyzer 'keyword'.
               ⚠ Bẫy đề: INCLUDE -> search phải lọc 'parent_id ne null' để không trả lẫn doc cha.
Ưu điểm      : Precision của chunk nhỏ + recall ngữ cảnh của doc lớn.
Nhược điểm   : Thêm 1 bước truy vấn; doc cha quá dài có thể vượt context window LLM.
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

# ── Azure Blob Storage: nguồn tài liệu ──────────────────────────
# azure-storage-blob v12 (tiền nhiệm: azure-storage legacy).
from azure.storage.blob import BlobServiceClient, ContainerClient

# ── SDK Azure AI Search (tiền nhiệm: Azure Cognitive Search) ────
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient, SearchIndexerClient
from azure.search.documents.indexes.models import (
    SearchIndex, SimpleField, SearchableField, SearchFieldDataType,
    SearchIndexerDataSourceConnection, SearchIndexerDataContainer,
    SearchIndexerSkillset, SplitSkill, TextSplitMode, InputFieldMappingEntry, OutputFieldMappingEntry,
    SearchIndexerIndexProjection, SearchIndexerIndexProjectionSelector,
    SearchIndexerIndexProjectionsParameters, IndexProjectionMode,
    SearchIndexer, FieldMapping, FieldMappingFunction,
)

SOURCE_FILES = {
    "warranty_policy.txt": (
        "Warranty Policy. All electronics include a twelve month warranty for hardware defects. "
        "The warranty starts on the delivery date printed on the invoice. "
        "Covered: faulty batteries, dead pixels and motherboard failures. We repair first, then replace. "
        "Not covered: water damage, drops, cracked screens and software problems. "
        "Devices opened by third party shops lose the warranty. "
        "To claim, open a ticket with photos and the invoice and ship the device to the Hanoi service center. "
        "Extended warranty of twelve or twenty four months can be bought within thirty days of delivery."
    ),
    "return_policy.txt": (
        "Return Policy. You can return any product within 30 days of delivery for a full refund. "
        "Laptops must be returned unopened unless they are defective on arrival. "
        "Refunds go back to the original payment method within 5 business days. "
        "Software licenses, gift cards and personalized items cannot be returned. "
        "Return shipping is free for defective items and paid by the customer otherwise."
    ),
}
USER_QUESTION = "is water damage covered"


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


def wait_for_indexer(indexer_client: SearchIndexerClient, indexer_name: str, timeout_seconds: int = 240) -> None:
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


def run_projection_mode(endpoint: str, credential: AzureKeyCredential, data_source_name: str,
                        container_client: ContainerClient, suffix: str, mode: IndexProjectionMode) -> None:
    index_name = f"ai103-adv17-{suffix}-{'include' if mode == IndexProjectionMode.INCLUDE_INDEXING_PARENT_DOCUMENTS else 'skip'}"
    skillset_name, indexer_name = f"{index_name}-skillset", f"{index_name}-indexer"
    index_client = SearchIndexClient(endpoint, credential)
    indexer_client = SearchIndexerClient(endpoint, credential)
    print(f"\n══ projection_mode = {mode.value}")
    try:
        index_client.create_index(SearchIndex(name=index_name, fields=[
            SearchableField(name="chunk_id", key=True, analyzer_name="keyword"),
            SimpleField(name="parent_id", type=SearchFieldDataType.STRING, filterable=True),
            SearchableField(name="title", filterable=True),
            SearchableField(name="chunk"),      # text của CHUNK CON
            SearchableField(name="content"),    # text đầy đủ của DOC CHA (chỉ có khi INCLUDE)
        ]))
        indexer_client.create_skillset(SearchIndexerSkillset(
            name=skillset_name,
            skills=[SplitSkill(
                context="/document", text_split_mode=TextSplitMode.PAGES,
                maximum_page_length=300, page_overlap_length=30,
                inputs=[InputFieldMappingEntry(name="text", source="/document/content")],
                outputs=[OutputFieldMappingEntry(name="textItems", target_name="chunks")],
            )],
            index_projection=SearchIndexerIndexProjection(
                selectors=[SearchIndexerIndexProjectionSelector(
                    target_index_name=index_name,
                    parent_key_field_name="parent_id",          # mỗi chunk con nhớ key của doc cha
                    source_context="/document/chunks/*",
                    mappings=[
                        InputFieldMappingEntry(name="chunk", source="/document/chunks/*"),
                        InputFieldMappingEntry(name="title", source="/document/metadata_storage_name"),
                    ],
                )],
                parameters=SearchIndexerIndexProjectionsParameters(projection_mode=mode),
            ),
        ))
        indexer_client.create_indexer(SearchIndexer(
            name=indexer_name, data_source_name=data_source_name,
            target_index_name=index_name, skillset_name=skillset_name,
            # Doc CHA (chỉ được ghi khi INCLUDE): key = base64(đường dẫn blob), title = tên file.
            # 'content' của blob tự map sang field 'content' cùng tên.
            field_mappings=[
                FieldMapping(source_field_name="metadata_storage_path", target_field_name="chunk_id",
                             mapping_function=FieldMappingFunction(name="base64Encode")),
                FieldMapping(source_field_name="metadata_storage_name", target_field_name="title"),
            ],
        ))
        wait_for_indexer(indexer_client, indexer_name)
        time.sleep(2)
        search_client = SearchClient(endpoint, index_name, credential)

        parent_count = search_client.search(search_text="*", filter="parent_id eq null",
                                            include_total_count=True, top=0).get_count()
        child_count = search_client.search(search_text="*", filter="parent_id ne null",
                                           include_total_count=True, top=0).get_count()
        print(f"   doc cha trong index: {parent_count} | chunk con: {child_count}")

        # BƯỚC 1 (small): tìm trên chunk con — lọc parent_id ne null để không trả lẫn doc cha.
        best_child = next(iter(search_client.search(
            search_text=USER_QUESTION, search_fields=["chunk"], filter="parent_id ne null",
            select=["chunk", "parent_id", "title"], top=1)), None)
        if best_child is None:
            print("   Không tìm thấy chunk.")
            return
        print(f"   [SMALL] chunk khớp nhất ({len(best_child['chunk'])} ký tự): {best_child['chunk'][:100]!r}")

        # BƯỚC 2 (big): lấy văn bản cha.
        if mode == IndexProjectionMode.INCLUDE_INDEXING_PARENT_DOCUMENTS:
            parent = search_client.get_document(key=best_child["parent_id"], selected_fields=["content"])
            parent_text = parent["content"]
            print("   [BIG] lấy cha bằng get_document(parent_id) ngay trong index")
        else:
            # SKIP: cha không có trong index -> đọc lại file nguồn từ blob theo tên file.
            parent_text = container_client.download_blob(best_child["title"]).readall().decode("utf-8")
            print("   [BIG] cha KHÔNG có trong index -> tải lại từ blob nguồn")
        print(f"   [BIG] văn bản cha ({len(parent_text)} ký tự) đưa vào prompt LLM: {parent_text[:100]!r}...")
    finally:
        for delete_action in (lambda: indexer_client.delete_indexer(indexer_name),
                              lambda: indexer_client.delete_skillset(skillset_name),
                              lambda: index_client.delete_index(index_name)):
            try:
                delete_action()
            except Exception:
                pass


def main() -> None:
    config = require_env("AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_API_KEY", "BLOB_CONNECTION_STRING")
    endpoint = config["AZURE_SEARCH_ENDPOINT"]
    credential = AzureKeyCredential(config["AZURE_SEARCH_API_KEY"])
    suffix = uuid.uuid4().hex[:8]
    container_name, data_source_name = f"ai103-adv17-{suffix}", f"ai103-adv17-{suffix}-datasource"

    container_client = BlobServiceClient.from_connection_string(
        config["BLOB_CONNECTION_STRING"]).create_container(container_name)
    for file_name, text in SOURCE_FILES.items():
        container_client.upload_blob(file_name, text.encode("utf-8"))
    indexer_client = SearchIndexerClient(endpoint, credential)
    try:
        indexer_client.create_data_source_connection(SearchIndexerDataSourceConnection(
            name=data_source_name, type="azureblob",
            connection_string=config["BLOB_CONNECTION_STRING"],
            container=SearchIndexerDataContainer(name=container_name),
        ))
        for mode in IndexProjectionMode:
            run_projection_mode(endpoint, credential, data_source_name, container_client, suffix, mode)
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
# $ uv run 06_rag_and_foundry_iq_grounding/advanced_labs/17_chunking_parent_child_small_to_big_projection_modes.py
#
# ══ projection_mode = skipIndexingParentDocuments
#    doc cha trong index: 0 | chunk con: 5
#    [SMALL] chunk khớp nhất (259 ký tự): 'We repair first, then replace. Not covered: water damage, drops, cracked screens and software proble'
#    [BIG] cha KHÔNG có trong index -> tải lại từ blob nguồn
#    [BIG] văn bản cha (572 ký tự) đưa vào prompt LLM: 'Warranty Policy. All electronics include a twelve month warranty for hardware defects. The warranty '...
#
# ══ projection_mode = includeIndexingParentDocuments
#    doc cha trong index: 2 | chunk con: 5
#    [SMALL] chunk khớp nhất (259 ký tự): 'We repair first, then replace. Not covered: water damage, drops, cracked screens and software proble'
#    [BIG] lấy cha bằng get_document(parent_id) ngay trong index
#    [BIG] văn bản cha (572 ký tự) đưa vào prompt LLM: 'Warranty Policy. All electronics include a twelve month warranty for hardware defects. The warranty '...
#
# Đã xoá datasource 'ai103-adv17-a1b2c3d4-datasource' và container 'ai103-adv17-a1b2c3d4'.
#
# ── Đọc output ──
# - skip: 0 doc cha, chỉ có chunk con. include: thêm 2 doc cha (2 file) vào cùng index.
# - Chunk con nhỏ để tìm chính xác, văn bản cha dài để LLM đủ ngữ cảnh. Cả 2 mode ra cùng văn bản, chỉ khác nơi lấy.
# - Số chunk và ranh giới là mô phỏng theo 300 ký tự / overlap 30; với INCLUDE văn bản cha có thể lệch vài ký tự xuống dòng ở cuối.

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
