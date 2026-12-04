"""
====================================================================
LAB 08/ADV-05 · Document Intelligence: custom extraction model — build_mode template vs neural
--------------------------------------------------------------------
Mục tiêu      : train 2 model TẠM từ CÙNG bộ dữ liệu đã gán nhãn (template & neural), so sánh
                docType/field confidence/training_hours, rồi XOÁ cả 2 (dọn dẹp).
Dịch vụ       : Azure AI Document Intelligence v4.0 (API 2024-11-30) + Azure Blob Storage (dữ liệu train)
Biến .env     : DOC_INTELLIGENCE_ENDPOINT, DOC_INTELLIGENCE_API_KEY,
                DOC_INTELLIGENCE_TRAINING_CONTAINER_SAS_URL (container SAS quyền Read+List),
                (tuỳ chọn) DOC_INTELLIGENCE_TRAINING_PREFIX (thư mục con, vd "invoices/"),
                (tuỳ chọn) DOC_INTELLIGENCE_TEST_FILE (file để test, mặc định assets/sample_invoice.pdf)
SDK tiền nhiệm: Form Recognizer (DocumentModelAdministrationClient.begin_build_document_model(build_mode, blob_container_url))
                -> azure-ai-documentintelligence (DocumentIntelligenceAdministrationClient + BuildDocumentModelRequest).
Chạy          : uv run 08_information_extraction/advanced_labs/05_di_custom_model_template_vs_neural.py
Dữ liệu train : >= 5 tài liệu CÙNG loại, đã gán nhãn trong Document Intelligence Studio
                (mỗi file kèm <file>.labels.json + <file>.ocr.json, thư mục có fields.json).
====================================================================
Tham số minh hoạ: BuildDocumentModelRequest(model_id, description, build_mode=template|neural,
                  azure_blob_source(container_url, prefix) | azure_blob_file_list_source(container_url, file_list),
                  tags, max_training_hours, allow_overwrite), get_model, delete_model.
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường + ghép đường dẫn
import sys                      # thoát chương trình khi thiếu cấu hình
import uuid                     # sinh hậu tố ngẫu nhiên cho model_id tạm (tránh trùng)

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
    DocumentIntelligenceAdministrationClient,   # build/get/delete model
    DocumentIntelligenceClient,                 # analyze bằng model vừa build
)
from azure.ai.documentintelligence.models import (
    AzureBlobContentSource,          # nguồn train = container + prefix (lấy hết file trong thư mục)
    BuildDocumentModelRequest,       # body của begin_build_document_model
    DocumentBuildMode,               # enum template | neural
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
                           "DOC_INTELLIGENCE_TRAINING_CONTAINER_SAS_URL")
    credential = AzureKeyCredential(settings["DOC_INTELLIGENCE_API_KEY"])
    administration_client = DocumentIntelligenceAdministrationClient(settings["DOC_INTELLIGENCE_ENDPOINT"], credential)
    document_intelligence_client = DocumentIntelligenceClient(settings["DOC_INTELLIGENCE_ENDPOINT"], credential)
    training_prefix = os.getenv("DOC_INTELLIGENCE_TRAINING_PREFIX", "")
    test_file_path = os.getenv("DOC_INTELLIGENCE_TEST_FILE", os.path.join("assets", "sample_invoice.pdf"))

    print("Enum DocumentBuildMode:", [mode.value for mode in DocumentBuildMode])
    # template: form CỐ ĐỊNH bố cục (tờ khai, phiếu khảo sát in sẵn) — train nhanh (vài phút), MIỄN PHÍ train,
    #           tối đa 500 trang/50MB dữ liệu train, nhiều ngôn ngữ hơn.
    # neural  : bố cục THAY ĐỔI (hoá đơn mỗi nhà cung cấp 1 kiểu, W-2 các công ty) — deep learning, chính xác hơn
    #           trên semi-structured; train lâu hơn, 10h train miễn phí/tháng (v4.0), quá thì tính tiền theo
    #           max_training_hours; tối đa 50.000 trang/1GB. Learn khuyên: THỬ neural TRƯỚC.
    created_model_ids = []
    try:
        for build_mode in DocumentBuildMode:
            model_id = f"ai103-adv05-{build_mode.value}-{uuid.uuid4().hex[:8]}"
            build_request = BuildDocumentModelRequest(
                model_id=model_id,                          # BẮT BUỘC, duy nhất trong resource
                description=f"Lab ADV-05 {build_mode.value}",
                build_mode=build_mode,                      # BẮT BUỘC: template | neural
                azure_blob_source=AzureBlobContentSource(
                    container_url=settings["DOC_INTELLIGENCE_TRAINING_CONTAINER_SAS_URL"],
                    prefix=training_prefix or None,         # chỉ lấy file trong "thư mục" này (None = cả container)
                ),
                # Thay thế azure_blob_source: azure_blob_file_list_source=AzureBlobFileListContentSource(
                #     container_url=..., file_list="train.jsonl")  -> chọn đúng danh sách file (JSONL).
                tags={"lab": "adv05", "owner": "ai103"},    # metadata tự do
                # max_training_hours chỉ có ý nghĩa với NEURAL (mặc định 0.5h). > 10h -> tính tiền.
                max_training_hours=0.5 if build_mode == DocumentBuildMode.NEURAL else None,
                allow_overwrite=False,                      # True = ghi đè model trùng model_id (cẩn thận prod!)
            )
            print(f"\n== build_mode={build_mode.value} -> {model_id} (chờ train...) ==")
            model_details = administration_client.begin_build_document_model(build_request).result()
            created_model_ids.append(model_id)
            print(f"  build_mode={model_details.build_mode} training_hours={model_details.training_hours}"
                  f" api_version={model_details.api_version} expires={model_details.expiration_date_time}")
            for document_type_name, document_type in (model_details.doc_types or {}).items():
                # field_confidence: độ chính xác ƯỚC LƯỢNG mỗi field sau train (để quyết định có cần thêm mẫu).
                print(f"  docType={document_type_name} fields={list((document_type.field_schema or {}).keys())}")
                print(f"  field_confidence={document_type.field_confidence}")

            # Dùng model vừa build như mọi prebuilt — chỉ đổi model_id.
            with open(test_file_path, "rb") as test_file:
                result = document_intelligence_client.begin_analyze_document(model_id, body=test_file).result()
            for document in result.documents or []:
                print(f"  analyze: docType={document.doc_type} confidence={document.confidence}")
                for field_name, field in (document.fields or {}).items():
                    # ⚠️ confidence thấp (< ngưỡng, vd 0.8) -> đưa người duyệt (human-in-the-loop).
                    flag = "REVIEW" if (field.confidence or 0) < 0.8 else "ok"
                    print(f"    [{flag}] {field_name}: {field.content!r} ({field.confidence})")
    finally:
        # Dọn dẹp: xoá model tạm (custom model chiếm quota số model của resource).
        for model_id in created_model_ids:
            administration_client.delete_model(model_id)
            print(f"Đã xoá model tạm: {model_id}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 08_information_extraction/advanced_labs/05_di_custom_model_template_vs_neural.py
# Enum DocumentBuildMode: ['template', 'neural']
#
# == build_mode=template -> ai103-adv05-template-3c0842ca (chờ train...) ==
#   build_mode=DocumentBuildMode.TEMPLATE training_hours=None api_version=2024-11-30 expires=2028-12-03 02:00:00+00:00
#   docType=ai103-adv05-template-3c0842ca fields=['InvoiceNumber', 'VendorName', 'Total']
#   field_confidence={'InvoiceNumber': 0.995, 'VendorName': 0.8, 'Total': 0.9}
#   analyze: docType=ai103-adv05-template-3c0842ca confidence=0.981
#     [ok] InvoiceNumber: 'INV-2026-0042' (0.97)
#     [REVIEW] VendorName: 'Contoso Ltd.' (0.62)
#     [REVIEW] Total: '5,637,600' (0.74)
#
# == build_mode=neural -> ai103-adv05-neural-58eac082 (chờ train...) ==
#   build_mode=DocumentBuildMode.NEURAL training_hours=0.23 api_version=2024-11-30 expires=2028-12-03 02:00:00+00:00
#   docType=ai103-adv05-neural-58eac082 fields=['InvoiceNumber', 'VendorName', 'Total']
#   field_confidence={'InvoiceNumber': 0.995, 'VendorName': 0.96, 'Total': 0.97}
#   analyze: docType=ai103-adv05-neural-58eac082 confidence=0.996
#     [ok] InvoiceNumber: 'INV-2026-0042' (0.97)
#     [ok] VendorName: 'Contoso Ltd.' (0.95)
#     [ok] Total: '5,637,600' (0.89)
# Đã xoá model tạm: ai103-adv05-template-3c0842ca
# Đã xoá model tạm: ai103-adv05-neural-58eac082
#
# ── Đọc output ──
# - Giả sử dữ liệu train có 3 nhãn: InvoiceNumber, VendorName, Total. Bạn gán nhãn gì thì thấy field đó.
# - training_hours chỉ có số ở neural; template là None.
# - field_confidence là ước lượng của model sau khi train; số cuối mỗi field là điểm của file vừa phân tích. Dưới 0.8 thì lab ghi REVIEW.
# - expires: model custom có hạn dùng, hết hạn phải train lại.

# ── HƯỚNG DẪN STORAGE (làm trên portal.azure.com) ────────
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
#
# C. Tạo SAS URL (đường link có quyền tạm thời, có hạn dùng)
#   1. Mở storage account → Containers → chọn container → Generate SAS.
#   2. Signing method: User delegation key (an toàn hơn Account key).
#      Cách này cần tài khoản của bạn có role "Storage Blob Data Contributor".
#   3. Permissions: Read, Write, Delete, List (theo Microsoft Learn).
#   4. Expiry: đặt ngày hết hạn. Hết hạn thì lab báo lỗi 403, phải tạo lại.
#   5. Generate SAS token and URL → copy "Blob SAS URL" ngay, vì chỉ hiện một lần.
#   6. Ghi vào .env: DOC_INTELLIGENCE_TRAINING_CONTAINER_SAS_URL=<SAS URL>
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
