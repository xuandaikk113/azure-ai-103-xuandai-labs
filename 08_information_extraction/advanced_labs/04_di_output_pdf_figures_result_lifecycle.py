"""
====================================================================
LAB 08/ADV-04 · Document Intelligence: output=[pdf|figures] + vòng đời kết quả (result_id)
--------------------------------------------------------------------
Mục tiêu      : (1) output="pdf"     -> tải SEARCHABLE PDF (PDF scan có lớp chữ ẩn, chỉ prebuilt-read)
                (2) output="figures" -> tải ẢNH từng hình (figure) đã cắt (prebuilt-layout)
                (3) lấy result_id từ poller.details, tải file qua get_analyze_result_pdf/figure,
                    rồi delete_analyze_result để xoá kết quả khỏi service (mặc định lưu 24h).
                (4) continuation_token: lưu trạng thái poller để "resume" ở tiến trình khác.
Dịch vụ       : Azure AI Document Intelligence v4.0 (API 2024-11-30)
Biến .env     : DOC_INTELLIGENCE_ENDPOINT, DOC_INTELLIGENCE_API_KEY
SDK tiền nhiệm: Form Recognizer (không có output pdf/figures) -> azure-ai-documentintelligence.
Chạy          : uv run 08_information_extraction/advanced_labs/04_di_output_pdf_figures_result_lifecycle.py
Cần           : assets/sample_document.pdf; file sinh ra ở assets/output/ (đã .gitignore)
====================================================================
Tham số minh hoạ: output = AnalyzeOutputOption.PDF | AnalyzeOutputOption.FIGURES,
                  poller.details["operation_id"], get_analyze_result_pdf, get_analyze_result_figure,
                  delete_analyze_result, poller.continuation_token() + polling=... (resume).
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

# ── SDK Document Intelligence ───────────────────────────────────
# azure-ai-documentintelligence (tiền nhiệm: azure-ai-formrecognizer — không có tính năng output file).
from azure.ai.documentintelligence import DocumentIntelligenceClient
# AnalyzeOutputOption: enum 2 giá trị "pdf" | "figures"
from azure.ai.documentintelligence.models import AnalyzeOutputOption

OUTPUT_DIRECTORY = os.path.join("assets", "output")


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


def save_stream(chunks, file_path: str) -> None:
    """Ghi Iterator[bytes] (SDK trả stream) ra file."""
    with open(file_path, "wb") as output_file:
        for chunk in chunks:
            output_file.write(chunk)
    print(f"  đã lưu {file_path} ({os.path.getsize(file_path)} bytes)")


def main() -> None:
    settings = require_env("DOC_INTELLIGENCE_ENDPOINT", "DOC_INTELLIGENCE_API_KEY")
    document_intelligence_client = DocumentIntelligenceClient(
        settings["DOC_INTELLIGENCE_ENDPOINT"], AzureKeyCredential(settings["DOC_INTELLIGENCE_API_KEY"]),
    )
    os.makedirs(OUTPUT_DIRECTORY, exist_ok=True)
    with open(os.path.join("assets", "sample_document.pdf"), "rb") as document_file:
        document_bytes = document_file.read()

    print("Enum AnalyzeOutputOption:", [option.value for option in AnalyzeOutputOption])

    # ── 1) output=["pdf"] — Searchable PDF ──────────────────────
    # Tình huống: số hoá kho hồ sơ giấy (scan) để người dùng Ctrl+F / SharePoint index được.
    # ⚠️ CHỈ prebuilt-read hỗ trợ; là add-on TÍNH THÊM tiền.
    print("\n== output=[pdf] (prebuilt-read) ==")
    poller = document_intelligence_client.begin_analyze_document(
        "prebuilt-read", body=document_bytes, output=[AnalyzeOutputOption.PDF],
    )
    poller.result()
    result_id = poller.details["operation_id"]         # result_id = operation id trong Operation-Location
    print(f"  result_id={result_id}")
    save_stream(document_intelligence_client.get_analyze_result_pdf(model_id="prebuilt-read", result_id=result_id),
                os.path.join(OUTPUT_DIRECTORY, "searchable.pdf"))
    # Xoá kết quả trên service ngay (dữ liệu nhạy cảm) thay vì chờ tự hết hạn 24h.
    document_intelligence_client.delete_analyze_result(model_id="prebuilt-read", result_id=result_id)
    print("  đã delete_analyze_result")

    # ── 2) output=["figures"] — cắt ảnh từng figure ─────────────
    # Tình huống: RAG đa phương thức — gửi ảnh biểu đồ sang GPT-4o để mô tả rồi index cùng text.
    print("\n== output=[figures] (prebuilt-layout) ==")
    poller = document_intelligence_client.begin_analyze_document(
        "prebuilt-layout", body=document_bytes, output=[AnalyzeOutputOption.FIGURES],
    )
    result = poller.result()
    result_id = poller.details["operation_id"]
    if not result.figures:
        print("  (PDF mẫu không có figure — thử với PDF có biểu đồ/ảnh)")
    for figure in result.figures or []:
        # figure.id dạng "<trang>.<thứ tự>", vd "1.0"
        save_stream(document_intelligence_client.get_analyze_result_figure(
            model_id="prebuilt-layout", result_id=result_id, figure_id=figure.id),
            os.path.join(OUTPUT_DIRECTORY, f"figure_{figure.id}.png"))
    document_intelligence_client.delete_analyze_result(model_id="prebuilt-layout", result_id=result_id)

    # ── 3) continuation_token — resume poller ở tiến trình khác ─
    # Tình huống: Azure Function A submit job, lưu token vào queue; Function B lấy kết quả sau.
    print("\n== continuation_token ==")
    first_poller = document_intelligence_client.begin_analyze_document("prebuilt-read", body=document_bytes)
    token = first_poller.continuation_token()
    resumed_poller = document_intelligence_client.begin_analyze_document(
        "prebuilt-read", None, continuation_token=token,    # body bỏ qua khi resume
    )
    print(f"  resume OK, số trang = {len(resumed_poller.result().pages)}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 08_information_extraction/advanced_labs/04_di_output_pdf_figures_result_lifecycle.py
# Enum AnalyzeOutputOption: ['pdf', 'figures']
#
# == output=[pdf] (prebuilt-read) ==
#   result_id=00000000-0000-0000-0000-000000000000
#   đã lưu assets\output\searchable.pdf (18432 bytes)
#   đã delete_analyze_result
#
# == output=[figures] (prebuilt-layout) ==
#   (PDF mẫu không có figure — thử với PDF có biểu đồ/ảnh)
#
# == continuation_token ==
#   resume OK, số trang = 1
#
# ── Đọc output ──
# - Tạo file assets/output/searchable.pdf: PDF có lớp chữ để Ctrl+F (kích thước chỉ là ví dụ).
# - output=[pdf] chỉ đi với prebuilt-read; output=[figures] đi với prebuilt-layout. PDF mẫu không có hình nên không có file PNG.
# - result_id lấy từ Operation-Location, cần nó để tải hoặc xóa kết quả. Kết quả tự hết hạn sau 24 giờ.
# - continuation_token cho một tiến trình khác lấy tiếp kết quả mà không phải gửi lại file.
