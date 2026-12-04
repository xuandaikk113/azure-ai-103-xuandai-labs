"""
====================================================================
LAB 07/ADV-17 · Sinh ảnh & video: so sánh từng tham số
                images.generate: size, quality, n, output_format, output_compression, background,
                moderation, style/response_format (chỉ dall-e-3);
                images.edit: mask, input_fidelity;
                videos.create: seconds, size, input_reference; remix; download variant
--------------------------------------------------------------------
Dịch vụ       : Azure OpenAI trong Microsoft Foundry (gpt-image-1 / gpt-image-1.5 / gpt-image-2, sora-2)
Biến .env     : AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, AZURE_OPENAI_IMAGE_DEPLOYMENT
                (tuỳ chọn) AZURE_OPENAI_VIDEO_DEPLOYMENT — có thì chạy thêm phần video (tốn phí, chậm)
SDK tiền nhiệm: DALL-E 2/3 qua openai<1.0 (openai.Image.create) -> openai>=1 images.generate (v1 endpoint);
                Sora (preview cũ, /video/generations/jobs) -> sora-2 qua client.videos.
Chạy          : uv run 07_vision_language_and_speech/advanced_labs/17_generation_image_and_video_options.py
Kết quả       : assets/output/advanced_gen_*.png|jpeg|webp|mp4
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường, ghép đường dẫn
import sys                      # thoát chương trình khi thiếu cấu hình
import base64                   # gpt-image-* trả ảnh base64 -> giải mã để lưu

# Windows: console mặc định cp1252 không in được tiếng Việt -> ép stdout sang UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp file .env vào os.environ.
from dotenv import load_dotenv

# ── SDK ─────────────────────────────────────────────────────────
# openai: client OpenAI trỏ endpoint v1 của Azure (https://<res>.openai.azure.com/openai/v1/), KHÔNG cần api_version.
# (Tiền nhiệm: AzureOpenAI(api_version=...) cổ điển; azure-ai-inference đã deprecated.)
# OpenAIError: lớp lỗi gốc (BadRequestError khi tham số không hợp lệ với model, content filter...).
from openai import OpenAI, OpenAIError

OUTPUT_DIR = os.path.join("assets", "output")
PROMPT = "A minimalist flat illustration of a red bicycle in front of a Hanoi street food stall"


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


def save_images(response, base_name: str, extension: str) -> None:
    """Lưu mọi ảnh trong response (b64_json) ra file."""
    for index, image_item in enumerate(response.data):
        if image_item.b64_json:
            output_path = os.path.join(OUTPUT_DIR, f"{base_name}_{index}.{extension}")
            with open(output_path, "wb") as output_file:
                output_file.write(base64.b64decode(image_item.b64_json))
            print(f"     -> {output_path}")
        else:
            print(f"     -> URL (hết hạn sau ~1 giờ, chỉ dall-e): {image_item.url}")
    if getattr(response, "usage", None):
        print(f"     usage: {response.usage.total_tokens} tokens (gpt-image tính phí theo token, quality cao = nhiều token)")


def main() -> None:
    config = require_env("AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY", "AZURE_OPENAI_IMAGE_DEPLOYMENT")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    client = OpenAI(base_url=config["AZURE_OPENAI_ENDPOINT"].rstrip("/") + "/openai/v1/",
                    api_key=config["AZURE_OPENAI_API_KEY"])
    image_deployment = config["AZURE_OPENAI_IMAGE_DEPLOYMENT"]

    # ── 1) images.generate: mỗi cấu hình 1 tình huống ───────────
    # size     : 'auto' (mặc định gpt-image) | '1024x1024' vuông | '1536x1024' ngang (banner) | '1024x1536' dọc (poster/story).
    #            (dall-e-3: 1024x1024 | 1792x1024 | 1024x1792; dall-e-2: 256/512/1024 vuông.)
    # quality  : gpt-image: 'low' (nháp nhanh, rẻ) | 'medium' | 'high' (in ấn/marketing) | 'auto' (mặc định).
    #            dall-e-3: 'standard' | 'hd'.
    # n        : số ảnh 1..10 (dall-e-3 CHỈ n=1) -> tạo nhiều phương án cho designer chọn.
    # output_format: 'png' (mặc định, hỗ trợ nền trong suốt) | 'jpeg' (ảnh chụp, nhỏ) | 'webp' (web, nhỏ + trong suốt).
    # output_compression: 0-100, CHỈ với jpeg/webp.
    # background: 'transparent' (logo/sticker; cần png hoặc webp) | 'opaque' | 'auto' (mặc định).
    # moderation: 'auto' (mặc định, lọc chuẩn) | 'low' (bớt khắt khe — vẫn chịu content filter của Azure).
    scenarios = [
        ("Nháp ý tưởng nhanh, rẻ — 2 phương án", "draft", "png",
         dict(size="1024x1024", quality="low", n=2)),
        ("Banner website ngang, nén webp nhẹ", "banner", "webp",
         dict(size="1536x1024", quality="medium", output_format="webp", output_compression=70)),
        ("Sticker/logo nền trong suốt", "sticker", "png",
         dict(size="1024x1024", quality="medium", background="transparent", output_format="png")),
        ("Poster dọc in ấn chất lượng cao (jpeg)", "poster", "jpeg",
         dict(size="1024x1536", quality="high", output_format="jpeg", output_compression=90)),
    ]
    for scenario, base_name, extension, options in scenarios:
        print(f"\n== generate | {scenario} | {options}")
        try:
            response = client.images.generate(model=image_deployment, prompt=PROMPT, **options)
            save_images(response, f"advanced_gen_{base_name}", extension)
        except OpenAIError as error:
            print(f"     LỖI: {error}")

    # ⚠ Bẫy đề thi (dall-e-3, không chạy):
    #   style='vivid' (mặc định, kịch tính, siêu thực) | 'natural' (chân thực hơn) — CHỈ dall-e-3.
    #   response_format='url' | 'b64_json' — CHỈ dall-e-2/3; gpt-image LUÔN trả b64_json.
    #   dall-e-3 tự viết lại prompt -> xem response.data[0].revised_prompt.

    # ── 2) images.edit: inpainting với mask + input_fidelity ────
    # image: 1 hoặc NHIỀU ảnh tham chiếu (gpt-image ghép nhiều ảnh, vd 'đặt sản phẩm này vào cảnh kia').
    # mask : PNG cùng kích thước, vùng TRONG SUỐT (alpha=0) = vùng được vẽ lại.
    # input_fidelity: 'low' (mặc định) | 'high' -> giữ chi tiết khuôn mặt/logo của ảnh gốc sát hơn (tốn token hơn).
    base_image_path = os.path.join("assets", "sample_image.png")
    mask_image_path = os.path.join("assets", "sample_mask.png")
    if os.path.exists(base_image_path) and os.path.exists(mask_image_path):
        for input_fidelity in ("low", "high"):
            print(f"\n== edit (mask) input_fidelity={input_fidelity}")
            try:
                with open(base_image_path, "rb") as base_image, open(mask_image_path, "rb") as mask_image:
                    response = client.images.edit(
                        model=image_deployment, image=base_image, mask=mask_image,
                        prompt="Add a small red hat in the masked area", input_fidelity=input_fidelity, quality="low",
                    )
                save_images(response, f"advanced_gen_edit_{input_fidelity}", "png")
            except OpenAIError as error:
                print(f"     LỖI (model có thể chưa hỗ trợ input_fidelity): {error}")

    # ── 3) Video (sora-2) ───────────────────────────────────────
    # ⚠ Deprecated: Microsoft ghi sora-2 trên Foundry ngừng ngày 02/11/2026, không có model thay thế.
    # seconds : '4' | '8' | '12' (chuỗi!). size: '1280x720' ngang | '720x1280' dọc (Reels/TikTok)
    #           ('1792x1024' | '1024x1792' là của sora-2-pro bên OpenAI; Microsoft Learn chỉ ghi 2 size 720p ở trên cho sora-2).
    # input_reference: ảnh khung đầu (image-to-video) — ảnh phải ĐÚNG kích thước size.
    # Long-running: create -> poll (status queued/in_progress/completed/failed) -> download_content.
    # download_content(variant=): 'video' (mp4) | 'thumbnail' (ảnh bìa) | 'spritesheet' (lưới khung hình xem nhanh).
    # remix(video_id, prompt=...): sửa video ĐÃ tạo (đổi màu, thêm chi tiết) mà giữ bố cục — rẻ hơn tạo lại.
    video_deployment = os.getenv("AZURE_OPENAI_VIDEO_DEPLOYMENT")
    if not video_deployment:
        print("\n(bỏ qua video: đặt AZURE_OPENAI_VIDEO_DEPLOYMENT để chạy — tốn phí, mất vài phút)")
        return
    print("\n== video: 4 giây, dọc 720x1280 cho mạng xã hội")
    try:
        video = client.videos.create_and_poll(
            model=video_deployment, prompt="A red bicycle rolling slowly past a Hanoi street food stall at dusk",
            seconds="4", size="720x1280",
        )
        print(f"   job {video.id}: {video.status}")
        if video.status == "completed":
            for variant, extension in (("video", "mp4"), ("thumbnail", "webp")):
                output_path = os.path.join(OUTPUT_DIR, f"advanced_gen_video_{variant}.{extension}")
                client.videos.download_content(video.id, variant=variant).write_to_file(output_path)
                print(f"   -> {output_path}")
            remixed = client.videos.remix(video.id, prompt="Same scene but in heavy rain")
            print(f"   remix job {remixed.id}: {remixed.status} (poll bằng client.videos.poll(remixed.id))")
    except OpenAIError as error:
        print(f"   LỖI: {error}")


if __name__ == "__main__":
    # Bắt lỗi để khi học thấy thông báo thân thiện thay vì traceback dài.
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/advanced_labs/17_generation_image_and_video_options.py
#
# == generate | Nháp ý tưởng nhanh, rẻ — 2 phương án | {'size': '1024x1024', 'quality': 'low', 'n': 2}
#      -> assets\output\advanced_gen_draft_0.png
#      -> assets\output\advanced_gen_draft_1.png
#      usage: 561 tokens (gpt-image tính phí theo token, quality cao = nhiều token)
#
# == generate | Banner website ngang, nén webp nhẹ | {'size': '1536x1024', 'quality': 'medium', 'output_format': 'webp', 'output_compression': 70}
#      -> assets\output\advanced_gen_banner_0.webp
#      usage: 1585 tokens (gpt-image tính phí theo token, quality cao = nhiều token)
#
# == generate | Sticker/logo nền trong suốt | {'size': '1024x1024', 'quality': 'medium', 'background': 'transparent', 'output_format': 'png'}
#      -> assets\output\advanced_gen_sticker_0.png
#      usage: 1073 tokens (gpt-image tính phí theo token, quality cao = nhiều token)
#
# == generate | Poster dọc in ấn chất lượng cao (jpeg) | {'size': '1024x1536', 'quality': 'high', 'output_format': 'jpeg', 'output_compression': 90}
#      -> assets\output\advanced_gen_poster_0.jpeg
#      usage: 6225 tokens (gpt-image tính phí theo token, quality cao = nhiều token)
#
# == edit (mask) input_fidelity=low
#      -> assets\output\advanced_gen_edit_low_0.png
#      usage: 737 tokens (gpt-image tính phí theo token, quality cao = nhiều token)
#
# == edit (mask) input_fidelity=high
#      -> assets\output\advanced_gen_edit_high_0.png
#      usage: 6977 tokens (gpt-image tính phí theo token, quality cao = nhiều token)
#
# == video: 4 giây, dọc 720x1280 cho mạng xã hội
#    job video_00000000000000000000000000000000: completed
#    -> assets\output\advanced_gen_video_video.mp4
#    -> assets\output\advanced_gen_video_thumbnail.webp
#    remix job video_11111111111111111111111111111111: queued (poll bằng client.videos.poll(remixed.id))
#
# ── Đọc output ──
# - Số token theo gpt-image-1: ảnh vuông low 272, medium 1056; ngang medium 1568; dọc high 6208; cộng khoảng 17 token prompt. Nháp có 2 ảnh: 2 x 272 + 17 = 561.
# - input_fidelity=high tốn hơn nhiều vì model đọc ảnh gốc kỹ hơn (số token edit là ước tính). Model không hỗ trợ input_fidelity hoặc nền trong suốt sẽ in dòng LỖI.
# - Không đặt AZURE_OPENAI_VIDEO_DEPLOYMENT thì phần cuối chỉ in "(bỏ qua video: ...)". remix chỉ mới tạo job (queued), chưa xong.
# - Tạo file ảnh (khoảng 0,1-3 MB mỗi ảnh) và MP4 4 giây (vài MB) trong assets/output.
