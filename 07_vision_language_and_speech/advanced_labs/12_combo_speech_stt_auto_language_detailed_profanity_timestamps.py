"""
====================================================================
LAB 07/ADV-12 · COMBO Speech-to-text: auto language detection (AtStart vs Continuous)
                + OutputFormat Detailed + ProfanityOption (Masked/Removed/Raw)
                + word-level timestamps + segmentation silence timeout
                + single-shot (recognize_once) vs continuous recognition
--------------------------------------------------------------------
Dịch vụ       : Azure AI Speech - Speech to text (real-time)
Biến .env     : SPEECH_KEY, SPEECH_REGION
SDK tiền nhiệm: Bing Speech API / Custom Speech Service cũ -> azure-cognitiveservices-speech (Speech SDK).
Chạy          : uv run 07_vision_language_and_speech/advanced_labs/12_combo_speech_stt_auto_language_detailed_profanity_timestamps.py
====================================================================
assets/sample_audio.wav chỉ là tone 440Hz (STT trả rỗng) -> lab TỰ SINH audio thật bằng TTS
(1 file song ngữ Việt + Anh, 1 file tiếng Anh có từ tục) vào assets/output/ rồi nhận dạng lại.
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường, ghép đường dẫn
import sys                      # thoát chương trình khi thiếu cấu hình
import json                     # đọc JSON kết quả Detailed (NBest, Words)
import threading                # chờ continuous recognition kết thúc (event session_stopped)

# Windows: console mặc định cp1252 không in được tiếng Việt -> ép stdout sang UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp file .env vào os.environ.
from dotenv import load_dotenv

# ── SDK Speech ──────────────────────────────────────────────────
# azure-cognitiveservices-speech 1.53 (import alias speechsdk). Tiền nhiệm: Bing Speech API (retired).
# Chứa: SpeechConfig, SpeechRecognizer, AutoDetectSourceLanguageConfig, PropertyId, OutputFormat, ProfanityOption...
import azure.cognitiveservices.speech as speechsdk

OUTPUT_DIR = os.path.join("assets", "output")
MIXED_AUDIO_PATH = os.path.join(OUTPUT_DIR, "advanced_stt_mixed_vi_en.wav")
PROFANITY_AUDIO_PATH = os.path.join(OUTPUT_DIR, "advanced_stt_profanity_en.wav")

MIXED_SSML = """
<speak version='1.0' xml:lang='vi-VN'>
  <voice name='vi-VN-HoaiMyNeural'>Xin chào, tôi muốn kiểm tra đơn hàng số một hai ba.</voice>
  <voice name='en-US-JennyNeural'><break time='1500ms'/>Also, please send the invoice to my email today.</voice>
</speak>"""
PROFANITY_SSML = """
<speak version='1.0' xml:lang='en-US'>
  <voice name='en-US-GuyNeural'>This damn printer is broken again.</voice>
