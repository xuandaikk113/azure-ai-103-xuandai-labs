"""
====================================================================
LAB 08/ADV-09 · Content Understanding: config của analyzer TÀI LIỆU — chạy từng biến thể
--------------------------------------------------------------------
Mục tiêu      : tạo nhiều custom analyzer TẠM (base = prebuilt-document) chỉ khác nhau ở `config`,
                chạy cùng 1 PDF để thấy tác dụng của: returnDetails, enableOcr, enableLayout, enableFormula,
                tableFormat (html|markdown), enableFigureDescription, enableFigureAnalysis,
                chartFormat (chartJs|markdown), annotationFormat (none|markdown); xoá analyzer khi xong.
Dịch vụ       : Azure AI Content Understanding (API GA 2025-11-01, SDK 1.1.0)
Biến .env     : CONTENT_UNDERSTANDING_ENDPOINT, CONTENT_UNDERSTANDING_API_KEY
SDK tiền nhiệm: REST thủ công -> azure-ai-contentunderstanding (ContentAnalyzer / ContentAnalyzerConfig).
Chạy          : uv run 08_information_extraction/advanced_labs/09_cu_document_analyzer_config_options.py
Cần           : assets/sample_document.pdf; default model deployments đã cấu hình (figure description cần LLM).
====================================================================
Tham số minh hoạ: begin_create_analyzer(analyzer_id, resource, allow_replace), ContentAnalyzer(base_analyzer_id,
                  description, config, models, tags), ContentAnalyzerConfig (mọi option tài liệu),
                  TableFormat, ChartFormat, AnnotationFormat, get_analyzer, delete_analyzer.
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
from azure.ai.contentunderstanding.models import (
    AnnotationFormat,         # none | markdown — cách chèn highlight/gạch chân/ghi chú vào markdown
    ChartFormat,              # chartJs | markdown — cách biểu diễn biểu đồ trong markdown
    ContentAnalyzer,          # định nghĩa analyzer (typed model; dùng dict cũng được)
    ContentAnalyzerConfig,    # các option xử lý
    TableFormat,              # html | markdown — cách biểu diễn BẢNG trong markdown
)

# Model (TÊN model trong catalog, KHÔNG phải tên deployment) — service map sang deployment qua defaults.
ANALYZER_MODELS = {"completion": "gpt-4.1", "embedding": "text-embedding-3-large"}

# Mỗi biến thể: (tên, tình huống, config)
CONFIG_VARIANTS = [
    ("text_only", "Chỉ cần chữ để full-text search, rẻ & nhanh nhất",
     ContentAnalyzerConfig(enable_ocr=True, enable_layout=False, return_details=False)),
    ("layout_html_tables", "Bảng phức tạp (merge cell) cần giữ nguyên cấu trúc để render web",
     ContentAnalyzerConfig(enable_layout=True, table_format=TableFormat.HTML, return_details=True)),
    ("layout_markdown_tables", "Bảng đơn giản đưa vào LLM/RAG, tiết kiệm token",
     ContentAnalyzerConfig(enable_layout=True, table_format=TableFormat.MARKDOWN, return_details=True)),
    ("formula", "Tài liệu khoa học/kỹ thuật: công thức -> LaTeX",
     ContentAnalyzerConfig(enable_layout=True, enable_formula=True, return_details=True)),
    ("figures_chartjs", "Báo cáo tài chính có biểu đồ: mô tả hình + dữ liệu biểu đồ dạng Chart.js",
     ContentAnalyzerConfig(enable_layout=True, enable_figure_description=True, enable_figure_analysis=True,
                           chart_format=ChartFormat.CHART_JS, return_details=True)),
    ("figures_markdown", "Như trên nhưng biểu đồ thành bảng markdown (LLM đọc dễ hơn)",
     ContentAnalyzerConfig(enable_layout=True, enable_figure_analysis=True,
                           chart_format=ChartFormat.MARKDOWN, return_details=True)),
    ("annotations_none", "Bỏ highlight/ghi chú của người review khỏi markdown (bản sạch)",
     ContentAnalyzerConfig(enable_layout=True, annotation_format=AnnotationFormat.NONE, return_details=True)),
    ("annotations_markdown", "Giữ highlight/gạch xoá/comment trong PDF (rà soát hợp đồng đã redline)",
     ContentAnalyzerConfig(enable_layout=True, annotation_format=AnnotationFormat.MARKDOWN, return_details=True)),
]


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
    with open(os.path.join("assets", "sample_document.pdf"), "rb") as document_file:
        document_bytes = document_file.read()

    print("Enum TableFormat:", [item.value for item in TableFormat],
          "| ChartFormat:", [item.value for item in ChartFormat],
          "| AnnotationFormat:", [item.value for item in AnnotationFormat])

    # Xem config MẶC ĐỊNH mà base analyzer đang dùng (custom analyzer KẾ THỪA rồi override).
    base_analyzer = content_understanding_client.get_analyzer(analyzer_id="prebuilt-document")
    print("Config mặc định của prebuilt-document:", dict(base_analyzer.config or {}))

    suffix = uuid.uuid4().hex[:6]
    for variant_name, scenario, config in CONFIG_VARIANTS:
        analyzer_id = f"ai103_adv09_{variant_name}_{suffix}"   # chỉ chữ/số/dấu chấm/gạch dưới
        print(f"\n== {variant_name} · {scenario}")
        analyzer_definition = ContentAnalyzer(
            base_analyzer_id="prebuilt-document",   # chỉ được kế thừa từ 4 base: document/image/audio/video
            description=f"Lab ADV-09 {variant_name}",
            config=config,
            models=ANALYZER_MODELS,
            tags={"lab": "adv09"},
        )
        try:
            # allow_replace=True: chạy lại lab không lỗi "analyzer đã tồn tại".
            content_understanding_client.begin_create_analyzer(
                analyzer_id=analyzer_id, resource=analyzer_definition, allow_replace=True,
            ).result()
            content = content_understanding_client.begin_analyze_binary(
                analyzer_id=analyzer_id, binary_input=document_bytes,
            ).result().contents[0]
            # paragraphs/tables/figures/sections chỉ có khi returnDetails=true (+ enableLayout cho tables/figures).
            print(f"  paragraphs={len(getattr(content, 'paragraphs', None) or [])}"
                  f" tables={len(getattr(content, 'tables', None) or [])}"
                  f" figures={len(getattr(content, 'figures', None) or [])}"
                  f" sections={len(getattr(content, 'sections', None) or [])}")
            print("  markdown:", (content.markdown or "")[:200].replace("\n", " ⏎ "))
        except Exception as exc:
            print(f"  [LỖI] {exc}")
        finally:
            try:
                content_understanding_client.delete_analyzer(analyzer_id=analyzer_id)   # dọn dẹp
            except Exception:
                pass                         # tạo thất bại thì không có gì để xoá


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 08_information_extraction/advanced_labs/09_cu_document_analyzer_config_options.py
# Enum TableFormat: ['html', 'markdown'] | ChartFormat: ['chartJs', 'markdown'] | AnnotationFormat: ['none', 'markdown']
# Config mặc định của prebuilt-document: {'returnDetails': True, 'enableOcr': True, 'enableLayout': True, 'enableFormula': True, 'enableBarcode': True, 'tableFormat': 'html', 'chartFormat': 'chartJs', 'enableFigureDescription': False, 'enableFigureAnalysis': False, 'annotationFormat': 'markdown', 'estimateFieldSourceAndConfidence': False}
#
# == text_only · Chỉ cần chữ để full-text search, rẻ & nhanh nhất
#   paragraphs=0 tables=0 figures=0 sections=0
#   markdown: Contoso SmartHub X1 - Technical Overview ⏎  ⏎ The Contoso SmartHub X1 is a central smart-home controller connecting lights, ⏎  ⏎ sensors and cameras through a single app. It supports Wi-Fi 6, Zigbee 3.0 and M
#
# == layout_html_tables · Bảng phức tạp (merge cell) cần giữ nguyên cấu trúc để render web
#   paragraphs=13 tables=1 figures=0 sections=2
#   markdown: # Contoso SmartHub X1 - Technical Overview ⏎  ⏎ The Contoso SmartHub X1 is a central smart-home controller connecting lights, ⏎ sensors and cameras through a single app. It supports Wi-Fi 6, Zigbee 3.0 and
#
# == layout_markdown_tables · Bảng đơn giản đưa vào LLM/RAG, tiết kiệm token
#   paragraphs=13 tables=1 figures=0 sections=2
#   markdown: # Contoso SmartHub X1 - Technical Overview ⏎  ⏎ ... (200 ký tự đầu như layout_html_tables)
#
# == formula · Tài liệu khoa học/kỹ thuật: công thức -> LaTeX
#   paragraphs=13 tables=1 figures=0 sections=2
#   markdown: # Contoso SmartHub X1 - Technical Overview ⏎  ⏎ ... (200 ký tự đầu như layout_html_tables)
#
# == figures_chartjs · Báo cáo tài chính có biểu đồ: mô tả hình + dữ liệu biểu đồ dạng Chart.js
#   paragraphs=13 tables=1 figures=0 sections=2
#   markdown: # Contoso SmartHub X1 - Technical Overview ⏎  ⏎ ... (200 ký tự đầu như layout_html_tables)
#
# == figures_markdown · Như trên nhưng biểu đồ thành bảng markdown (LLM đọc dễ hơn)
#   paragraphs=13 tables=1 figures=0 sections=2
#   markdown: # Contoso SmartHub X1 - Technical Overview ⏎  ⏎ ... (200 ký tự đầu như layout_html_tables)
#
# == annotations_none · Bỏ highlight/ghi chú của người review khỏi markdown (bản sạch)
#   paragraphs=13 tables=1 figures=0 sections=2
#   markdown: # Contoso SmartHub X1 - Technical Overview ⏎  ⏎ ... (200 ký tự đầu như layout_html_tables)
#
# == annotations_markdown · Giữ highlight/gạch xoá/comment trong PDF (rà soát hợp đồng đã redline)
#   paragraphs=13 tables=1 figures=0 sections=2
#   markdown: # Contoso SmartHub X1 - Technical Overview ⏎  ⏎ ... (200 ký tự đầu như layout_html_tables)
#
# ── Dữ liệu thô (rút gọn) ──
# # tableFormat=html:
# <table>
# <tr>
# <th>Property</th>
# <th>Value</th>
# </tr>
# ...
# </table>
# # tableFormat=markdown:
# | Property | Value |
# | - | - |
# | Power | 5V / 2A USB-C |
# ...
#
# ── Đọc output ──
# - text_only: enableLayout=False và returnDetails=False nên không có paragraphs/tables/sections.
# - html và markdown trông giống nhau vì lab chỉ in 200 ký tự đầu, chưa tới bảng. Khác biệt thật nằm ở phần bảng (xem Dữ liệu thô ở trên).
# - PDF mẫu không có hình, biểu đồ, công thức hay ghi chú nên các biến thể sau không khác nhau. Dùng PDF có các thứ đó mới thấy tác dụng.
# - Config mặc định lấy từ service; mỗi phiên bản có thể khác.
