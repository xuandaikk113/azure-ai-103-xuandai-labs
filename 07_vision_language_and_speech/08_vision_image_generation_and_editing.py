"""
====================================================================
LAB 07/08 · Image generation + editing (text-to-image, inpainting)
--------------------------------------------------------------------
Dịch vụ      : Azure OpenAI (model image, vd gpt-image-1)
Biến .env    : AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, AZURE_OPENAI_IMAGE_DEPLOYMENT (v1: bỏ api_version)
SDK tiền nhiệm: không.
Lưu ý        : tạo ảnh/video đôi khi cần api-version preview -> nếu v1 GA chưa hỗ trợ, dùng AzureOpenAI (comment).
Chạy         : uv run 07_vision_language_and_speech/08_vision_image_generation_and_editing.py
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os
import sys
import base64                   # ảnh trả về dạng base64 -> giải mã để lưu file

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


def save_image(image_item, output_path: str) -> None:
    """Lưu ảnh từ kết quả: ưu tiên b64_json (gpt-image-1 trả sẵn), nếu chỉ có url thì báo link."""
    if getattr(image_item, "b64_json", None):
        with open(output_path, "wb") as output_file:
            output_file.write(base64.b64decode(image_item.b64_json))
        print("Đã lưu:", output_path)
    else:
        print("Ảnh trả về dạng URL (tự tải nếu cần):", image_item.url)


def main() -> None:
    cfg = require_env(
        "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY", "AZURE_OPENAI_IMAGE_DEPLOYMENT",
    )
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    # Cách KHUYẾN NGHỊ (v1). Nếu model image chưa có trong v1 GA, dùng AzureOpenAI + api_version preview.
    client = OpenAI(
        base_url=cfg["AZURE_OPENAI_ENDPOINT"].rstrip("/") + "/openai/v1/",
        api_key=cfg["AZURE_OPENAI_API_KEY"],
    )
    deployment = cfg["AZURE_OPENAI_IMAGE_DEPLOYMENT"]

    # 1) TEXT-TO-IMAGE: tạo ảnh từ mô tả
    result = client.images.generate(
        model=deployment,
        prompt="Một chú mèo phi hành gia dễ thương, phong cách hoạt hình",
        size="1024x1024",        # generation control: kích thước
        n=1,
    )
    save_image(result.data[0], os.path.join(OUTPUT_DIR, "generated.png"))

    # 2) EDITING (inpainting): sửa vùng theo mask + prompt
    #    Cần ảnh gốc + mask (vùng trong suốt = vùng được vẽ lại).
    base_image_path = os.path.join("assets", "sample_image.png")
    mask_image_path = os.path.join("assets", "sample_mask.png")
    if os.path.exists(base_image_path) and os.path.exists(mask_image_path):
        # dùng 'with' để đóng file handle sau khi gọi API
        with open(base_image_path, "rb") as base_image, open(mask_image_path, "rb") as mask_image:
            edited = client.images.edit(
                model=deployment,
                image=base_image,
                mask=mask_image,
                prompt="Thêm một chiếc mũ đỏ vào vùng được chọn",
            )
        save_image(edited.data[0], os.path.join(OUTPUT_DIR, "edited.png"))
    else:
        print("(bỏ qua inpainting: cần assets/sample_image.png + assets/sample_mask.png)")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/08_vision_image_generation_and_editing.py
# Đã lưu: assets\output\generated.png
# Đã lưu: assets\output\edited.png
#
# ── Đọc output ──
# - File tạo ra: generated.png 1024x1024, thường 1-2 MB (gpt-image-1 trả b64_json, mặc định PNG).
# - edited.png là ảnh mẫu thêm mũ đỏ, sửa chủ yếu trong ô 320x320 giữa ảnh (vùng trong suốt của mask). Cần cả 2 file sample_image.png và sample_mask.png; repo đã có sẵn.
# - Nếu model trả link thay vì base64 thì in 'Ảnh trả về dạng URL (tự tải nếu cần): https://...'.

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Tạo ảnh từ text + inpainting trong Images playground (New Foundry).
#
# Trước tiên: Bật công tắc "New Foundry" ở banner trên cùng của portal (ON) trước khi làm.
#
# Mục tiêu: Tạo ảnh từ prompt + sửa ảnh bằng mask (inpainting).
#
# Chuẩn bị:
#   - Foundry project + model image đã deploy.
#
# Các bước trên Portal:
#   1. Deploy model image
#      Discover → Models → deploy gpt-image-1 (hoặc MAI-Image-2).
#   2. Mở Images playground
#      New Foundry → Playground → chọn model image → Images playground.
#   3. Tạo & sửa
#      Nhập prompt → Generate; dùng inpainting/mask để sửa vùng; so sánh model.
#
# Nghiệm thu: Ảnh được tạo; inpainting sửa đúng vùng.
#
# Lưu ý thi: Generation controls (size/quality/mask). Phân biệt TẠO ảnh vs PHÂN TÍCH ảnh (07/01).
#
# Tham khảo:
#   - Foundry playgrounds (image/video/audio)
#     https://learn.microsoft.com/azure/foundry/concepts/concept-playgrounds
