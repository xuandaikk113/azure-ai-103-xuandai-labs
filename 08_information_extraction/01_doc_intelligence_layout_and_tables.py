"""
====================================================================
LAB 08/01 · Document Intelligence: Layout + Tables
--------------------------------------------------------------------
Dịch vụ      : Azure AI Document Intelligence (prebuilt-layout)
Biến .env    : DOC_INTELLIGENCE_ENDPOINT, DOC_INTELLIGENCE_API_KEY
SDK tiền nhiệm: Form Recognizer (azure-ai-formrecognizer) -> azure-ai-documentintelligence.
Chạy         : uv run 08_information_extraction/01_doc_intelligence_layout_and_tables.py
Cần          : file assets/sample_document.pdf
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

# ── SDK Document Intelligence ───────────────────────────────────
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import AnalyzeResult, DocumentContentFormat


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
    cfg = require_env("DOC_INTELLIGENCE_ENDPOINT", "DOC_INTELLIGENCE_API_KEY")
    path = os.path.join("assets", "sample_document.pdf")
    if not os.path.exists(path):
        sys.exit(f"[THIẾU DỮ LIỆU] Đặt file tại: {path}")

    client = DocumentIntelligenceClient(
        cfg["DOC_INTELLIGENCE_ENDPOINT"], AzureKeyCredential(cfg["DOC_INTELLIGENCE_API_KEY"]),
    )
    # ── Alternative KEYLESS (Entra ID, khuyến nghị production) — thay cho AzureKeyCredential ──
    #   from azure.identity import DefaultAzureCredential
    #   client = DocumentIntelligenceClient(cfg["DOC_INTELLIGENCE_ENDPOINT"], DefaultAzureCredential())
    #   (keyless chạy được khi principal có đúng RBAC data-plane role cho service này —
    #    vd Cognitive Services User trên resource Document Intelligence; xem lab 00/04)

    # prebuilt-layout: trích cấu trúc trang, đoạn, BẢNG, toạ độ.
    # output_content_format=MARKDOWN -> result.content là markdown sạch (tốt cho RAG/agent).
    with open(path, "rb") as document_file:
        poller = client.begin_analyze_document(
            "prebuilt-layout", body=document_file,
            output_content_format=DocumentContentFormat.MARKDOWN,
        )
    result: AnalyzeResult = poller.result()

    print(f"Số trang: {len(result.pages)}")

    # Nội dung markdown toàn tài liệu (giữ heading/bảng) — rất hợp để nhét vào index RAG.
    if result.content:
        print("\nContent (markdown, 400 ký tự đầu):\n", result.content[:400])

    # Đoạn văn (paragraph) + vai trò (title/sectionHeading/pageFooter...) nếu có.
    if result.paragraphs:
        print(f"\nSố đoạn: {len(result.paragraphs)} (3 đoạn đầu):")
        for paragraph in result.paragraphs[:3]:
            print(f"  [{paragraph.role or 'text'}] {paragraph.content[:80]}")

    # Đọc bảng: số dòng/cột + nội dung từng ô
    if result.tables:
        for table_index, table in enumerate(result.tables):
            print(f"\nBảng {table_index}: {table.row_count} dòng x {table.column_count} cột")
            for cell in table.cells:
                print(f"  [{cell.row_index}][{cell.column_index}] = {cell.content!r}")
    else:
        print("\nKhông có bảng nào.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 08_information_extraction/01_doc_intelligence_layout_and_tables.py
# Số trang: 1
#
# Content (markdown, 400 ký tự đầu):
#  # Contoso SmartHub X1 - Technical Overview
#
# The Contoso SmartHub X1 is a central smart-home controller connecting lights,
# sensors and cameras through a single app. It supports Wi-Fi 6, Zigbee 3.0 and Matter.
# This document is sample data for Azure Document Intelligence layout analysis.
#
#
# ## Specifications
#
#
# <table>
# <tr>
# <th>Property</th>
# <th>Value</th>
# </tr>
# <tr>
# <td>Power</td>
# <td>5V / 2A USB-C</t
#
# Số đoạn: 13 (3 đoạn đầu):
#   [ParagraphRole.TITLE] Contoso SmartHub X1 - Technical Overview
#   [text] The Contoso SmartHub X1 is a central smart-home controller connecting lights, se
#   [ParagraphRole.SECTION_HEADING] Specifications
#
# Bảng 0: 5 dòng x 2 cột
#   [0][0] = 'Property'
#   [0][1] = 'Value'
#   [1][0] = 'Power'
#   [1][1] = '5V / 2A USB-C'
#   [2][0] = 'Memory'
#   [2][1] = '2 GB RAM, 16 GB storage'
#   [3][0] = 'Weight'
#   [3][1] = '180 g'
#   [4][0] = 'Operating temp'
#   [4][1] = '0-40 C'
#
# ── Đọc output ──
# - Markdown của DI ghi bảng bằng thẻ HTML <table>. Tiêu đề thành # và ##.
# - Bảng đánh số dòng/cột từ 0: ô [1][1] là dòng 2, cột 2. Dòng 0 là header.
# - Vai trò in ra là tên enum (ParagraphRole.TITLE); giá trị trong JSON là 'title'. Đoạn không có vai trò thì code in 'text'.
# - Nội dung 400 ký tự bị cắt giữa bảng vì lab chỉ in [:400].

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Trích layout/bảng trên Document Intelligence Studio.
#
# Trước tiên: Document Intelligence Studio tại documentintelligence.ai.azure.com (không phải Foundry
# portal) — cần chọn resource (endpoint + key). Đổi tên từ Form Recognizer Studio.
#
# Mục tiêu: Dùng model Layout để trích text, đoạn, bảng, selection marks, toạ độ.
#
# Chuẩn bị:
#   - 1 Document Intelligence (hoặc Foundry) resource — Studio cần endpoint + key.
#   - File mẫu PDF/ảnh.
#
# Các bước trên Portal:
#   1. Mở Studio
#      Vào documentintelligence.ai.azure.com → đăng nhập → chọn resource (endpoint + key).
#   2. Chọn Layout
#      Trang chủ → mục Layout.
#   3. Upload + phân tích
#      Dùng file mẫu hoặc Upload → Run analysis (chỉnh Analyze options nếu cần).
#   4. Xem kết quả
#      Xem text/bảng/selection marks được highlight + JSON output ở panel bên.
#
# Nghiệm thu: Kết quả hiển thị bảng + cấu trúc; copy được JSON.
#
# Lưu ý thi: Layout cho cấu trúc + bảng. Đổi tên từ Form Recognizer. Hỗ trợ PDF/ảnh/Office.
#
# Tham khảo:
#   - Dùng Document Intelligence Studio
#     https://learn.microsoft.com/en-us/training/modules/extract-data-with-document-intelligence/3-use-document-intelligence-studio
