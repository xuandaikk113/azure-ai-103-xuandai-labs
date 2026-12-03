"""
====================================================================
LAB 07/07 · Voice Live: giọng nói thời gian thực (speech-to-speech)
--------------------------------------------------------------------
Dịch vụ      : Azure AI Voice Live
Biến .env    : SPEECH_KEY, SPEECH_REGION (hoặc FOUNDRY_PROJECT_ENDPOINT + keyless)
SDK tiền nhiệm: ghép tay azure-cognitiveservices-speech (STT) + LLM + TTS -> nay hợp nhất 1 SDK.
Chạy         : uv run 07_vision_language_and_speech/07_speech_voice_live_realtime_agent_modality.py
⚠ Lưu ý      : azure-ai-voicelive ASYNC-ONLY (cài kèm [aiohttp]). Code dưới dùng API thật
               (connect -> session.update -> vòng lặp event). Phần THU MIC / PHÁT LOA phụ thuộc
               thiết bị (sounddevice/pyaudio) nên để ở dạng chú thích — ráp vào khi chạy thật.
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os
import sys
import asyncio                  # Voice Live chạy bất đồng bộ (websocket realtime)

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
from azure.core.credentials import AzureKeyCredential

# ── SDK Voice Live (async) ──────────────────────────────────────
# azure-ai-voicelive: kết nối websocket realtime, hợp nhất STT + LLM + TTS.
from azure.ai.voicelive.aio import connect   # async client (cài: azure-ai-voicelive[aiohttp])
from azure.ai.voicelive.models import RequestSession, Modality, ServerEventType


def require_env(*names: str) -> dict:
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        (values.__setitem__(name, value) if value else missing.append(name))
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


async def main() -> None:
    cfg = require_env("SPEECH_KEY", "SPEECH_REGION")

    # Mở phiên realtime (async context manager). connect() trả về VoiceLiveConnection:
    #   - connection.session   -> cấu hình phiên (voice/modality/instructions)
    #   - connection.input_audio_buffer  -> đẩy audio micro VÀO
    #   - connection.output_audio_buffer -> nhận audio RA để phát loa
    #   - duyệt event bằng 'async for' (speech-to-speech, có LLM trả lời).
    async with connect(
        endpoint=f"wss://{cfg['SPEECH_REGION']}.voice.live.azure.com",
        credential=AzureKeyCredential(cfg["SPEECH_KEY"]),
        model="gpt-4o-realtime-preview",
    ) as connection:
        # 1) Cấu hình phiên: bật cả TEXT + AUDIO, đặt chỉ dẫn vai trò cho model.
        #    (Tuỳ chọn thêm: voice=..., input/output audio format, turn_detection — xem docs.)
        await connection.session.update(session=RequestSession(
            modalities=[Modality.TEXT, Modality.AUDIO],
            instructions="Bạn là trợ lý giọng nói tiếng Việt, trả lời ngắn gọn, thân thiện.",
        ))
        print("Đã mở phiên Voice Live. Đang nghe event...")

        # 2) GỬI audio micro: ở app thật, đọc từng khung PCM từ mic rồi:
        #       await connection.input_audio_buffer.append(audio=<pcm_bytes_base64>)
        #    (phần thu mic phụ thuộc thiết bị, vd dùng sounddevice/pyaudio — bỏ qua ở demo.)

        # 3) NHẬN event realtime và xử lý theo loại:
        async for event in connection:
            if event.type == ServerEventType.RESPONSE_AUDIO_DELTA:
                # từng mảnh audio model nói -> ghi ra loa qua output_audio_buffer/phát trực tiếp
                pass
            elif event.type == ServerEventType.RESPONSE_AUDIO_TRANSCRIPT_DELTA:
                print(event.delta, end="", flush=True)   # phụ đề (transcript) model đang nói
            elif event.type == ServerEventType.INPUT_AUDIO_BUFFER_SPEECH_STARTED:
                print("\n[người dùng bắt đầu nói]")
            elif event.type == ServerEventType.RESPONSE_DONE:
                print("\n[xong 1 lượt trả lời]")
                break                                     # demo: dừng sau 1 lượt
            elif event.type == ServerEventType.ERROR:
                print("\n[lỗi]", event.error.message)
                break


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/07_speech_voice_live_realtime_agent_modality.py
# Đã mở phiên Voice Live. Đang nghe event...
#
# [người dùng bắt đầu nói]
# Chào bạn! Mình có thể giúp gì cho bạn hôm nay?
# [xong 1 lượt trả lời]
#
# ── Đọc output ──
# - Output trên là khi đã ráp phần thu mic và endpoint đúng. Code demo không gửi audio, nên dự kiến chỉ in dòng đầu rồi đứng chờ.
# - Phụ đề về thành từng mảnh nhỏ (delta) và được in nối liền nhau; audio cũng về từng mảnh nhưng lab bỏ qua (pass).
# - [người dùng bắt đầu nói] = service nghe thấy giọng người. [xong 1 lượt trả lời] = event response.done, lab dừng ở đây.
# - Chạy nguyên bản có thể lỗi kết nối: tài liệu hiện ghi endpoint là https://<resource>.services.ai.azure.com/, khác với địa chỉ trong code.
