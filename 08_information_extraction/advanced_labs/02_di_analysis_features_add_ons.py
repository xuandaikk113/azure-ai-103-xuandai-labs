"""
====================================================================
LAB 08/ADV-02 · Document Intelligence: features (add-on capabilities) — chạy TỪNG giá trị
--------------------------------------------------------------------
Mục tiêu      : bật lần lượt 7 giá trị DocumentAnalysisFeature trên cùng 1 PDF với prebuilt-layout,
                in đúng phần kết quả mà feature đó sinh ra + tình huống thực tế + có tốn thêm tiền không.
Dịch vụ       : Azure AI Document Intelligence v4.0 (API 2024-11-30)
Biến .env     : DOC_INTELLIGENCE_ENDPOINT, DOC_INTELLIGENCE_API_KEY
SDK tiền nhiệm: Form Recognizer (azure-ai-formrecognizer, AnalysisFeature) -> azure-ai-documentintelligence
                (DocumentAnalysisFeature).
Chạy          : uv run 08_information_extraction/advanced_labs/02_di_analysis_features_add_ons.py
Cần           : assets/sample_document.pdf
====================================================================
Tham số minh hoạ: features = ocrHighResolution | languages | barcodes | formulas | keyValuePairs
                  | styleFont | queryFields (+ query_fields bắt buộc đi kèm queryFields).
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
# DocumentAnalysisFeature: enum 7 add-on; AnalyzeResult: kết quả phân tích.
from azure.ai.documentintelligence.models import AnalyzeResult, DocumentAnalysisFeature

# Mỗi feature -> (tình huống thực tế, chi phí). "Add-on" = tính THÊM tiền mỗi trang.
FEATURE_SCENARIOS = {
    DocumentAnalysisFeature.OCR_HIGH_RESOLUTION: ("Bản vẽ kỹ thuật/bản đồ khổ lớn, chữ rất nhỏ", "Add-on (tốn thêm)"),
    DocumentAnalysisFeature.LANGUAGES: ("Hồ sơ đa ngôn ngữ, cần biết đoạn nào tiếng gì để route dịch", "Miễn phí"),
    DocumentAnalysisFeature.BARCODES: ("Nhãn vận chuyển, phiếu kho có QR/Code128", "Miễn phí"),
    DocumentAnalysisFeature.FORMULAS: ("Bài báo khoa học, đề thi toán -> LaTeX", "Add-on (tốn thêm)"),
    DocumentAnalysisFeature.KEY_VALUE_PAIRS: ("Form chung chưa có prebuilt (thay prebuilt-document cũ)", "Miễn phí"),
    DocumentAnalysisFeature.STYLE_FONT: ("Phát hiện chữ in đậm/nghiêng/màu, chữ viết tay vs in", "Add-on (tốn thêm)"),
    DocumentAnalysisFeature.QUERY_FIELDS: ("Thêm vài field lẻ mà KHÔNG cần train custom model", "Add-on (giá riêng)"),
}

# Các field muốn "hỏi thêm" (queryFields) — tên field tự đặt, model tự tìm giá trị.
QUERY_FIELD_NAMES = ["ProductName", "PowerRating"]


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


def print_feature_output(feature: DocumentAnalysisFeature, result: AnalyzeResult) -> None:
    """Mỗi feature đổ dữ liệu vào MỘT chỗ khác nhau trong AnalyzeResult — in đúng chỗ đó."""
    pages = result.pages or []
    if feature == DocumentAnalysisFeature.OCR_HIGH_RESOLUTION:
        # Không thêm thuộc tính mới — chỉ OCR chính xác hơn (số từ/độ tin cậy có thể khác).
        words = [word for page in pages for word in page.words or []]
        average_confidence = sum(word.confidence for word in words) / max(len(words), 1)
        print(f"    words={len(words)} average_confidence={average_confidence:.3f}")
    elif feature == DocumentAnalysisFeature.LANGUAGES:
        for language in result.languages or []:               # result.languages[]
            print(f"    locale={language.locale} confidence={language.confidence}")
    elif feature == DocumentAnalysisFeature.BARCODES:
        for page in pages:                                    # page.barcodes[]
            for barcode in page.barcodes or []:
                print(f"    page {page.page_number}: {barcode.kind} = {barcode.value}")
    elif feature == DocumentAnalysisFeature.FORMULAS:
        for page in pages:                                    # page.formulas[] (kind inline/display)
            for formula in page.formulas or []:
                print(f"    page {page.page_number}: [{formula.kind}] {formula.value}")
    elif feature == DocumentAnalysisFeature.KEY_VALUE_PAIRS:
        for pair in (result.key_value_pairs or [])[:8]:      # result.key_value_pairs[]
            value_text = pair.value.content if pair.value else None
            print(f"    {pair.key.content!r} -> {value_text!r} (conf={pair.confidence})")
    elif feature == DocumentAnalysisFeature.STYLE_FONT:
        for style in result.styles or []:                     # result.styles[]
            print(f"    handwritten={style.is_handwritten} font={style.similar_font_family}"
                  f" style={style.font_style} weight={style.font_weight} color={style.color}")
    elif feature == DocumentAnalysisFeature.QUERY_FIELDS:
        for document in result.documents or []:               # documents[0].fields[<tên query>]
            for field_name in QUERY_FIELD_NAMES:
                field = (document.fields or {}).get(field_name)
                print(f"    {field_name} = {field.content if field else None!r}")


def main() -> None:
    settings = require_env("DOC_INTELLIGENCE_ENDPOINT", "DOC_INTELLIGENCE_API_KEY")
    document_intelligence_client = DocumentIntelligenceClient(
        settings["DOC_INTELLIGENCE_ENDPOINT"], AzureKeyCredential(settings["DOC_INTELLIGENCE_API_KEY"]),
    )
    document_path = os.path.join("assets", "sample_document.pdf")
    with open(document_path, "rb") as document_file:
        document_bytes = document_file.read()      # đọc 1 lần, gửi lại nhiều lần

    print("Enum DocumentAnalysisFeature:", [feature.value for feature in DocumentAnalysisFeature])

    for feature, (scenario, cost) in FEATURE_SCENARIOS.items():
        print(f"\n== features=[{feature.value}] · {cost} · {scenario}")
        # ⚠️ queryFields: PHẢI vừa bật feature "queryFields" VỪA truyền query_fields=[...].
        #    Chỉ truyền query_fields mà quên feature -> service báo lỗi tham số.
        query_fields = QUERY_FIELD_NAMES if feature == DocumentAnalysisFeature.QUERY_FIELDS else None
        try:
            result = document_intelligence_client.begin_analyze_document(
                "prebuilt-layout",            # layout hỗ trợ cả 7 feature (read KHÔNG hỗ trợ keyValuePairs/queryFields)
                body=document_bytes,
                features=[feature],
                query_fields=query_fields,
            ).result()
            print_feature_output(feature, result)
        except Exception as exc:              # 1 feature lỗi (vd vùng không hỗ trợ) không làm dừng cả lab
            print(f"    [LỖI feature {feature.value}] {exc}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 08_information_extraction/advanced_labs/02_di_analysis_features_add_ons.py
# Enum DocumentAnalysisFeature: ['ocrHighResolution', 'languages', 'barcodes', 'formulas', 'keyValuePairs', 'styleFont', 'queryFields']
#
# == features=[ocrHighResolution] · Add-on (tốn thêm) · Bản vẽ kỹ thuật/bản đồ khổ lớn, chữ rất nhỏ
#     words=65 average_confidence=0.995
#
# == features=[languages] · Miễn phí · Hồ sơ đa ngôn ngữ, cần biết đoạn nào tiếng gì để route dịch
#     locale=en confidence=0.99
#
# == features=[barcodes] · Miễn phí · Nhãn vận chuyển, phiếu kho có QR/Code128
#
# == features=[formulas] · Add-on (tốn thêm) · Bài báo khoa học, đề thi toán -> LaTeX
#
# == features=[keyValuePairs] · Miễn phí · Form chung chưa có prebuilt (thay prebuilt-document cũ)
#     'Power' -> '5V / 2A USB-C' (conf=0.878)
#     'Memory' -> '2 GB RAM, 16 GB storage' (conf=0.864)
#     'Weight' -> '180 g' (conf=0.871)
#     'Operating temp' -> '0-40 C' (conf=0.812)
#
# == features=[styleFont] · Add-on (tốn thêm) · Phát hiện chữ in đậm/nghiêng/màu, chữ viết tay vs in
#     handwritten=None font=Arial, sans-serif style=None weight=None color=None
#     handwritten=None font=None style=None weight=DocumentFontWeight.BOLD color=None
#     handwritten=None font=None style=None weight=DocumentFontWeight.NORMAL color=None
#     handwritten=None font=None style=None weight=None color=#000000
#
# == features=[queryFields] · Add-on (giá riêng) · Thêm vài field lẻ mà KHÔNG cần train custom model
#     ProductName = 'Contoso SmartHub X1'
#     PowerRating = '5V / 2A USB-C'
#
# ── Đọc output ──
# - Mỗi feature ghi kết quả vào một chỗ khác nhau. barcodes và formulas trống vì PDF mẫu không có mã vạch hay công thức.
# - queryFields trả về documents[0].fields; keyValuePairs trả về result.key_value_pairs.
# - styleFont: mỗi style thường chỉ mang MỘT thuộc tính, nên các cột khác là None.
# - average_confidence là trung bình độ tin cậy từng từ (0-1).
