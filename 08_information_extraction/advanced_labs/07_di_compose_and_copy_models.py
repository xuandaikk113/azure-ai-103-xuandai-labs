"""
====================================================================
LAB 08/ADV-07 · Document Intelligence: composed model (v4.0 = classifier + doc_types) + copy model
--------------------------------------------------------------------
Mục tiêu      : (1) build 1 template model + 1 classifier TẠM
                (2) begin_compose_model: classifier route từng docType -> model trích xuất, có
                    confidence_threshold / features / query_fields / max_documents_to_analyze / split
                (3) authorize_model_copy + begin_copy_model_to: chép model sang resource khác (DR / dev->prod)
                (4) xoá TẤT CẢ model/classifier tạm.
Dịch vụ       : Azure AI Document Intelligence v4.0 (API 2024-11-30) + Azure Blob Storage
Biến .env     : DOC_INTELLIGENCE_ENDPOINT, DOC_INTELLIGENCE_API_KEY,
                DOC_INTELLIGENCE_TRAINING_CONTAINER_SAS_URL, (tuỳ chọn) DOC_INTELLIGENCE_TRAINING_PREFIX,
                DOC_INTELLIGENCE_CLASSIFIER_CONTAINER_SAS_URL, DOC_INTELLIGENCE_CLASSIFIER_DOC_TYPES,
                (tuỳ chọn) DOC_INTELLIGENCE_TARGET_ENDPOINT + DOC_INTELLIGENCE_TARGET_API_KEY (resource đích copy;
                bỏ trống = copy trong CÙNG resource), (tuỳ chọn) DOC_INTELLIGENCE_TEST_FILE
SDK tiền nhiệm: Form Recognizer 3.x begin_compose_document_model(component_model_ids=[...]) — compose NGẦM
                -> v4.0 begin_compose_model(ComposeDocumentModelRequest(classifier_id=..., doc_types=...)).
Chạy          : uv run 08_information_extraction/advanced_labs/07_di_compose_and_copy_models.py
====================================================================
Tham số minh hoạ: ComposeDocumentModelRequest(model_id, description, classifier_id, split, doc_types, tags),
                  DocumentTypeDetails(model_id, confidence_threshold, features, query_fields, max_documents_to_analyze),
                  AuthorizeCopyRequest(model_id, description, tags), begin_copy_model_to(model_id, authorization).
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường + ghép đường dẫn
import sys                      # thoát chương trình khi thiếu cấu hình
import uuid                     # hậu tố ngẫu nhiên cho id tạm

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
# azure-ai-documentintelligence (tiền nhiệm: azure-ai-formrecognizer 3.x).
from azure.ai.documentintelligence import (
    DocumentIntelligenceAdministrationClient,   # build/compose/copy/delete
    DocumentIntelligenceClient,                 # analyze bằng composed model
)
from azure.ai.documentintelligence.models import (
    AuthorizeCopyRequest,                # xin "giấy phép" copy ở resource ĐÍCH
    AzureBlobContentSource,              # nguồn dữ liệu train
    BuildDocumentClassifierRequest,      # body build classifier
    BuildDocumentModelRequest,           # body build model trích xuất
    ClassifierDocumentTypeDetails,       # nguồn mẫu cho 1 docType của classifier
    ComposeDocumentModelRequest,         # body compose (v4.0: BẮT BUỘC classifier_id)
    DocumentAnalysisFeature,             # add-on bật riêng cho từng docType trong composed model
    DocumentBuildMode,                   # template | neural
    DocumentTypeDetails,                 # cấu hình route cho 1 docType
    SplitMode,                           # auto | none | perPage
)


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
                           "DOC_INTELLIGENCE_TRAINING_CONTAINER_SAS_URL",
                           "DOC_INTELLIGENCE_CLASSIFIER_CONTAINER_SAS_URL", "DOC_INTELLIGENCE_CLASSIFIER_DOC_TYPES")
    credential = AzureKeyCredential(settings["DOC_INTELLIGENCE_API_KEY"])
    source_administration_client = DocumentIntelligenceAdministrationClient(
        settings["DOC_INTELLIGENCE_ENDPOINT"], credential)
    document_intelligence_client = DocumentIntelligenceClient(settings["DOC_INTELLIGENCE_ENDPOINT"], credential)
    # Resource ĐÍCH để copy (DR sang region khác / dev -> prod). Không đặt -> copy vào chính resource nguồn.
    target_administration_client = DocumentIntelligenceAdministrationClient(
        os.getenv("DOC_INTELLIGENCE_TARGET_ENDPOINT") or settings["DOC_INTELLIGENCE_ENDPOINT"],
        AzureKeyCredential(os.getenv("DOC_INTELLIGENCE_TARGET_API_KEY") or settings["DOC_INTELLIGENCE_API_KEY"]),
    )
    document_type_names = [name.strip() for name in settings["DOC_INTELLIGENCE_CLASSIFIER_DOC_TYPES"].split(",")]
    test_file_path = os.getenv("DOC_INTELLIGENCE_TEST_FILE", os.path.join("assets", "sample_invoice.pdf"))
    suffix = uuid.uuid4().hex[:8]
    extraction_model_id = f"ai103-adv07-extract-{suffix}"
    classifier_id = f"ai103-adv07-classifier-{suffix}"
    composed_model_id = f"ai103-adv07-composed-{suffix}"
    copied_model_id = f"ai103-adv07-copied-{suffix}"
    created_models, created_classifiers, target_models = [], [], []

    try:
        # 1) Model trích xuất (template cho nhanh) cho docType ĐẦU TIÊN
        print(f"Build template model {extraction_model_id} ...")
        source_administration_client.begin_build_document_model(BuildDocumentModelRequest(
            model_id=extraction_model_id, build_mode=DocumentBuildMode.TEMPLATE,
            azure_blob_source=AzureBlobContentSource(
                container_url=settings["DOC_INTELLIGENCE_TRAINING_CONTAINER_SAS_URL"],
                prefix=os.getenv("DOC_INTELLIGENCE_TRAINING_PREFIX") or None),
        )).result()
        created_models.append(extraction_model_id)

        # 2) Classifier (>= 2 docType)
        print(f"Build classifier {classifier_id} ...")
        source_administration_client.begin_build_classifier(BuildDocumentClassifierRequest(
            classifier_id=classifier_id,
            doc_types={name: ClassifierDocumentTypeDetails(azure_blob_source=AzureBlobContentSource(
                container_url=settings["DOC_INTELLIGENCE_CLASSIFIER_CONTAINER_SAS_URL"], prefix=f"{name}/"))
                for name in document_type_names},
        )).result()
        created_classifiers.append(classifier_id)

        # 3) Compose: chỉ MAP docType đầu tiên -> model trích xuất. docType KHÔNG map = bị BỎ QUA
        #    (cách "lọc" loại tài liệu không cần xử lý, vd trang bìa/fax cover).
        routed_document_type = document_type_names[0]
        print(f"Compose {composed_model_id}: '{routed_document_type}' -> {extraction_model_id}")
        source_administration_client.begin_compose_model(ComposeDocumentModelRequest(
            model_id=composed_model_id,
            description="Lab ADV-07 composed",
            classifier_id=classifier_id,                 # v4.0: BẮT BUỘC (tiền nhiệm: classify ngầm)
            split=SplitMode.AUTO,                        # file gộp nhiều tài liệu -> tự tách
            doc_types={
                routed_document_type: DocumentTypeDetails(
                    model_id=extraction_model_id,        # model dùng cho docType này
                    confidence_threshold=0.7,            # classify < 0.7 -> KHÔNG trích xuất (tránh route sai)
                    features=[DocumentAnalysisFeature.BARCODES],   # add-on riêng cho docType này
                    query_fields=None,                   # vd ["PONumber"] + features QUERY_FIELDS
                    max_documents_to_analyze=10,         # tối đa 10 tài liệu loại này/file (mặc định: tất cả)
                ),
            },
            tags={"lab": "adv07"},
        )).result()
        created_models.append(composed_model_id)

        with open(test_file_path, "rb") as test_file:
            result = document_intelligence_client.begin_analyze_document(composed_model_id, body=test_file).result()
        for document in result.documents or []:
            # docType trả về dạng "<composedModelId>:<docType>" hoặc docType -> biết đã route vào đâu
            print(f"  docType={document.doc_type} confidence={document.confidence}"
                  f" fields={list((document.fields or {}).keys())}")

        # 4) Copy model sang resource đích — 2 bước:
        #    (a) ĐÍCH cấp authorization (chứa access_token, target_model_id, hết hạn sau ~ vài giờ)
        #    (b) NGUỒN gọi begin_copy_model_to(model nguồn, authorization)
        print(f"\nCopy {extraction_model_id} -> {copied_model_id}")
        authorization = target_administration_client.authorize_model_copy(AuthorizeCopyRequest(
            model_id=copied_model_id, description="Bản copy lab ADV-07", tags={"lab": "adv07"}))
        print(f"  target_resource_region={authorization.target_resource_region}"
              f" expires={authorization.expiration_date_time}")
        copied_details = source_administration_client.begin_copy_model_to(extraction_model_id, authorization).result()
        target_models.append(copied_details.model_id)
        print(f"  copied model_id={copied_details.model_id}")
        # Classifier copy tương tự: authorize_classifier_copy + begin_copy_classifier_to.
    finally:
        # Dọn dẹp — composed trước, rồi component; classifier sau cùng.
        for model_id in reversed(created_models):
            source_administration_client.delete_model(model_id)
            print(f"Đã xoá model: {model_id}")
        for model_id in target_models:
            target_administration_client.delete_model(model_id)
            print(f"Đã xoá model ở resource đích: {model_id}")
        for created_classifier_id in created_classifiers:
            source_administration_client.delete_classifier(created_classifier_id)
            print(f"Đã xoá classifier: {created_classifier_id}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 08_information_extraction/advanced_labs/07_di_compose_and_copy_models.py
# Build template model ai103-adv07-extract-458af64a ...
# Build classifier ai103-adv07-classifier-458af64a ...
# Compose ai103-adv07-composed-458af64a: 'invoice' -> ai103-adv07-extract-458af64a
#   docType=invoice confidence=0.94 fields=['InvoiceNumber', 'VendorName', 'Total']
#
# Copy ai103-adv07-extract-458af64a -> ai103-adv07-copied-458af64a
#   target_resource_region=swedencentral expires=2026-12-04 02:10:00+00:00
#   copied model_id=ai103-adv07-copied-458af64a
# Đã xoá model: ai103-adv07-composed-458af64a
# Đã xoá model: ai103-adv07-extract-458af64a
# Đã xoá model ở resource đích: ai103-adv07-copied-458af64a
# Đã xoá classifier: ai103-adv07-classifier-458af64a
#
# ── Đọc output ──
# - Giả sử DOC_TYPES=invoice,receipt. Chỉ 'invoice' được map sang model; 'receipt' sẽ bị bỏ qua.
# - Composed model trả docType (đã route vào đâu) kèm field của model con.
# - Copy: resource ĐÍCH cấp authorization trước (có region và hạn dùng), rồi NGUỒN mới copy.
# - Vùng swedencentral và ngày giờ là ví dụ. Cuối lab xóa hết tài nguyên tạm.

# ── HƯỚNG DẪN STORAGE (làm trên portal.azure.com) ────────
# Cần 2 container: một cho form đã gán nhãn (xem lab ADV-05), một cho classifier (xem lab ADV-06).
#
# A. Tạo storage account (bỏ qua nếu đã có)
#   1. Vào portal.azure.com → tìm "Storage accounts" → Create.
#   2. Subscription, Resource group: chọn cùng resource group với service của lab này.
#   3. Storage account name: 3-24 ký tự, chỉ chữ thường và số, không trùng với ai trên thế giới.
#   4. Region: gần Document Intelligence resource.
#   5. Primary service: Azure Blob Storage or Azure Data Lake Storage Gen 2.
#   6. Performance: Standard.
#   7. Redundancy: Locally-redundant storage (LRS): rẻ nhất, đủ để học.
#   8. Review + create → Create.
#
# B. Tạo container (giống "thư mục gốc" chứa file)
#   1. Mở storage account → Storage browser → Blob containers → + Container (hoặc Data storage → Containers).
#   2. Tên: tên tuỳ bạn, ví dụ sampleforms.
#   3. Anonymous access level: Private (no anonymous access).
#   4. Upload các form mẫu. Bộ mẫu có sẵn của Microsoft (thư mục sample-forms):
#      https://github.com/MicrosoftLearning/mslearn-ai-information-extraction/tree/main/Labfiles/03-document-intelligence/custom
#   5. Muốn tự gán nhãn: Document Intelligence Studio → Custom extraction model → Create a project
#      → chọn storage account + container này. Cần ít nhất 5 mẫu đã gán nhãn.
#   6. Container thứ hai cho classifier: mỗi loại một thư mục, ví dụ invoice/..., receipt/...
#
# C. Tạo SAS URL (đường link có quyền tạm thời, có hạn dùng)
#   1. Mở storage account → Containers → chọn container → Generate SAS.
#   2. Signing method: User delegation key (an toàn hơn Account key).
#      Cách này cần tài khoản của bạn có role "Storage Blob Data Contributor".
#   3. Permissions: Read, Write, Delete, List (theo Microsoft Learn).
#   4. Expiry: đặt ngày hết hạn. Hết hạn thì lab báo lỗi 403, phải tạo lại.
#   5. Generate SAS token and URL → copy "Blob SAS URL" ngay, vì chỉ hiện một lần.
#   6. Làm cho cả 2 container, rồi ghi vào .env:
#      DOC_INTELLIGENCE_TRAINING_CONTAINER_SAS_URL=<SAS URL container 1>
#      DOC_INTELLIGENCE_CLASSIFIER_CONTAINER_SAS_URL=<SAS URL container 2>
#
# Lưu ý thi: storage account bị chặn bởi firewall hoặc VNet thì SAS KHÔNG dùng được.
# Khi đó phải dùng managed identity của Document Intelligence.
# Script của bài tập Microsoft mở container cho mọi người đọc. Không cần làm vậy: Private + SAS là đủ.
#
# Dọn dẹp: xoá storage account (hoặc cả resource group học tập) khi xong để khỏi tốn tiền.
#
# Tham khảo:
#   - https://microsoftlearning.github.io/mslearn-ai-information-extraction/Instructions/Exercises/03-document-intelligence.html
#   - https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/authentication/create-sas-tokens
