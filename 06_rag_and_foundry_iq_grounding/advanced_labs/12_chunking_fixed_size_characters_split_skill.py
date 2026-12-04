"""
====================================================================
LAB 06/ADV-12 · CHUNKING (a) Fixed-size theo KÝ TỰ: SplitSkill pages vs sentences,
               maximum_page_length, page_overlap_length, maximum_pages_to_take
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search (indexer + skillset + index projections) + Azure Blob Storage
               (tự tạo container/datasource/index/skillset/indexer TẠM rồi xoá hết ở cuối)
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_API_KEY, BLOB_CONNECTION_STRING
SDK tiền nhiệm: Azure Cognitive Search -> Azure AI Search (azure-search-documents 12.x).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/advanced_labs/12_chunking_fixed_size_characters_split_skill.py
Tình huống   : Bộ chính sách bảo hành dạng .txt (không heading rõ ràng) cần cắt nhỏ để embed + RAG.
Trọng tâm    : SplitSkill (miễn phí, không cần AI Services):
               text_split_mode     PAGES (cắt theo độ dài, cố gắng dừng ở cuối câu) | SENTENCES (mỗi câu 1 chunk)
               maximum_page_length chỉ cho PAGES; ký tự; min 300, max 50.000, mặc định 5.000 (Learn)
                                   ⚠ docstring SDK 12.1.0 ghi "Default is 10000" — tin Learn/REST hơn.
               page_overlap_length chỉ cho PAGES; chunk n+1 bắt đầu bằng N ký tự cuối chunk n (thường 10-15%)
               maximum_pages_to_take chỉ cho PAGES; 0 = lấy hết; >0 = chỉ lấy N chunk đầu (tiết kiệm embedding)
               default_language_code tránh cắt đôi từ ở ngôn ngữ không có khoảng trắng (zh/ja/ko)
Ưu điểm      : Đơn giản, rẻ, dự đoán được kích thước -> vừa giới hạn token của embedding model.
Nhược điểm   : Mù cấu trúc — có thể cắt giữa bảng/mục; một ý bị chia 2 chunk (overlap giảm bớt vấn đề này).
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
# AzureKeyCredential: admin key của Search (keyless: DefaultAzureCredential + Search Service Contributor).
from azure.core.credentials import AzureKeyCredential

# ── Azure Blob Storage: nơi chứa file nguồn cho indexer ─────────
# azure-storage-blob v12 (tiền nhiệm: azure-storage legacy 'BlockBlobService').
from azure.storage.blob import BlobServiceClient

# ── SDK Azure AI Search (tiền nhiệm: Azure Cognitive Search) ────
from azure.search.documents import SearchClient                                  # đọc chunk đã index
from azure.search.documents.indexes import SearchIndexClient, SearchIndexerClient  # index / indexer+skillset
from azure.search.documents.indexes.models import (
    SearchIndex, SimpleField, SearchableField, SearchFieldDataType,
    SearchIndexerDataSourceConnection, SearchIndexerDataContainer,
    SearchIndexerSkillset, SplitSkill, TextSplitMode, InputFieldMappingEntry, OutputFieldMappingEntry,
    SearchIndexerIndexProjection, SearchIndexerIndexProjectionSelector,
    SearchIndexerIndexProjectionsParameters, IndexProjectionMode,
    SearchIndexer,
)

SAMPLE_TEXT = """Warranty Policy. All electronics sold by our shop include a twelve month warranty that covers hardware defects. The warranty starts on the delivery date printed on the invoice. Keep the invoice, because we cannot verify purchases without it.
What is covered. Faulty batteries, dead pixels above the manufacturer threshold, broken hinges that were not caused by drops, and motherboard failures are covered. We repair the device first; if a repair is impossible we replace it with the same or a better model.
What is not covered. Water damage, drops, cracked screens, software problems, viruses and cosmetic scratches are not covered. Devices opened by third party repair shops lose the warranty immediately.
How to claim. Open a ticket on our website, attach photos and the invoice, then ship the device to the Hanoi service center. Shipping to us is paid by the customer; shipping back is free. Typical turnaround is seven business days.
Extended warranty. You can buy an extra twelve or twenty four months within thirty days of delivery. Extended warranty follows the same rules and can be transferred once to a new owner."""

# Mỗi cấu hình = 1 tình huống thực tế (nhãn, các tham số SplitSkill).
SPLIT_CONFIGURATIONS = [
    ("PAGES 300, overlap 0   — chunk nhỏ, chính xác nhưng dễ mất ngữ cảnh ranh giới",
     {"text_split_mode": TextSplitMode.PAGES, "maximum_page_length": 300, "page_overlap_length": 0}),
    ("PAGES 300, overlap 45  — ~15% overlap: giữ câu nối giữa 2 chunk (khuyến nghị RAG)",
     {"text_split_mode": TextSplitMode.PAGES, "maximum_page_length": 300, "page_overlap_length": 45}),
    ("PAGES 1000, overlap 100 — chunk lớn: ít chunk, nhiều ngữ cảnh, tốn token prompt",
     {"text_split_mode": TextSplitMode.PAGES, "maximum_page_length": 1000, "page_overlap_length": 100}),
    ("PAGES 300, maximum_pages_to_take=2 — chỉ cần phần mở đầu (tóm tắt/preview)",
     {"text_split_mode": TextSplitMode.PAGES, "maximum_page_length": 300, "maximum_pages_to_take": 2}),
    ("SENTENCES — mỗi câu 1 chunk (FAQ ngắn, trích dẫn chính xác; overlap/length bị bỏ qua)",
     {"text_split_mode": TextSplitMode.SENTENCES}),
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


def build_chunk_index(index_name: str) -> SearchIndex:
    """Index cấp CHUNK: key phải dùng analyzer 'keyword' (projection tự sinh key)."""
    return SearchIndex(name=index_name, fields=[
        SearchableField(name="chunk_id", key=True, analyzer_name="keyword"),
        SimpleField(name="parent_id", type=SearchFieldDataType.STRING, filterable=True),
        SearchableField(name="chunk"),
    ])


def wait_for_indexer(indexer_client: SearchIndexerClient, indexer_name: str, timeout_seconds: int = 240) -> None:
    """Poll trạng thái lần chạy gần nhất; in lỗi/cảnh báo nếu có."""
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        last_result = indexer_client.get_indexer_status(indexer_name).last_result
        if last_result and last_result.status in ("success", "transientFailure"):
            for error in last_result.errors or []:
                print(f"   [indexer lỗi] {error.error_message}")
            for warning in last_result.warnings or []:
                print(f"   [indexer cảnh báo] {warning.message}")
            return
        time.sleep(5)
    print("   [CẢNH BÁO] Hết thời gian chờ indexer.")


def run_split_configuration(endpoint: str, credential: AzureKeyCredential, data_source_name: str,
                            suffix: str, order: int, label: str, split_options: dict) -> None:
    """Dựng index+skillset+indexer cho 1 cấu hình, in các chunk, rồi xoá."""
    index_name = f"ai103-adv12-{suffix}-{order}"
    skillset_name, indexer_name = f"{index_name}-skillset", f"{index_name}-indexer"
    index_client = SearchIndexClient(endpoint, credential)
    indexer_client = SearchIndexerClient(endpoint, credential)
    print(f"\n══ {label}\n   SplitSkill{ {key: str(value) for key, value in split_options.items()} }")
    try:
        index_client.create_index(build_chunk_index(index_name))
        indexer_client.create_skillset(SearchIndexerSkillset(
            name=skillset_name,
            skills=[SplitSkill(
                context="/document",
                default_language_code="en",
                inputs=[InputFieldMappingEntry(name="text", source="/document/content")],
                outputs=[OutputFieldMappingEntry(name="textItems", target_name="chunks")],
                **split_options,
            )],
            index_projection=SearchIndexerIndexProjection(
                selectors=[SearchIndexerIndexProjectionSelector(
                    target_index_name=index_name,
                    parent_key_field_name="parent_id",
                    source_context="/document/chunks/*",
                    mappings=[InputFieldMappingEntry(name="chunk", source="/document/chunks/*")],
                )],
                parameters=SearchIndexerIndexProjectionsParameters(
                    projection_mode=IndexProjectionMode.SKIP_INDEXING_PARENT_DOCUMENTS),
            ),
        ))
        indexer_client.create_indexer(SearchIndexer(
            name=indexer_name, data_source_name=data_source_name,
            target_index_name=index_name, skillset_name=skillset_name,
        ))
        wait_for_indexer(indexer_client, indexer_name)
        time.sleep(2)   # chờ document hiển thị cho truy vấn
        chunks = [document["chunk"] for document in
                  SearchClient(endpoint, index_name, credential).search(search_text="*", select=["chunk"], top=1000)]
        # Sắp lại theo vị trí xuất hiện trong văn bản gốc (kết quả search không có thứ tự).
        chunks.sort(key=lambda chunk: SAMPLE_TEXT.find(chunk[:40]))
        print(f"   -> {len(chunks)} chunk, độ dài: {[len(chunk) for chunk in chunks]}")
        for position, chunk in enumerate(chunks[:6]):
            print(f"   [{position}] {chunk[:70]!r} ... {chunk[-40:]!r}")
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
    container_name, data_source_name = f"ai103-adv12-{suffix}", f"ai103-adv12-{suffix}-datasource"

    # 1) Container + file nguồn tạm
    blob_service_client = BlobServiceClient.from_connection_string(config["BLOB_CONNECTION_STRING"])
    container_client = blob_service_client.create_container(container_name)
    container_client.upload_blob("warranty_policy.txt", SAMPLE_TEXT.encode("utf-8"))
    indexer_client = SearchIndexerClient(endpoint, credential)
    try:
        # 2) Data source dùng chung cho mọi cấu hình
        indexer_client.create_data_source_connection(SearchIndexerDataSourceConnection(
            name=data_source_name, type="azureblob",
            connection_string=config["BLOB_CONNECTION_STRING"],
            container=SearchIndexerDataContainer(name=container_name),
        ))
        print(f"Văn bản gốc: {len(SAMPLE_TEXT)} ký tự.")
        # 3) Chạy lần lượt từng cấu hình SplitSkill
        for order, (label, split_options) in enumerate(SPLIT_CONFIGURATIONS):
            run_split_configuration(endpoint, credential, data_source_name, suffix, order, label, split_options)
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
# $ uv run 06_rag_and_foundry_iq_grounding/advanced_labs/12_chunking_fixed_size_characters_split_skill.py
# Văn bản gốc: 1123 ký tự.
#
# ══ PAGES 300, overlap 0   — chunk nhỏ, chính xác nhưng dễ mất ngữ cảnh ranh giới
#    SplitSkill{'text_split_mode': 'TextSplitMode.PAGES', 'maximum_page_length': '300', 'page_overlap_length': '0'}
#    -> 5 chunk, độ dài: [258, 268, 192, 235, 166]
#    [0] 'Warranty Policy. All electronics sold by our shop include a twelve mon' ... 'y purchases without it.\nWhat is covered.'
#    [1] 'Faulty batteries, dead pixels above the manufacturer threshold, broken' ... ' or a better model.\nWhat is not covered.'
#    [2] 'Water damage, drops, cracked screens, software problems, viruses and c' ... ' the warranty immediately.\nHow to claim.'
#    [3] 'Open a ticket on our website, attach photos and the invoice, then ship' ... ' seven business days.\nExtended warranty.'
#    [4] 'You can buy an extra twelve or twenty four months within thirty days o' ... ' can be transferred once to a new owner.'
#
# ══ PAGES 300, overlap 45  — ~15% overlap: giữ câu nối giữa 2 chunk (khuyến nghị RAG)
#    SplitSkill{'text_split_mode': 'TextSplitMode.PAGES', 'maximum_page_length': '300', 'page_overlap_length': '45'}
#    -> 5 chunk, độ dài: [258, 293, 259, 281, 212]
#    [0] 'Warranty Policy. All electronics sold by our shop include a twelve mon' ... 'y purchases without it.\nWhat is covered.'
#    [1] 'verify purchases without it.\nWhat is covered. Faulty batteries, dead p' ... 'lace it with the same or a better model.'
#    [2] 'e replace it with the same or a better model.\nWhat is not covered. Wat' ... ' the warranty immediately.\nHow to claim.'
#    [3] ' lose the warranty immediately.\nHow to claim. Open a ticket on our web' ... ' seven business days.\nExtended warranty.'
#    [4] 'nd is seven business days.\nExtended warranty. You can buy an extra twe' ... ' can be transferred once to a new owner.'
#
# ══ PAGES 1000, overlap 100 — chunk lớn: ít chunk, nhiều ngữ cảnh, tốn token prompt
#    SplitSkill{'text_split_mode': 'TextSplitMode.PAGES', 'maximum_page_length': '1000', 'page_overlap_length': '100'}
#    -> 2 chunk, độ dài: [956, 267]
#    [0] 'Warranty Policy. All electronics sold by our shop include a twelve mon' ... ' seven business days.\nExtended warranty.'
#    [1] 'y the customer; shipping back is free. Typical turnaround is seven bus' ... ' can be transferred once to a new owner.'
#
# ══ PAGES 300, maximum_pages_to_take=2 — chỉ cần phần mở đầu (tóm tắt/preview)
#    SplitSkill{'text_split_mode': 'TextSplitMode.PAGES', 'maximum_page_length': '300', 'maximum_pages_to_take': '2'}
#    -> 2 chunk, độ dài: [258, 268]
#    [0] 'Warranty Policy. All electronics sold by our shop include a twelve mon' ... 'y purchases without it.\nWhat is covered.'
#    [1] 'Faulty batteries, dead pixels above the manufacturer threshold, broken' ... ' or a better model.\nWhat is not covered.'
#
# ══ SENTENCES — mỗi câu 1 chunk (FAQ ngắn, trích dẫn chính xác; overlap/length bị bỏ qua)
#    SplitSkill{'text_split_mode': 'TextSplitMode.SENTENCES'}
#    -> 17 chunk, độ dài: [16, 94, 64, 64, 16, 146, 100, 20, 104, 73, 13, 110, 62, 42, 18, 81, 84]
#    [0] 'Warranty Policy.' ... 'Warranty Policy.'
#    [1] 'All electronics sold by our shop include a twelve month warranty that ' ... 'h warranty that covers hardware defects.'
#    [2] 'The warranty starts on the delivery date printed on the invoice.' ... 'he delivery date printed on the invoice.'
#    [3] 'Keep the invoice, because we cannot verify purchases without it.' ... 'e we cannot verify purchases without it.'
#    [4] 'What is covered.' ... 'What is covered.'
#    [5] 'Faulty batteries, dead pixels above the manufacturer threshold, broken' ... 's, and motherboard failures are covered.'
#
# Đã xoá datasource 'ai103-adv12-a1b2c3d4-datasource' và container 'ai103-adv12-a1b2c3d4'.
#
# ── Đọc output ──
# - Độ dài tính bằng ký tự và <= maximum_page_length; chunk hay ngắn hơn vì skill cố dừng ở cuối câu.
# - overlap 45: đầu chunk sau lặp lại 45 ký tự cuối chunk trước, có thể bắt đầu giữa từ hoặc câu.
# - maximum_pages_to_take=2 bỏ hết phần sau; SENTENCES tạo 17 chunk nhưng chỉ in 6 (code giới hạn [:6]).
# - Ranh giới chunk được mô phỏng bằng Python; SplitSkill thật có thể cắt lệch một chút.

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
