"""
====================================================================
LAB 08/ADV-03 · Document Intelligence: nguồn input + pages + locale + string_index_type + output_content_format
--------------------------------------------------------------------
Mục tiêu      : chạy lần lượt MỌI giá trị của các tham số "vận hành" của begin_analyze_document
                trên cùng 1 PDF, mỗi giá trị kèm 1 tình huống thực tế.
Dịch vụ       : Azure AI Document Intelligence v4.0 (API 2024-11-30)
Biến .env     : DOC_INTELLIGENCE_ENDPOINT, DOC_INTELLIGENCE_API_KEY
                (tuỳ chọn) CU_DOCUMENT_URL — URL public/SAS của 1 PDF để thử url_source
SDK tiền nhiệm: Form Recognizer (begin_analyze_document(model, document) / begin_analyze_document_from_url)
                -> azure-ai-documentintelligence (1 hàm duy nhất, body = stream | AnalyzeDocumentRequest).
Chạy          : uv run 08_information_extraction/advanced_labs/03_di_input_pages_locale_index_format.py
Cần           : assets/sample_document.pdf
====================================================================
Tham số minh hoạ: body (IO[bytes] | AnalyzeDocumentRequest(bytes_source) | AnalyzeDocumentRequest(url_source)),
                  pages ("1", "1-3,5"), locale (None/en-US/vi-VN),
                  string_index_type (textElements | unicodeCodePoint | utf16CodeUnit),
                  output_content_format (text | markdown).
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
# azure-ai-documentintelligence (tiền nhiệm: azure-ai-formrecognizer).
from azure.ai.documentintelligence import DocumentIntelligenceClient
# AnalyzeDocumentRequest: body JSON (url_source HOẶC bytes_source — chọn 1)
# DocumentContentFormat : text | markdown;  StringIndexType: 3 cách đếm offset
from azure.ai.documentintelligence.models import (
    AnalyzeDocumentRequest,
    DocumentContentFormat,
    StringIndexType,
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


def explain_string_index_offline() -> None:
    """Minh hoạ OFFLINE vì sao offset khác nhau giữa 3 StringIndexType (không cần gọi Azure)."""
    sample_text = "Giá 5€ 👍🏽 ok"      # có emoji ghép (👍 + skin tone) = 1 ký tự hiển thị nhưng 2 code point
    utf16_length = len(sample_text.encode("utf-16-le")) // 2
    print("\n== string_index_type (offline) ==")
    print(f"  chuỗi: {sample_text!r}")
    print(f"  unicodeCodePoint = {len(sample_text)}  -> khớp len()/slicing của PYTHON (khuyên dùng cho Python)")
    print(f"  utf16CodeUnit    = {utf16_length}  -> khớp string của JavaScript/C#/Java")
    print("  textElements     = đếm 'grapheme' (ký tự người nhìn thấy) — mặc định của service, ")
    print("                     dễ LỆCH offset khi slicing trong Python nếu có emoji/dấu tổ hợp")


def main() -> None:
    settings = require_env("DOC_INTELLIGENCE_ENDPOINT", "DOC_INTELLIGENCE_API_KEY")
    document_intelligence_client = DocumentIntelligenceClient(
        settings["DOC_INTELLIGENCE_ENDPOINT"], AzureKeyCredential(settings["DOC_INTELLIGENCE_API_KEY"]),
    )
    document_path = os.path.join("assets", "sample_document.pdf")
    with open(document_path, "rb") as document_file:
        document_bytes = document_file.read()

    # ── 1) BA cách đưa input vào (body) ─────────────────────────
    print("== body / nguồn input ==")
    # 1a. Stream file (IO[bytes]) — app upload file trực tiếp (form web, file local).
    with open(document_path, "rb") as document_file:
        result = document_intelligence_client.begin_analyze_document("prebuilt-read", body=document_file).result()
    print(f"  IO[bytes] stream        -> {len(result.content)} ký tự")
    # 1b. bytes_source — đã có bytes trong RAM (vd đọc từ queue/DB); SDK tự base64.
    result = document_intelligence_client.begin_analyze_document(
        "prebuilt-read", body=AnalyzeDocumentRequest(bytes_source=document_bytes),
    ).result()
    print(f"  bytes_source            -> {len(result.content)} ký tự")
    # 1c. url_source — file đã nằm trên Blob (SAS) / web: KHÔNG phải tải về rồi upload lại.
    document_url = os.getenv("CU_DOCUMENT_URL")
    if document_url:
        result = document_intelligence_client.begin_analyze_document(
            "prebuilt-read", body=AnalyzeDocumentRequest(url_source=document_url),
        ).result()
        print(f"  url_source              -> {len(result.content)} ký tự")
    else:
        print("  url_source              -> (bỏ qua: chưa đặt CU_DOCUMENT_URL)")
    # ⚠️ url_source và bytes_source LOẠI TRỪ nhau — chỉ truyền 1.

    # ── 2) pages — chỉ phân tích (và chỉ TRẢ TIỀN) cho trang cần ─
    print("\n== pages ==")
    for pages in ("1", "1-3,5"):
        # "1-3,5": trang 1→3 và 5 (1-based). Tình huống: hợp đồng 200 trang, chỉ cần trang chữ ký cuối.
        try:
            result = document_intelligence_client.begin_analyze_document(
                "prebuilt-layout", body=document_bytes, pages=pages,
            ).result()
            print(f"  pages={pages!r:8} -> trả về trang {[page.page_number for page in result.pages]}")
        except Exception as exc:
            print(f"  pages={pages!r:8} -> lỗi: {exc}")

    # ── 3) locale — GỢI Ý ngôn ngữ cho OCR/prebuilt (không phải dịch) ─
    print("\n== locale ==")
    for locale in (None, "en-US", "vi-VN"):
        # None = tự nhận diện (mặc định, đúng cho đa số). Đặt locale khi model nhận nhầm định dạng
        # ngày/tiền (vd hoá đơn en-GB: 03/04 = 3 tháng 4) hoặc tài liệu ngắn khó đoán ngôn ngữ.
        try:
            result = document_intelligence_client.begin_analyze_document(
                "prebuilt-read", body=document_bytes, locale=locale,
            ).result()
            print(f"  locale={locale!s:6} -> dòng đầu: {result.pages[0].lines[0].content!r}")
        except Exception as exc:
            print(f"  locale={locale!s:6} -> lỗi: {exc}")

    # ── 4) string_index_type — đơn vị đếm offset của span ─────────
    explain_string_index_offline()
    for string_index_type in StringIndexType:
        result = document_intelligence_client.begin_analyze_document(
            "prebuilt-read", body=document_bytes, string_index_type=string_index_type,
        ).result()
        first_span = result.paragraphs[0].spans[0] if result.paragraphs else None
        print(f"  {string_index_type.value:16} -> result.string_index_type={result.string_index_type}"
              f" span đầu={first_span.offset if first_span else None}/{first_span.length if first_span else None}")

    # ── 5) output_content_format — dạng của result.content ────────
    print("\n== output_content_format ==")
    for content_format in DocumentContentFormat:
        # text    : mặc định; chuỗi thuần, đúng thứ tự đọc -> search full-text, NLP đơn giản.
        # markdown: giữ heading (#), bảng (|), selection mark -> chunk theo heading cho RAG / đưa vào LLM.
        # ⚠️ markdown chỉ có ở prebuilt-layout (+ prebuilt/custom dựa trên layout), KHÔNG có ở prebuilt-read.
        result = document_intelligence_client.begin_analyze_document(
            "prebuilt-layout", body=document_bytes, output_content_format=content_format,
        ).result()
        print(f"  [{content_format.value}] content_format={result.content_format}\n{result.content[:250]}\n")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 08_information_extraction/advanced_labs/03_di_input_pages_locale_index_format.py
# == body / nguồn input ==
#   IO[bytes] stream        -> 398 ký tự
#   bytes_source            -> 398 ký tự
#   url_source              -> 398 ký tự
#
# == pages ==
#   pages='1'      -> trả về trang [1]
#   pages='1-3,5'  -> lỗi: (InvalidArgument) Invalid argument.
# Code: InvalidArgument
# Message: Invalid argument.
# Inner error: {
#     "code": "InvalidParameter",
#     "message": "The parameter pages is invalid: The page range is out of bounds."
# }
#
# == locale ==
#   locale=None   -> dòng đầu: 'Contoso SmartHub X1 - Technical Overview'
#   locale=en-US  -> dòng đầu: 'Contoso SmartHub X1 - Technical Overview'
#   locale=vi-VN  -> dòng đầu: 'Contoso SmartHub X1 - Technical Overview'
#
# == string_index_type (offline) ==
#   chuỗi: 'Giá 5€ 👍🏽 ok'
#   unicodeCodePoint = 12  -> khớp len()/slicing của PYTHON (khuyên dùng cho Python)
#   utf16CodeUnit    = 14  -> khớp string của JavaScript/C#/Java
#   textElements     = đếm 'grapheme' (ký tự người nhìn thấy) — mặc định của service,
#                      dễ LỆCH offset khi slicing trong Python nếu có emoji/dấu tổ hợp
#   textElements     -> result.string_index_type=StringIndexType.TEXT_ELEMENTS span đầu=0/40
#   unicodeCodePoint -> result.string_index_type=StringIndexType.UNICODE_CODE_POINT span đầu=0/40
#   utf16CodeUnit    -> result.string_index_type=StringIndexType.UTF16_CODE_UNIT span đầu=0/40
#
# == output_content_format ==
#   [text] content_format=DocumentContentFormat.TEXT
# Contoso SmartHub X1 - Technical Overview
# The Contoso SmartHub X1 is a central smart-home controller connecting lights,
# sensors and cameras through a single app. It supports Wi-Fi 6, Zigbee 3.0 and Matter.
# This document is sample data for Azure Docume
#
#   [markdown] content_format=DocumentContentFormat.MARKDOWN
# # Contoso SmartHub X1 - Technical Overview
#
# The Contoso SmartHub X1 is a central smart-home controller connecting lights,
# sensors and cameras through a single app. It supports Wi-Fi 6, Zigbee 3.0 and Matter.
# This document is sample data for Azure Doc
#
# ── Đọc output ──
# - Phần string_index_type từ 'chuỗi:' tới 'dễ LỆCH' là offline, đã chạy thật: 12 code point nhưng 14 đơn vị UTF-16. Các phần khác minh họa.
# - Giả sử CU_DOCUMENT_URL là cùng file PDF nên cả 3 nguồn cho 398 ký tự.
# - PDF chỉ có 1 trang nên pages='1-3,5' vượt quá số trang; câu lỗi thật (hoặc kết quả chỉ trang 1) có thể khác.
# - span=offset/length. Ba kiểu ra cùng 0/40 vì dòng đầu toàn ký tự ASCII; có emoji thì mới lệch. markdown giữ '# ', text thì không.
