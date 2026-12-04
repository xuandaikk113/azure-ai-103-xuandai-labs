"""
====================================================================
LAB 08/04 · Content Understanding: Audio / Video (đa phương thức)
--------------------------------------------------------------------
Dịch vụ      : Azure AI Content Understanding
Biến .env    : CONTENT_UNDERSTANDING_ENDPOINT, CONTENT_UNDERSTANDING_API_KEY, CU_AUDIO_URL, CU_VIDEO_URL
SDK tiền nhiệm: REST thủ công bằng requests -> azure-ai-contentunderstanding.
Chạy         : uv run 08_information_extraction/04_content_understanding_audio_video_multimodal.py
Lưu ý        : điểm mạnh của CU là ĐA PHƯƠNG THỨC (document/audio/video/image) — khác Document
               Intelligence (chỉ document). Input qua URL; ID prebuilt xem list_analyzers() nếu không hợp lệ.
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
    cfg = require_env("CONTENT_UNDERSTANDING_ENDPOINT", "CONTENT_UNDERSTANDING_API_KEY",
                      "CU_AUDIO_URL", "CU_VIDEO_URL")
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

    # AUDIO: phiên âm + phân đoạn (cùng một API begin_analyze, chỉ đổi analyzer_id)
    audio_poller = client.begin_analyze(
        analyzer_id="prebuilt-audioSearch",
        inputs=[AnalysisInput(url=cfg["CU_AUDIO_URL"])],
    )
    audio_result: AnalysisResult = audio_poller.result()
    print("Audio markdown:\n", (getattr(audio_result.contents[0], "markdown", "") or "")[:300])

    # VIDEO: phân tích phân cảnh + tóm tắt nội dung (cùng begin_analyze, đổi analyzer_id)
    video_poller = client.begin_analyze(
        analyzer_id="prebuilt-videoSearch",
        inputs=[AnalysisInput(url=cfg["CU_VIDEO_URL"])],
    )
    video_result: AnalysisResult = video_poller.result()
    print("\nVideo markdown:\n", (getattr(video_result.contents[0], "markdown", "") or "")[:300])


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 08_information_extraction/04_content_understanding_audio_video_multimodal.py
# Audio markdown:
#  # Audio: 00:00.000 => 00:12.400
#
# Transcript
# ```
# WEBVTT
#
# 00:00.480 --> 00:03.200
# <Speaker 1>Hello, thank you for calling Contoso support.
#
# 00:03.900 --> 00:07.640
# <Speaker 2>Hi, my SmartHub X1 cannot connect to Wi-Fi.
#
# 00:08.100 --> 00:11.800
# <Speaker 1>Let me check that for you right now.
# ```
#
#
# Video markdown:
#  # Video: 00:00.000 => 00:42.520
# Width: 640
# Height: 360
#
# Transcript
# ```
# WEBVTT
#
# 00:02.480 --> 00:04.720
# <Speaker 1>Meet the Contoso SmartHub X1.
#
# 00:05.440 --> 00:08.840
# <Speaker 1>One app for your lights, sensors and cameras.
# ```
#
# Key Frames
# - 00:00.400 ![](keyFrame.400.jpg)
# - 00:01.800 ![](keyFrame
#
# ── Đọc output ──
# - Nội dung là ví dụ: file audio/video do bạn đặt trong CU_AUDIO_URL và CU_VIDEO_URL.
# - Dòng # cho loại và độ dài (phút:giây.mili giây). Lời thoại theo chuẩn WEBVTT, có <Speaker N>.
# - Video có thêm Width/Height và Key Frames; tên keyFrame.1800.jpg nghĩa là mốc 1800 ms.
# - Mỗi phần chỉ in 300 ký tự đầu nên phần video bị cắt ngang.

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Phân tích audio/video trên Content Understanding Studio.
#
# Trước tiên: Content Understanding Studio — nhớ chọn "try the new Content Understanding experience"
# để có đa phương thức. Foundry portal chỉ có vài prebuilt; custom analyzer làm ở Studio. Model mặc
# định: gpt-4.1 retire 10/2026 → chuyển gpt-5.2.
#
# Mục tiêu: Phiên âm + phân đoạn + tóm tắt audio/video — điểm mạnh đa phương thức của CU.
#
# Chuẩn bị:
#   - CU resource (new experience).
#   - File audio/video.
#
# Các bước trên Portal:
#   1. Mở Studio (new experience)
#      Content Understanding Studio → chọn trải nghiệm mới (đa phương thức).
#   2. Tạo project + upload
#      Create project → upload file audio hoặc video.
#   3. Chọn modality analyzer
#      Chọn analyzer audio/video (prebuilt) → phân tích.
#   4. Xem kết quả
#      Xem transcript + speaker/segment + tóm tắt.
#
# Nghiệm thu: Có transcript + phân đoạn cho audio/video.
#
# Lưu ý thi: CU đa phương thức (khác Document Intelligence chỉ document). Audio/video có analyzer
# riêng.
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
#   4. Upload 1 file audio và 1 file video (tạo SAS cho từng file).
#
# C. Tạo SAS URL (đường link có quyền tạm thời, có hạn dùng)
#   1. Mở storage account → Containers → chọn container → chọn FILE vừa tải → Generate SAS.
#   2. Signing method: User delegation key (an toàn hơn Account key).
#      Cách này cần tài khoản của bạn có role "Storage Blob Data Contributor".
#   3. Permissions: Read.
#   4. Expiry: đặt ngày hết hạn. Hết hạn thì lab báo lỗi 403, phải tạo lại.
#   5. Generate SAS token and URL → copy "Blob SAS URL" ngay, vì chỉ hiện một lần.
#   6. Ghi vào .env:
#      CU_AUDIO_URL=<SAS URL của file>
#      CU_VIDEO_URL=<SAS URL của file>
#
# BẪY: phải là SAS của FILE (link có tên file), không phải SAS của container.
#
# Dọn dẹp: xoá storage account (hoặc cả resource group học tập) khi xong để khỏi tốn tiền.
#
# Tham khảo:
#   - https://learn.microsoft.com/en-us/azure/storage/common/storage-sas-overview
