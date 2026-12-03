"""
====================================================================
LAB 08/ADV-06 · Document Intelligence: custom classifier + split = auto | none | perPage
--------------------------------------------------------------------
Mục tiêu      : train 1 classifier TẠM (>= 2 loại tài liệu, >= 5 mẫu/loại), rồi classify CÙNG 1 file
                gộp nhiều tài liệu với 3 giá trị SplitMode để thấy khác biệt; xoá classifier khi xong.
Dịch vụ       : Azure AI Document Intelligence v4.0 (API 2024-11-30) + Azure Blob Storage
Biến .env     : DOC_INTELLIGENCE_ENDPOINT, DOC_INTELLIGENCE_API_KEY,
                DOC_INTELLIGENCE_CLASSIFIER_CONTAINER_SAS_URL (container SAS Read+List, mỗi loại 1 thư mục con),
                DOC_INTELLIGENCE_CLASSIFIER_DOC_TYPES (vd "invoice,receipt" = tên thư mục = tên docType),
                (tuỳ chọn) DOC_INTELLIGENCE_TEST_FILE (file gộp nhiều tài liệu để thử split)
SDK tiền nhiệm: Form Recognizer 3.1 (begin_build_document_classifier / begin_classify_document)
                -> azure-ai-documentintelligence (begin_build_classifier / begin_classify_document(split=...)).
Chạy          : uv run 08_information_extraction/advanced_labs/06_di_custom_classifier_split_modes.py
Dữ liệu train : <container>/invoice/*.pdf, <container>/receipt/*.pdf ... (KHÔNG cần gán nhãn field).
====================================================================
Tham số minh hoạ: BuildDocumentClassifierRequest(classifier_id, description, doc_types, base_classifier_id,
                  allow_overwrite), ClassifierDocumentTypeDetails(azure_blob_source | azure_blob_file_list_source),
                  begin_classify_document(classifier_id, body, split, pages, string_index_type),
                  delete_classifier.
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường + ghép đường dẫn
import sys                      # thoát chương trình khi thiếu cấu hình
import uuid                     # sinh hậu tố ngẫu nhiên cho classifier_id tạm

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
# azure-ai-documentintelligence (tiền nhiệm: azure-ai-formrecognizer 3.1).
from azure.ai.documentintelligence import (
    DocumentIntelligenceAdministrationClient,   # build/delete classifier
    DocumentIntelligenceClient,                 # begin_classify_document
)
from azure.ai.documentintelligence.models import (
    AzureBlobContentSource,              # nguồn mẫu của 1 docType = container + prefix (thư mục)
    BuildDocumentClassifierRequest,      # body build classifier
    ClassifierDocumentTypeDetails,       # cấu hình nguồn dữ liệu của 1 docType
    SplitMode,                           # enum auto | none | perPage
)

# Mỗi SplitMode -> tình huống thực tế.
SPLIT_SCENARIOS = {
    SplitMode.NONE: "Cả file = 1 tài liệu (mỗi email đính kèm đúng 1 hồ sơ) -> 1 docType cho cả file.",
    SplitMode.PER_PAGE: "Mỗi trang = 1 tài liệu (scan hàng loạt biên lai 1 trang/biên lai).",
    SplitMode.AUTO: "Service TỰ tìm ranh giới (PDF scan gộp: hoá đơn 2 trang + biên lai 1 trang + ...).",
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
    settings = require_env("DOC_INTELLIGENCE_ENDPOINT", "DOC_INTELLIGENCE_API_KEY",
                           "DOC_INTELLIGENCE_CLASSIFIER_CONTAINER_SAS_URL", "DOC_INTELLIGENCE_CLASSIFIER_DOC_TYPES")
    credential = AzureKeyCredential(settings["DOC_INTELLIGENCE_API_KEY"])
    administration_client = DocumentIntelligenceAdministrationClient(settings["DOC_INTELLIGENCE_ENDPOINT"], credential)
    document_intelligence_client = DocumentIntelligenceClient(settings["DOC_INTELLIGENCE_ENDPOINT"], credential)
    document_type_names = [name.strip() for name in settings["DOC_INTELLIGENCE_CLASSIFIER_DOC_TYPES"].split(",")]
    test_file_path = os.getenv("DOC_INTELLIGENCE_TEST_FILE", os.path.join("assets", "sample_invoice.pdf"))

    # ⚠️ Yêu cầu train classifier: TỐI THIỂU 2 docType, mỗi loại >= 5 mẫu. Không cần gán nhãn field.
    if len(document_type_names) < 2:
        sys.exit("[CẤU HÌNH] Classifier cần ít nhất 2 docType (vd: invoice,receipt)")

    classifier_id = f"ai103-adv06-classifier-{uuid.uuid4().hex[:8]}"
    build_request = BuildDocumentClassifierRequest(
        classifier_id=classifier_id,                    # BẮT BUỘC
        description="Lab ADV-06 phân loại hồ sơ",
        doc_types={                                     # BẮT BUỘC: tên docType -> nguồn mẫu
            name: ClassifierDocumentTypeDetails(
                azure_blob_source=AzureBlobContentSource(
                    container_url=settings["DOC_INTELLIGENCE_CLASSIFIER_CONTAINER_SAS_URL"],
                    prefix=f"{name}/",
                ),
            )
            for name in document_type_names
        },
        # base_classifier_id="<classifier cũ>" -> INCREMENTAL training: thêm mẫu/loại mới lên classifier đã có.
        allow_overwrite=False,
    )
    print(f"Build classifier {classifier_id} với docTypes={document_type_names} (chờ train...)")
    classifier_details = administration_client.begin_build_classifier(build_request).result()
    print(f"  api_version={classifier_details.api_version} expires={classifier_details.expiration_date_time}")

    try:
        with open(test_file_path, "rb") as test_file:
            test_bytes = test_file.read()
        print("\nEnum SplitMode:", [mode.value for mode in SplitMode])
        for split_mode, scenario in SPLIT_SCENARIOS.items():
            print(f"\n== split={split_mode.value} · {scenario}")
            result = document_intelligence_client.begin_classify_document(
                classifier_id,
                body=test_bytes,
                split=split_mode,
                # pages="1-3"   -> chỉ phân loại các trang này (giảm chi phí)
            ).result()
            for document in result.documents or []:
                page_numbers = [region.page_number for region in document.bounding_regions or []]
                # docType + confidence: dùng ngưỡng để route; thấp -> "unknown"/người duyệt.
                print(f"  docType={document.doc_type} confidence={document.confidence} pages={page_numbers}")
    finally:
        administration_client.delete_classifier(classifier_id)
        print(f"\nĐã xoá classifier tạm: {classifier_id}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 08_information_extraction/advanced_labs/06_di_custom_classifier_split_modes.py
# Build classifier ai103-adv06-classifier-5723945b với docTypes=['invoice', 'receipt'] (chờ train...)
#   api_version=2024-11-30 expires=2028-12-03 02:00:00+00:00
#
# Enum SplitMode: ['auto', 'none', 'perPage']
#
# == split=none · Cả file = 1 tài liệu (mỗi email đính kèm đúng 1 hồ sơ) -> 1 docType cho cả file.
#   docType=invoice confidence=0.962 pages=[1]
#
# == split=perPage · Mỗi trang = 1 tài liệu (scan hàng loạt biên lai 1 trang/biên lai).
#   docType=invoice confidence=0.957 pages=[1]
#
# == split=auto · Service TỰ tìm ranh giới (PDF scan gộp: hoá đơn 2 trang + biên lai 1 trang + ...).
#   docType=invoice confidence=0.957 pages=[1]
#
# Đã xoá classifier tạm: ai103-adv06-classifier-5723945b
#
# ── Đọc output ──
# - Giả sử DOC_TYPES=invoice,receipt. File test có 1 trang nên 3 kiểu split ra gần như giống nhau.
# - Với file nhiều trang: none = 1 dòng cho cả file; perPage = mỗi trang 1 dòng; auto = service tự gộp trang.
# - confidence 0-1 là độ chắc về loại tài liệu. Classifier KHÔNG trích xuất field.
