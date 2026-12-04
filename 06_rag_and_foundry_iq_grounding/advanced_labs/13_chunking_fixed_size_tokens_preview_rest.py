"""
====================================================================
LAB 06/ADV-13 · CHUNKING (b) Fixed-size theo TOKEN: SplitSkill unit=azureOpenAITokens
               + azureOpenAITokenizerParameters (encoderModelName, allowedSpecialTokens)
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search (PREVIEW REST API) + Azure Blob Storage (tự tạo/xoá tài nguyên tạm)
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_API_KEY, BLOB_CONNECTION_STRING
SDK tiền nhiệm: Azure Cognitive Search -> Azure AI Search (azure-search-documents 12.x).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/advanced_labs/13_chunking_fixed_size_tokens_preview_rest.py
⚠ SỰ THẬT SDK: azure-search-documents 12.1.0 (GA, API 2026-10-01) KHÔNG có tham số 'unit' /
               'azure_open_ai_tokenizer_parameters' trên SplitSkill, cũng KHÔNG có enum SplitSkillUnit /
               SplitSkillEncoderModelName — vì 2 tham số này vẫn là (preview) trên Microsoft Learn.
               -> Lab gửi định nghĩa skillset bằng JSON thô qua SearchIndexerClient.send_request() với
                  api-version PREVIEW. Index/datasource/indexer vẫn dùng SDK GA bình thường.
Tình huống   : Chunk phải vừa giới hạn token của embedding model (text-embedding-3: 8191 token) và
               Microsoft khuyến nghị ~512 token/chunk; đếm theo KÝ TỰ chỉ là ước lượng (tiếng Việt/
               ký tự đặc biệt tốn nhiều token hơn tiếng Anh) -> đếm đúng bằng tokenizer của model.
Trọng tâm    : unit                 characters (mặc định) | azureOpenAITokens  (chỉ khi textSplitMode=pages)
               encoderModelName     cl100k_base (mặc định, GPT-4/text-embedding-3) | r50k_base | p50k_base | p50k_edit
                                    (o200k_base của GPT-4o CHƯA hỗ trợ)
               allowedSpecialTokens chuỗi đặc biệt không bị tách (vd "[START]", "[END]")
               maximumPageLength/pageOverlapLength đổi nghĩa thành SỐ TOKEN khi unit=azureOpenAITokens.
Ưu điểm      : Kích thước chunk khớp chính xác giới hạn/chi phí của model.
Nhược điểm   : Preview; vẫn mù cấu trúc như fixed-size ký tự.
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
# HttpRequest: gửi REST thô qua pipeline của client SDK (tự gắn auth + retry) — dùng cho tính năng preview.
from azure.core.rest import HttpRequest

# ── Azure Blob Storage: nơi chứa file nguồn ─────────────────────
# azure-storage-blob v12 (tiền nhiệm: azure-storage legacy).
from azure.storage.blob import BlobServiceClient

# ── SDK Azure AI Search (tiền nhiệm: Azure Cognitive Search) ────
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient, SearchIndexerClient
from azure.search.documents.indexes.models import (
    SearchIndex, SimpleField, SearchableField, SearchFieldDataType,
    SearchIndexerDataSourceConnection, SearchIndexerDataContainer, SearchIndexer,
)

# API preview có SplitSkill.unit (đối chiếu trang "Search REST API versions" để lấy bản preview mới nhất).
PREVIEW_API_VERSION = "2026-11-01-preview"

SAMPLE_TEXT = (
    "[START] Chính sách bảo hành: mọi thiết bị điện tử được bảo hành 12 tháng cho lỗi phần cứng. "
    "Không bảo hành khi vào nước, rơi vỡ, nứt màn hình hoặc lỗi phần mềm. [END] "
    "Warranty policy: all electronics include a twelve month warranty for hardware defects. "
    "Water damage, drops, cracked screens and software problems are not covered. "
    "To claim, open a ticket with photos and the invoice, then ship the device to the service center. "
) * 4

# (nhãn, phần tham số SplitSkill dạng JSON REST)
TOKEN_CONFIGURATIONS = [
    ("characters 300 / overlap 30 (so sánh: đơn vị KÝ TỰ)",
     {"unit": "characters", "maximumPageLength": 300, "pageOverlapLength": 30}),
    ("azureOpenAITokens 128 / overlap 16, cl100k_base",
     {"unit": "azureOpenAITokens", "maximumPageLength": 128, "pageOverlapLength": 16,
      "azureOpenAITokenizerParameters": {"encoderModelName": "cl100k_base"}}),
    ("azureOpenAITokens 128 + allowedSpecialTokens [START]/[END] (giữ nguyên marker)",
     {"unit": "azureOpenAITokens", "maximumPageLength": 128, "pageOverlapLength": 16,
      "azureOpenAITokenizerParameters": {"encoderModelName": "cl100k_base",
                                         "allowedSpecialTokens": ["[START]", "[END]"]}}),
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


def build_skillset_json(skillset_name: str, index_name: str, split_parameters: dict) -> dict:
    """Skillset dạng JSON REST (camelCase, có @odata.type) — đúng format trên Microsoft Learn."""
    return {
        "name": skillset_name,
        "skills": [{
            "@odata.type": "#Microsoft.Skills.Text.SplitSkill",
            "context": "/document",
            "textSplitMode": "pages",          # unit chỉ áp dụng cho pages
            "defaultLanguageCode": "en",
            **split_parameters,
            "inputs": [{"name": "text", "source": "/document/content"}],
            "outputs": [{"name": "textItems", "targetName": "chunks"}],
        }],
        "indexProjections": {
            "selectors": [{
                "targetIndexName": index_name,
                "parentKeyFieldName": "parent_id",
                "sourceContext": "/document/chunks/*",
                "mappings": [{"name": "chunk", "source": "/document/chunks/*"}],
            }],
            "parameters": {"projectionMode": "skipIndexingParentDocuments"},
        },
    }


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


def run_token_configuration(endpoint: str, credential: AzureKeyCredential, data_source_name: str,
                            suffix: str, order: int, label: str, split_parameters: dict) -> None:
    index_name = f"ai103-adv13-{suffix}-{order}"
    skillset_name, indexer_name = f"{index_name}-skillset", f"{index_name}-indexer"
    index_client = SearchIndexClient(endpoint, credential)
    indexer_client = SearchIndexerClient(endpoint, credential)
    print(f"\n══ {label}")
    try:
        index_client.create_index(SearchIndex(name=index_name, fields=[
            SearchableField(name="chunk_id", key=True, analyzer_name="keyword"),
            SimpleField(name="parent_id", type=SearchFieldDataType.STRING, filterable=True),
            SearchableField(name="chunk"),
        ]))
        # PUT skillset bằng REST preview (SDK GA không serialize được 'unit').
        response = indexer_client.send_request(HttpRequest(
            "PUT", f"{endpoint.rstrip('/')}/skillsets/{skillset_name}?api-version={PREVIEW_API_VERSION}",
            json=build_skillset_json(skillset_name, index_name, split_parameters),
        ))
        if response.status_code >= 300:
            print(f"   [LỖI tạo skillset {response.status_code}] {response.text()[:300]}")
            return
        indexer_client.create_indexer(SearchIndexer(
            name=indexer_name, data_source_name=data_source_name,
            target_index_name=index_name, skillset_name=skillset_name,
        ))
        wait_for_indexer(indexer_client, indexer_name)
        time.sleep(2)
        chunks = [document["chunk"] for document in
                  SearchClient(endpoint, index_name, credential).search(search_text="*", select=["chunk"], top=1000)]
        print(f"   -> {len(chunks)} chunk; độ dài (ký tự): {sorted(len(chunk) for chunk in chunks)}")
        print("   (cùng 128 token nhưng đoạn tiếng Việt có dấu ngắn hơn về ký tự -> tốn token hơn)")
        for chunk in chunks[:3]:
            print(f"   • {chunk[:90]!r}")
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
    container_name, data_source_name = f"ai103-adv13-{suffix}", f"ai103-adv13-{suffix}-datasource"

    container_client = BlobServiceClient.from_connection_string(
        config["BLOB_CONNECTION_STRING"]).create_container(container_name)
    container_client.upload_blob("policy_mixed_language.txt", SAMPLE_TEXT.encode("utf-8"))
    indexer_client = SearchIndexerClient(endpoint, credential)
    try:
        indexer_client.create_data_source_connection(SearchIndexerDataSourceConnection(
            name=data_source_name, type="azureblob",
            connection_string=config["BLOB_CONNECTION_STRING"],
            container=SearchIndexerDataContainer(name=container_name),
        ))
        print(f"Văn bản gốc: {len(SAMPLE_TEXT)} ký tự. Gợi ý: đếm token cục bộ bằng tiktoken (uv add tiktoken).")
        for order, (label, split_parameters) in enumerate(TOKEN_CONFIGURATIONS):
            run_token_configuration(endpoint, credential, data_source_name, suffix, order, label, split_parameters)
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
# $ uv run 06_rag_and_foundry_iq_grounding/advanced_labs/13_chunking_fixed_size_tokens_preview_rest.py
# Văn bản gốc: 1708 ký tự. Gợi ý: đếm token cục bộ bằng tiktoken (uv add tiktoken).
#
# ══ characters 300 / overlap 30 (so sánh: đơn vị KÝ TỰ)
#    -> 7 chunk; độ dài (ký tự): [204, 253, 268, 284, 288, 295, 296]
#    (cùng 128 token nhưng đoạn tiếng Việt có dấu ngắn hơn về ký tự -> tốn token hơn)
#    • '[START] Chính sách bảo hành: mọi thiết bị điện tử được bảo hành 12 tháng cho lỗi phần cứng'
#    • 'warranty for hardware defects. Water damage, drops, cracked screens and software problems '
#    • 'nh 12 tháng cho lỗi phần cứng. Không bảo hành khi vào nước, rơi vỡ, nứt màn hình hoặc lỗi '
#
# ══ azureOpenAITokens 128 / overlap 16, cl100k_base
#    -> 5 chunk; độ dài (ký tự): [331, 394, 398, 415, 426]
#    (cùng 128 token nhưng đoạn tiếng Việt có dấu ngắn hơn về ký tự -> tốn token hơn)
#    • '[START] Chính sách bảo hành: mọi thiết bị điện tử được bảo hành 12 tháng cho lỗi phần cứng'
#    • 'tos and the invoice, then ship the device to the service center. [START] Chính sách bảo hà'
#    • 'e, drops, cracked screens and software problems are not covered. To claim, open a ticket w'
#
# ══ azureOpenAITokens 128 + allowedSpecialTokens [START]/[END] (giữ nguyên marker)
#    -> 5 chunk; độ dài (ký tự): [331, 394, 398, 415, 426]
#    (cùng 128 token nhưng đoạn tiếng Việt có dấu ngắn hơn về ký tự -> tốn token hơn)
#    • '[START] Chính sách bảo hành: mọi thiết bị điện tử được bảo hành 12 tháng cho lỗi phần cứng'
#    • 'tos and the invoice, then ship the device to the service center. [START] Chính sách bảo hà'
#    • 'e, drops, cracked screens and software problems are not covered. To claim, open a ticket w'
#
# Đã xoá datasource 'ai103-adv13-a1b2c3d4-datasource' và container 'ai103-adv13-a1b2c3d4'.
#
# ── Đọc output ──
# - Dòng '(cùng 128 token...)' là chữ cố định: nó in ở cả cấu hình characters, khi đó hãy bỏ qua.
# - characters: mỗi chunk <= 300 ký tự. azureOpenAITokens: mỗi chunk <= 128 token, số ký tự thay đổi theo ngôn ngữ.
# - allowedSpecialTokens coi [START]/[END] là 1 token liền, ở văn bản ngắn này kết quả gần như không đổi.
# - Số chunk theo token là ước lượng (không có tiktoken khi soạn); thứ tự chunk khi search '*' không cố định.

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
