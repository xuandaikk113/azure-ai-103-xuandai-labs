"""
====================================================================
LAB 07/ADV-14 · Conversation transcription (diarization: AI NÓI CÂU NÀO) vs SpeechRecognizer
--------------------------------------------------------------------
Dịch vụ       : Azure AI Speech - real-time diarization (ConversationTranscriber)
Biến .env     : SPEECH_KEY, SPEECH_REGION
SDK tiền nhiệm: Speech SDK 1.2x ConversationTranscriber cũ (cần mic array 8 kênh + voice signature)
                -> ConversationTranscriber mới (1 kênh, KHÔNG cần đăng ký giọng, trả Guest-1/Guest-2).
                MeetingTranscriber = API cũ đổi tên, dùng khi có participants/voice signature.
Chạy          : uv run 07_vision_language_and_speech/advanced_labs/14_speech_conversation_transcription_diarization.py
====================================================================
Chọn gì?
  - 1 người nói (lệnh giọng nói, đọc chính tả)       -> SpeechRecognizer (lab ADV-12).
  - Nhiều người, cần biết AI nói (biên bản họp, cuộc gọi CSKH agent/khách) -> ConversationTranscriber.
  - File ghi âm lớn, xử lý offline hàng loạt          -> Batch transcription REST (diarization.enabled + maxSpeakers),
    hoặc Fast transcription API (đồng bộ, nhanh) — không cần stream real-time.
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường, ghép đường dẫn
import sys                      # thoát chương trình khi thiếu cấu hình
import threading                # chờ phiên transcribe kết thúc

# Windows: console mặc định cp1252 không in được tiếng Việt -> ép stdout sang UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp file .env vào os.environ.
from dotenv import load_dotenv

# ── SDK Speech ──────────────────────────────────────────────────
# azure-cognitiveservices-speech (tiền nhiệm: Bing Speech). ConversationTranscriber nằm ở module transcription.
import azure.cognitiveservices.speech as speechsdk

OUTPUT_DIR = os.path.join("assets", "output")
DIALOG_AUDIO_PATH = os.path.join(OUTPUT_DIR, "advanced_dialog_two_speakers.wav")
# 2 giọng KHÁC nhau xen kẽ = giả lập cuộc gọi agent (nữ) và khách (nam).
DIALOG_SSML = """
<speak version='1.0' xml:lang='en-US'>
  <voice name='en-US-JennyNeural'>Thank you for calling Contoso support. How can I help you today?</voice>
  <voice name='en-US-GuyNeural'><break time='700ms'/>Hi, my laptop will not turn on after the latest update.</voice>
  <voice name='en-US-JennyNeural'><break time='700ms'/>I am sorry to hear that. Could you tell me the serial number?</voice>
  <voice name='en-US-GuyNeural'><break time='700ms'/>Sure, it is C X four four two one.</voice>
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


def synthesize_dialog(key: str, region: str) -> None:
    """Sinh file hội thoại 2 người (WAV 16kHz mono) bằng TTS."""
    if os.path.exists(DIALOG_AUDIO_PATH):
        return
    synthesis_config = speechsdk.SpeechConfig(subscription=key, region=region)
    synthesis_config.set_speech_synthesis_output_format(speechsdk.SpeechSynthesisOutputFormat.Riff16Khz16BitMonoPcm)
    synthesizer = speechsdk.SpeechSynthesizer(
        speech_config=synthesis_config, audio_config=speechsdk.audio.AudioOutputConfig(filename=DIALOG_AUDIO_PATH),
    )
    result = synthesizer.speak_ssml_async(DIALOG_SSML).get()
    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        raise RuntimeError(f"Không sinh được audio: {result.cancellation_details.error_details}")
    del synthesizer


