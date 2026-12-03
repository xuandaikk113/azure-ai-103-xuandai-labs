"""
====================================================================
LAB 07/ADV-15 · Text-to-speech: SpeechSynthesisOutputFormat theo kênh phát, voice name,
                SSML (prosody / break / silence / emphasis / say-as / phoneme / sub / lang /
                mstts:express-as style+styledegree+role / audio / bookmark), sự kiện word boundary,
                liệt kê voice (get_voices_async)
--------------------------------------------------------------------
Dịch vụ       : Azure AI Speech - Text to speech (neural voices)
Biến .env     : SPEECH_KEY, SPEECH_REGION
SDK tiền nhiệm: Bing Speech / giọng 'Standard' (non-neural, đã retire) -> Neural TTS qua Speech SDK.
Chạy          : uv run 07_vision_language_and_speech/advanced_labs/15_speech_tts_output_formats_voices_ssml_elements.py
Kết quả       : các file âm thanh trong assets/output/advanced_tts_*.{wav,mp3,ogg}
====================================================================
Các loại giọng (đề hay hỏi):
  - Prebuilt neural voice  : 'vi-VN-HoaiMyNeural', 'en-US-JennyNeural' — dùng ngay.
  - Multilingual / HD voice: 'en-US-AvaMultilingualNeural', 'en-US-Ava:DragonHDLatestNeural' — tự nhiên hơn, đa ngữ.
  - Custom Neural Voice (CNV) Pro: train giọng THƯƠNG HIỆU từ ~300-2000 câu thu âm chuyên nghiệp của voice talent
    (cần đăng ký Limited Access + consent statement) -> dùng qua deployment/endpoint_id + tên voice.
  - Personal voice (CNV Lite cũ): clone nhanh từ ~vài chục giây audio + consent, cho trải nghiệm cá nhân hoá;
    SSML <mstts:ttsembedding speakerProfileId='...'> với voice 'DragonLatestNeural'.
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

# ── SDK Speech ──────────────────────────────────────────────────
# azure-cognitiveservices-speech (tiền nhiệm: Bing Speech API; giọng Standard/non-neural đã retire).
import azure.cognitiveservices.speech as speechsdk

OUTPUT_DIR = os.path.join("assets", "output")

# Định dạng đầu ra theo KÊNH PHÁT (enum có ~39 giá trị; nhóm: Raw*/Riff* PCM, *Mp3, Ogg/Webm Opus, μ-law/A-law, AMR, G722).
OUTPUT_FORMAT_SCENARIOS = [
    (speechsdk.SpeechSynthesisOutputFormat.Riff24Khz16BitMonoPcm, "wav",
     "MẶC ĐỊNH-ish: WAV chất lượng tốt, phát loa/app desktop, xử lý tiếp"),
    (speechsdk.SpeechSynthesisOutputFormat.Audio24Khz48KBitRateMonoMp3, "mp3",
     "Podcast/web: file nhỏ, mọi trình duyệt phát được"),
    (speechsdk.SpeechSynthesisOutputFormat.Ogg24Khz16BitMonoOpus, "ogg",
     "Streaming qua mạng yếu/mobile: Opus nén tốt, độ trễ thấp"),
    (speechsdk.SpeechSynthesisOutputFormat.Riff8Khz8BitMonoMULaw, "wav",
     "IVR/tổng đài điện thoại PSTN (G.711 μ-law 8kHz) — Bắc Mỹ/Nhật"),
    (speechsdk.SpeechSynthesisOutputFormat.Riff8Khz8BitMonoALaw, "wav",
     "Tổng đài châu Âu/VN (G.711 A-law 8kHz)"),
    (speechsdk.SpeechSynthesisOutputFormat.Raw16Khz16BitMonoPcm, "pcm",
     "RAW không header: đẩy thẳng vào pipeline realtime/Teams bot"),
]

SSML_DOCUMENT = """
<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis'
       xmlns:mstts='https://www.w3.org/2001/mstts' xml:lang='en-US'>
  <voice name='en-US-JennyNeural'>
    <!-- mstts:silence: chèn khoảng lặng ĐẦU câu cho mọi câu (Leading/Tailing/Sentenceboundary) -->
    <mstts:silence type='Sentenceboundary' value='300ms'/>
    <!-- mstts:express-as: phong cách cảm xúc (chỉ voice có style_list). styledegree 0.01-2 = độ đậm -->
    <mstts:express-as style='cheerful' styledegree='1.5'>
      Welcome to Contoso!
    </mstts:express-as>
    <!-- bookmark: đánh dấu vị trí -> sự kiện bookmark_reached (đồng bộ animation/slide) -->
    <bookmark mark='after_welcome'/>
    <!-- break: dừng giữa câu. time='500ms' hoặc strength='x-weak|weak|medium|strong|x-strong' -->
    Your order <break time='500ms'/>
    <!-- say-as: cách ĐỌC dữ liệu. interpret-as: cardinal|ordinal|characters|spell-out|date|time|telephone|currency|address... -->
    number <say-as interpret-as='characters'>A12</say-as>
    will arrive on <say-as interpret-as='date' format='mdy'>12/24/2026</say-as>.
    Call us at <say-as interpret-as='telephone'>425-555-0199</say-as>.
    <!-- emphasis: nhấn mạnh (reduced|none|moderate|strong) — chỉ 1 số voice hỗ trợ -->
    This is <emphasis level='strong'>very</emphasis> important.
    <!-- prosody: rate (x-slow..x-fast hoặc ±%), pitch (x-low..x-high, ±%, ±Hz, ±st), volume (silent..x-loud, ±%), contour -->
    <prosody rate='-20%' pitch='+5%' volume='+10%'>Please read the terms carefully.</prosody>
    <!-- sub: đọc chữ thay thế (viết tắt) -->
    Powered by <sub alias='World Wide Web Consortium'>W3C</sub>.
    <!-- phoneme: phát âm chính xác bằng IPA/sapi/ups (tên riêng khó đọc). Nhiều từ -> dùng <lexicon uri='...'/> -->
    Our CEO is <phoneme alphabet='ipa' ph='ˈnɡwiən'>Nguyen</phoneme>.
  </voice>
  <!-- Đổi giọng/ngôn ngữ trong cùng tài liệu: nhiều <voice>; giọng Multilingual dùng <lang xml:lang='..'> -->
  <voice name='en-US-AvaMultilingualNeural'>
    <lang xml:lang='vi-VN'>Cảm ơn quý khách đã mua hàng.</lang>
  </voice>
  <!-- Role-play: mstts:express-as role='Girl|Boy|YoungAdultFemale|OlderAdultMale|...' (zh-CN voices).
       Đọc từ điển phát âm ngoài: <lexicon uri='https://.../lexicon.xml'/> ngay sau thẻ <voice>.
       Chèn file âm thanh: <audio src='https://.../chime.wav'/>. -->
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


