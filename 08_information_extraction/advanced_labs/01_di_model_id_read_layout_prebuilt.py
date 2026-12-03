"""
====================================================================
LAB 08/ADV-01 · Document Intelligence: chọn model_id (read vs layout vs prebuilt-*)
--------------------------------------------------------------------
Mục tiêu      : chạy CÙNG tài liệu qua nhiều model_id để thấy mỗi model trả gì,
                + liệt kê danh sách prebuilt model THẬT trên resource (list_models).
Dịch vụ       : Azure AI Document Intelligence v4.0 (API 2024-11-30)
Biến .env     : DOC_INTELLIGENCE_ENDPOINT, DOC_INTELLIGENCE_API_KEY
SDK tiền nhiệm: Form Recognizer (azure-ai-formrecognizer, DocumentAnalysisClient)
                -> azure-ai-documentintelligence (DocumentIntelligenceClient).
Chạy          : uv run 08_information_extraction/advanced_labs/01_di_model_id_read_layout_prebuilt.py
Cần           : assets/sample_document.pdf, assets/sample_invoice.pdf, assets/sample_id.jpg
====================================================================
Tham số minh hoạ: model_id = prebuilt-read | prebuilt-layout | prebuilt-invoice | prebuilt-idDocument
                  (+ in catalog mọi prebuilt model khác), DocumentIntelligenceAdministrationClient.list_models().
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường + ghép đường dẫn
import sys                      # thoát chương trình khi thiếu cấu hình

# Windows: console mặc định cp1252 không in được tiếng Việt -> ép stdout sang UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp file .env vào os.environ (chỉ tiện cho local dev).
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
# azure-core: AzureKeyCredential = xác thực bằng API key (keyless: DefaultAzureCredential của azure-identity).
from azure.core.credentials import AzureKeyCredential

# ── SDK Document Intelligence ───────────────────────────────────
# azure-ai-documentintelligence (tiền nhiệm: azure-ai-formrecognizer / Form Recognizer):
#   - DocumentIntelligenceClient              : PHÂN TÍCH tài liệu (analyze/classify)
#   - DocumentIntelligenceAdministrationClient: QUẢN LÝ model (list/build/compose/copy/delete)
#     (tiền nhiệm: DocumentModelAdministrationClient trong azure-ai-formrecognizer 3.x)
from azure.ai.documentintelligence import (
    DocumentIntelligenceAdministrationClient,
    DocumentIntelligenceClient,
)
# AnalyzeResult: kiểu kết quả trả về của begin_analyze_document
from azure.ai.documentintelligence.models import AnalyzeResult

# Catalog prebuilt model v4.0 (theo Microsoft Learn 2026) + tình huống chọn.
# ⚠️ businessCard đã DEPRECATED ở v4.0; prebuilt-document (general document) đã GỘP vào prebuilt-layout
#    (dùng features=["keyValuePairs"]).
PREBUILT_MODEL_CATALOG = {
    "prebuilt-read": "Chỉ OCR chữ in + viết tay, ngôn ngữ; KHÔNG bảng/selection mark. Rẻ nhất.",
    "prebuilt-layout": "OCR + bảng + selection mark + paragraph role + section/figure; nền cho RAG.",
    "prebuilt-invoice": "Hoá đơn: VendorName, InvoiceTotal, Items[] ...",
    "prebuilt-receipt": "Biên lai bán lẻ/nhà hàng (cả biên lai khách sạn).",
    "prebuilt-idDocument": "CCCD/bằng lái/hộ chiếu (docType idDocument.driverLicense/passport...).",
    "prebuilt-healthInsuranceCard.us": "Thẻ bảo hiểm y tế Mỹ.",
    "prebuilt-contract": "Hợp đồng: các bên, ngày hiệu lực, thẩm quyền tài phán.",
    "prebuilt-bankStatement.us": "Sao kê ngân hàng Mỹ (giao dịch dạng bảng).",
    "prebuilt-payStub.us": "Phiếu lương Mỹ.",
    "prebuilt-check.us": "Séc ngân hàng Mỹ.",
    "prebuilt-creditCard": "Thẻ tín dụng/ghi nợ.",
    "prebuilt-marriageCertificate.us": "Giấy đăng ký kết hôn Mỹ.",
    "prebuilt-tax.us": "Thuế Mỹ UNIFIED: tự phân loại rồi route sang W-2/1098/1099/1040...",
    "prebuilt-tax.us.w2": "Form W-2 (lương). Có thêm w4, 1040(+schedules), 1095A/C, 1098/1098E/1098T, 1099*.",
    "prebuilt-mortgage.us.1003": "Hồ sơ vay thế chấp Mỹ; còn 1004, 1005, 1008, closingDisclosure.",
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


def analyze_file(client: DocumentIntelligenceClient, model_id: str, path: str) -> AnalyzeResult:
    """Gửi file local tới một model_id và chờ kết quả (long-running operation)."""
    with open(path, "rb") as document_file:
        return client.begin_analyze_document(model_id, body=document_file).result()


def summarize_result(model_id: str, result: AnalyzeResult) -> None:
    """In những phần CÓ/KHÔNG có trong kết quả để so sánh các model."""
    print(f"\n== {model_id} ==")
    print(f"  pages={len(result.pages or [])}  paragraphs={len(result.paragraphs or [])}"
          f"  tables={len(result.tables or [])}  sections={len(result.sections or [])}"
          f"  figures={len(result.figures or [])}")
    # paragraph.role (title/sectionHeading/pageHeader...) chỉ có từ layout trở lên, read KHÔNG có.
    roles = sorted({paragraph.role for paragraph in result.paragraphs or [] if paragraph.role})
    print(f"  paragraph roles: {roles or '(không có)'}")
    # documents[] chỉ có ở model có SCHEMA (prebuilt-invoice/idDocument/custom...), read/layout = rỗng.
    for document in result.documents or []:
        print(f"  docType={document.doc_type} confidence={document.confidence}")
        for field_name, field in list((document.fields or {}).items())[:6]:
            print(f"    {field_name}: {field.content!r} (conf={field.confidence})")


def main() -> None:
    settings = require_env("DOC_INTELLIGENCE_ENDPOINT", "DOC_INTELLIGENCE_API_KEY")
    credential = AzureKeyCredential(settings["DOC_INTELLIGENCE_API_KEY"])
    # Keyless: thay credential bằng DefaultAzureCredential() (role Cognitive Services User).
    document_intelligence_client = DocumentIntelligenceClient(settings["DOC_INTELLIGENCE_ENDPOINT"], credential)
    administration_client = DocumentIntelligenceAdministrationClient(settings["DOC_INTELLIGENCE_ENDPOINT"], credential)

    # 1) Danh sách model THẬT trên resource (prebuilt + custom) — nguồn sự thật hơn mọi bảng tĩnh.
    print("== list_models() trên resource ==")
    model_ids = [model.model_id for model in administration_client.list_models()]
    print("  " + ", ".join(model_ids))

    print("\n== Catalog prebuilt (ghi nhớ cho đề thi) ==")
    for model_id, scenario in PREBUILT_MODEL_CATALOG.items():
        print(f"  {model_id:34} -> {scenario}")

    # 2) Cùng 1 file PDF: read vs layout
    document_path = os.path.join("assets", "sample_document.pdf")
    for model_id in ("prebuilt-read", "prebuilt-layout"):
        summarize_result(model_id, analyze_file(document_intelligence_client, model_id, document_path))

    # 3) Prebuilt có schema: invoice (hoá đơn) + idDocument (giấy tờ tuỳ thân)
    summarize_result("prebuilt-invoice",
                     analyze_file(document_intelligence_client, "prebuilt-invoice",
                                  os.path.join("assets", "sample_invoice.pdf")))
    summarize_result("prebuilt-idDocument",
                     analyze_file(document_intelligence_client, "prebuilt-idDocument",
                                  os.path.join("assets", "sample_id.jpg")))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 08_information_extraction/advanced_labs/01_di_model_id_read_layout_prebuilt.py
# == list_models() trên resource ==
#   prebuilt-bankStatement.us, prebuilt-check.us, prebuilt-contract, prebuilt-creditCard, prebuilt-healthInsuranceCard.us, prebuilt-idDocument, prebuilt-invoice, prebuilt-layout, prebuilt-marriageCertificate.us, prebuilt-mortgage.us.1003, prebuilt-payStub.us, prebuilt-read, prebuilt-receipt, prebuilt-tax.us, prebuilt-tax.us.w2, ...
#
# == Catalog prebuilt (ghi nhớ cho đề thi) ==
#   prebuilt-read                      -> Chỉ OCR chữ in + viết tay, ngôn ngữ; KHÔNG bảng/selection mark. Rẻ nhất.
#   prebuilt-layout                    -> OCR + bảng + selection mark + paragraph role + section/figure; nền cho RAG.
#   prebuilt-invoice                   -> Hoá đơn: VendorName, InvoiceTotal, Items[] ...
#   prebuilt-receipt                   -> Biên lai bán lẻ/nhà hàng (cả biên lai khách sạn).
#   prebuilt-idDocument                -> CCCD/bằng lái/hộ chiếu (docType idDocument.driverLicense/passport...).
#   prebuilt-healthInsuranceCard.us    -> Thẻ bảo hiểm y tế Mỹ.
#   prebuilt-contract                  -> Hợp đồng: các bên, ngày hiệu lực, thẩm quyền tài phán.
#   prebuilt-bankStatement.us          -> Sao kê ngân hàng Mỹ (giao dịch dạng bảng).
#   prebuilt-payStub.us                -> Phiếu lương Mỹ.
#   prebuilt-check.us                  -> Séc ngân hàng Mỹ.
#   prebuilt-creditCard                -> Thẻ tín dụng/ghi nợ.
#   prebuilt-marriageCertificate.us    -> Giấy đăng ký kết hôn Mỹ.
#   prebuilt-tax.us                    -> Thuế Mỹ UNIFIED: tự phân loại rồi route sang W-2/1098/1099/1040...
#   prebuilt-tax.us.w2                 -> Form W-2 (lương). Có thêm w4, 1040(+schedules), 1095A/C, 1098/1098E/1098T, 1099*.
#   prebuilt-mortgage.us.1003          -> Hồ sơ vay thế chấp Mỹ; còn 1004, 1005, 1008, closingDisclosure.
#
# == prebuilt-read ==
#   pages=1  paragraphs=13  tables=0  sections=0  figures=0
#   paragraph roles: (không có)
#
# == prebuilt-layout ==
#   pages=1  paragraphs=13  tables=1  sections=2  figures=0
#   paragraph roles: [<ParagraphRole.SECTION_HEADING: 'sectionHeading'>, <ParagraphRole.TITLE: 'title'>]
#
# == prebuilt-invoice ==
#   pages=1  paragraphs=0  tables=1  sections=0  figures=0
#   paragraph roles: (không có)
#   docType=invoice confidence=1.0
#     BillingAddress: '456 Nguyen Hue, Ho Chi Minh City' (conf=0.861)
#     BillingAddressRecipient: 'Fabrikam Inc.' (conf=0.872)
#     CustomerName: 'Fabrikam Inc.' (conf=0.905)
#     DueDate: '2026-12-20' (conf=0.958)
#     InvoiceDate: '2026-11-20' (conf=0.961)
#     InvoiceId: 'INV-2026-0042' (conf=0.969)
#
# == prebuilt-idDocument ==
#   pages=1  paragraphs=0  tables=0  sections=0  figures=0
#   paragraph roles: (không có)
#   docType=idDocument confidence=0.612
#     CountryRegion: 'Vietnam' (conf=0.71)
#     DateOfBirth: '1990-05-12' (conf=0.843)
#     DateOfExpiration: '2030-05-12' (conf=0.821)
#     DocumentNumber: 'DEMO-0123456789' (conf=0.758)
#     FirstName: 'VAN AN' (conf=0.684)
#     LastName: 'NGUYEN' (conf=0.702)
#
# ── Đọc output ──
# - read không có bảng, section hay role; layout có đủ. Đây là khác biệt hay hỏi thi.
# - Chỉ model có schema (invoice, idDocument) mới có docType và field; read/layout thì documents rỗng.
# - confidence của docType là độ chắc về LOẠI giấy tờ; conf là độ chắc của từng field. Thẻ demo không phải giấy tờ thật nên điểm thấp.
# - Danh sách list_models() đã rút gọn; resource thật có thêm nhiều model khác, cả custom.
