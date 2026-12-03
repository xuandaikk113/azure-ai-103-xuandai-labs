"""
====================================================================
LAB 08/ADV-12 · COMBO Document Intelligence cho RAG: layout + markdown + ocrHighResolution + keyValuePairs
                + languages + queryFields  ->  chunk theo heading kèm metadata
--------------------------------------------------------------------
Mục tiêu      : 1 lần gọi begin_analyze_document bật NHIỀU option cùng lúc như pipeline ingest thật:
                markdown để chunk theo heading, KVP + queryFields làm metadata filter, languages để gắn
                ngôn ngữ chunk; in ra danh sách chunk JSON sẵn sàng đẩy vào Azure AI Search.
Dịch vụ       : Azure AI Document Intelligence v4.0 (API 2024-11-30)
Biến .env     : DOC_INTELLIGENCE_ENDPOINT, DOC_INTELLIGENCE_API_KEY
SDK tiền nhiệm: Form Recognizer -> azure-ai-documentintelligence. (Trong Azure AI Search, skill tương đương
                là DocumentIntelligenceLayoutSkill — tiền nhiệm OCR skill + SplitSkill thủ công.)
Chạy          : uv run 08_information_extraction/advanced_labs/12_combo_di_layout_markdown_rag_chunks.py
Cần           : assets/sample_document.pdf
====================================================================
Tham số minh hoạ (combo): model_id=prebuilt-layout, output_content_format=markdown,
                  features=[ocrHighResolution, keyValuePairs, languages, queryFields], query_fields,
                  string_index_type=unicodeCodePoint (slicing Python đúng offset).
"""

# ── stdlib ──────────────────────────────────────────────────────
import json                     # in chunk dạng JSON
import os                       # đọc biến môi trường + ghép đường dẫn
import re                       # tách markdown theo heading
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
from azure.ai.documentintelligence.models import (
    DocumentAnalysisFeature,   # các add-on bật cùng lúc
    DocumentContentFormat,     # markdown để chunk theo heading
    StringIndexType,           # unicodeCodePoint = khớp len()/slicing của Python
)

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


def split_markdown_by_heading(markdown: str) -> list:
    """Chia markdown thành các khối bắt đầu bằng heading (#, ##, ...). Không có heading -> 1 khối."""
    # ponytail: chunk theo heading đơn giản; khối quá dài thì cần thêm cắt theo số token (vd 512) + overlap.
    blocks = re.split(r"(?m)^(?=#{1,6} )", markdown)
    return [block.strip() for block in blocks if block.strip()]


def main() -> None:
    settings = require_env("DOC_INTELLIGENCE_ENDPOINT", "DOC_INTELLIGENCE_API_KEY")
    document_intelligence_client = DocumentIntelligenceClient(
        settings["DOC_INTELLIGENCE_ENDPOINT"], AzureKeyCredential(settings["DOC_INTELLIGENCE_API_KEY"]),
    )
    with open(os.path.join("assets", "sample_document.pdf"), "rb") as document_file:
        result = document_intelligence_client.begin_analyze_document(
            "prebuilt-layout",
            body=document_file,
            output_content_format=DocumentContentFormat.MARKDOWN,    # giữ heading/bảng
            string_index_type=StringIndexType.UNICODE_CODE_POINT,    # offset khớp Python
            features=[
                DocumentAnalysisFeature.OCR_HIGH_RESOLUTION,   # add-on: chữ nhỏ trong bảng thông số
                DocumentAnalysisFeature.KEY_VALUE_PAIRS,       # miễn phí: cặp "Power: 5V" làm metadata
                DocumentAnalysisFeature.LANGUAGES,             # miễn phí: gắn ngôn ngữ cho chunk
                DocumentAnalysisFeature.QUERY_FIELDS,          # add-on: field nghiệp vụ không cần train
            ],
            query_fields=QUERY_FIELD_NAMES,
        ).result()

    # Metadata cấp tài liệu: query fields + KVP + ngôn ngữ chiếm ưu thế
    query_field_values = {}
    for document in result.documents or []:
        for field_name in QUERY_FIELD_NAMES:
            field = (document.fields or {}).get(field_name)
            query_field_values[field_name] = field.content if field else None
    key_values = {pair.key.content: pair.value.content
                  for pair in result.key_value_pairs or [] if pair.value}
    dominant_language = max(result.languages or [], key=lambda language: language.confidence, default=None)

    chunks = []
    for chunk_index, block in enumerate(split_markdown_by_heading(result.content)):
        chunks.append({
            "id": f"sample_document-{chunk_index}",
            "heading": block.splitlines()[0][:80],
            "content": block,                                  # field searchable + đem đi embedding
            "language": dominant_language.locale if dominant_language else None,
            "has_table": "<table>" in block or "|" in block,   # markdown bảng của DI dùng HTML <table>
            **query_field_values,                              # field filterable trong index
        })

    print(f"Trang={len(result.pages)} · KVP={len(key_values)} · chunk={len(chunks)}")
    print("KVP:", json.dumps(key_values, ensure_ascii=False)[:300])
    print(json.dumps(chunks, ensure_ascii=False, indent=2)[:1500])


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 08_information_extraction/advanced_labs/12_combo_di_layout_markdown_rag_chunks.py
# Trang=1 · KVP=4 · chunk=2
# KVP: {"Power": "5V / 2A USB-C", "Memory": "2 GB RAM, 16 GB storage", "Weight": "180 g", "Operating temp": "0-40 C"}
# [
#   {
#     "id": "sample_document-0",
#     "heading": "# Contoso SmartHub X1 - Technical Overview",
#     "content": "# Contoso SmartHub X1 - Technical Overview\n\nThe Contoso SmartHub X1 is a central smart-home controller connecting lights,\nsensors and cameras through a single app. It supports Wi-Fi 6, Zigbee 3.0 and Matter.\nThis document is sample data for Azure Document Intelligence layout analysis.",
#     "language": "en",
#     "has_table": false,
#     "ProductName": "Contoso SmartHub X1",
#     "PowerRating": "5V / 2A USB-C"
#   },
#   {
#     "id": "sample_document-1",
#     "heading": "## Specifications",
#     "content": "## Specifications\n\n\n<table>\n<tr>\n<th>Property</th>\n<th>Value</th>\n</tr>\n<tr>\n<td>Power</td>\n<td>5V / 2A USB-C</td>\n</tr>\n<tr>\n<td>Memory</td>\n<td>2 GB RAM, 16 GB storage</td>\n</tr>\n<tr>\n<td>Weight</td>\n<td>180 g</td>\n</tr>\n<tr>\n<td>Operating temp</td>\n<td>0-40 C</td>\n</tr>\n</table>",
#     "language": "en",
#     "has_table": true,
#     "ProductName": "Contoso SmartHub X1",
#     "PowerRating": "5V / 2A USB-C"
#   }
# ]
#
# ── Đọc output ──
# - 2 heading (# và ##) nên có 2 chunk. Chunk 2 có bảng nên has_table=true.
# - Mỗi chunk mang cùng metadata của tài liệu: language, ProductName, PowerRating. Dùng để lọc khi search.
# - Danh sách KVP và query field do model đoán, thực tế có thể ít hơn. Phép tách chunk là code Python thuần.