def main() -> None:
    config = require_env("SPEECH_KEY", "SPEECH_REGION")
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # ── 1) Output format theo kênh phát ─────────────────────────
    # audio_config=None -> KHÔNG phát loa, audio trả về trong result.audio_data (bytes) để tự lưu/stream.
    print("== 1) SpeechSynthesisOutputFormat ==")
    for output_format, extension, scenario in OUTPUT_FORMAT_SCENARIOS:
        speech_config = speechsdk.SpeechConfig(subscription=config["SPEECH_KEY"], region=config["SPEECH_REGION"])
        speech_config.speech_synthesis_voice_name = "vi-VN-HoaiMyNeural"
        speech_config.set_speech_synthesis_output_format(output_format)
        synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=None)
        result = synthesizer.speak_text_async("Xin chào, cảm ơn bạn đã gọi.").get()
        if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
            output_path = os.path.join(OUTPUT_DIR, f"advanced_tts_{output_format.name}.{extension}")
            with open(output_path, "wb") as output_file:
                output_file.write(result.audio_data)
            print(f"  {output_format.name:<32} {len(result.audio_data):>7} bytes | {scenario}")
        else:
            print(f"  {output_format.name}: lỗi {result.cancellation_details.error_details}")

    # ── 2) Voice name: speech_synthesis_voice_name vs speech_synthesis_language ──
    # Đặt voice_name -> dùng đúng giọng đó. Chỉ đặt language (vd 'vi-VN') -> service chọn giọng MẶC ĐỊNH của locale.
    # Khi dùng SSML, <voice name> trong SSML THẮNG cấu hình voice_name của SpeechConfig.
    print("\n== 2) Liệt kê voice vi-VN (get_voices_async) ==")
    speech_config = speechsdk.SpeechConfig(subscription=config["SPEECH_KEY"], region=config["SPEECH_REGION"])
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=None)
    voices_result = synthesizer.get_voices_async("vi-VN").get()
    for voice in voices_result.voices:
        print(f"  {voice.short_name:<28} {voice.gender.name:<7} type={voice.voice_type.name} styles={voice.style_list}")

    # ── 3) SSML đầy đủ phần tử + sự kiện ────────────────────────
    print("\n== 3) SSML + word boundary + bookmark ==")
    speech_config = speechsdk.SpeechConfig(subscription=config["SPEECH_KEY"], region=config["SPEECH_REGION"])
    speech_config.set_speech_synthesis_output_format(speechsdk.SpeechSynthesisOutputFormat.Audio24Khz48KBitRateMonoMp3)
    output_path = os.path.join(OUTPUT_DIR, "advanced_tts_ssml_all_elements.mp3")
    synthesizer = speechsdk.SpeechSynthesizer(
        speech_config=speech_config, audio_config=speechsdk.audio.AudioOutputConfig(filename=output_path),
    )
    # synthesis_word_boundary: mỗi từ/dấu câu/câu (boundary_type Word|Punctuation|Sentence) kèm audio_offset
    #   -> tô sáng chữ đang đọc (karaoke, e-learning). viseme_received: khẩu hình cho avatar 2D/3D.
    word_events = []
    synthesizer.synthesis_word_boundary.connect(
        lambda event: word_events.append((event.text, event.boundary_type.name, event.audio_offset / 10_000)))
    synthesizer.bookmark_reached.connect(lambda event: print(f"  [bookmark '{event.text}' tại {event.audio_offset / 10_000:.0f}ms]"))
    result = synthesizer.speak_ssml_async(SSML_DOCUMENT).get()
    if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
        print(f"  Đã lưu {output_path} ({result.audio_duration.total_seconds():.1f}s)")
        print("  10 word boundary đầu:", [f"{text}@{offset:.0f}ms({kind})" for text, kind, offset in word_events[:10]])
    else:
        # Lỗi SSML thường gặp: thiếu xmlns:mstts, voice không hỗ trợ style, sai thẻ đóng.
        print(f"  Lỗi SSML: {result.cancellation_details.error_details}")


