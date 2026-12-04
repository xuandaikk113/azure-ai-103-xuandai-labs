"""
====================================================================
LAB 07/ADV-11 · Document Translation: BATCH (blob, async/LRO) với nhiều target + glossary
                + prefix/suffix + storage_type  vs  SINGLE document (đồng bộ, không cần blob)
--------------------------------------------------------------------
Dịch vụ       : Azure AI Translator - Document Translation
Biến .env     : TRANSLATOR_DOCUMENT_ENDPOINT, TRANSLATOR_API_KEY
                (batch) DOC_TRANSLATION_SOURCE_SAS_URL, DOC_TRANSLATION_TARGET_SAS_URL, DOC_TRANSLATION_TARGET_LANGUAGE
                (tuỳ chọn) DOC_TRANSLATION_GLOSSARY_SAS_URL — SAS URL tới FILE glossary (.tsv/.csv/.xlf)
                (tuỳ chọn) TRANSLATOR_CUSTOM_CATEGORY_ID
SDK tiền nhiệm: không có SDK document trước đó (chỉ REST batch v1.0) -> azure-ai-translation-document 1.x
                -> 2.0 (thêm SingleDocumentTranslationClient + API 2024-05-01 / 2026-03-01).
Chạy          : uv run 07_vision_language_and_speech/advanced_labs/11_translator_document_batch_glossary_vs_single_document.py
====================================================================
Chọn gì?
  - 1 file nhỏ, cần kết quả NGAY trong request (upload từ app)  -> SingleDocumentTranslationClient.translate
  - Cả thư mục/nhiều file, file lớn, nhiều ngôn ngữ đích       -> DocumentTranslationClient.begin_translation (blob + SAS)
  - Text thuần (chuỗi)                                         -> Text translation (lab ADV-09/10), KHÔNG phải document.
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường, ghép đường dẫn
import sys                      # thoát chương trình khi thiếu cấu hình

# Windows: console mặc định cp1252 không in được tiếng Việt -> ép stdout sang UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp file .env vào os.environ.
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
# azure-core: AzureKeyCredential (API key). Keyless: DefaultAzureCredential + managed identity của
# Translator được cấp quyền Storage Blob Data Reader/Contributor trên container (khi đó KHÔNG cần SAS).
from azure.core.credentials import AzureKeyCredential

# ── SDK Document Translation ────────────────────────────────────
# azure-ai-translation-document 2.0:
#   DocumentTranslationClient       : batch, đọc/ghi Azure Blob, long-running.
#   SingleDocumentTranslationClient : đồng bộ, gửi file trong body, nhận file dịch trong response.
from azure.ai.translation.document import DocumentTranslationClient, SingleDocumentTranslationClient
# Models: DocumentTranslationInput (1 nguồn + nhiều target), TranslationTarget (container đích + ngôn ngữ
# + category + glossaries), TranslationGlossary (file thuật ngữ), DocumentTranslateContent (body cho single).
from azure.ai.translation.document.models import (
    DocumentTranslationInput,
    TranslationTarget,
    TranslationGlossary,
    DocumentTranslateContent,
)

OUTPUT_DIR = os.path.join("assets", "output")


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


def translate_single_document(endpoint: str, api_key: str) -> None:
    """Dịch ĐỒNG BỘ 1 file nhỏ (không cần blob). Trả về bytes file đã dịch."""
    client = SingleDocumentTranslationClient(endpoint, AzureKeyCredential(api_key))
    source_text = "Welcome to Contoso.\nYour warranty lasts 24 months.\n".encode("utf-8")
    # document = tuple (tên file, nội dung bytes, content-type). glossary (tuỳ chọn) = list tuple tương tự.
    glossary_tsv = "Contoso\tContoso\nwarranty\tchế độ bảo hành\n".encode("utf-8")
    body = DocumentTranslateContent(
        document=("welcome.txt", source_text, "text/plain"),
        glossary=[("glossary.tsv", glossary_tsv, "text/tab-separated-values")],
    )
    # Tham số: target_language (bắt buộc), source_language (bỏ = auto-detect), category (custom model),
    # deployment_name (custom/LLM), allow_fallback, translate_text_within_image (dịch chữ trong ảnh nhúng).
    translated_chunks = client.translate(body=body, target_language="vi", source_language="en")
    output_path = os.path.join(OUTPUT_DIR, "welcome_vi.txt")
    with open(output_path, "wb") as output_file:
        for chunk in translated_chunks:
            output_file.write(chunk)
    with open(output_path, encoding="utf-8") as output_file:
        print(f"  Đã lưu {output_path}:\n    " + output_file.read().replace("\n", "\n    "))


def translate_batch(endpoint: str, api_key: str) -> None:
    """Dịch HÀNG LOẠT từ container nguồn -> container đích (LRO)."""
    source_url = os.getenv("DOC_TRANSLATION_SOURCE_SAS_URL")
    target_url = os.getenv("DOC_TRANSLATION_TARGET_SAS_URL")
    target_language = os.getenv("DOC_TRANSLATION_TARGET_LANGUAGE")
    if not (source_url and target_url and target_language):
        print("  (bỏ qua batch: cần DOC_TRANSLATION_SOURCE_SAS_URL + DOC_TRANSLATION_TARGET_SAS_URL + DOC_TRANSLATION_TARGET_LANGUAGE)")
        return
    client = DocumentTranslationClient(endpoint, AzureKeyCredential(api_key))

    # Định dạng hỗ trợ -> trả lời câu "file .xyz có dịch được không?"
    document_formats = [file_format.file_format for file_format in client.get_supported_document_formats()]
    glossary_formats = [file_format.file_format for file_format in client.get_supported_glossary_formats()]
    print(f"  Định dạng document: {document_formats}\n  Định dạng glossary: {glossary_formats}")

    # Glossary: file thuật ngữ (TSV/CSV/XLIFF) nằm trên blob, SAS cần quyền READ. file_format bắt buộc.
    glossary_url = os.getenv("DOC_TRANSLATION_GLOSSARY_SAS_URL")
    glossaries = [TranslationGlossary(glossary_url=glossary_url, file_format="tsv")] if glossary_url else None
    custom_category = os.getenv("TRANSLATOR_CUSTOM_CATEGORY_ID")

    translation_input = DocumentTranslationInput(
        source_url=source_url,              # SAS container nguồn: quyền READ + LIST
        source_language="en",               # bỏ = auto-detect từng file
        storage_type="Folder",              # 'Folder' (mặc định, cả container/thư mục) | 'File' (source_url trỏ 1 blob)
        prefix="contracts/",                # chỉ dịch blob bắt đầu bằng 'contracts/' (lọc thư mục con), phân biệt hoa thường
        suffix=".docx",                     # chỉ dịch file .docx (lọc đuôi)
        targets=[
            # Mỗi target = 1 ngôn ngữ + 1 container đích (SAS quyền WRITE + LIST). Nhiều ngôn ngữ = nhiều target.
            # ⚠ Mỗi target nên trỏ container/thư mục KHÁC nhau, nếu không file trùng tên sẽ đè nhau.
            TranslationTarget(
                target_url=target_url,
                language=target_language,
                glossaries=glossaries,
                category=custom_category,   # model Custom Translator; None = 'general'
            ),
        ],
    )
    poller = client.begin_translation([translation_input])
    # Cách gọi rút gọn (1 nguồn -> 1 đích): client.begin_translation(source_url, target_url, "vi",
    #   prefix=..., suffix=..., storage_type=..., glossaries=..., category_id=..., translate_text_within_image=...)
    print(f"  Job {poller.id} đang chạy... (có thể huỷ bằng client.cancel_translation(poller.id))")
    for document_status in poller.result():
        if document_status.status == "Succeeded":
            print(f"   OK {document_status.source_document_url} -> {document_status.translated_document_url} "
                  f"({document_status.characters_charged} ký tự tính tiền)")
        else:
            print(f"   {document_status.status}: {document_status.error.message if document_status.error else ''}")
    summary = poller.details.summary   # TranslationStatus.summary: total/success/failed/total_characters_charged
    print(f"  Tổng: {summary.success}/{summary.total} thành công, {summary.failed} lỗi, "
          f"{summary.total_characters_charged} ký tự tính tiền")


def main() -> None:
    config = require_env("TRANSLATOR_DOCUMENT_ENDPOINT", "TRANSLATOR_API_KEY")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    # ⚠ Endpoint document translation = custom domain https://<tên>.cognitiveservices.azure.com/
    #   (KHÔNG phải global api.cognitive.microsofttranslator.com của text translation).
    print("== 1) SINGLE document (đồng bộ) ==")
    translate_single_document(config["TRANSLATOR_DOCUMENT_ENDPOINT"], config["TRANSLATOR_API_KEY"])
    print("\n== 2) BATCH (blob + SAS, long-running) ==")
    translate_batch(config["TRANSLATOR_DOCUMENT_ENDPOINT"], config["TRANSLATOR_API_KEY"])


if __name__ == "__main__":
    # Bắt lỗi để khi học thấy thông báo thân thiện thay vì traceback dài.
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/advanced_labs/11_translator_document_batch_glossary_vs_single_document.py
# == 1) SINGLE document (đồng bộ) ==
#   Đã lưu assets\output\welcome_vi.txt:
#     Chào mừng đến với Contoso.
#     chế độ bảo hành của bạn kéo dài 24 tháng.
#
#
# == 2) BATCH (blob + SAS, long-running) ==
#   Định dạng document: ['PlainText', 'OpenXmlWord', 'OpenXmlPresentation', 'OpenXmlSpreadsheet', 'PortableDocumentFormat', 'HtmlFile', ...]
#   Định dạng glossary: ['XLIFF', 'TSV', 'CSV', ...]
#   Job 00000000-0000-0000-0000-000000000000 đang chạy... (có thể huỷ bằng client.cancel_translation(poller.id))
#    OK https://contoso.blob.core.windows.net/source/contracts/msa.docx -> https://contoso.blob.core.windows.net/target/contracts/msa.docx (3120 ký tự tính tiền)
#    OK https://contoso.blob.core.windows.net/source/contracts/nda.docx -> https://contoso.blob.core.windows.net/target/contracts/nda.docx (1880 ký tự tính tiền)
#   Tổng: 2/2 thành công, 0 lỗi, 5000 ký tự tính tiền
#
# ── Đọc output ──
# - Mục 1 trả file ngay: assets/output/welcome_vi.txt, text UTF-8, khoảng 80 byte. Glossary ép "warranty" thành "chế độ bảo hành".
# - Mục 2 cần 3 biến DOC_TRANSLATION_* (source, target, language); thiếu thì chỉ in dòng "(bỏ qua batch: ...)".
# - Danh sách định dạng đã rút gọn bằng "..."; 2 file .docx là ví dụ. Chỉ file contracts/*.docx được dịch vì có prefix và suffix.
# - Tiền tính theo số ký tự NGUỒN: 3120 + 1880 = 5000.

# ── HƯỚNG DẪN STORAGE (làm trên portal.azure.com) ────────
# Chỉ cần cho phần BATCH. Dịch SINGLE document không cần storage.
#
# A. Tạo storage account (bỏ qua nếu đã có)
#   1. Vào portal.azure.com → tìm "Storage accounts" → Create.
#   2. Subscription, Resource group: chọn cùng resource group với service của lab này.
#   3. Storage account name: 3-24 ký tự, chỉ chữ thường và số, không trùng với ai trên thế giới.
#   4. Region: gần Translator resource.
#   5. Primary service: Azure Blob Storage or Azure Data Lake Storage Gen 2.
#   6. Performance: Standard.
#   7. Redundancy: Locally-redundant storage (LRS): rẻ nhất, đủ để học.
#   8. Review + create → Create.
#
# B. Tạo container (giống "thư mục gốc" chứa file)
#   1. Mở storage account → Storage browser → Blob containers → + Container (hoặc Data storage → Containers).
#   2. Tên: source (chứa file gốc), target (để trống, nhận file dịch).
#   3. Anonymous access level: Private (no anonymous access).
#   4. Mở container source → Upload → chọn file cần dịch vào thư mục contracts/ (lab lọc prefix "contracts/").
#
# C. Tạo SAS URL (đường link có quyền tạm thời, có hạn dùng)
#   1. Mở storage account → Containers → chọn từng container (làm 2 lần) → Generate SAS.
#   2. Signing method: User delegation key (an toàn hơn Account key).
#      Cách này cần tài khoản của bạn có role "Storage Blob Data Contributor".
#   3. Permissions: container source: Read + List. Container target: Write + List.
#   4. Expiry: đặt ngày hết hạn. Hết hạn thì lab báo lỗi 403, phải tạo lại.
#   5. Generate SAS token and URL → copy "Blob SAS URL" ngay, vì chỉ hiện một lần.
#   6. Ghi vào .env:
#      DOC_TRANSLATION_SOURCE_SAS_URL=<SAS URL của source>
#      DOC_TRANSLATION_TARGET_SAS_URL=<SAS URL của target>
#   7. (Tuỳ chọn) Glossary: tải file .tsv lên, tạo SAS quyền Read cho riêng file đó, ghi vào
#      DOC_TRANSLATION_GLOSSARY_SAS_URL.
#
# Lưu ý thi: cách không cần SAS là bật managed identity trên Translator, rồi gán cho nó role
# "Storage Blob Data Contributor" trên storage account. Khi đó dùng URL thường của container.
# BẪY THI: dịch báo lỗi quyền ở container đích → thường do SAS của target thiếu Write hoặc List.
#
# Dọn dẹp: xoá storage account (hoặc cả resource group học tập) khi xong để khỏi tốn tiền.
#
# Tham khảo:
#   - https://learn.microsoft.com/en-us/azure/ai-services/translator/document-translation/how-to-guides/create-sas-tokens
#   - https://learn.microsoft.com/en-us/azure/ai-services/translator/document-translation/how-to-guides/create-use-managed-identities
