"""
====================================================================
LAB 08/02 · Document Intelligence: prebuilt-invoice + prebuilt-idDocument
--------------------------------------------------------------------
Dịch vụ      : Azure AI Document Intelligence
Biến .env    : DOC_INTELLIGENCE_ENDPOINT, DOC_INTELLIGENCE_API_KEY
SDK tiền nhiệm: Form Recognizer -> azure-ai-documentintelligence.
Chạy         : uv run 08_information_extraction/02_doc_intelligence_prebuilt_invoice_and_id.py
Cần          : assets/sample_invoice.pdf (và tuỳ chọn assets/sample_id.jpg)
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
from azure.ai.documentintelligence.models import AnalyzeResult


def require_env(*names: str) -> dict:
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        (values.__setitem__(name, value) if value else missing.append(name))
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


def analyze_prebuilt(client: DocumentIntelligenceClient, model_id: str, path: str,
                     field_names: list, show_line_items: bool = False) -> None:
    """Chạy 1 prebuilt model và in các field + độ tin cậy (confidence)."""
    with open(path, "rb") as document_file:
        poller = client.begin_analyze_document(model_id, body=document_file)
    result: AnalyzeResult = poller.result()

    for doc in result.documents or []:
        fields = doc.fields or {}
        for name in field_names:
            field = fields.get(name)
            if field:
                # field.get('valueString') lấy giá trị chuẩn hoá; .confidence là độ tin cậy
                print(f"  {name}: {field.get('valueString')} (conf={field.get('confidence')})")

        # Hoá đơn: field 'Items' là MẢNG dòng hàng (valueArray), mỗi dòng là 1 object.
        if show_line_items:
            items_field = fields.get("Items")
            for line_index, item in enumerate(items_field.get("valueArray") if items_field else []):
                item_object = item.get("valueObject") or {}
                description = (item_object.get("Description") or {}).get("valueString")
                amount = (item_object.get("Amount") or {}).get("valueCurrency")
                print(f"    dòng {line_index}: {description} = {amount}")


def main() -> None:
    cfg = require_env("DOC_INTELLIGENCE_ENDPOINT", "DOC_INTELLIGENCE_API_KEY")
    client = DocumentIntelligenceClient(
        cfg["DOC_INTELLIGENCE_ENDPOINT"], AzureKeyCredential(cfg["DOC_INTELLIGENCE_API_KEY"]),
    )
    # ── Alternative KEYLESS (Entra ID, khuyến nghị production) — thay cho AzureKeyCredential ──
    #   from azure.identity import DefaultAzureCredential
    #   client = DocumentIntelligenceClient(cfg["DOC_INTELLIGENCE_ENDPOINT"], DefaultAzureCredential())
    #   (keyless chạy được khi principal có đúng RBAC data-plane role cho service này —
    #    vd Cognitive Services User trên resource Document Intelligence; xem lab 00/04)

    # 1) Hoá đơn
    invoice_path = os.path.join("assets", "sample_invoice.pdf")
    if os.path.exists(invoice_path):
        print("== Invoice ==")
        analyze_prebuilt(client, "prebuilt-invoice", invoice_path,
                         ["VendorName", "InvoiceId", "InvoiceTotal", "InvoiceDate"],
                         show_line_items=True)
    else:
        print(f"(bỏ qua invoice: chưa có {invoice_path})")

    # 2) Giấy tờ tuỳ thân
    id_path = os.path.join("assets", "sample_id.jpg")
    if os.path.exists(id_path):
        print("\n== ID Document ==")
        analyze_prebuilt(client, "prebuilt-idDocument", id_path,
                         ["FirstName", "LastName", "DocumentNumber", "DateOfBirth"])
    else:
        print(f"(bỏ qua ID: chưa có {id_path})")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 08_information_extraction/02_doc_intelligence_prebuilt_invoice_and_id.py
# == Invoice ==
#   VendorName: Contoso Ltd. (conf=0.937)
#   InvoiceId: INV-2026-0042 (conf=0.969)
#   InvoiceTotal: None (conf=0.934)
#   InvoiceDate: None (conf=0.961)
#     dòng 0: SmartHub X1 = {'amount': 3980000, 'currencyCode': 'VND'}
#     dòng 1: Motion Sensor = {'amount': 1000000, 'currencyCode': 'VND'}
#     dòng 2: USB-C Adapter = {'amount': 240000, 'currencyCode': 'VND'}
#
# == ID Document ==
#   FirstName: VAN AN (conf=0.684)
#   LastName: NGUYEN (conf=0.702)
#   DocumentNumber: DEMO-0123456789 (conf=0.758)
#   DateOfBirth: None (conf=0.843)
#
# ── Dữ liệu thô (rút gọn) ──
# "InvoiceTotal": {
#   "type": "currency",
#   "valueCurrency": {"amount": 5637600, "currencyCode": "VND"},
#   "content": "5,637,600",
#   "confidence": 0.934
# },
# "InvoiceDate": {
#   "type": "date",
#   "valueDate": "2026-11-20",
#   "content": "2026-11-20",
#   "confidence": 0.961
# }
#
# ── Đọc output ──
# - conf là độ tin cậy 0-1. Điểm thấp thì nên cho người duyệt lại.
# - InvoiceTotal, InvoiceDate, DateOfBirth in None vì code chỉ đọc valueString. Giá trị thật nằm ở valueCurrency và valueDate (xem dữ liệu thô).
# - Mỗi dòng hàng nằm trong Items.valueArray; Amount là object gồm amount + currencyCode.
# - Ảnh ID là thẻ demo, nên kết quả thật có thể thiếu field.

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Trích field từ hoá đơn & giấy tờ tuỳ thân trên Document Intelligence Studio.
#
# Trước tiên: Document Intelligence Studio tại documentintelligence.ai.azure.com (không phải Foundry
# portal) — cần chọn resource (endpoint + key). Đổi tên từ Form Recognizer Studio.
#
# Mục tiêu: Dùng prebuilt model để trích field chuẩn hoá + confidence từ invoice và ID.
#
# Chuẩn bị:
#   - DI/Foundry resource.
#   - File hoá đơn / ảnh giấy tờ.
#
# Các bước trên Portal:
#   1. Mở Studio
#      documentintelligence.ai.azure.com → chọn resource.
#   2. Chọn model
#      Trang chủ → Invoices (hoặc Identity documents cho ID).
#   3. Phân tích
#      Dùng sample hoặc upload → Run analysis.
#   4. Đọc field
#      Xem field (VendorName, InvoiceTotal...) + confidence + line items/tables.
#
# Nghiệm thu: Các field hiện giá trị + confidence.
#
# Lưu ý thi: prebuilt model trả field có confidence; chọn đúng model id (prebuilt-invoice /
# prebuilt-idDocument).
#
# Tham khảo:
#   - Dùng Document Intelligence Studio
#     https://learn.microsoft.com/en-us/training/modules/extract-data-with-document-intelligence/3-use-document-intelligence-studio
#   - Prebuilt invoice model
#     https://learn.microsoft.com/azure/ai-services/document-intelligence/concept-invoice
