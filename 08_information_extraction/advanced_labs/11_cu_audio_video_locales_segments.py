"""
====================================================================
LAB 08/ADV-11 · Content Understanding: analyzer AUDIO/VIDEO — locales, returnDetails, segment, face blurring
--------------------------------------------------------------------
Mục tiêu      : (1) custom analyzer base prebuilt-audio: locales + returnDetails + field schema (call center),
                    content_range tính bằng MILLISECOND
                (2) custom analyzer base prebuilt-video: contentCategories (video chỉ 1 category) + enableSegment,
                    disableFaceBlurring, key frame / camera shot, tải ảnh key frame bằng get_result_file
                -> xoá analyzer tạm.
Dịch vụ       : Azure AI Content Understanding (API GA 2025-11-01, SDK 1.1.0)
Biến .env     : CONTENT_UNDERSTANDING_ENDPOINT, CONTENT_UNDERSTANDING_API_KEY, (tuỳ chọn) CU_VIDEO_URL
SDK tiền nhiệm: REST thủ công; trước CU: Speech batch transcription + Video Indexer riêng rẽ
                -> azure-ai-contentunderstanding (1 API cho mọi modality).
Chạy          : uv run 08_information_extraction/advanced_labs/11_cu_audio_video_locales_segments.py
Cần           : assets/sample_audio.wav (tone placeholder -> transcript rỗng; thay bằng file giọng nói thật).
====================================================================
Tham số minh hoạ: config.locales, config.returnDetails, config.contentCategories, config.enableSegment,
                  config.disableFaceBlurring, content_range (ms), AudioVisualContent.transcript_phrases /
                  key_frame_times_ms / camera_shot_times_ms / segments, get_result_file(operation_id, path).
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
# AnalysisInput: input dạng url (video lớn nên dùng url thay vì upload bytes).
from azure.ai.contentunderstanding.models import AnalysisInput

ANALYZER_MODELS = {"completion": "gpt-4.1", "embedding": "text-embedding-3-large"}

AUDIO_ANALYZER_DEFINITION = {
    "baseAnalyzerId": "prebuilt-audio",
    "description": "Cuộc gọi tổng đài chăm sóc khách hàng",
    "models": ANALYZER_MODELS,
    "config": {
        # locales: GỢI Ý ngôn ngữ để phiên âm chính xác (nhiều locale = cho phép tự nhận diện trong danh sách).
        # Rỗng [] (mặc định) = tự nhận diện. Tình huống: tổng đài VN khách nói xen tiếng Anh.
        "locales": ["vi-VN", "en-US"],
        "returnDetails": True,              # trả transcriptPhrases (speaker, thời gian, locale từng câu)
        # ⚠️ Audio CHỈ hỗ trợ returnDetails + locales; không có enableOcr/tableFormat/segment.
    },
    "fieldSchema": {"fields": {
        "Summary": {"type": "string", "method": "generate", "description": "Tóm tắt cuộc gọi"},
        "Sentiment": {"type": "string", "method": "classify", "enum": ["positive", "neutral", "negative"],
                      "description": "Cảm xúc khách hàng"},
        "Topics": {"type": "array", "method": "generate", "items": {"type": "string"},
                   "description": "Các chủ đề chính"},
    }},
}

VIDEO_ANALYZER_DEFINITION = {
    "baseAnalyzerId": "prebuilt-video",
    "description": "Video quảng cáo xen nội dung chính",
    "models": ANALYZER_MODELS,
    "config": {
        "returnDetails": True,               # keyFrameTimesMs, cameraShotTimesMs, transcriptPhrases
        "locales": ["en-US"],
        "enableSegment": True,               # chia video thành đoạn theo contentCategories
        # ⚠️ Video: chỉ được định nghĩa ĐÚNG 1 content category.
        "contentCategories": {"advertisement": {"description": "Đoạn quảng cáo sản phẩm, logo, kêu gọi mua hàng"}},
        # Mặc định CU LÀM MỜ khuôn mặt (privacy). True = tắt làm mờ — cần lý do hợp lệ (Limited Access).
        "disableFaceBlurring": False,
    },
    "fieldSchema": {"fields": {
        "SegmentDescription": {"type": "string", "method": "generate", "description": "Mô tả cảnh trong đoạn"},
    }},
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


def run_audio(content_understanding_client: ContentUnderstandingClient, analyzer_id: str) -> None:
    """Phân tích audio: content_range theo ms, in transcript + field."""
    with open(os.path.join("assets", "sample_audio.wav"), "rb") as audio_file:
        content = content_understanding_client.begin_analyze_binary(
            analyzer_id=analyzer_id,
            binary_input=audio_file.read(),
            content_type="audio/wav",
            content_range="0-5000",          # chỉ 5 GIÂY đầu (audio/video dùng millisecond, document dùng trang)
        ).result().contents[0]
    print(f"  kind={content.kind} {content.start_time_ms}-{content.end_time_ms} ms")
    for phrase in (content.transcript_phrases or [])[:5]:
        print(f"  [{phrase.speaker} {phrase.locale} {phrase.start_time_ms}ms] {phrase.text}")
    for field_name, field in (content.fields or {}).items():
        print(f"  {field_name} = {field.value!r}")


def run_video(content_understanding_client: ContentUnderstandingClient, analyzer_id: str, video_url: str) -> None:
    """Phân tích video qua URL: segment, key frame, camera shot + tải 1 ảnh key frame."""
    poller = content_understanding_client.begin_analyze(
        analyzer_id=analyzer_id, inputs=[AnalysisInput(url=video_url)],
    )
    result = poller.result()
    for content in result.contents:
        print(f"  content kind={content.kind} category={content.category} "
              f"{content.start_time_ms}-{content.end_time_ms} ms")
        print(f"  key frames={(content.key_frame_times_ms or [])[:5]} shots={(content.camera_shot_times_ms or [])[:5]}")
        for segment in content.segments or []:
            print(f"  segment {segment.segment_id}: {segment.category} {segment.start_time_ms}-{segment.end_time_ms}")
    first_content = result.contents[0]
    if first_content.key_frame_times_ms:
        # get_result_file: tải file phụ sinh ra trong lúc phân tích (ảnh key frame...).
        frame_time = first_content.key_frame_times_ms[0]
        output_path = os.path.join("assets", "output", f"keyframe_{frame_time}.jpg")
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "wb") as output_file:
            for chunk in content_understanding_client.get_result_file(
                    operation_id=poller.operation_id, path=f"keyframes/{frame_time}"):
                output_file.write(chunk)
        print(f"  đã lưu {output_path}")


def main() -> None:
    settings = require_env("CONTENT_UNDERSTANDING_ENDPOINT", "CONTENT_UNDERSTANDING_API_KEY")
    content_understanding_client = ContentUnderstandingClient(
        endpoint=settings["CONTENT_UNDERSTANDING_ENDPOINT"],
        credential=AzureKeyCredential(settings["CONTENT_UNDERSTANDING_API_KEY"]),
    )
    suffix = uuid.uuid4().hex[:6]
    jobs = [("audio", AUDIO_ANALYZER_DEFINITION)]
    video_url = os.getenv("CU_VIDEO_URL")
    if video_url:
        jobs.append(("video", VIDEO_ANALYZER_DEFINITION))
    else:
        print("(bỏ qua phần video: chưa đặt CU_VIDEO_URL)")

    for modality, definition in jobs:
        analyzer_id = f"ai103_adv11_{modality}_{suffix}"
        print(f"\n== {modality}: tạo {analyzer_id}")
        content_understanding_client.begin_create_analyzer(
            analyzer_id=analyzer_id, resource=definition, allow_replace=True,
        ).result()
        try:
            if modality == "audio":
                run_audio(content_understanding_client, analyzer_id)
            else:
                run_video(content_understanding_client, analyzer_id, video_url)
        except Exception as exc:
            print(f"  [LỖI] {exc}")
        finally:
            content_understanding_client.delete_analyzer(analyzer_id=analyzer_id)
            print(f"  đã xoá {analyzer_id}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 08_information_extraction/advanced_labs/11_cu_audio_video_locales_segments.py
#
# == audio: tạo ai103_adv11_audio_0c00e6
#   kind=audioVisual 0-2000 ms
#   Summary = 'Không có lời thoại trong đoạn ghi âm.'
#   Sentiment = 'neutral'
#   Topics = []
#   đã xoá ai103_adv11_audio_0c00e6
#
# == video: tạo ai103_adv11_video_0c00e6
#   content kind=audioVisual category=None 0-42520 ms
#   key frames=[400, 1800, 2840, 3880, 4920] shots=[1800, 10400, 25600]
#   segment segment1: advertisement 0-10400
#   segment segment2: advertisement 25600-42520
#   đã lưu assets\output\keyframe_400.jpg
#   đã xoá ai103_adv11_video_0c00e6
#
# ── Đọc output ──
# - Audio mẫu dài 2 giây, chỉ là tiếng bíp 440 Hz, nên không có câu thoại nào (kể cả content_range 0-5000 ms). Field có thể khác.
# - Audio và video đều có kind=audioVisual; mọi mốc giờ tính bằng mili giây.
# - Phần video giả sử có CU_VIDEO_URL dài 42,52 giây. Không có thì lab in '(bỏ qua phần video...)' ở đầu.
# - Lưu assets/output/keyframe_400.jpg: ảnh JPEG tại mốc 400 ms, cỡ vài chục KB. category=None ở content gốc; nhãn nằm trong segments.

# ── HƯỚNG DẪN STORAGE (làm trên portal.azure.com) ────────
# Dùng để có URL cho Content Understanding tải file về. Phần này tuỳ chọn.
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
#   4. Upload 1 file video.
#
# C. Tạo SAS URL (đường link có quyền tạm thời, có hạn dùng)
#   1. Mở storage account → Containers → chọn container → chọn FILE vừa tải → Generate SAS.
#   2. Signing method: User delegation key (an toàn hơn Account key).
#      Cách này cần tài khoản của bạn có role "Storage Blob Data Contributor".
#   3. Permissions: Read.
#   4. Expiry: đặt ngày hết hạn. Hết hạn thì lab báo lỗi 403, phải tạo lại.
#   5. Generate SAS token and URL → copy "Blob SAS URL" ngay, vì chỉ hiện một lần.
#   6. Ghi vào .env:
#      CU_VIDEO_URL=<SAS URL của file>
#
# BẪY: phải là SAS của FILE (link có tên file), không phải SAS của container.
#
# Dọn dẹp: xoá storage account (hoặc cả resource group học tập) khi xong để khỏi tốn tiền.
#
# Tham khảo:
#   - https://learn.microsoft.com/en-us/azure/storage/common/storage-sas-overview