</speak>"""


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


def synthesize_test_audio(key: str, region: str, ssml: str, output_path: str) -> None:
    """Sinh file WAV 16kHz/16-bit/mono (định dạng STT ưa thích) từ SSML để làm input cho STT."""
    if os.path.exists(output_path):
        return
    synthesis_config = speechsdk.SpeechConfig(subscription=key, region=region)
    synthesis_config.set_speech_synthesis_output_format(speechsdk.SpeechSynthesisOutputFormat.Riff16Khz16BitMonoPcm)
    synthesizer = speechsdk.SpeechSynthesizer(
        speech_config=synthesis_config, audio_config=speechsdk.audio.AudioOutputConfig(filename=output_path),
    )
    result = synthesizer.speak_ssml_async(ssml).get()
    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        raise RuntimeError(f"Không sinh được audio test: {result.cancellation_details.error_details}")
    del synthesizer   # giải phóng file handle để recognizer đọc được ngay


def run_continuous_recognition(recognizer: speechsdk.SpeechRecognizer) -> None:
    """Chạy continuous recognition tới hết file, in từng câu (recognized) kèm ngôn ngữ + timestamp từ."""
    finished = threading.Event()

    def on_recognized(event: speechsdk.SpeechRecognitionEventArgs) -> None:
        result = event.result
        if result.reason != speechsdk.ResultReason.RecognizedSpeech:
            return
        detected_language = speechsdk.AutoDetectSourceLanguageResult(result).language
        print(f"  [{detected_language}] {result.text}")
        # OutputFormat.Detailed -> JSON có NBest: Lexical / ITN / MaskedITN / Display + Confidence + Words.
        detailed = json.loads(result.json)
        best = detailed.get("NBest", [{}])[0]
        print(f"      Lexical='{best.get('Lexical')}' | ITN='{best.get('ITN')}' | conf={best.get('Confidence')}")
        # Words chỉ có khi request_word_level_timestamps(); Offset/Duration tính bằng tick 100ns.
        for word in best.get("Words", [])[:6]:
            print(f"      {word['Word']:<12} offset={word['Offset'] / 10_000_000:.2f}s dur={word['Duration'] / 10_000_000:.2f}s")

    def on_canceled(event: speechsdk.SpeechRecognitionCanceledEventArgs) -> None:
        if event.reason == speechsdk.CancellationReason.Error:   # EndOfStream = hết file, không phải lỗi
            print(f"  [huỷ do lỗi] {event.error_code}: {event.error_details}")
        finished.set()

    recognizer.recognized.connect(on_recognized)
    recognizer.session_stopped.connect(lambda _event: finished.set())
    recognizer.canceled.connect(on_canceled)
    recognizer.start_continuous_recognition()
    finished.wait(timeout=60)
    recognizer.stop_continuous_recognition()


def main() -> None:
    config = require_env("SPEECH_KEY", "SPEECH_REGION")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    synthesize_test_audio(config["SPEECH_KEY"], config["SPEECH_REGION"], MIXED_SSML, MIXED_AUDIO_PATH)
    synthesize_test_audio(config["SPEECH_KEY"], config["SPEECH_REGION"], PROFANITY_SSML, PROFANITY_AUDIO_PATH)

    # ── 1) single-shot vs continuous ────────────────────────────
    # recognize_once(): DỪNG sau câu đầu tiên (gặp im lặng, tối đa ~15-30s) -> lệnh giọng nói ngắn ("bật đèn").
    # start_continuous_recognition(): nghe tới khi stop/hết stream -> transcript cuộc gọi, phụ đề, đọc chính tả.
    print("== 1) recognize_once trên file 2 câu (chỉ lấy CÂU ĐẦU) ==")
    single_config = speechsdk.SpeechConfig(subscription=config["SPEECH_KEY"], region=config["SPEECH_REGION"])
    single_config.speech_recognition_language = "vi-VN"   # mặc định 'en-US' nếu không đặt!
    single_recognizer = speechsdk.SpeechRecognizer(
        speech_config=single_config, audio_config=speechsdk.audio.AudioConfig(filename=MIXED_AUDIO_PATH),
    )
    result = single_recognizer.recognize_once()
    print(f"  reason={result.reason} text='{result.text}'")
    if result.reason == speechsdk.ResultReason.NoMatch:
        print(f"  NoMatch: {result.no_match_details.reason}")   # NotRecognized / InitialSilenceTimeout / ...
    del single_recognizer

    # ── 2) COMBO: continuous + auto LID Continuous + Detailed + word timestamps + segmentation ──
    print("\n== 2) COMBO continuous: LID Continuous + Detailed + Masked + word timestamps + segmentation 800ms ==")
    speech_config = speechsdk.SpeechConfig(subscription=config["SPEECH_KEY"], region=config["SPEECH_REGION"])
    # Language ID mode:
    #   'AtStart' (mặc định): đoán ngôn ngữ trong ~5s đầu rồi GIỮ CỐ ĐỊNH -> cuộc gọi 1 ngôn ngữ (tối đa 4 ứng viên).
    #   'Continuous'        : đoán lại liên tục -> người nói CHUYỂN ngôn ngữ giữa chừng (tối đa 10 ứng viên).
    #   (SDK cũ cần thêm endpoint wss://<region>.stt.speech.microsoft.com/speech/universal/v2 cho Continuous.)
    speech_config.set_property(speechsdk.PropertyId.SpeechServiceConnection_LanguageIdMode, "Continuous")
    # OutputFormat: Simple (mặc định, chỉ text Display) | Detailed (NBest + Lexical/ITN/MaskedITN + Confidence).
    speech_config.output_format = speechsdk.OutputFormat.Detailed
    # Profanity: Masked (mặc định, '****') | Removed (xoá) | Raw (giữ nguyên). Xem phần 3.
    speech_config.set_profanity(speechsdk.ProfanityOption.Masked)
    # Word-level timestamps: thời điểm từng từ -> tạo phụ đề karaoke, nhảy tới đoạn audio khi click từ.
    speech_config.request_word_level_timestamps()
    # Segmentation silence timeout [100, 5000] ms: im lặng bao lâu thì "chốt câu".
    #   Thấp (vd 300) -> câu cắt nhanh (lệnh ngắn, người nói nhanh). Cao (vd 2000) -> không cắt giữa câu khi
    #   người nói ngập ngừng (đọc chính tả, người lớn tuổi). Cùng nhóm: Speech_SegmentationStrategy
    #   ('Default' | 'Time' | 'Semantic'), Speech_SegmentationMaximumTimeMs [20000, 70000] (chỉ với Time).
    speech_config.set_property(speechsdk.PropertyId.Speech_SegmentationSilenceTimeoutMs, "800")
    # Initial silence timeout: chờ người bắt đầu nói bao lâu trước khi trả NoMatch(InitialSilenceTimeout).
    speech_config.set_property(speechsdk.PropertyId.SpeechServiceConnection_InitialSilenceTimeoutMs, "5000")

    auto_detect_config = speechsdk.AutoDetectSourceLanguageConfig(languages=["vi-VN", "en-US"])
    # ⚠ Bẫy: khi dùng auto_detect_source_language_config thì KHÔNG đặt speech_recognition_language.
    #   Muốn custom model riêng cho từng ngôn ngữ: AutoDetectSourceLanguageConfig(sourceLanguageConfigs=[
    #   speechsdk.languageconfig.SourceLanguageConfig("vi-VN", "<endpoint_id>"), ...]).
    recognizer = speechsdk.SpeechRecognizer(
        speech_config=speech_config,
        auto_detect_source_language_config=auto_detect_config,
        audio_config=speechsdk.audio.AudioConfig(filename=MIXED_AUDIO_PATH),
    )
    run_continuous_recognition(recognizer)
    del recognizer

    # ── 3) ProfanityOption: Masked vs Removed vs Raw ────────────
    #   Masked : phụ đề TV/app công khai — vẫn biết có từ tục ở đó (***).
    #   Removed: transcript đưa vào chatbot/NLP — bỏ hẳn từ.
    #   Raw    : lưu trữ pháp lý/kiểm duyệt nội dung — cần nguyên văn.
    print("\n== 3) ProfanityOption ==")
    for profanity_option in (speechsdk.ProfanityOption.Masked, speechsdk.ProfanityOption.Removed, speechsdk.ProfanityOption.Raw):
        profanity_config = speechsdk.SpeechConfig(subscription=config["SPEECH_KEY"], region=config["SPEECH_REGION"])
        profanity_config.speech_recognition_language = "en-US"
        profanity_config.set_profanity(profanity_option)
        profanity_recognizer = speechsdk.SpeechRecognizer(
            speech_config=profanity_config, audio_config=speechsdk.audio.AudioConfig(filename=PROFANITY_AUDIO_PATH),
        )
        print(f"  {profanity_option.name:<8} -> {profanity_recognizer.recognize_once().text}")
        del profanity_recognizer

    # ── 4) Các tuỳ chọn còn lại (ghi nhớ) ───────────────────────
    #   speech_config.enable_dictation()   : bật chế độ đọc chính tả (nói 'dấu phẩy' -> ','), CHỈ continuous.
    #   speech_config.enable_audio_logging(): lưu audio + transcript phía service (BYOS) để debug/huấn luyện.
    #   PropertyId.SpeechServiceResponse_PostProcessingOption='TrueText': làm sạch ngập ngừng 'ờ, à'.
    #   PropertyId.SpeechServiceResponse_StablePartialResultThreshold: số lần 1 từ phải xuất hiện trong
    #       partial (recognizing) mới trả về -> giảm "nhảy chữ" khi hiển thị phụ đề live.
    #   PropertyId.Speech_StartEventSensitivity: 'low' (mặc định) | 'medium' | 'high' — báo speech_start sớm/muộn.


if __name__ == "__main__":
    # Bắt lỗi để khi học thấy thông báo thân thiện thay vì traceback dài.
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/advanced_labs/12_combo_speech_stt_auto_language_detailed_profanity_timestamps.py
# == 1) recognize_once trên file 2 câu (chỉ lấy CÂU ĐẦU) ==
#   reason=ResultReason.RecognizedSpeech text='Xin chào, tôi muốn kiểm tra đơn hàng số 123.'
#
# == 2) COMBO continuous: LID Continuous + Detailed + Masked + word timestamps + segmentation 800ms ==
#   [vi-VN] Xin chào, tôi muốn kiểm tra đơn hàng số 123.
#       Lexical='xin chào tôi muốn kiểm tra đơn hàng số một hai ba' | ITN='xin chào tôi muốn kiểm tra đơn hàng số 123' | conf=0.8912
#       xin          offset=0.10s dur=0.28s
#       chào         offset=0.38s dur=0.36s
#       tôi          offset=0.95s dur=0.22s
#       muốn         offset=1.17s dur=0.27s
#       kiểm         offset=1.44s dur=0.22s
#       tra          offset=1.66s dur=0.24s
#   [en-US] Also, please send the invoice to my email today.
#       Lexical='also please send the invoice to my email today' | ITN='also please send the invoice to my email today' | conf=0.9437
#       also         offset=6.10s dur=0.42s
#       please       offset=6.72s dur=0.33s
#       send         offset=7.05s dur=0.28s
#       the          offset=7.33s dur=0.10s
#       invoice      offset=7.43s dur=0.46s
#       to           offset=7.89s dur=0.12s
#
# == 3) ProfanityOption ==
#   Masked   -> This **** printer is broken again.
#   Removed  -> This printer is broken again.
#   Raw      -> This damn printer is broken again.
#
# ── Dữ liệu thô (rút gọn) ──
# {"RecognitionStatus": "Success", "Offset": 1000000, "Duration": 39000000,
#  "NBest": [{"Confidence": 0.8912,
#    "Lexical": "xin chào tôi muốn kiểm tra đơn hàng số một hai ba",
#    "ITN": "xin chào tôi muốn kiểm tra đơn hàng số 123",
#    "MaskedITN": "xin chào tôi muốn kiểm tra đơn hàng số 123",
#    "Display": "Xin chào, tôi muốn kiểm tra đơn hàng số 123.",
#    "Words": [{"Word": "xin", "Offset": 1000000, "Duration": 2800000}, ...]}]}
#
# ── Đọc output ──
# - Mục 1 dừng sau câu đầu; mục 2 lấy cả 2 câu và đổi ngôn ngữ giữa chừng (LID Continuous).
# - Lexical = từng chữ đọc ra; ITN = đã đổi số (một hai ba -> 123); dòng text = bản Display có dấu câu. conf: 0 đến 1.
# - offset/dur tính bằng giây trên màn hình; JSON gốc dùng tick 100ns (chia 10 triệu). Code chỉ in 6 từ đầu mỗi câu.
# - Tạo 2 file WAV 16kHz mono trong assets/output: mixed khoảng 9s (~290 KB), profanity khoảng 2,5s (~80 KB). Service có thể không che "damn" vì từ này nhẹ.