if __name__ == "__main__":
    # Bắt lỗi để khi học thấy thông báo thân thiện thay vì traceback dài.
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/advanced_labs/15_speech_tts_output_formats_voices_ssml_elements.py
# == 1) SpeechSynthesisOutputFormat ==
#   Riff24Khz16BitMonoPcm             110446 bytes | MẶC ĐỊNH-ish: WAV chất lượng tốt, phát loa/app desktop, xử lý tiếp
#   Audio24Khz48KBitRateMonoMp3        13824 bytes | Podcast/web: file nhỏ, mọi trình duyệt phát được
#   Ogg24Khz16BitMonoOpus               9216 bytes | Streaming qua mạng yếu/mobile: Opus nén tốt, độ trễ thấp
#   Riff8Khz8BitMonoMULaw              18446 bytes | IVR/tổng đài điện thoại PSTN (G.711 μ-law 8kHz) — Bắc Mỹ/Nhật
#   Riff8Khz8BitMonoALaw               18446 bytes | Tổng đài châu Âu/VN (G.711 A-law 8kHz)
#   Raw16Khz16BitMonoPcm               73600 bytes | RAW không header: đẩy thẳng vào pipeline realtime/Teams bot
#
# == 2) Liệt kê voice vi-VN (get_voices_async) ==
#   vi-VN-HoaiMyNeural           Female  type=OnlineNeural styles=['']
#   vi-VN-NamMinhNeural          Male    type=OnlineNeural styles=['']
#
# == 3) SSML + word boundary + bookmark ==
#   [bookmark 'after_welcome' tại 1250ms]
#   Đã lưu assets\output\advanced_tts_ssml_all_elements.mp3 (27.6s)
#   10 word boundary đầu: ['Welcome@50ms(Word)', 'to@510ms(Word)', 'Contoso@620ms(Word)', '!@1250ms(Punctuation)', 'Your@1860ms(Word)', 'order@2010ms(Word)', 'number@2980ms(Word)', 'A12@3420ms(Word)', 'will@4700ms(Word)', 'arrive@4860ms(Word)']
#
# ── Đọc output ──
# - Mục 1: cùng câu khoảng 2,3 giây. PCM 24kHz to nhất (48.000 byte/giây); G.711 8kHz chỉ 8.000 byte/giây; MP3 48kbps là 6.000 byte/giây. Cỡ header WAV có thể lệch vài chục byte.
# - Riff có header WAV; Raw không có header, phải tự biết 16kHz/16-bit/mono mới phát được.
# - styles=[''] = giọng không có style cảm xúc (SDK tách chuỗi rỗng thành list 1 phần tử rỗng). Danh sách giọng có thể dài hơn.
# - Các mốc ms dùng để tô sáng chữ; bookmark là mốc bạn tự đặt. Tạo 6 file advanced_tts_* (nhỏ) và 1 MP3 khoảng 28s (~165 KB) trong assets/output.
