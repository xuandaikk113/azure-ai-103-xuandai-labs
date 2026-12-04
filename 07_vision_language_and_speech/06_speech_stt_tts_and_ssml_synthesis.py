"""
====================================================================
LAB 07/06 · Speech: STT + TTS + SSML
--------------------------------------------------------------------
Dịch vụ      : Azure AI Speech
Biến .env    : SPEECH_KEY, SPEECH_REGION
SDK tiền nhiệm: không (azure-cognitiveservices-speech là SDK hiện hành).
Chạy         : uv run 07_vision_language_and_speech/06_speech_stt_tts_and_ssml_synthesis.py
Cần (STT)    : file assets/sample_audio.wav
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

# ── SDK Speech ──────────────────────────────────────────────────
# azure-cognitiveservices-speech: STT/TTS/translation giọng nói (import alias 'speechsdk').
import azure.cognitiveservices.speech as speechsdk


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
    cfg = require_env("SPEECH_KEY", "SPEECH_REGION")
    speech_config = speechsdk.SpeechConfig(subscription=cfg["SPEECH_KEY"], region=cfg["SPEECH_REGION"])
    # ── Alternative KEYLESS (Entra ID) — thay cho subscription key ──
    #   from azure.identity import DefaultAzureCredential, get_bearer_token_provider
    #   token_provider = get_bearer_token_provider(DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default")
    #   speech_config = speechsdk.SpeechConfig(auth_token="aad#{resourceId}#" + token_provider(), region=cfg["SPEECH_REGION"])
    #   (Speech yêu cầu định dạng auth_token đặc thù "aad#{resourceId}#{aadToken}" — {resourceId} là
    #    resource ID đầy đủ của Speech resource; principal cần role Cognitive Services User; xem lab 00/04)
    speech_config.speech_synthesis_voice_name = "vi-VN-HoaiMyNeural"   # giọng neural tiếng Việt

    # 1) TTS: text -> giọng nói, LƯU RA FILE (chạy được cả khi không có loa/headless).
    #    Bỏ audio_config -> phát ra loa mặc định thay vì ghi file.
    output_dir = os.path.join("assets", "output")
    os.makedirs(output_dir, exist_ok=True)
    tts_path = os.path.join(output_dir, "tts_vi.wav")
    audio_output = speechsdk.audio.AudioOutputConfig(filename=tts_path)
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=audio_output)

    tts_result = synthesizer.speak_text_async("Xin chào, đây là bài lab tổng hợp giọng nói.").get()
    if tts_result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
        print(f"Đã lưu TTS: {tts_path}")
    elif tts_result.reason == speechsdk.ResultReason.Canceled:
        details = tts_result.cancellation_details
        print(f"TTS bị huỷ: {details.reason} - {details.error_details}")

    # 2) SSML: điều khiển ngữ điệu/tốc độ/ngắt nghỉ/giọng
    ssml = """
    <speak version='1.0' xml:lang='vi-VN'>
      <voice name='vi-VN-HoaiMyNeural'>
        Đọc chậm rãi <break time='400ms'/>
        <prosody rate='-20%' pitch='+10%'>và nhấn nhá hơn.</prosody>
      </voice>
    </speak>"""
    synthesizer.speak_ssml_async(ssml).get()
    print("Đã tổng hợp SSML.")

    # 3) STT: audio file -> text, KIỂM TRA reason (RecognizedSpeech / NoMatch / Canceled)
    audio_path = os.path.join("assets", "sample_audio.wav")
    if os.path.exists(audio_path):
        audio_config = speechsdk.audio.AudioConfig(filename=audio_path)
        recognizer = speechsdk.SpeechRecognizer(speech_config=speech_config, audio_config=audio_config)
        stt_result = recognizer.recognize_once()
        if stt_result.reason == speechsdk.ResultReason.RecognizedSpeech:
            print("STT:", stt_result.text)
        elif stt_result.reason == speechsdk.ResultReason.NoMatch:
            print("STT: không nhận ra giọng nói nào.")
        elif stt_result.reason == speechsdk.ResultReason.Canceled:
            details = stt_result.cancellation_details
            print(f"STT bị huỷ: {details.reason} - {details.error_details}")
    else:
        print(f"(bỏ qua STT: chưa có {audio_path})")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/06_speech_stt_tts_and_ssml_synthesis.py
# Đã lưu TTS: assets\output\tts_vi.wav
# Đã tổng hợp SSML.
# STT: không nhận ra giọng nói nào.
#
# ── Đọc output ──
# - File tạo ra: assets/output/tts_vi.wav (WAV PCM). Câu đầu dài khoảng 3 giây, tầm 100-200 KB tùy định dạng mặc định của SDK.
# - SSML dùng chung synthesizer nên audio cũng đi vào file đó. Lab không kiểm tra kết quả SSML, nên dòng 'Đã tổng hợp SSML.' luôn in ra.
# - sample_audio.wav chỉ là tiếng 'tuýt' 440 Hz dài 2 giây, không có lời nói. Thường ra NoMatch, hoặc 'STT: ' với chuỗi rỗng.
# - Có lời nói thật thì in 'STT: <câu>'. Không đặt speech_recognition_language nên mặc định nghe tiếng Anh en-US.

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Thử speech-to-text, text-to-speech, SSML trên Speech Studio.
#
# Trước tiên: Speech Studio tại speech.microsoft.com (STT/TTS/SSML/custom voice). Foundry cũng có
# audio/speech playground.
#
# Mục tiêu: Thử STT, TTS và tuỳ biến ngữ điệu bằng SSML.
#
# Chuẩn bị:
#   - 1 Speech / Foundry resource.
#   - (STT) file audio.
#
# Các bước trên Portal:
#   1. Mở Speech Studio
#      speech.microsoft.com → chọn resource.
#   2. Text to speech
#      Mục Text to speech → chọn neural voice → gõ text → Play; chỉnh SSML (rate/pitch/break).
#   3. Speech to text
#      Mục Speech to text → upload/record audio → xem transcript.
#
# Nghiệm thu: Nghe được TTS; SSML đổi ngữ điệu; STT ra transcript.
#
# Lưu ý thi: SSML điều khiển ngữ điệu; chọn neural voice. Có real-time & batch STT.
#
# Tham khảo:
#   - Speech Studio overview
#     https://learn.microsoft.com/azure/ai-services/speech-service/speech-studio-overview
