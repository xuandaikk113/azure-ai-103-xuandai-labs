"""
====================================================================
LAB 07/ADV-13 · Môi trường ỒN + thuật ngữ riêng: base model vs PhraseListGrammar
                vs Custom Speech model (endpoint_id)
--------------------------------------------------------------------
Dịch vụ       : Azure AI Speech - Speech to text (base model + Custom Speech)
Biến .env     : SPEECH_KEY, SPEECH_REGION
                (tuỳ chọn) SPEECH_CUSTOM_ENDPOINT_ID — endpoint id của Custom Speech model đã deploy
SDK tiền nhiệm: Custom Speech Service (CRIS, portal riêng) -> Custom Speech trong Speech Studio / Foundry;
                Bing Speech -> Speech SDK.
Chạy          : uv run 07_vision_language_and_speech/advanced_labs/13_speech_noisy_environment_base_vs_custom_model_vs_phrase_list.py
====================================================================
CÂU HỎI THI KINH ĐIỂN: "Ứng dụng STT cho nhà máy/kho/xe cứu thương ồn ào, nhận dạng kém. Chọn model nào?
  base / base with customizations / custom speech-to-text / default?"
  -> ĐÁP ÁN: Custom Speech model huấn luyện bằng DỮ LIỆU ÂM THANH (audio + transcript gán nhãn tay)
     THU TẠI CHÍNH MÔI TRƯỜNG ĐÓ (acoustic adaptation). Base model chỉ được train trên dữ liệu
     "sạch/chung", không biết đặc trưng tiếng ồn máy móc, micro, kênh điện thoại 8kHz của bạn.

Bảng chọn nhanh:
  | Vấn đề                                   | Giải pháp                                   | Cần train? |
  |------------------------------------------|---------------------------------------------|-----------|
  | Audio sạch, từ vựng phổ thông            | Base model (mặc định, không endpoint_id)    | Không     |
  | Vài tên riêng/SKU/thuật ngữ bị nghe sai  | PhraseListGrammar (runtime, tức thì)        | Không     |
  | Nhiều thuật ngữ ngành (y khoa, pháp lý)  | Custom Speech + PLAIN TEXT / structured text| Có        |
  | Ồn, micro đặc thù, giọng địa phương      | Custom Speech + AUDIO + transcript gán nhãn | Có        |
  | Từ đọc khác cách viết (viết tắt 'IEEE')  | Custom Speech + PRONUNCIATION file          | Có        |
  Ngoài ra: giảm ồn PHÍA CLIENT (Microsoft Audio Stack / AudioProcessingOptions) hoặc noise suppression
  của Voice Live (lab ADV-16) — xử lý tín hiệu, KHÔNG thay thế việc adapt model.
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường, ghép đường dẫn
import sys                      # thoát chương trình khi thiếu cấu hình
import wave                     # đọc/ghi WAV PCM để trộn tiếng ồn
import array                    # thao tác mẫu PCM 16-bit nhanh, không cần numpy
import random                   # sinh tiếng ồn trắng giả lập nhà xưởng

# Windows: console mặc định cp1252 không in được tiếng Việt -> ép stdout sang UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp file .env vào os.environ.
from dotenv import load_dotenv

# ── SDK Speech ──────────────────────────────────────────────────
# azure-cognitiveservices-speech (tiền nhiệm: Bing Speech API; Custom Speech Service/CRIS cũ cho model tuỳ biến).
# PhraseListGrammar: bias nhận dạng về danh sách cụm từ lúc RUNTIME (không train).
import azure.cognitiveservices.speech as speechsdk

OUTPUT_DIR = os.path.join("assets", "output")
CLEAN_AUDIO_PATH = os.path.join(OUTPUT_DIR, "advanced_noisy_clean.wav")
NOISY_AUDIO_PATH = os.path.join(OUTPUT_DIR, "advanced_noisy_mixed.wav")
# Câu chứa mã sản phẩm + tên riêng mà base model hay nghe sai.
SPOKEN_TEXT = "Move pallet Contoso XQ nine hundred to dock Zephyrine, then scan the Kestrelix barcode."
PHRASES = ["Contoso XQ-900", "Zephyrine", "Kestrelix"]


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


def synthesize_clean_audio(key: str, region: str) -> None:
    """Sinh câu nói sạch (WAV 16kHz/16-bit/mono) bằng TTS làm 'ground truth'."""
    if os.path.exists(CLEAN_AUDIO_PATH):
        return
    synthesis_config = speechsdk.SpeechConfig(subscription=key, region=region)
    synthesis_config.speech_synthesis_voice_name = "en-US-GuyNeural"
    synthesis_config.set_speech_synthesis_output_format(speechsdk.SpeechSynthesisOutputFormat.Riff16Khz16BitMonoPcm)
    synthesizer = speechsdk.SpeechSynthesizer(
        speech_config=synthesis_config, audio_config=speechsdk.audio.AudioOutputConfig(filename=CLEAN_AUDIO_PATH),
    )
    result = synthesizer.speak_text_async(SPOKEN_TEXT).get()
    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        raise RuntimeError(f"Không sinh được audio: {result.cancellation_details.error_details}")
    del synthesizer


def add_white_noise(noise_level: float) -> None:
    """Trộn tiếng ồn trắng vào audio sạch. noise_level = biên độ ồn / biên độ tối đa (0.0..1.0)."""
    # ponytail: ồn trắng ngẫu nhiên — đủ minh hoạ; ồn thật (máy móc, hội thoại nền) khó hơn nhiều.
    with wave.open(CLEAN_AUDIO_PATH, "rb") as clean_file:
        parameters = clean_file.getparams()
        samples = array.array("h", clean_file.readframes(parameters.nframes))
    random_generator = random.Random(42)            # cố định seed để lần chạy nào cũng giống nhau
    noise_amplitude = int(32767 * noise_level)
    noisy_samples = array.array("h", (
        max(-32768, min(32767, sample + random_generator.randint(-noise_amplitude, noise_amplitude)))
        for sample in samples
    ))
    with wave.open(NOISY_AUDIO_PATH, "wb") as noisy_file:
        noisy_file.setparams(parameters)
        noisy_file.writeframes(noisy_samples.tobytes())


def recognize(speech_config: speechsdk.SpeechConfig, audio_path: str, phrases: list | None = None,
              phrase_weight: float | None = None) -> str:
    """Nhận dạng 1 câu; nếu có phrases thì gắn PhraseListGrammar (tuỳ chọn weight)."""
    recognizer = speechsdk.SpeechRecognizer(
        speech_config=speech_config, audio_config=speechsdk.audio.AudioConfig(filename=audio_path),
    )
    if phrases:
        # PhraseListGrammar gắn vào TỪNG recognizer (không phải SpeechConfig). Thêm TRƯỚC khi recognize.
        phrase_list = speechsdk.PhraseListGrammar.from_recognizer(recognizer)
        for phrase in phrases:
            phrase_list.addPhrase(phrase)
        if phrase_weight is not None:
            # setWeight trong [0.0, 2.0], mặc định 1.0; 0 = tắt phrase list. Tăng khi từ vẫn bị nghe sai,
            # giảm nếu bắt đầu "ảo giác" ra cụm từ ở chỗ không có.
            phrase_list.setWeight(phrase_weight)
    result = recognizer.recognize_once()
    del recognizer
    if result.reason == speechsdk.ResultReason.Canceled:
        return f"(huỷ: {result.cancellation_details.error_details})"
    return result.text or f"(không nhận ra: {result.reason})"


def main() -> None:
    config = require_env("SPEECH_KEY", "SPEECH_REGION")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    synthesize_clean_audio(config["SPEECH_KEY"], config["SPEECH_REGION"])
    add_white_noise(noise_level=0.25)
    print(f"Câu gốc: {SPOKEN_TEXT}\n")

    # ── A) BASE model ───────────────────────────────────────────
    # Không đặt endpoint_id -> dùng base model mới nhất cho speech_recognition_language.
    base_config = speechsdk.SpeechConfig(subscription=config["SPEECH_KEY"], region=config["SPEECH_REGION"])
    base_config.speech_recognition_language = "en-US"
    print("A) Base model:")
    print(f"   sạch : {recognize(base_config, CLEAN_AUDIO_PATH)}")
    print(f"   ồn   : {recognize(base_config, NOISY_AUDIO_PATH)}")

    # ── B) Base model + PhraseListGrammar ───────────────────────
    # Nhẹ, tức thì, miễn phí thêm, KHÔNG train: sửa TÊN RIÊNG/thuật ngữ cụ thể (tối đa ~500 cụm/ recognizer).
    # ⚠ KHÔNG giải quyết được tiếng ồn/âm học — chỉ "gợi ý từ vựng".
    print("\nB) Base model + PhraseListGrammar:")
    for weight in (None, 1.5, 0.0):
        label = "mặc định 1.0" if weight is None else f"weight={weight}{' (TẮT)' if weight == 0 else ''}"
        print(f"   ồn + phrase list ({label}): {recognize(base_config, NOISY_AUDIO_PATH, PHRASES, weight)}")

    # ── C) CUSTOM SPEECH model (endpoint_id) ────────────────────
    # Quy trình: Speech Studio/Foundry -> Custom Speech project -> upload dataset -> train trên 1 base model
    #   -> test (WER) -> DEPLOY endpoint -> lấy Endpoint ID -> speech_config.endpoint_id = '<id>'.
    # Dataset:
    #   - Audio + human-labeled transcript  : thích nghi ÂM HỌC (ồn, micro, kênh 8kHz, giọng) -> ĐÁP ÁN môi trường ồn.
    #   - Plain text / structured text      : thích nghi NGÔN NGỮ (thuật ngữ, câu mẫu ngành).
    #   - Pronunciation                      : cách đọc đặc biệt.
    #   - Audio KHÔNG transcript            : chỉ dùng để TEST/đánh giá, không train được.
    # ⚠ Endpoint custom tính phí hosting theo giờ; model base dùng để train có ngày hết hạn (phải retrain).
    custom_endpoint_id = os.getenv("SPEECH_CUSTOM_ENDPOINT_ID")
    print("\nC) Custom Speech model:")
    if custom_endpoint_id:
        custom_config = speechsdk.SpeechConfig(subscription=config["SPEECH_KEY"], region=config["SPEECH_REGION"])
        custom_config.speech_recognition_language = "en-US"
        custom_config.endpoint_id = custom_endpoint_id   # = set_property(PropertyId.SpeechServiceConnection_EndpointId, ...)
        print(f"   ồn   : {recognize(custom_config, NOISY_AUDIO_PATH)}")
        print(f"   ồn + phrase list (kết hợp được): {recognize(custom_config, NOISY_AUDIO_PATH, PHRASES)}")
    else:
        print("   (đặt SPEECH_CUSTOM_ENDPOINT_ID để so sánh; model phải được train bằng audio ồn thật của bạn)")

    print("\nKết luận: ồn/âm học -> Custom Speech (audio + transcript); vài tên riêng -> phrase list; "
          "WER đo trên tập test THẬT trước khi chọn.")


if __name__ == "__main__":
    # Bắt lỗi để khi học thấy thông báo thân thiện thay vì traceback dài.
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/advanced_labs/13_speech_noisy_environment_base_vs_custom_model_vs_phrase_list.py
# Câu gốc: Move pallet Contoso XQ nine hundred to dock Zephyrine, then scan the Kestrelix barcode.
#
# A) Base model:
#    sạch : Move pallet Contoso XQ 900 to dock Zephyrin, then scan the Kestrel X barcode.
#    ồn   : Move pallet Contoso 900 to dock the Safran, then scan the castle barcode.
#
# B) Base model + PhraseListGrammar:
#    ồn + phrase list (mặc định 1.0): Move pallet Contoso XQ-900 to dock Zephyrine, then scan the castle barcode.
#    ồn + phrase list (weight=1.5): Move pallet Contoso XQ-900 to dock Zephyrine, then scan the Kestrelix barcode.
#    ồn + phrase list (weight=0.0 (TẮT)): Move pallet Contoso 900 to dock the Safran, then scan the castle barcode.
#
# C) Custom Speech model:
#    (đặt SPEECH_CUSTOM_ENDPOINT_ID để so sánh; model phải được train bằng audio ồn thật của bạn)
#
# Kết luận: ồn/âm học -> Custom Speech (audio + transcript); vài tên riêng -> phrase list; WER đo trên tập test THẬT trước khi chọn.
#
# ── Đọc output ──
# - weight=0.0 tắt phrase list, nên kết quả giống base model ở phần A (ồn).
# - weight cao hơn (1.5) kéo mạnh hơn về các cụm trong danh sách; cao quá có thể "nghe ra" cụm không có.
# - Câu chữ bị nghe sai là ví dụ. Nếu ồn quá, có thể in "(không nhận ra: ResultReason.NoMatch)".
# - Tạo 2 file WAV 16kHz mono trong assets/output (sạch và ồn), mỗi file khoảng 6s (~190 KB).
