"""
====================================================================
LAB 08/03 · Content Understanding: prebuilt document analyzer
--------------------------------------------------------------------
Dịch vụ      : Azure AI Content Understanding (SDK GA 1.1.0)
Biến .env    : CONTENT_UNDERSTANDING_ENDPOINT, CONTENT_UNDERSTANDING_API_KEY, CU_DOCUMENT_URL
SDK tiền nhiệm: trước khi có SDK phải gọi REST thủ công bằng requests.
Chạy         : uv run 08_information_extraction/03_content_understanding_prebuilt_document_analyzer.py
Lưu ý        : CU nhận input qua URL (blob + SAS). Cần cấu hình default-model một lần (gpt-4.1,
               text-embedding-3-large) + role Cognitive Services User trước khi dùng prebuilt.
               Danh sách prebuilt analyzer đổi theo bản -> xem client.list_analyzers() để lấy ID hợp lệ.
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
from azure.core.credentials import AzureKeyCredential

# ── SDK Content Understanding ───────────────────────────────────
from azure.ai.contentunderstanding import ContentUnderstandingClient
from azure.ai.contentunderstanding.models import AnalysisInput, AnalysisResult


def require_env(*names: str) -> dict:
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        (values.__setitem__(name, value) if value else missing.append(name))
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


def main() -> None:
    cfg = require_env("CONTENT_UNDERSTANDING_ENDPOINT", "CONTENT_UNDERSTANDING_API_KEY", "CU_DOCUMENT_URL")
    client = ContentUnderstandingClient(
        endpoint=cfg["CONTENT_UNDERSTANDING_ENDPOINT"],
        credential=AzureKeyCredential(cfg["CONTENT_UNDERSTANDING_API_KEY"]),
    )
    # ── Alternative KEYLESS (Entra ID, khuyến nghị production) — thay cho AzureKeyCredential ──
    #   from azure.identity import DefaultAzureCredential
    #   client = ContentUnderstandingClient(
    #       endpoint=cfg["CONTENT_UNDERSTANDING_ENDPOINT"],
    #       credential=DefaultAzureCredential(),
    #   )
    #   (keyless chạy được khi principal có đúng RBAC data-plane role cho service này —
    #    vd Cognitive Services User trên resource Content Understanding; xem lab 00/04)

    # begin_analyze: chọn analyzer prebuilt + truyền input qua URL (long-running)
    poller = client.begin_analyze(
        analyzer_id="prebuilt-documentSearch",   # ID prebuilt; xem list_analyzers() nếu không hợp lệ
        inputs=[AnalysisInput(url=cfg["CU_DOCUMENT_URL"])],
    )
    result: AnalysisResult = poller.result()

    # result.contents[0]: nội dung đã trích; .markdown là biểu diễn sạch cho RAG/agent
    content = result.contents[0]
    markdown = getattr(content, "markdown", None) or ""
    print("Markdown:\n", markdown[:500])


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 08_information_extraction/03_content_understanding_prebuilt_document_analyzer.py
# Markdown:
#  # Contoso SmartHub X1 - Technical Overview
#
# The Contoso SmartHub X1 is a central smart-home controller connecting lights,
# sensors and cameras through a single app. It supports Wi-Fi 6, Zigbee 3.0 and Matter.
# This document is sample data for Azure Document Intelligence layout analysis.
#
#
# ## Specifications
#
#
# <table>
# <tr>
# <th>Property</th>
# <th>Value</th>
# </tr>
# <tr>
# <td>Power</td>
# <td>5V / 2A USB-C</td>
# </tr>
# <tr>
# <td>Memory</td>
# <td>2 GB RAM, 16 GB storage</td>
# </tr>
# <tr>
# <td>Weight</td>
# <td>180 g<
#
# ── Đọc output ──
# - Giả sử CU_DOCUMENT_URL trỏ tới bản sao của assets/sample_document.pdf.
# - Markdown có # heading và bảng HTML: dùng được ngay cho RAG. Bị cắt ở 500 ký tự do [:500].
# - prebuilt-documentSearch còn sinh field Summary (cần LLM), nhưng lab này không in.
