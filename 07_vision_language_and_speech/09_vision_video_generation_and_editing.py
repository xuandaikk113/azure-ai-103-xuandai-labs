"""
====================================================================
LAB 07/09 · Video generation (text-to-video) — ví dụ Sora trên Foundry
--------------------------------------------------------------------
Dịch vụ      : Azure OpenAI / Foundry (model video, vd Sora)
Biến .env    : AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, AZURE_OPENAI_VIDEO_DEPLOYMENT (v1: bỏ api_version)
SDK tiền nhiệm: không.
Chạy         : uv run 07_vision_language_and_speech/09_vision_video_generation_and_editing.py
⚠ Deprecated  : Microsoft ghi sora-2 trên Foundry ngừng ngày 02/11/2026, không có model thay thế.
               https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/retired-models
⚠ Lưu ý      : Tạo video là tác vụ LONG-RUNNING (job). API video có thể khác giữa các bản —
               đối chiếu tài liệu Sora/Video trên Microsoft Learn; khung dưới minh hoạ luồng job.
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

# ── SDK ─────────────────────────────────────────────────────────
from openai import OpenAI   # client v1 (khuyến nghị)

OUTPUT_DIR = os.path.join("assets", "output")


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
    cfg = require_env(
        "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY", "AZURE_OPENAI_VIDEO_DEPLOYMENT",
    )
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    # Cách KHUYẾN NGHỊ (v1). Nếu model video chưa có trong v1 GA, dùng AzureOpenAI + api_version preview.
    client = OpenAI(
        base_url=cfg["AZURE_OPENAI_ENDPOINT"].rstrip("/") + "/openai/v1/",
        api_key=cfg["AZURE_OPENAI_API_KEY"],
    )

    # 1) Tạo job sinh video từ prompt + CHỜ xong (create_and_poll gộp create + poll).
    #    Luồng long-running: create -> poll trạng thái -> download nội dung.
    video = client.videos.create_and_poll(
        model=cfg["AZURE_OPENAI_VIDEO_DEPLOYMENT"],
        prompt="Một con thuyền nhỏ trôi trên hồ lúc hoàng hôn",
        seconds="4",              # độ dài video: chỉ nhận "4" | "8" | "12" (chuỗi, không phải số)
        size="1280x720",          # độ phân giải
    )
    print(f"Video job {video.id}: status={video.status}")

    # 2) Khi completed: tải nội dung video (bytes) về file.
    if video.status == "completed":
        output_path = os.path.join(OUTPUT_DIR, f"{video.id}.mp4")
        content = client.videos.download_content(video.id, variant="video")   # variant: video/thumbnail/spritesheet
        content.write_to_file(output_path)
        print("Đã tải video:", output_path)
    else:
        print(f"Video chưa xong (status={video.status}); thử lại hoặc kiểm tra lỗi.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/09_vision_video_generation_and_editing.py
# Video job video_00000000: status=completed
# Đã tải video: assets\output\video_00000000.mp4
#
# ── Đọc output ──
# - Output trên là kết quả khi model còn hoạt động. seconds chỉ nhận '4', '8', '12'; giá trị khác (vd '5') không hợp lệ.
# - status: queued -> in_progress -> completed hoặc failed. create_and_poll tự chờ đến completed/failed.
# - File tạo ra: <id>.mp4, 1280x720, dài bằng seconds, vài MB. id thật là chuỗi dài hơn.
# - Khi chạy còn có DeprecationWarning trên stderr: SDK OpenAI báo Sora API ngừng ngày 24/09/2026.
