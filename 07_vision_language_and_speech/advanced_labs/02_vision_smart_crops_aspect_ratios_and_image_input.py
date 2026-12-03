"""
====================================================================
LAB 07/ADV-02 · Smart crops: KHÔNG truyền tỉ lệ vs 1 tỉ lệ vs nhiều tỉ lệ vs tỉ lệ ngoài dải
--------------------------------------------------------------------
Dịch vụ       : Azure AI Vision - Image Analysis 4.0
Biến .env     : VISION_ENDPOINT, VISION_API_KEY
SDK tiền nhiệm: Computer Vision 3.2 generate_thumbnail (trả ẢNH đã cắt) -> Image Analysis 4.0
                SMART_CROPS (chỉ trả TOẠ ĐỘ, app tự cắt).
Chạy          : uv run 07_vision_language_and_speech/advanced_labs/02_vision_smart_crops_aspect_ratios_and_image_input.py
Cần           : ảnh mẫu assets/sample_image.jpg
====================================================================
Ghi nhớ thi:
  - smart_crops_aspect_ratios = width / height, mỗi giá trị trong [0.75, 1.8].
  - KHÔNG truyền -> service tự chọn 1 tỉ lệ trong [0.5, 2.0].
  - Tham số này CHỈ có tác dụng khi visual_features chứa SMART_CROPS.
  - Kiểm tra input: JPEG/PNG/GIF/BMP/WEBP/ICO/TIFF/MPO, < 20 MB, 50x50 .. 16000x16000 px.
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường, ghép đường dẫn
import sys                      # thoát chương trình khi thiếu cấu hình

# Windows: console mặc định cp1252 không in được tiếng Việt -> ép stdout sang UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp file .env vào os.environ.
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
# azure-core: AzureKeyCredential (API key) + HttpResponseError (lỗi HTTP từ service).
from azure.core.credentials import AzureKeyCredential
from azure.core.exceptions import HttpResponseError

# ── SDK Image Analysis 4.0 ──────────────────────────────────────
# azure-ai-vision-imageanalysis (tiền nhiệm: azure-cognitiveservices-vision-computervision 3.2).
from azure.ai.vision.imageanalysis import ImageAnalysisClient
from azure.ai.vision.imageanalysis.models import VisualFeatures
# Pillow: đọc kích thước ảnh + cắt ảnh theo toạ độ service trả về.
from PIL import Image

IMAGE_PATH = os.path.join("assets", "sample_image.jpg")
OUTPUT_DIR = os.path.join("assets", "output")

# Mỗi phương án tỉ lệ + tình huống thực tế.
ASPECT_RATIO_SCENARIOS = [
    (None, "Không biết khung hiển thị -> để service tự chọn tỉ lệ đẹp nhất"),
    ([1.0], "Avatar/thumbnail vuông trên mạng xã hội"),
    ([0.75, 1.0, 1.33, 1.78], "1 ảnh gốc -> nhiều khung: dọc 3:4, vuông, 4:3, banner 16:9"),
    ([0.5], "Story dọc 9:16 (0.56) -> NGOÀI dải [0.75, 1.8] -> kỳ vọng lỗi"),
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
    config = require_env("VISION_ENDPOINT", "VISION_API_KEY")
    if not os.path.exists(IMAGE_PATH):
        sys.exit(f"[THIẾU DỮ LIỆU] Đặt ảnh tại: {IMAGE_PATH}")
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Kiểm tra giới hạn input TRƯỚC khi gọi (tránh tốn 1 call bị 400).
    original_image = Image.open(IMAGE_PATH)
    width, height = original_image.size
    size_megabytes = os.path.getsize(IMAGE_PATH) / (1024 * 1024)
    print(f"Ảnh gốc {width}x{height}px, {size_megabytes:.2f} MB "
          f"(hợp lệ: >50x50, <16000x16000, <20 MB) -> "
          f"{'OK' if 50 < width < 16000 and 50 < height < 16000 and size_megabytes < 20 else 'KHÔNG hợp lệ'}")

    client = ImageAnalysisClient(config["VISION_ENDPOINT"], AzureKeyCredential(config["VISION_API_KEY"]))
    with open(IMAGE_PATH, "rb") as image_file:
        image_data = image_file.read()

    for aspect_ratios, scenario in ASPECT_RATIO_SCENARIOS:
        print(f"\n-- smart_crops_aspect_ratios={aspect_ratios} | {scenario}")
        try:
            result = client.analyze(
                image_data=image_data,
                visual_features=[VisualFeatures.SMART_CROPS],
                smart_crops_aspect_ratios=aspect_ratios,      # None = để service tự chọn
            )
        except HttpResponseError as error:
            print(f"   LỖI: {error.message}")
            continue
        for crop_region in result.smart_crops.list:
            box = crop_region.bounding_box
            # Pillow crop nhận (left, upper, right, lower); service trả (x, y, width, height).
            cropped_image = original_image.crop((box.x, box.y, box.x + box.width, box.y + box.height))
            output_path = os.path.join(OUTPUT_DIR, f"advanced_crop_{crop_region.aspect_ratio}.jpg")
            cropped_image.convert("RGB").save(output_path)
            print(f"   tỉ lệ {crop_region.aspect_ratio}: box=({box.x},{box.y},{box.width},{box.height}) -> {output_path}")

    # ⚠ Bẫy đề thi: truyền smart_crops_aspect_ratios mà KHÔNG có SMART_CROPS trong visual_features
    # -> tham số bị bỏ qua (không có crop nào). Chạy thử để thấy:
    print("\n-- Có tỉ lệ nhưng thiếu SMART_CROPS trong visual_features:")
    try:
        result = client.analyze(
            image_data=image_data, visual_features=[VisualFeatures.TAGS], smart_crops_aspect_ratios=[1.0],
        )
        print(f"   smart_crops = {result.smart_crops} (không sinh crop)")
    except HttpResponseError as error:
        print(f"   LỖI: {error.message}")


if __name__ == "__main__":
    # Bắt lỗi để khi học thấy thông báo thân thiện thay vì traceback dài.
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/advanced_labs/02_vision_smart_crops_aspect_ratios_and_image_input.py
# Ảnh gốc 1024x768px, 0.04 MB (hợp lệ: >50x50, <16000x16000, <20 MB) -> OK
#
# -- smart_crops_aspect_ratios=None | Không biết khung hiển thị -> để service tự chọn tỉ lệ đẹp nhất
#    tỉ lệ 1.33: box=(0,0,1021,768) -> assets\output\advanced_crop_1.33.jpg
#
# -- smart_crops_aspect_ratios=[1.0] | Avatar/thumbnail vuông trên mạng xã hội
#    tỉ lệ 1.0: box=(110,0,768,768) -> assets\output\advanced_crop_1.0.jpg
#
# -- smart_crops_aspect_ratios=[0.75, 1.0, 1.33, 1.78] | 1 ảnh gốc -> nhiều khung: dọc 3:4, vuông, 4:3, banner 16:9
#    tỉ lệ 0.75: box=(206,0,576,768) -> assets\output\advanced_crop_0.75.jpg
#    tỉ lệ 1.0: box=(110,0,768,768) -> assets\output\advanced_crop_1.0.jpg
#    tỉ lệ 1.33: box=(0,0,1021,768) -> assets\output\advanced_crop_1.33.jpg
#    tỉ lệ 1.78: box=(0,193,1024,575) -> assets\output\advanced_crop_1.78.jpg
#
# -- smart_crops_aspect_ratios=[0.5] | Story dọc 9:16 (0.56) -> NGOÀI dải [0.75, 1.8] -> kỳ vọng lỗi
#    LỖI: (InvalidRequest) The value of parameter smartcrops-aspect-ratios must be between 0.75 and 1.8 (inclusive).
# Code: InvalidRequest
# Message: The value of parameter smartcrops-aspect-ratios must be between 0.75 and 1.8 (inclusive).
#
# -- Có tỉ lệ nhưng thiếu SMART_CROPS trong visual_features:
#    smart_crops = None (không sinh crop)
#
# ── Đọc output ──
# - Tỉ lệ = rộng / cao. Ví dụ 576/768 = 0.75. Hộp là (x, y, rộng, cao) tính bằng pixel.
# - None -> service tự chọn 1 tỉ lệ. Truyền 4 tỉ lệ -> 4 hộp. 0.5 nằm ngoài [0.75, 1.8] -> lỗi.
# - File tạo ra: 4 ảnh JPG trong assets/output (mỗi file vài chục KB). Tỉ lệ trùng thì file sau ghi đè file trước.
# - Dòng đầu (kích thước ảnh, dung lượng) tính tại máy, là số thật. Hộp thật có thể nhỏ hơn hoặc lệch chỗ khác.
