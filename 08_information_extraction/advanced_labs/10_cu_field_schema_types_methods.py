"""
====================================================================
LAB 08/ADV-10 · Content Understanding: field schema — đủ 9 type, 3 method, enum, $ref, grounding
--------------------------------------------------------------------
Mục tiêu      : 1 custom analyzer TẠM có field dùng ĐỦ ContentFieldType (string/date/time/number/integer/
                boolean/array/object/json) và ĐỦ GenerationMethod (extract/generate/classify), kèm
                enum + enumDescriptions, examples, $ref/definitions, estimateSourceAndConfidence,
                dynamicFieldSchema; chạy trên hoá đơn mẫu, in value + confidence + source; xoá analyzer.
Dịch vụ       : Azure AI Content Understanding (API GA 2025-11-01, SDK 1.1.0)
Biến .env     : CONTENT_UNDERSTANDING_ENDPOINT, CONTENT_UNDERSTANDING_API_KEY
SDK tiền nhiệm: REST thủ công -> azure-ai-contentunderstanding. (Ở Document Intelligence, muốn field riêng
                phải gán nhãn + train custom model; CU chỉ cần MÔ TẢ field bằng ngôn ngữ tự nhiên.)
Chạy          : uv run 08_information_extraction/advanced_labs/10_cu_field_schema_types_methods.py
Cần           : assets/sample_invoice.pdf; default model deployments đã cấu hình.
====================================================================
Tham số minh hoạ: fieldSchema(name, description, fields, definitions), field(type, method, description, examples,
                  enum, enumDescriptions, items, properties, $ref, estimateSourceAndConfidence),
                  config.estimateFieldSourceAndConfidence, dynamicFieldSchema, ContentFieldType, GenerationMethod.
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
# ContentFieldType / GenerationMethod: enum để in danh sách giá trị hợp lệ.
from azure.ai.contentunderstanding.models import ContentFieldType, GenerationMethod

# Định nghĩa analyzer dạng dict (y hệt JSON REST — dễ đối chiếu tài liệu Learn).
ANALYZER_DEFINITION = {
    "baseAnalyzerId": "prebuilt-document",
    "description": "Hoá đơn bán hàng của nhà cung cấp Việt Nam",   # description = ngữ cảnh/prompt cho LLM
    "models": {"completion": "gpt-4.1", "embedding": "text-embedding-3-large"},
    "config": {
        "returnDetails": True,
        # Bật grounding cho MỌI field (field có thể override bằng estimateSourceAndConfidence riêng).
        "estimateFieldSourceAndConfidence": True,
    },
    # true = cho phép model trả THÊM field ngoài schema (khám phá dữ liệu); false = đúng schema (production).
    "dynamicFieldSchema": False,
    "fieldSchema": {
        "name": "InvoiceSchema",
        "definitions": {
            # Định nghĩa dùng lại qua "$ref" — tránh lặp schema Address cho Seller và Buyer.
            "Address": {"type": "object", "properties": {
                "Street": {"type": "string"}, "City": {"type": "string"}}},
        },
        "fields": {
            # ── method=extract: lấy NGUYÊN VĂN từ tài liệu ──
            # ⚠️ extract YÊU CẦU estimateSourceAndConfidence = true (ở field hoặc config analyzer).
            "VendorName": {"type": "string", "method": "extract", "description": "Tên bên bán",
                           "estimateSourceAndConfidence": True, "examples": ["Contoso Ltd."]},
            "InvoiceDate": {"type": "date", "method": "extract", "description": "Ngày lập hoá đơn"},
            "IssueTime": {"type": "time", "method": "extract", "description": "Giờ lập hoá đơn nếu có"},
            "TotalAmount": {"type": "number", "method": "extract", "description": "Tổng tiền phải trả"},
            "LineItemCount": {"type": "integer", "method": "generate", "description": "Số dòng hàng"},
            # ── method=generate: model SUY LUẬN/TÓM TẮT (giá trị không có sẵn nguyên văn) ──
            "IsOverOneThousand": {"type": "boolean", "method": "generate",
                                  "description": "Tổng tiền có lớn hơn 1000 không"},
            "Summary": {"type": "string", "method": "generate", "description": "Tóm tắt 1 câu tiếng Việt"},
            # ── method=classify: chọn 1 giá trị trong enum ──
            "ExpenseCategory": {"type": "string", "method": "classify",
                                "description": "Nhóm chi phí của hoá đơn",
                                "enum": ["hardware", "software", "services", "other"],
                                "enumDescriptions": {"hardware": "Thiết bị vật lý",
                                                     "software": "License/phần mềm",
                                                     "services": "Dịch vụ, nhân công",
                                                     "other": "Không thuộc nhóm nào"}},
            # ── array of object: bảng dòng hàng ──
            "LineItems": {"type": "array", "method": "generate", "description": "Các dòng hàng",
                          "items": {"type": "object", "properties": {
                              "Description": {"type": "string"}, "Quantity": {"type": "number"},
                              "Amount": {"type": "number"}}}},
            # ── object qua $ref ──
            "SellerAddress": {"$ref": "#/$defs/Address", "description": "Địa chỉ bên bán"},
            # ── json: cấu trúc tự do (không cố định schema) ──
            "ExtraMetadata": {"type": "json", "method": "generate",
                              "description": "Mọi thông tin phụ khác dạng JSON (email, ghi chú...)"},
        },
    },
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
    settings = require_env("CONTENT_UNDERSTANDING_ENDPOINT", "CONTENT_UNDERSTANDING_API_KEY")
    content_understanding_client = ContentUnderstandingClient(
        endpoint=settings["CONTENT_UNDERSTANDING_ENDPOINT"],
        credential=AzureKeyCredential(settings["CONTENT_UNDERSTANDING_API_KEY"]),
    )
    print("Enum ContentFieldType:", [item.value for item in ContentFieldType])
    print("Enum GenerationMethod:", [item.value for item in GenerationMethod])
    # Đối chiếu cú pháp $ref/definitions với schema của chính prebuilt-invoice (nguồn sự thật trên service).
    prebuilt_invoice_schema = content_understanding_client.get_analyzer(analyzer_id="prebuilt-invoice").field_schema
    print("prebuilt-invoice definitions:", list((prebuilt_invoice_schema.definitions or {}).keys())
          if prebuilt_invoice_schema else None)

    analyzer_id = f"ai103_adv10_invoice_{uuid.uuid4().hex[:6]}"
    content_understanding_client.begin_create_analyzer(
        analyzer_id=analyzer_id, resource=ANALYZER_DEFINITION, allow_replace=True,
    ).result()
    print(f"Đã tạo analyzer {analyzer_id}")
    try:
        with open(os.path.join("assets", "sample_invoice.pdf"), "rb") as invoice_file:
            result = content_understanding_client.begin_analyze_binary(
                analyzer_id=analyzer_id, binary_input=invoice_file.read(),
            ).result()
        for field_name, field in (result.contents[0].fields or {}).items():
            # field.type: kiểu thực tế; field.value: giá trị đã chuẩn hoá (SDK gom value_string/value_number...)
            # confidence + source chỉ có khi bật estimate*SourceAndConfidence.
            # source: chuỗi mã hoá vị trí, vd "D(1,x1,y1,...)" = trang 1 + polygon -> tô vàng trên UI.
            print(f"  {field_name:18} [{field.type}] = {field.value!r}"
                  f"  conf={field.confidence} source={str(field.source)[:40] if field.source else None}")
    finally:
        content_understanding_client.delete_analyzer(analyzer_id=analyzer_id)
        print("Đã xoá analyzer tạm.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")
