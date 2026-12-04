"""
====================================================================
LAB 07/02 · Image Analysis: Objects, People, Smart Crops
--------------------------------------------------------------------
Dịch vụ      : Azure AI Vision - Image Analysis 4.0
Biến .env    : VISION_ENDPOINT, VISION_API_KEY
SDK tiền nhiệm: Computer Vision 3.x -> azure-ai-vision-imageanalysis.
Chạy         : uv run 07_vision_language_and_speech/02_vision_object_detection_and_smart_crops.py
Cần          : ảnh mẫu assets/sample_image.jpg
Kết quả      : lưu các ảnh đã cắt theo smart crop ra assets/sample_image_crop_<tỉ lệ>.jpg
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

# ── SDK Image Analysis ──────────────────────────────────────────
from azure.ai.vision.imageanalysis import ImageAnalysisClient
from azure.ai.vision.imageanalysis.models import VisualFeatures
# Pillow: cắt ảnh theo tọa độ smart crop (service chỉ TRẢ TỌA ĐỘ, không trả ảnh đã cắt).
from PIL import Image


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
    cfg = require_env("VISION_ENDPOINT", "VISION_API_KEY")
    image_path = os.path.join("assets", "sample_image.jpg")
    if not os.path.exists(image_path):
        sys.exit(f"[THIẾU DỮ LIỆU] Đặt ảnh tại: {image_path}")

    client = ImageAnalysisClient(cfg["VISION_ENDPOINT"], AzureKeyCredential(cfg["VISION_API_KEY"]))
    # ── Alternative KEYLESS (Entra ID, khuyến nghị production) — thay cho AzureKeyCredential ──
    #   from azure.identity import DefaultAzureCredential
    #   client = ImageAnalysisClient(cfg["VISION_ENDPOINT"], DefaultAzureCredential())
    #   (keyless chạy được khi principal có đúng RBAC data-plane role cho service này —
    #    vd Cognitive Services User trên resource Vision; xem lab 00/04)
    with open(image_path, "rb") as f:
        image_data = f.read()

    # SMART_CROPS: KHÔNG dùng prompt. Service chạy model 'saliency' (vùng thu hút thị giác:
    # mặt người, chủ thể chính) để đoán VÙNG ĐÁNG GIỮ, rồi với MỖI tỉ lệ ta yêu cầu, nó trả 1
    # bounding_box cắt sao cho chủ thể không bị chặt. Đưa NHIỀU tỉ lệ = 1 ảnh gốc phục vụ nhiều
    # khung hiển thị khác nhau (vuông cho thumbnail, 16:9 cho banner...). Tỉ lệ hợp lệ: 0.75–1.8.
    result = client.analyze(
        image_data=image_data,
        visual_features=[
            VisualFeatures.OBJECTS,      # phát hiện vật thể + bounding box (có gắn NHÃN)
            VisualFeatures.PEOPLE,       # phát hiện người + bounding box
            VisualFeatures.SMART_CROPS,  # gợi ý vùng cắt (KHÔNG gắn nhãn, chỉ tọa độ)
        ],
        smart_crops_aspect_ratios=[1.0, 1.78],   # 1:1 (thumbnail vuông) và 16:9 (banner ngang)
    )

    if result.objects:
        print("Objects:")
        for detected_object in result.objects.list:
            bounding_box = detected_object.bounding_box
            print(f"  - {detected_object.tags[0].name} tại "
                  f"(x={bounding_box.x}, y={bounding_box.y}, w={bounding_box.width}, h={bounding_box.height})")
    if result.people:
        print(f"Số người phát hiện: {len(result.people.list)}")

    # Smart crops: in tọa độ RỒI cắt ảnh thật theo từng box và lưu ra file.
    if result.smart_crops:
        original_image = Image.open(image_path)
        base_name, extension = os.path.splitext(image_path)
        for crop_region in result.smart_crops.list:
            bounding_box = crop_region.bounding_box
            print(f"Smart crop tỉ lệ {crop_region.aspect_ratio}: {bounding_box}")
            # Pillow crop nhận (left, upper, right, lower); box cho (x, y, width, height).
            left, upper = bounding_box.x, bounding_box.y
            cropped_image = original_image.crop(
                (left, upper, left + bounding_box.width, upper + bounding_box.height)
            )
            output_path = f"{base_name}_crop_{crop_region.aspect_ratio}{extension}"
            cropped_image.save(output_path)
            print(f"    -> đã lưu {output_path}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/02_vision_object_detection_and_smart_crops.py
# Objects:
#   - house tại (x=340, y=250, w=301, h=311)
# Số người phát hiện: 2
# Smart crop tỉ lệ 1.0: {'x': 110, 'y': 0, 'w': 768, 'h': 768}
#     -> đã lưu assets\sample_image_crop_1.0.jpg
# Smart crop tỉ lệ 1.78: {'x': 0, 'y': 193, 'w': 1024, 'h': 575}
#     -> đã lưu assets\sample_image_crop_1.78.jpg
#
# ── Đọc output ──
# - Ảnh mẫu không có người nhưng vẫn có thể in số > 0: list gồm cả ứng viên có confidence rất thấp. Muốn đếm đúng phải lọc, vd confidence > 0.5.
# - Hộp smart crop in dạng dict: khóa là 'w', 'h' (trong code thì gọi .width, .height).
# - Tạo 2 file JPG trong assets: 768x768 và 1024x575, mỗi file vài chục KB. Service chỉ trả tọa độ; Pillow mới là thứ cắt ảnh.
# - Hộp thật có thể nhỏ hơn và lệch chỗ khác; chỉ cần đúng tỉ lệ rộng/cao đã yêu cầu.

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Phát hiện vật thể/người + cắt ảnh thông minh trên Vision Studio.
#
# Trước tiên: Vision Studio tại portal.vision.cognitive.azure.com (demo Image Analysis 4.0). Vision
# cũng là một Foundry Tool — chọn Vision resource trước.
#
# Mục tiêu: Phát hiện object/người + tạo smart crop theo tỉ lệ.
#
# Chuẩn bị:
#   - Azure AI Vision / Foundry resource.
#   - Ảnh mẫu.
#
# Các bước trên Portal:
#   1. Mở Vision Studio
#      portal.vision.cognitive.azure.com → chọn resource.
#   2. Chọn tính năng
#      Image Analysis → 'Detect common objects' / 'Generate thumbnails (smart crop)'.
#   3. Thử ảnh
#      Upload → xem bounding box + vùng crop theo aspect ratio.
#
# Nghiệm thu: Bounding box object/người + vùng smart crop hiển thị.
#
# Lưu ý thi: Smart crop trả vùng quan tâm theo aspect ratio; object trả bounding box.
#
# Tham khảo:
#   - Image Analysis 4.0 (Vision Studio)
#     https://learn.microsoft.com/azure/ai-services/computer-vision/overview-image-analysis
