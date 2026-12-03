"""
====================================================================
LAB 08/ADV-13 · COMBO Content Understanding: phân loại -> ROUTE sang prebuilt analyzer (không cần train)
--------------------------------------------------------------------
Mục tiêu      : 1 analyzer "router" (base prebuilt-document) với contentCategories trỏ tới
                prebuilt-invoice / prebuilt-idDocument / "other" (chỉ phân loại), chạy 3 biến thể:
                  A. enableSegment=false              -> phân loại CẢ FILE vào 1 category
                  B. enableSegment=true               -> service tự cắt file theo ranh giới logic
                  C. enableSegment=true + segmentPerPage=true -> mỗi trang 1 segment
                tất cả với omitContent=true (chỉ trả kết quả của analyzer con). Xoá router khi xong.
Dịch vụ       : Azure AI Content Understanding (API GA 2025-11-01, SDK 1.1.0)
Biến .env     : CONTENT_UNDERSTANDING_ENDPOINT, CONTENT_UNDERSTANDING_API_KEY
SDK tiền nhiệm: Document Intelligence: custom classifier (phải train >= 5 mẫu/loại) + composed model
                -> CU contentCategories: mô tả category bằng LỜI, route thẳng sang prebuilt.
Chạy          : uv run 08_information_extraction/advanced_labs/13_combo_cu_classify_route_to_prebuilt.py
Cần           : assets/sample_invoice.pdf, assets/sample_id.jpg; default model deployments đã cấu hình.
====================================================================
Tham số minh hoạ (combo): config.contentCategories{description, analyzerId}, enableSegment, segmentPerPage,
                  omitContent; result.contents[i].category / analyzer_id / segments.
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường + ghép đường dẫn
import sys                      # thoát chương trình khi thiếu cấu hình
import uuid                     # hậu tố ngẫu nhiên cho analyzer_id tạm

try:
    sys.stdout.reconfigure(encoding="utf-8")   # in được tiếng Việt trên Windows
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
from dotenv import load_dotenv   # python-dotenv: nạp .env vào os.environ

# ── xác thực ────────────────────────────────────────────────────
# azure-core: AzureKeyCredential (API key); keyless thì dùng DefaultAzureCredential (azure-identity).
from azure.core.credentials import AzureKeyCredential

# ── SDK Content Understanding ───────────────────────────────────
# azure-ai-contentunderstanding (tiền nhiệm: REST thủ công bằng requests).
from azure.ai.contentunderstanding import ContentUnderstandingClient

# Category: description = "prompt" để LLM quyết định; analyzerId = analyzer con xử lý tiếp.
# ⚠️ Không có category "other" thì MỌI nội dung bị ÉP vào 1 category đã liệt kê -> luôn thêm "other".
CONTENT_CATEGORIES = {
    "invoice": {"description": "Hoá đơn bán hàng: có nhà cung cấp, dòng hàng, tổng tiền",
                "analyzerId": "prebuilt-invoice"},
    "identity": {"description": "Giấy tờ tuỳ thân: CCCD, bằng lái, hộ chiếu có ảnh chân dung",
                 "analyzerId": "prebuilt-idDocument"},
    "other": {"description": "Mọi tài liệu khác"},          # không analyzerId = chỉ phân loại, không trích xuất
}

VARIANTS = {
    "A_classify_whole_file": {"enableSegment": False},
    "B_auto_segment": {"enableSegment": True},
    "C_segment_per_page": {"enableSegment": True, "segmentPerPage": True},
}

INPUT_FILES = [("sample_invoice.pdf", "application/pdf"), ("sample_id.jpg", "image/jpeg")]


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
    settings = require_env("CONTENT_UNDERSTANDING_ENDPOINT", "CONTENT_UNDERSTANDING_API_KEY")
    content_understanding_client = ContentUnderstandingClient(
        endpoint=settings["CONTENT_UNDERSTANDING_ENDPOINT"],
        credential=AzureKeyCredential(settings["CONTENT_UNDERSTANDING_API_KEY"]),
    )
    suffix = uuid.uuid4().hex[:6]

    for variant_name, segment_config in VARIANTS.items():
        analyzer_id = f"ai103_adv13_{variant_name.lower()}_{suffix}"
        router_definition = {
            "baseAnalyzerId": "prebuilt-document",
            "description": "Router hồ sơ khách hàng",
            # models của router CHỈ dùng để phân loại/cắt segment; analyzer con dùng model của riêng nó.
            "models": {"completion": "gpt-4.1", "embedding": "text-embedding-3-large"},
            "config": {
                "contentCategories": CONTENT_CATEGORIES,
                "omitContent": True,       # bỏ content gốc của router, chỉ giữ output của prebuilt con
                **segment_config,
            },
        }
        print(f"\n===== {variant_name}: {segment_config}")
        content_understanding_client.begin_create_analyzer(
            analyzer_id=analyzer_id, resource=router_definition, allow_replace=True,
        ).result()
        try:
            for file_name, mime_type in INPUT_FILES:
                with open(os.path.join("assets", file_name), "rb") as input_file:
                    result = content_understanding_client.begin_analyze_binary(
                        analyzer_id=analyzer_id, binary_input=input_file.read(), content_type=mime_type,
                    ).result()
                print(f"  -- {file_name}: {len(result.contents)} content")
                for content in result.contents:
                    field_preview = {name: field.value for name, field in list((content.fields or {}).items())[:3]}
                    # category = nhãn router gán; analyzer_id = analyzer con đã xử lý content này
                    print(f"     category={content.category} analyzer={content.analyzer_id} fields={field_preview}")
                    for segment in getattr(content, "segments", None) or []:
                        print(f"     segment {segment.segment_id}: {segment.category}"
                              f" trang {segment.start_page_number}-{segment.end_page_number}")
        except Exception as exc:
            print(f"  [LỖI] {exc}")
        finally:
            content_understanding_client.delete_analyzer(analyzer_id=analyzer_id)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 08_information_extraction/advanced_labs/13_combo_cu_classify_route_to_prebuilt.py
#
# ===== A_classify_whole_file: {'enableSegment': False}
#   -- sample_invoice.pdf: 1 content
#      category=invoice analyzer=prebuilt-invoice fields={'CustomerName': 'Fabrikam Inc.', 'InvoiceDate': datetime.date(2026, 11, 20), 'InvoiceId': 'INV-2026-0042'}
#   -- sample_id.jpg: 1 content
#      category=identity analyzer=prebuilt-idDocument fields={'DocumentNumber': 'DEMO-0123456789', 'FirstName': 'VAN AN', 'LastName': 'NGUYEN'}
#
# ===== B_auto_segment: {'enableSegment': True}
#   -- sample_invoice.pdf: 1 content
#      category=invoice analyzer=prebuilt-invoice fields={'CustomerName': 'Fabrikam Inc.', 'InvoiceDate': datetime.date(2026, 11, 20), 'InvoiceId': 'INV-2026-0042'}
#   -- sample_id.jpg: 1 content
#      category=identity analyzer=prebuilt-idDocument fields={'DocumentNumber': 'DEMO-0123456789', 'FirstName': 'VAN AN', 'LastName': 'NGUYEN'}
#
# ===== C_segment_per_page: {'enableSegment': True, 'segmentPerPage': True}
#   -- sample_invoice.pdf: 1 content
#      category=invoice analyzer=prebuilt-invoice fields={'CustomerName': 'Fabrikam Inc.', 'InvoiceDate': datetime.date(2026, 11, 20), 'InvoiceId': 'INV-2026-0042'}
#   -- sample_id.jpg: 1 content
#      category=identity analyzer=prebuilt-idDocument fields={'DocumentNumber': 'DEMO-0123456789', 'FirstName': 'VAN AN', 'LastName': 'NGUYEN'}
#
# ── Đọc output ──
# - category là nhãn router chọn; analyzer là model con đã trích xuất field.
# - omitContent=True bỏ content gốc, mà segments nằm ở content gốc. Vì vậy không thấy dòng 'segment'.
# - Hai file đều 1 trang nên 3 biến thể giống nhau. File gộp nhiều trang: B tách theo tài liệu, C tách mỗi trang 1 phần.
# - Tài liệu rơi vào 'other' sẽ không có kết quả trích xuất (không có analyzerId).
