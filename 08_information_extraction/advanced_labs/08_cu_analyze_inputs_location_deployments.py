"""
====================================================================
LAB 08/ADV-08 · Content Understanding: các cách gửi input + processing_location + model_deployments
--------------------------------------------------------------------
Mục tiêu      : so sánh begin_analyze (url / data) vs begin_analyze_binary, content_range, mime_type,
                3 giá trị ProcessingLocation, override model_deployments, đọc operation_id + usage
                (để ước chi phí), delete_result; xem defaults + danh sách analyzer có trên resource.
Dịch vụ       : Azure AI Content Understanding (API GA 2025-11-01, SDK 1.1.0) trong Microsoft Foundry
Biến .env     : CONTENT_UNDERSTANDING_ENDPOINT, CONTENT_UNDERSTANDING_API_KEY,
                (tuỳ chọn) CU_DOCUMENT_URL — URL blob+SAS của 1 PDF để thử input dạng url
SDK tiền nhiệm: trước SDK phải gọi REST thủ công (requests + poll Operation-Location)
                -> azure-ai-contentunderstanding.
Chạy          : uv run 08_information_extraction/advanced_labs/08_cu_analyze_inputs_location_deployments.py
Cần           : assets/sample_document.pdf; đã cấu hình default model deployments (gpt-4.1,
                text-embedding-3-large...) cho resource — xem get_defaults() bên dưới.
====================================================================
Tham số minh hoạ: begin_analyze(analyzer_id, inputs=[AnalysisInput(url|data, name, mime_type, content_range)],
                  model_deployments, processing_location), begin_analyze_binary(analyzer_id, binary_input,
                  content_type, content_range, processing_location), ProcessingLocation = geography|dataZone|global,
                  poller.operation_id, poller.usage, delete_result, get_defaults, list_analyzers.
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường + ghép đường dẫn
import sys                      # thoát chương trình khi thiếu cấu hình

try:
    sys.stdout.reconfigure(encoding="utf-8")   # in được tiếng Việt trên Windows
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
from dotenv import load_dotenv   # python-dotenv: nạp .env vào os.environ

# ── xác thực ────────────────────────────────────────────────────
# azure-core: AzureKeyCredential (API key); keyless thì dùng DefaultAzureCredential (azure-identity).
from azure.core.credentials import AzureKeyCredential

# ── SDK Content Understanding ───────────────────────────────────
# azure-ai-contentunderstanding (tiền nhiệm: REST thủ công; trước nữa dùng Document Intelligence/Video Indexer riêng lẻ).
from azure.ai.contentunderstanding import ContentUnderstandingClient
# AnalysisInput: 1 input (url HOẶC data); ProcessingLocation: nơi dữ liệu được xử lý.
from azure.ai.contentunderstanding.models import AnalysisInput, ProcessingLocation

# Tình huống cho từng ProcessingLocation (data residency / compliance).
LOCATION_SCENARIOS = {
    ProcessingLocation.GEOGRAPHY: "Dữ liệu KHÔNG được rời geography của resource (vd ngân hàng EU, GDPR chặt).",
    ProcessingLocation.DATA_ZONE: "Được xử lý trong data zone (vd EU hoặc US) — cân bằng compliance & capacity.",
    ProcessingLocation.GLOBAL: "MẶC ĐỊNH — xử lý ở bất kỳ đâu, capacity/độ trễ tốt nhất, không ràng buộc residency.",
}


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


def main() -> None:
    settings = require_env("CONTENT_UNDERSTANDING_ENDPOINT", "CONTENT_UNDERSTANDING_API_KEY")
    content_understanding_client = ContentUnderstandingClient(
        endpoint=settings["CONTENT_UNDERSTANDING_ENDPOINT"],
        credential=AzureKeyCredential(settings["CONTENT_UNDERSTANDING_API_KEY"]),
    )
    with open(os.path.join("assets", "sample_document.pdf"), "rb") as document_file:
        document_bytes = document_file.read()

    # ── 0) Defaults + danh sách analyzer ────────────────────────
    # get_defaults: map TÊN model (gpt-4.1...) -> TÊN deployment của bạn. Prebuilt cần LLM sẽ lỗi nếu thiếu.
    # Đặt 1 lần: client.update_defaults(model_deployments={"gpt-4.1": "<deployment>",
    #            "text-embedding-3-large": "<deployment>"})  (lab KHÔNG tự sửa để khỏi đổi cấu hình của bạn)
    default_deployments = dict(content_understanding_client.get_defaults().model_deployments or {})
    print("Default model deployments:", default_deployments or "(chưa cấu hình)")
    analyzer_ids = [analyzer.analyzer_id for analyzer in content_understanding_client.list_analyzers()]
    print(f"list_analyzers(): {len(analyzer_ids)} analyzer, vd: {analyzer_ids[:12]}")

    # ── 1) begin_analyze_binary — gửi thẳng bytes (file local) ──
    # prebuilt-layout: chỉ OCR + layout, KHÔNG cần LLM -> rẻ, không phụ thuộc default deployments.
    print("\n== begin_analyze_binary ==")
    poller = content_understanding_client.begin_analyze_binary(
        analyzer_id="prebuilt-layout",
        binary_input=document_bytes,
        content_type="application/pdf",   # mặc định application/octet-stream (service tự nhận dạng)
        content_range="1",                 # document: trang 1-based "1-3,5,9-"; audio/video: MILLISECOND
    )
    result = poller.result()
    print(f"  operation_id={poller.operation_id} kind={result.contents[0].kind}"
          f" markdown[:120]={(result.contents[0].markdown or '')[:120]!r}")
    print(f"  usage={poller.usage}")        # document_pages_minimal/basic/standard, tokens... -> ước chi phí
    # Xoá kết quả lưu tạm trên service (dữ liệu nhạy cảm).
    content_understanding_client.delete_result(operation_id=poller.operation_id)

    # ── 2) begin_analyze + AnalysisInput(data=...) — JSON body ──
    # Dùng khi cần đặt name/mime_type/range cho từng input. ⚠️ data = bytes THÔ, KHÔNG tự base64.
    print("\n== begin_analyze(inputs=[AnalysisInput(data=...)]) ==")
    result = content_understanding_client.begin_analyze(
        analyzer_id="prebuilt-layout",
        inputs=[AnalysisInput(data=document_bytes, name="spec.pdf", mime_type="application/pdf",
                              content_range="1")],
    ).result()
    print(f"  pages={result.contents[0].start_page_number}-{result.contents[0].end_page_number}")

    # ── 3) begin_analyze + AnalysisInput(url=...) ───────────────
    # File đã nằm trên Blob/web (video lớn!) -> truyền URL, service tự tải. url và data LOẠI TRỪ nhau.
    document_url = os.getenv("CU_DOCUMENT_URL")
    if document_url:
        result = content_understanding_client.begin_analyze(
            analyzer_id="prebuilt-layout", inputs=[AnalysisInput(url=document_url)],
        ).result()
        print(f"\n== url input == markdown[:80]={(result.contents[0].markdown or '')[:80]!r}")

    # ── 4) processing_location — 3 giá trị ──────────────────────
    print("\nEnum ProcessingLocation:", [location.value for location in ProcessingLocation])
    for location, scenario in LOCATION_SCENARIOS.items():
        try:
            content_understanding_client.begin_analyze_binary(
                analyzer_id="prebuilt-layout", binary_input=document_bytes, processing_location=location,
            ).result()
            print(f"  {location.value:9} OK · {scenario}")
        except Exception as exc:          # vùng có thể không hỗ trợ geography/dataZone
            print(f"  {location.value:9} lỗi: {exc}")

    # ── 5) model_deployments — override deployment CHO 1 LẦN GỌI ─
    # Tình huống: A/B test deployment gpt-4.1 khác, hoặc tách quota team. Map: tên model -> tên deployment.
    # (ở đây truyền lại đúng defaults để chắc chắn hợp lệ; đổi giá trị thành deployment khác khi thử thật)
    if default_deployments:
        poller = content_understanding_client.begin_analyze(
            analyzer_id="prebuilt-documentSearch",     # RAG analyzer: CẦN LLM + embedding
            inputs=[AnalysisInput(data=document_bytes, mime_type="application/pdf")],
            model_deployments=default_deployments,
        )
        result = poller.result()
        print(f"\n== model_deployments override == summary field: "
              f"{list((result.contents[0].fields or {}).keys())} usage.tokens={poller.usage.tokens if poller.usage else None}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 08_information_extraction/advanced_labs/08_cu_analyze_inputs_location_deployments.py
# Default model deployments: {'gpt-4.1': 'gpt-4.1', 'text-embedding-3-large': 'text-embedding-3-large'}
# list_analyzers(): 82 analyzer, vd: ['prebuilt-audio', 'prebuilt-audioSearch', 'prebuilt-bankStatement.us', 'prebuilt-callCenter', 'prebuilt-check.us', 'prebuilt-contract', 'prebuilt-creditCard', 'prebuilt-creditMemo', 'prebuilt-document', 'prebuilt-documentFieldSchema', 'prebuilt-documentFields', 'prebuilt-documentSearch']
#
# == begin_analyze_binary ==
#   operation_id=00000000-0000-0000-0000-000000000000 kind=document markdown[:120]='# Contoso SmartHub X1 - Technical Overview\n\nThe Contoso SmartHub X1 is a central smart-home controller connecting lights'
#   usage={'documentPagesStandard': 1}
#
# == begin_analyze(inputs=[AnalysisInput(data=...)]) ==
#   pages=1-1
#
# == url input == markdown[:80]='# Contoso SmartHub X1 - Technical Overview\n\nThe Contoso SmartHub X1 is a central'
#
# Enum ProcessingLocation: ['geography', 'dataZone', 'global']
#   geography OK · Dữ liệu KHÔNG được rời geography của resource (vd ngân hàng EU, GDPR chặt).
#   dataZone  OK · Được xử lý trong data zone (vd EU hoặc US) — cân bằng compliance & capacity.
#   global    OK · MẶC ĐỊNH — xử lý ở bất kỳ đâu, capacity/độ trễ tốt nhất, không ràng buộc residency.
#
# == model_deployments override == summary field: ['Summary'] usage.tokens={'gpt-4.1-input': 1840, 'gpt-4.1-output': 62}
#
# ── Đọc output ──
# - Giả sử CU_DOCUMENT_URL là cùng PDF mẫu. Số analyzer (82) và số token là ví dụ.
# - Default deployments: khóa = TÊN model, giá trị = TÊN deployment của bạn.
# - usage của prebuilt-layout chỉ có số trang (không dùng LLM); documentSearch có thêm tokens.
# - content_range='1' là trang 1. geography/dataZone/global là nơi xử lý dữ liệu; vùng không hỗ trợ sẽ in 'lỗi:'.

# ── HƯỚNG DẪN STORAGE (làm trên portal.azure.com) ────────
# Dùng để có URL cho Content Understanding tải file về. Phần này tuỳ chọn.
#
# A. Tạo storage account (bỏ qua nếu đã có)
#   1. Vào portal.azure.com → tìm "Storage accounts" → Create.
#   2. Subscription, Resource group: chọn cùng resource group với service của lab này.
#   3. Storage account name: 3-24 ký tự, chỉ chữ thường và số, không trùng với ai trên thế giới.
#   4. Region: cùng region với service sẽ đọc file.
#   5. Primary service: Azure Blob Storage or Azure Data Lake Storage Gen 2.
#   6. Performance: Standard.
#   7. Redundancy: Locally-redundant storage (LRS): rẻ nhất, đủ để học.
#   8. Review + create → Create.
#
# B. Tạo container (giống "thư mục gốc" chứa file)
#   1. Mở storage account → Storage browser → Blob containers → + Container (hoặc Data storage → Containers).
#   2. Tên: documents.
#   3. Anonymous access level: Private (no anonymous access).
#   4. Upload assets/sample_document.pdf.
#
# C. Tạo SAS URL (đường link có quyền tạm thời, có hạn dùng)
#   1. Mở storage account → Containers → chọn container → chọn FILE vừa tải → Generate SAS.
#   2. Signing method: User delegation key (an toàn hơn Account key).
#      Cách này cần tài khoản của bạn có role "Storage Blob Data Contributor".
#   3. Permissions: Read.
#   4. Expiry: đặt ngày hết hạn. Hết hạn thì lab báo lỗi 403, phải tạo lại.
#   5. Generate SAS token and URL → copy "Blob SAS URL" ngay, vì chỉ hiện một lần.
#   6. Ghi vào .env:
#      CU_DOCUMENT_URL=<SAS URL của file>
#
# BẪY: phải là SAS của FILE (link có tên file), không phải SAS của container.
#
# Dọn dẹp: xoá storage account (hoặc cả resource group học tập) khi xong để khỏi tốn tiền.
#
# Tham khảo:
#   - https://learn.microsoft.com/en-us/azure/storage/common/storage-sas-overview
