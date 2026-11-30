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
