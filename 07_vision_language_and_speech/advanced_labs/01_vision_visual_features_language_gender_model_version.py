"""
====================================================================
LAB 07/ADV-01 · Image Analysis 4.0: chạy LẦN LƯỢT cả 7 VisualFeatures + language,
                gender_neutral_caption, model_version (so sánh từng giá trị)
--------------------------------------------------------------------
Dịch vụ       : Azure AI Vision - Image Analysis 4.0
Biến .env     : VISION_ENDPOINT, VISION_API_KEY
SDK tiền nhiệm: azure-cognitiveservices-vision-computervision (Computer Vision 3.2)
                -> azure-ai-vision-imageanalysis 1.0 (Image Analysis 4.0)
Chạy          : uv run 07_vision_language_and_speech/advanced_labs/01_vision_visual_features_language_gender_model_version.py
Cần           : ảnh mẫu assets/sample_image.jpg
====================================================================
Ý tưởng: đề thi hay hỏi "feature nào trả TOẠ ĐỘ", "feature nào chỉ có ở region X",
"muốn caption không phân biệt giới tính thì làm gì". Lab này gọi từng feature RIÊNG
để thấy rõ mỗi feature trả về cái gì, rồi bật/tắt từng tham số tuỳ chọn.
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
# python-dotenv: nạp file .env vào os.environ (chỉ tiện cho local dev).
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
# azure-core: AzureKeyCredential = xác thực bằng API key (keyless: DefaultAzureCredential của azure-identity).
from azure.core.credentials import AzureKeyCredential
# HttpResponseError: lỗi HTTP từ service (vd feature không hỗ trợ ở region, language không hợp lệ).
from azure.core.exceptions import HttpResponseError

# ── SDK Image Analysis 4.0 ──────────────────────────────────────
# azure-ai-vision-imageanalysis: client Image Analysis 4.0.
# (Tiền nhiệm: ComputerVisionClient của azure-cognitiveservices-vision-computervision — API 3.2,
#  có Brands/Faces/Celebrities/Adult... mà 4.0 KHÔNG có.)
from azure.ai.vision.imageanalysis import ImageAnalysisClient
# VisualFeatures: enum 7 feature của 4.0 (TAGS, CAPTION, DENSE_CAPTIONS, OBJECTS, READ, SMART_CROPS, PEOPLE).
from azure.ai.vision.imageanalysis.models import VisualFeatures

IMAGE_PATH = os.path.join("assets", "sample_image.jpg")

# Mỗi feature + tình huống thực tế nên chọn nó + có trả toạ độ hay không (bẫy đề thi hay hỏi).
FEATURE_SCENARIOS = [
    (VisualFeatures.CAPTION, "Alt-text 1 câu cho ảnh sản phẩm (accessibility)", "KHÔNG toạ độ"),
    (VisualFeatures.DENSE_CAPTIONS, "Mô tả TỪNG vùng ảnh cho người khiếm thị (tối đa ~10 vùng)", "CÓ bounding_box"),
    (VisualFeatures.TAGS, "Gắn nhãn để tìm kiếm/lọc thư viện ảnh", "KHÔNG toạ độ"),
    (VisualFeatures.OBJECTS, "Đếm sản phẩm trên kệ, biết vị trí từng vật", "CÓ bounding_box"),
    (VisualFeatures.READ, "OCR biển số/nhãn chai/biển hiệu (đồng bộ, 1 call)", "CÓ bounding_polygon (line + word)"),
    (VisualFeatures.SMART_CROPS, "Tạo thumbnail giữ chủ thể (xem lab ADV-02)", "CÓ bounding_box (vùng cắt)"),
    (VisualFeatures.PEOPLE, "Đếm người ra vào (KHÔNG nhận diện danh tính/tuổi/giới)", "CÓ bounding_box"),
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


def summarize_result(feature: VisualFeatures, result) -> str:
    """Rút gọn kết quả của 1 feature thành 1 dòng để so sánh."""
    if feature == VisualFeatures.CAPTION and result.caption:
        return f"'{result.caption.text}' (conf={result.caption.confidence:.2f})"
    if feature == VisualFeatures.DENSE_CAPTIONS and result.dense_captions:
        return f"{len(result.dense_captions.list)} vùng, vd '{result.dense_captions.list[0].text}'"
    if feature == VisualFeatures.TAGS and result.tags:
        return ", ".join(tag.name for tag in result.tags.list[:6])
    if feature == VisualFeatures.OBJECTS and result.objects:
        return ", ".join(item.tags[0].name for item in result.objects.list)
    if feature == VisualFeatures.READ and result.read:
        return " | ".join(line.text for block in result.read.blocks for line in block.lines) or "(không có chữ)"
    if feature == VisualFeatures.SMART_CROPS and result.smart_crops:
        crop = result.smart_crops.list[0]
        return f"tỉ lệ tự chọn={crop.aspect_ratio}, box={crop.bounding_box}"
    if feature == VisualFeatures.PEOPLE and result.people:
        confident_people = [person for person in result.people.list if person.confidence > 0.5]
        return f"{len(confident_people)} người (conf>0.5) / {len(result.people.list)} ứng viên"
    return "(rỗng)"


def main() -> None:
    config = require_env("VISION_ENDPOINT", "VISION_API_KEY")
    if not os.path.exists(IMAGE_PATH):
        sys.exit(f"[THIẾU DỮ LIỆU] Đặt ảnh tại: {IMAGE_PATH}")

    client = ImageAnalysisClient(config["VISION_ENDPOINT"], AzureKeyCredential(config["VISION_API_KEY"]))
    # Keyless: ImageAnalysisClient(endpoint, DefaultAzureCredential()) + role Cognitive Services User.
    with open(IMAGE_PATH, "rb") as image_file:
        image_data = image_file.read()

    # ── PHẦN 1: từng VisualFeature riêng lẻ ─────────────────────
    # Thực tế nên gộp nhiều feature vào 1 call (tính tiền theo feature/transaction, ít round-trip hơn);
    # ở đây tách riêng chỉ để HỌC xem feature nào trả gì.
    print("== PHẦN 1: 7 VisualFeatures, gọi riêng từng cái ==")
    for feature, scenario, coordinate_note in FEATURE_SCENARIOS:
        try:
            result = client.analyze(image_data=image_data, visual_features=[feature])
            print(f"- {feature.value:<15} [{coordinate_note}] -> {summarize_result(feature, result)}")
            print(f"    tình huống: {scenario}")
        except HttpResponseError as error:
            # Caption/DenseCaptions chỉ có ở 1 số region (East US, West US, France Central, North/West Europe,
            # Southeast Asia, East Asia, Korea Central). Region khác -> lỗi ở đây.
            print(f"- {feature.value:<15} LỖI: {error.message}")

    # ── PHẦN 2: gender_neutral_caption False vs True ────────────
    # Mặc định (None/False) = caption CÓ giới tính ('a man', 'a woman').
    # True = 'person'/'child' -> dùng khi chính sách Responsible AI yêu cầu không suy đoán giới tính.
    # CHỈ ảnh hưởng CAPTION và DENSE_CAPTIONS (feature khác bỏ qua tham số này).
    print("\n== PHẦN 2: gender_neutral_caption ==")
    for gender_neutral in (False, True):
        try:
            result = client.analyze(
                image_data=image_data,
                visual_features=[VisualFeatures.CAPTION],
                gender_neutral_caption=gender_neutral,
            )
            print(f"  gender_neutral_caption={gender_neutral!s:<5} -> {result.caption.text if result.caption else '(rỗng)'}")
        except HttpResponseError as error:
            print(f"  gender_neutral_caption={gender_neutral} LỖI: {error.message}")

    # ── PHẦN 3: language ────────────────────────────────────────
    # Mặc định 'en'. Ngôn ngữ khác chỉ hỗ trợ cho MỘT SỐ feature (chủ yếu TAGS; CAPTION/DENSE_CAPTIONS
    # chỉ tiếng Anh). Gửi language không hỗ trợ cho feature -> lỗi 400 (InvalidRequest / NotSupportedLanguage).
    # READ (OCR) tự nhận diện ngôn ngữ chữ trong ảnh, không cần tham số language.
    print("\n== PHẦN 3: language ==")
    for language, features in [
        ("en", [VisualFeatures.TAGS, VisualFeatures.CAPTION]),
        ("es", [VisualFeatures.TAGS]),                         # TAGS hỗ trợ nhiều ngôn ngữ
        ("es", [VisualFeatures.CAPTION]),                      # CAPTION chỉ 'en' -> kỳ vọng lỗi
    ]:
        try:
            result = client.analyze(image_data=image_data, visual_features=features, language=language)
            tags = ", ".join(tag.name for tag in result.tags.list[:5]) if result.tags else "-"
            caption = result.caption.text if result.caption else "-"
            print(f"  language={language} features={[feature.value for feature in features]} -> tags: {tags} | caption: {caption}")
        except HttpResponseError as error:
            print(f"  language={language} features={[feature.value for feature in features]} -> LỖI (đúng kỳ vọng nếu feature không hỗ trợ): {error.message}")

    # ── PHẦN 4: model_version ───────────────────────────────────
    # Mặc định 'latest'. Ghim 1 phiên bản cụ thể (vd '2023-10-01') khi cần kết quả ỔN ĐỊNH để so sánh
    # theo thời gian (regression test); version không tồn tại -> lỗi. Xem version thật đang dùng ở
    # result.model_version rồi ghim đúng giá trị đó ('2023-10-01' dưới đây chỉ là ví dụ, có thể không tồn tại).
    print("\n== PHẦN 4: model_version ==")
    for model_version in ("latest", "2023-10-01", "1999-01-01"):
        try:
            result = client.analyze(
                image_data=image_data, visual_features=[VisualFeatures.TAGS], model_version=model_version,
            )
            print(f"  model_version={model_version:<11} -> service dùng model {result.model_version}")
        except HttpResponseError as error:
            print(f"  model_version={model_version:<11} -> LỖI: {error.message}")

    # ── PHẦN 5: analyze (bytes) vs analyze_from_url (URL công khai) ──
    # analyze(image_data=bytes)        : ảnh nằm local/trong app (upload thẳng, < 20 MB).
    # analyze_from_url(image_url=str)  : ảnh đã có URL public hoặc blob + SAS (service tự tải về).
    # Hai hàm có ĐÚNG cùng bộ tham số keyword còn lại.
    print("\n(analyze_from_url: dùng khi ảnh có URL public/SAS — cùng tham số với analyze)")


if __name__ == "__main__":
    # Bắt lỗi để khi học thấy thông báo thân thiện thay vì traceback dài.
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/advanced_labs/01_vision_visual_features_language_gender_model_version.py
# == PHẦN 1: 7 VisualFeatures, gọi riêng từng cái ==
# - caption         [KHÔNG toạ độ] -> 'a cartoon house with a tree and a sun' (conf=0.78)
#     tình huống: Alt-text 1 câu cho ảnh sản phẩm (accessibility)
# - denseCaptions   [CÓ bounding_box] -> 5 vùng, vd 'a cartoon house with a tree and a sun'
#     tình huống: Mô tả TỪNG vùng ảnh cho người khiếm thị (tối đa ~10 vùng)
# - tags            [KHÔNG toạ độ] -> cartoon, house, text, sky, illustration, grass
#     tình huống: Gắn nhãn để tìm kiếm/lọc thư viện ảnh
# - objects         [CÓ bounding_box] -> house
#     tình huống: Đếm sản phẩm trên kệ, biết vị trí từng vật
# - read            [CÓ bounding_polygon (line + word)] -> XuanDai Labs - AI-103 Demo | Hello Azure Vision
#     tình huống: OCR biển số/nhãn chai/biển hiệu (đồng bộ, 1 call)
# - smartCrops      [CÓ bounding_box (vùng cắt)] -> tỉ lệ tự chọn=1.33, box={'x': 0, 'y': 0, 'w': 1021, 'h': 768}
#     tình huống: Tạo thumbnail giữ chủ thể (xem lab ADV-02)
# - people          [CÓ bounding_box] -> 0 người (conf>0.5) / 2 ứng viên
#     tình huống: Đếm người ra vào (KHÔNG nhận diện danh tính/tuổi/giới)
#
# == PHẦN 2: gender_neutral_caption ==
#   gender_neutral_caption=False -> a cartoon house with a tree and a sun
#   gender_neutral_caption=True  -> a cartoon house with a tree and a sun
#
# == PHẦN 3: language ==
#   language=en features=['tags', 'caption'] -> tags: cartoon, house, text, sky, illustration | caption: a cartoon house with a tree and a sun
#   language=es features=['tags'] -> tags: dibujos animados, casa, texto, cielo, ilustración | caption: -
#   language=es features=['caption'] -> LỖI (đúng kỳ vọng nếu feature không hỗ trợ): (InvalidRequest) The input language is not supported for the requested feature.
# Code: InvalidRequest
# Message: The input language is not supported for the requested feature.
#
# == PHẦN 4: model_version ==
#   model_version=latest      -> service dùng model 2023-10-01
#   model_version=2023-10-01  -> service dùng model 2023-10-01
#   model_version=1999-01-01  -> LỖI: (InvalidRequest) Model version '1999-01-01' is not supported.
# Code: InvalidRequest
# Message: Model version '1999-01-01' is not supported.
#
# (analyze_from_url: dùng khi ảnh có URL public/SAS — cùng tham số với analyze)
#
# ── Đọc output ──
# - Nhìn phần trong [...]: caption và tags KHÔNG có tọa độ, 5 feature còn lại CÓ.
# - gender_neutral_caption ở đây cho kết quả giống nhau vì ảnh mẫu không có người. Ảnh có người: 'a man ...' đổi thành 'a person ...'.
# - language=es: tags chạy được, caption thì lỗi. Câu chữ lỗi thật có thể khác; error.message in kèm 2 dòng Code/Message.
# - people: có 2 ứng viên điểm rất thấp nhưng 0 người đạt > 0.5. Luôn lọc theo confidence.
