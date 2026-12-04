"""
====================================================================
LAB 07/01 · Image Analysis: Caption, Dense Captions, Tags, Read (OCR)
--------------------------------------------------------------------
Dịch vụ      : Azure AI Vision - Image Analysis 4.0
Biến .env    : VISION_ENDPOINT, VISION_API_KEY
SDK tiền nhiệm: azure-cognitiveservices-vision-computervision (Computer Vision 3.x) -> azure-ai-vision-imageanalysis.
Chạy         : uv run 07_vision_language_and_speech/01_vision_image_analysis_captions_tags_ocr.py
Cần          : ảnh mẫu assets/sample_image.jpg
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
from azure.ai.vision.imageanalysis.models import VisualFeatures   # danh sách feature cần phân tích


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
    with open(image_path, "rb") as image_file:
        image_data = image_file.read()

    # 1 call -> nhiều feature cùng lúc (ưu điểm Image Analysis 4.0)
    result = client.analyze(
        image_data=image_data,
        visual_features=[
            VisualFeatures.CAPTION,         # mô tả tổng thể 1 câu (KHÔNG tọa độ)
            VisualFeatures.DENSE_CAPTIONS,  # mô tả chi tiết từng vùng (CÓ bounding_box)
            VisualFeatures.TAGS,            # nhãn nội dung (KHÔNG tọa độ)
            VisualFeatures.READ,            # OCR đọc chữ trong ảnh (CÓ bounding_polygon)
        ],
        gender_neutral_caption=True,   # caption trung tính giới ('person' thay vì 'man/woman')
    )

    # CAPTION: 1 câu mô tả toàn ảnh
    if result.caption:
        print(f"Caption: {result.caption.text} (conf={result.caption.confidence:.2f})")

    # DENSE_CAPTIONS: nhiều mô tả vùng, mỗi vùng có bounding_box (x,y,w,h)
    if result.dense_captions:
        print("Dense captions (mô tả theo vùng + tọa độ):")
        for dense_caption in result.dense_captions.list:
            box = dense_caption.bounding_box
            print(f"  - {dense_caption.text} (conf={dense_caption.confidence:.2f}) "
                  f"@ (x={box.x}, y={box.y}, w={box.width}, h={box.height})")

    # TAGS: nhãn mức ảnh
    if result.tags:
        print("Tags:", [f"{tag.name}({tag.confidence:.2f})" for tag in result.tags.list])

    # READ (OCR): có tọa độ ở CẢ dòng (line) lẫn từ (word)
    if result.read:
        print("Text (OCR) — line + words:")
        for block in result.read.blocks:
            for line in block.lines:
                print(f"  line: {line.text}")
                for word in line.words:
                    print(f"      word: {word.text} (conf={word.confidence:.2f})")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/01_vision_image_analysis_captions_tags_ocr.py
# Caption: a cartoon house with a tree and a sun (conf=0.78)
# Dense captions (mô tả theo vùng + tọa độ):
#   - a cartoon house with a tree and a sun (conf=0.78) @ (x=0, y=0, w=1024, h=768)
#   - a red and orange house with a brown door (conf=0.74) @ (x=338, y=248, w=306, h=314)
#   - a green tree with a brown trunk (conf=0.72) @ (x=117, y=357, w=157, h=206)
#   - a yellow circle in a blue sky (conf=0.70) @ (x=817, y=37, w=146, h=147)
#   - a close up of a text (conf=0.66) @ (x=36, y=40, w=658, h=110)
# Tags: ['cartoon(0.97)', 'house(0.95)', 'text(0.93)', 'sky(0.91)', 'illustration(0.88)', 'grass(0.86)', 'tree(0.84)', 'screenshot(0.79)']
# Text (OCR) — line + words:
#   line: XuanDai Labs - AI-103 Demo
#       word: XuanDai (conf=0.99)
#       word: Labs (conf=0.99)
#       word: - (conf=0.98)
#       word: AI-103 (conf=0.99)
#       word: Demo (conf=0.99)
#   line: Hello Azure Vision
#       word: Hello (conf=0.99)
#       word: Azure (conf=0.99)
#       word: Vision (conf=0.99)
#
# ── Đọc output ──
# - conf là độ tin cậy, từ 0 đến 1. Càng gần 1 thì model càng chắc.
# - x, y là góc trên bên trái của vùng; w, h là rộng và cao. Đơn vị là pixel (ảnh gốc 1024x768).
# - Caption và Tags không có tọa độ. Dense captions có. READ cũng có (bounding_polygon), nhưng lab không in ra.
# - Chữ OCR và vị trí hộp lấy đúng theo ảnh mẫu; câu mô tả và điểm số là minh họa.

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Thử Caption/Tags/Read trên ảnh bằng Vision Studio.
#
# Trước tiên: Vision Studio tại portal.vision.cognitive.azure.com (demo Image Analysis 4.0). Vision
# cũng là một Foundry Tool — chọn Vision resource trước.
#
# Mục tiêu: Thử Caption, Dense captions, Tags, Read (OCR) trên ảnh.
#
# Chuẩn bị:
#   - 1 Azure AI Vision / Foundry resource.
#   - Ảnh mẫu.
#
# Các bước trên Portal:
#   1. Mở Vision Studio
#      portal.vision.cognitive.azure.com → chọn resource.
#   2. Chọn tính năng
#      Nhóm Image Analysis → 'Add captions', 'Extract common tags', 'Extract text (OCR)'.
#   3. Thử ảnh
#      Dùng ảnh mẫu hoặc upload → xem caption/tags/OCR + JSON.
#
# Nghiệm thu: Caption + tags + text OCR hiển thị.
#
# Lưu ý thi: Image Analysis 4.0: 1 call nhiều feature; Read thay OCR cũ. Caption giới hạn vài region
# (ngoài đó dùng 3.2).
#
# Tham khảo:
#   - Image Analysis 4.0 (Vision Studio)
#     https://learn.microsoft.com/azure/ai-services/computer-vision/overview-image-analysis
