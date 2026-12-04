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

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Phân tích tài liệu bằng prebuilt analyzer trên Content Understanding Studio.
#
# Trước tiên: Content Understanding Studio — nhớ chọn "try the new Content Understanding experience"
# để có đa phương thức. Foundry portal chỉ có vài prebuilt; custom analyzer làm ở Studio. Model mặc
# định: gpt-4.1 retire 10/2026 → chuyển gpt-5.2.
#
# Mục tiêu: Dùng prebuilt analyzer để trích nội dung tài liệu ra schema/markdown sạch cho RAG/agent.
#
# Chuẩn bị:
#   - Foundry/CU resource + default model (vd gpt-5.2).
#   - File tài liệu.
#
# Các bước trên Portal:
#   1. Mở Studio
#      Content Understanding Studio → chọn 'try the new Content Understanding experience'.
#   2. Tạo project
#      Create project → đặt tên → upload sample data.
#   3. Chọn prebuilt analyzer
#      Chọn analyzer tài liệu có sẵn (document) → phân tích file.
#   4. Xem kết quả
#      Xem fields + markdown output; lấy được code/API.
#
# Nghiệm thu: Kết quả trích đúng field/markdown của tài liệu.
#
# Lưu ý thi: CU thống nhất doc/audio/video/image. Foundry portal chỉ có vài prebuilt; custom → CU
# Studio.
#
# Tham khảo:
#   - Content Understanding Studio quickstart
#     https://learn.microsoft.com/azure/ai-services/content-understanding/quickstart/content-understanding-studio

# ── HƯỚNG DẪN STORAGE (làm trên portal.azure.com) ────────
# Dùng để có URL cho Content Understanding tải file về.
#
# A. Tạo storage account (bỏ qua nếu đã có)
#   1. Vào portal.azure.com → tìm "Storage accounts" → Create.
#   2. Subscription, Resource group: chọn cùng resource group với service của lab này.
#   3. Storage account name: 3-24 ký tự, chỉ chữ thường và số, không trùng với ai trên thế giới.
#   4. Region: cùng region với service sẽ đọc file.
#   5. Primary service: Azure Blob Storage or Azure Data Lake Storage Gen 2.
#   6. Performance: Standard.
#   7. Redundancy: Locally-redundant storage (LRS): rẻ nhất, đủ để học.
#   8. Review + create → Create.
#
# B. Tạo container (giống "thư mục gốc" chứa file)
#   1. Mở storage account → Storage browser → Blob containers → + Container (hoặc Data storage → Containers).
#   2. Tên: documents.
#   3. Anonymous access level: Private (no anonymous access).
#   4. Upload assets/sample_document.pdf.
#
# C. Tạo SAS URL (đường link có quyền tạm thời, có hạn dùng)
#   1. Mở storage account → Containers → chọn container → chọn FILE vừa tải → Generate SAS.
#   2. Signing method: User delegation key (an toàn hơn Account key).
#      Cách này cần tài khoản của bạn có role "Storage Blob Data Contributor".
#   3. Permissions: Read.
#   4. Expiry: đặt ngày hết hạn. Hết hạn thì lab báo lỗi 403, phải tạo lại.
#   5. Generate SAS token and URL → copy "Blob SAS URL" ngay, vì chỉ hiện một lần.
#   6. Ghi vào .env:
#      CU_DOCUMENT_URL=<SAS URL của file>
#
# BẪY: phải là SAS của FILE (link có tên file), không phải SAS của container.
#
# Dọn dẹp: xoá storage account (hoặc cả resource group học tập) khi xong để khỏi tốn tiền.
#
# Tham khảo:
#   - https://learn.microsoft.com/en-us/azure/storage/common/storage-sas-overview