def transcribe(key: str, region: str, diarize_intermediate_results: bool) -> None:
    """Chạy ConversationTranscriber trên file hội thoại, in speaker_id cho từng câu."""
    speech_config = speechsdk.SpeechConfig(subscription=key, region=region)
    speech_config.speech_recognition_language = "en-US"
    # DiarizeIntermediateResults: 'false' (mặc định) -> chỉ câu CUỐI (transcribed) có speaker_id;
    #   'true' -> cả kết quả tạm (transcribing) cũng có speaker_id (phụ đề live hiện tên người nói ngay).
    speech_config.set_property(
        speechsdk.PropertyId.SpeechServiceResponse_DiarizeIntermediateResults,
        "true" if diarize_intermediate_results else "false",
    )
    transcriber = speechsdk.transcription.ConversationTranscriber(
        speech_config=speech_config, audio_config=speechsdk.audio.AudioConfig(filename=DIALOG_AUDIO_PATH),
    )
    finished = threading.Event()

    def on_transcribing(event) -> None:
        if diarize_intermediate_results:
            print(f"    (tạm) {event.result.speaker_id}: {event.result.text}")

    def on_transcribed(event) -> None:
        if event.result.reason == speechsdk.ResultReason.RecognizedSpeech:
            # speaker_id: 'Guest-1', 'Guest-2'... ; 'Unknown' khi chưa đủ dữ liệu phân biệt.
            print(f"  {event.result.speaker_id:<8} [{event.result.offset / 10_000_000:5.1f}s] {event.result.text}")

    def on_canceled(event) -> None:
        if event.reason == speechsdk.CancellationReason.Error:
            print(f"  [lỗi] {event.error_details}")
        finished.set()

    transcriber.transcribing.connect(on_transcribing)
    transcriber.transcribed.connect(on_transcribed)
    transcriber.session_stopped.connect(lambda _event: finished.set())
    transcriber.canceled.connect(on_canceled)
    transcriber.start_transcribing_async().get()
    finished.wait(timeout=90)
    transcriber.stop_transcribing_async().get()
    del transcriber


def main() -> None:
    config = require_env("SPEECH_KEY", "SPEECH_REGION")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    synthesize_dialog(config["SPEECH_KEY"], config["SPEECH_REGION"])

    print("== DiarizeIntermediateResults = false (chỉ kết quả cuối có speaker) ==")
    transcribe(config["SPEECH_KEY"], config["SPEECH_REGION"], diarize_intermediate_results=False)
    print("\n== DiarizeIntermediateResults = true (cả kết quả tạm) ==")
    transcribe(config["SPEECH_KEY"], config["SPEECH_REGION"], diarize_intermediate_results=True)
    # ⚠ Bẫy đề thi: diarization chỉ trả nhãn ẩn danh Guest-N, KHÔNG cho biết danh tính.
    #   Muốn biết "đây là ông A" -> tự map Guest-N sang tên ở tầng app (Speaker Recognition đã retire 2025-09-30).


if __name__ == "__main__":
    # Bắt lỗi để khi học thấy thông báo thân thiện thay vì traceback dài.
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/advanced_labs/14_speech_conversation_transcription_diarization.py
# == DiarizeIntermediateResults = false (chỉ kết quả cuối có speaker) ==
#   Guest-1  [  0.1s] Thank you for calling Contoso support. How can I help you today?
#   Guest-2  [  5.2s] Hi, my laptop will not turn on after the latest update.
#   Guest-1  [  9.6s] I am sorry to hear that. Could you tell me the serial number?
#   Guest-2  [ 14.5s] Sure, it is CX4421.
#
# == DiarizeIntermediateResults = true (cả kết quả tạm) ==
#     (tạm) Unknown: thank you for
#     (tạm) Guest-1: thank you for calling contoso support how can I
#   Guest-1  [  0.1s] Thank you for calling Contoso support. How can I help you today?
#     (tạm) Guest-2: hi my laptop will not
#   Guest-2  [  5.2s] Hi, my laptop will not turn on after the latest update.
#     (tạm) Guest-1: i am sorry to hear that could you
#   Guest-1  [  9.6s] I am sorry to hear that. Could you tell me the serial number?
#     (tạm) Guest-2: sure it is
#   Guest-2  [ 14.5s] Sure, it is CX4421.
# ... (còn nhiều dòng (tạm) tương tự, mỗi câu khoảng 5-15 dòng)
#
# ── Đọc output ──
# - Guest-1, Guest-2 là nhãn ẩn danh, không phải tên. Số thứ tự theo ai nói trước.
# - [giây] = lúc câu bắt đầu trong file. Dòng (tạm) không có dấu câu và có thể bị sửa; dòng cuối mới chắc.
# - Unknown = chưa đủ tiếng để biết ai nói.
# - Tạo file WAV 16kHz mono assets/output/advanced_dialog_two_speakers.wav, khoảng 17s (~540 KB).
