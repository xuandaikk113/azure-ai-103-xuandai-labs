"""
====================================================================
LAB 07/07 · Voice Live: trợ lý giọng nói thời gian thực (nói vào -> nghe trả lời)
--------------------------------------------------------------------
Dịch vụ      : Azure AI Voice Live (Microsoft Foundry resource)
Biến .env    : VOICE_LIVE_ENDPOINT (https://<foundry-resource>.services.ai.azure.com/)
               (tuỳ chọn) VOICE_LIVE_API_KEY — không đặt thì dùng keyless (az login)
               (tuỳ chọn) VOICE_LIVE_MODEL   — mặc định 'gpt-realtime'
Quyền keyless: role 'Cognitive Services User' + 'Foundry User' trên Foundry resource
SDK tiền nhiệm: ghép tay azure-cognitiveservices-speech (STT) + LLM + TTS -> azure-ai-voicelive (1 websocket).
Chạy (micro) : uv run 07_vision_language_and_speech/07_speech_voice_live_realtime_agent_modality.py
Chạy (WAV)   : uv run 07_vision_language_and_speech/07_speech_voice_live_realtime_agent_modality.py --wav cau_hoi.wav
               (máy không có micro; WAV phải PCM 16-bit, mono, 16000 hoặc 24000 Hz;
                có thể dùng assets/output/tts_vi.wav do lab 07/06 tạo ra)
Mẹo          : đeo TAI NGHE khi dùng micro để bot không nghe lại giọng của chính nó.
====================================================================
LUỒNG DỮ LIỆU (2 chiều, chạy CÙNG LÚC trên 1 websocket):

  micro/WAV --PCM16--> hàng đợi --base64--> input_audio_buffer.append ----> Voice Live
                                                                            (VAD -> model -> giọng)
  loa <--PCM16-- vùng đệm loa <----------- response.audio.delta <---------- Voice Live

7 BƯỚC: 1) kết nối  2) session.update  3) gửi audio  4) nhận audio + phụ đề
        5) ngắt lời (barge-in)  6) gọi hàm (function calling)  7) dọn tài nguyên
"""

# ── stdlib ──────────────────────────────────────────────────────
import argparse                 # đọc tham số --wav
import asyncio                  # Voice Live SDK là async-only (websocket)
import base64                   # audio GỬI đi phải là chuỗi base64
import json                     # tham số/kết quả của hàm là chuỗi JSON
import os
import sys
import threading                # khoá vùng đệm loa (callback loa chạy ở luồng khác)
import wave                     # đọc WAV câu hỏi, ghi WAV câu trả lời
from contextlib import suppress

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")   # thông báo của sys.exit() đi ra stderr
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
from dotenv import load_dotenv

# ── thu micro / phát loa ────────────────────────────────────────
# sounddevice: thu/phát âm thanh qua PortAudio (thay pyaudio trong quickstart; không cần numpy ở chế độ Raw).
import sounddevice

# ── xác thực ────────────────────────────────────────────────────
# azure-core: API key. azure-identity.aio: DefaultAzureCredential bản ASYNC (keyless).
from azure.core.credentials import AzureKeyCredential
from azure.identity.aio import DefaultAzureCredential

# ── SDK Voice Live ──────────────────────────────────────────────
# azure-ai-voicelive[aiohttp] (tiền nhiệm: ghép STT+LLM+TTS, hoặc Azure OpenAI Realtime API).
from azure.ai.voicelive.aio import connect
from azure.ai.voicelive.models import (
    AudioEchoCancellation,          # khử vọng giọng bot từ loa lọt vào micro
    AudioInputTranscriptionOptions, # chép lời người dùng ra chữ
    AudioNoiseReduction,            # khử ồn phía server
    AzureSemanticVadMultilingual,   # VAD theo ngữ nghĩa: đoán khi nào người dùng nói xong
    AzureStandardVoice,             # giọng Azure neural
    FunctionCallOutputItem,         # kết quả hàm gửi lại cho model
    FunctionTool,                   # khai báo hàm cho model
    InputAudioFormat,
    Modality,
    OutputAudioFormat,
    RequestSession,                 # toàn bộ cấu hình phiên
    ResponseStatus,
    ServerEventType,                # loại event server gửi về
)

OUTPUT_SAMPLE_RATE = 24000          # pcm16 của Voice Live trả về: 24 kHz, mono, 16-bit
BYTES_PER_SAMPLE = 2                # 16-bit = 2 byte
CHUNK_MILLISECONDS = 50             # gửi mỗi khung 50 ms: đủ nhanh mà không quá nhiều gói
WAV_MODE_TIMEOUT_SECONDS = 60
REPLY_PATH = os.path.join("assets", "output", "voice_live_reply.wav")

# Dữ liệu giả cho function calling (app thật: truy vấn CSDL/API).
FAKE_ORDERS = {"1001": "đang giao, dự kiến tới ngày mai", "1002": "đã giao"}

ORDER_STATUS_TOOL = FunctionTool(
    name="get_order_status",
    description="Tra trạng thái đơn hàng theo mã đơn.",
    parameters={                    # JSON Schema: model dựa vào đây để điền tham số
        "type": "object",
        "properties": {"order_id": {"type": "string", "description": "Mã đơn, chỉ gồm chữ số, vd 1001"}},
        "required": ["order_id"],
    },
)


def require_env(*names: str) -> dict:
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        (values.__setitem__(name, value) if value else missing.append(name))
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


def run_function(name: str, arguments: str) -> str:
    """Chạy hàm model yêu cầu. Lỗi cũng trả về JSON để model biết mà nói lại với người dùng."""
    if name != "get_order_status":
        return json.dumps({"error": f"Không có hàm {name}"}, ensure_ascii=False)
    try:
        order_id = str(json.loads(arguments)["order_id"])
    except (ValueError, KeyError, TypeError):
        return json.dumps({"error": "Thiếu order_id"}, ensure_ascii=False)
    return json.dumps(
        {"order_id": order_id, "status": FAKE_ORDERS.get(order_id, "không tìm thấy")}, ensure_ascii=False
    )


def read_wav(path: str) -> tuple[bytes, int]:
    """Đọc WAV câu hỏi -> (dữ liệu PCM thô, tần số lấy mẫu). Sai định dạng thì báo rõ."""
    with wave.open(path, "rb") as wav_file:
        sample_rate = wav_file.getframerate()
        is_valid = (
            wav_file.getnchannels() == 1
            and wav_file.getsampwidth() == BYTES_PER_SAMPLE
            and sample_rate in (16000, 24000)
        )
        if not is_valid:
            raise ValueError("WAV phải là PCM 16-bit, mono, 16000 hoặc 24000 Hz.")
        return wav_file.readframes(wav_file.getnframes()), sample_rate


class Speaker:
    """Vùng đệm + loa. Audio về NHANH hơn tốc độ phát nên phải xếp hàng trong vùng đệm."""

    def __init__(self) -> None:
        self._buffer = bytearray()
        self._lock = threading.Lock()
        self.received = bytearray()          # giữ toàn bộ câu trả lời để ghi ra file WAV
        self._stream = sounddevice.RawOutputStream(
            samplerate=OUTPUT_SAMPLE_RATE, channels=1, dtype="int16", callback=self._fill
        )

    def _fill(self, output_data, frame_count, time_info, status) -> None:
        """Loa gọi hàm này khi cần thêm audio; thiếu thì đệm số 0 (im lặng)."""
        with self._lock:
            chunk = bytes(self._buffer[: len(output_data)])
            del self._buffer[: len(chunk)]
        output_data[:] = chunk.ljust(len(output_data), b"\x00")

    def play(self, pcm: bytes) -> None:
        with self._lock:
            self._buffer.extend(pcm)
        self.received.extend(pcm)

    def clear(self) -> None:
        """Ngắt lời: bỏ phần audio chưa phát -> bot im ngay."""
        with self._lock:
            self._buffer.clear()

    async def wait_until_finished(self) -> None:
        while True:
            with self._lock:
                if not self._buffer:
                    return
            await asyncio.sleep(0.1)

    def __enter__(self):
        self._stream.start()
        return self

    def __exit__(self, *exception_info) -> None:
        self._stream.close()


def build_session(model: str, input_sample_rate: int) -> RequestSession:
    """BƯỚC 2: cấu hình phiên."""
    # Model realtime tự 'nghe' audio -> chép lời bằng whisper-1; model chữ (gpt-4.1...) đi qua azure-speech.
    if "realtime" in model:
        transcription = AudioInputTranscriptionOptions(model="whisper-1", language="vi")
    else:
        transcription = AudioInputTranscriptionOptions(model="azure-speech", language="vi-VN")

    return RequestSession(
        modalities=[Modality.TEXT, Modality.AUDIO],             # phải có AUDIO thì bot mới nói
        instructions=(
            "Bạn là trợ lý giọng nói tiếng Việt của Contoso. Trả lời tối đa 2 câu. "
            "Khi khách hỏi đơn hàng, hãy gọi get_order_status; thiếu mã đơn thì hỏi lại."
        ),
        voice=AzureStandardVoice(name="vi-VN-HoaiMyNeural"),
        input_audio_format=InputAudioFormat.PCM16,
        input_audio_sampling_rate=input_sample_rate,            # phải KHỚP audio gửi lên, lệch là méo tiếng
        output_audio_format=OutputAudioFormat.PCM16,
        # VAD tự cắt lượt: im lặng 500 ms -> coi như nói xong -> server TỰ tạo câu trả lời.
        turn_detection=AzureSemanticVadMultilingual(
            threshold=0.5,
            prefix_padding_ms=300,                              # giữ 300 ms trước lúc nói để không mất âm đầu
            silence_duration_ms=500,
            create_response=True,                               # nên KHÔNG cần tự gọi commit()/response.create()
            interrupt_response=True,                            # cho phép người dùng cắt lời bot
            auto_truncate=True,                                 # cắt phần trả lời bị ngắt khỏi ngữ cảnh
        ),
        input_audio_noise_reduction=AudioNoiseReduction(type="azure_deep_noise_suppression"),
        input_audio_echo_cancellation=AudioEchoCancellation(),
        input_audio_transcription=transcription,
        tools=[ORDER_STATUS_TOOL],
        tool_choice="auto",                                     # model tự quyết khi nào gọi hàm
    )


async def append_audio(connection, pcm: bytes) -> None:
    """BƯỚC 3: gửi 1 khung audio. append() nhận CHUỖI base64, không nhận bytes."""
    await connection.input_audio_buffer.append(audio=base64.b64encode(pcm).decode("ascii"))


async def send_microphone(connection, sample_rate: int) -> None:
    """Micro -> hàng đợi -> Voice Live, tới khi bị huỷ."""
    audio_queue: asyncio.Queue = asyncio.Queue()
    event_loop = asyncio.get_running_loop()

    def on_audio(input_data, frame_count, time_info, status) -> None:
        # Chạy ở LUỒNG của sounddevice: không được await, chỉ chuyển dữ liệu về event loop.
        event_loop.call_soon_threadsafe(audio_queue.put_nowait, bytes(input_data))

    # Không ghi device= -> dùng MICRO MẶC ĐỊNH của hệ điều hành (không cần tên micro).
    # Muốn chọn micro khác: xem danh sách bằng `uv run python -m sounddevice`, rồi thêm device=<số thứ tự>.
    with sounddevice.RawInputStream(
        samplerate=sample_rate, channels=1, dtype="int16",
        blocksize=sample_rate * CHUNK_MILLISECONDS // 1000, callback=on_audio,
    ):
        while True:
            await append_audio(connection, await audio_queue.get())


async def send_wav(connection, pcm: bytes, sample_rate: int) -> None:
    """Giả lập micro: gửi WAV đúng tốc độ thật, rồi gửi 2 giây im lặng để VAD biết đã nói xong."""
    chunk_size = sample_rate * BYTES_PER_SAMPLE * CHUNK_MILLISECONDS // 1000
    audio = pcm + bytes(sample_rate * BYTES_PER_SAMPLE * 2)
    for start in range(0, len(audio), chunk_size):
        await append_audio(connection, audio[start:start + chunk_size])
        await asyncio.sleep(CHUNK_MILLISECONDS / 1000)


async def wait_until_session_ready(connection) -> None:
    """Đợi session.updated rồi mới gửi audio; lỗi cấu hình thì dừng luôn."""
    async for event in connection:
        if event.type == ServerEventType.SESSION_UPDATED:
            return
        if event.type == ServerEventType.ERROR:
            raise RuntimeError(f"Cấu hình phiên bị từ chối: {event.error.message}")
    raise RuntimeError("Kết nối đóng trước khi phiên sẵn sàng.")


async def handle_events(connection, speaker: Speaker, stop_after_answer: bool) -> None:
    """BƯỚC 4-6: nhận event, phát loa, xử lý ngắt lời và gọi hàm."""
    pending_calls = []              # các hàm model yêu cầu trong lượt hiện tại
    current_response_id = None
    interrupted_response_id = None  # lượt bị cắt lời: bỏ audio đến muộn của lượt này

    async for event in connection:
        # ── người dùng nói ──
        if event.type == ServerEventType.INPUT_AUDIO_BUFFER_SPEECH_STARTED:
            # BƯỚC 5 · NGẮT LỜI: server tự huỷ câu trả lời, client phải tự xoá audio đang chờ phát.
            interrupted_response_id = current_response_id
            speaker.clear()
            print("\n[bắt đầu nói]")
        elif event.type == ServerEventType.INPUT_AUDIO_BUFFER_SPEECH_STOPPED:
            print("[nói xong, đang xử lý]")
        elif event.type == ServerEventType.CONVERSATION_ITEM_INPUT_AUDIO_TRANSCRIPTION_COMPLETED:
            # Chép lời chạy SONG SONG với model nên có thể in SAU câu trả lời.
            print(f"\nBạn : {event.transcript.strip()}")
        elif event.type == ServerEventType.CONVERSATION_ITEM_INPUT_AUDIO_TRANSCRIPTION_FAILED:
            print(f"\n[không chép được lời] {event.error.message}")

        # ── bot trả lời ──
        elif event.type == ServerEventType.RESPONSE_CREATED:
            current_response_id = event.response.id
        elif event.type == ServerEventType.RESPONSE_AUDIO_DELTA:
            if event.response_id != interrupted_response_id:
                speaker.play(event.delta)                   # SDK đã giải base64 -> bytes PCM16
        elif event.type == ServerEventType.RESPONSE_AUDIO_TRANSCRIPT_DELTA:
            if event.response_id != interrupted_response_id:
                print(event.delta, end="", flush=True)      # phụ đề về từng mảnh nhỏ

        # ── BƯỚC 6 · GỌI HÀM ──
        elif event.type == ServerEventType.RESPONSE_FUNCTION_CALL_ARGUMENTS_DONE:
            pending_calls.append(event)                     # chờ response.done rồi mới trả kết quả

        elif event.type == ServerEventType.RESPONSE_DONE:
            current_response_id = None
            status = event.response.status
            calls, pending_calls = pending_calls, []
            if status == ResponseStatus.CANCELLED:
                print("\n[câu trả lời bị ngắt]")
                continue
            if status == ResponseStatus.FAILED:
                print("\n[câu trả lời bị lỗi]", event.response.status_details)
            if event.response.usage:
                print(f"\n[xong lượt | token vào {event.response.usage.input_tokens}, "
                      f"ra {event.response.usage.output_tokens}]")
            for call in calls:
                output = run_function(call.name, call.arguments)
                print(f"[gọi hàm] {call.name}({call.arguments}) -> {output}")
                await connection.conversation.item.create(
                    item=FunctionCallOutputItem(call_id=call.call_id, output=output)   # call_id phải khớp
                )
            if calls:
                await connection.response.create()          # có kết quả hàm -> yêu cầu model nói tiếp
            elif stop_after_answer:
                return

        elif event.type == ServerEventType.ERROR:
            # Đa số lỗi không làm đứt phiên: in ra rồi nghe tiếp.
            print(f"\n[lỗi] {event.error.message}")

    raise RuntimeError("Kết nối Voice Live đã đóng.")


async def talk(connection, speaker: Speaker, model: str, wav_path: str | None) -> None:
    """Chạy CÙNG LÚC 2 việc: gửi audio và nhận event."""
    pcm, input_sample_rate = read_wav(wav_path) if wav_path else (b"", 24000)

    await connection.session.update(session=build_session(model, input_sample_rate))
    await wait_until_session_ready(connection)
    print("Phiên đã sẵn sàng.", f"Đang gửi {wav_path}..." if wav_path else "Hãy nói. Nhấn Ctrl+C để dừng.")

    if wav_path:
        sender = asyncio.create_task(send_wav(connection, pcm, input_sample_rate))
        receiver = asyncio.create_task(handle_events(connection, speaker, stop_after_answer=True))
    else:
        # Bot chào trước: kiểm tra loa ngay, chưa cần nói.
        await connection.response.create(additional_instructions="Hãy chào khách một câu ngắn.")
        sender = asyncio.create_task(send_microphone(connection, input_sample_rate))
        receiver = asyncio.create_task(handle_events(connection, speaker, stop_after_answer=False))

    try:
        async with asyncio.timeout(WAV_MODE_TIMEOUT_SECONDS if wav_path else None):
            # Một trong hai việc LỖI thì dừng ngay (vd rút micro); gửi xong WAV thì vẫn chờ trả lời.
            await asyncio.gather(sender, receiver)
            await speaker.wait_until_finished()
    except TimeoutError:
        raise RuntimeError("Không có câu trả lời. WAV có tiếng nói rõ không?") from None
    finally:
        # BƯỚC 7a: dừng 2 việc nền.
        for task in (sender, receiver):
            task.cancel()
        await asyncio.gather(sender, receiver, return_exceptions=True)


def save_reply(audio: bytes) -> None:
    """Ghi phần audio bot đã gửi (kể cả đoạn bị ngắt lời) để nghe lại."""
    if not audio:
        return
    os.makedirs(os.path.dirname(REPLY_PATH), exist_ok=True)
    with wave.open(REPLY_PATH, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(BYTES_PER_SAMPLE)
        wav_file.setframerate(OUTPUT_SAMPLE_RATE)
        wav_file.writeframes(audio)
    seconds = len(audio) / (OUTPUT_SAMPLE_RATE * BYTES_PER_SAMPLE)
    print(f"\nĐã lưu giọng bot: {REPLY_PATH} ({seconds:.1f} giây)")


async def main(wav_path: str | None) -> None:
    config = require_env("VOICE_LIVE_ENDPOINT")
    api_key = os.getenv("VOICE_LIVE_API_KEY")
    model = os.getenv("VOICE_LIVE_MODEL", "gpt-realtime")

    # Kiểm tra micro TRƯỚC khi mở phiên (phiên tính tiền).
    if not wav_path:
        try:
            sounddevice.query_devices(kind="input")
        except (sounddevice.PortAudioError, ValueError):
            sys.exit("[KHÔNG CÓ MICRO] Bật micro mặc định, hoặc chạy lại với --wav <file.wav>.")

    credential = AzureKeyCredential(api_key) if api_key else DefaultAzureCredential()
    try:
        with Speaker() as speaker:
            try:
                # BƯỚC 1: mở websocket. SDK tự đổi https -> wss và thêm /voice-live/realtime.
                async with connect(
                    endpoint=config["VOICE_LIVE_ENDPOINT"], credential=credential, model=model,
                ) as connection:
                    await talk(connection, speaker, model, wav_path)
            finally:
                save_reply(bytes(speaker.received))     # BƯỚC 7b: lưu cả khi nhấn Ctrl+C
    finally:
        if isinstance(credential, DefaultAzureCredential):
            await credential.close()                    # BƯỚC 7c


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Trợ lý giọng nói Voice Live")
    parser.add_argument("--wav", help="file WAV câu hỏi (khi không có micro)")
    arguments = parser.parse_args()
    try:
        with suppress(KeyboardInterrupt):               # Ctrl+C = kết thúc bình thường
            asyncio.run(main(arguments.wav))
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chạy với server giả, chưa chạy thật trên Azure; câu chữ/token sẽ khác) ──
# $ uv run 07_vision_language_and_speech/07_speech_voice_live_realtime_agent_modality.py
# Phiên đã sẵn sàng. Hãy nói. Nhấn Ctrl+C để dừng.
# Xin chào, Contoso xin nghe!
# [bắt đầu nói]
#
# [câu trả lời bị ngắt]
# [nói xong, đang xử lý]
#
# Bạn : Đơn hàng 1001 của tôi tới đâu rồi?
#
# [xong lượt | token vào 310, ra 22]
# [gọi hàm] get_order_status({"order_id":"1001"}) -> {"order_id": "1001", "status": "đang giao, dự kiến tới ngày mai"}
# Đơn 1001 đang giao, dự kiến tới ngày mai.
# [xong lượt | token vào 365, ra 74]
# ^C
# Đã lưu giọng bot: assets\outputoice_live_reply.wav (4.5 giây)
#
# ── Các event chính theo thứ tự (rút gọn) ──
# session.updated                             -> cấu hình được nhận, bắt đầu gửi audio
# response.created / response.audio.delta     -> bot chào, audio về từng mảnh PCM16
# input_audio_buffer.speech_started           -> khách cắt lời: xoá vùng đệm loa
# response.done (status = cancelled)          -> lời chào bị huỷ
# input_audio_buffer.speech_stopped           -> VAD thấy khách nói xong
# response.function_call_arguments.done       -> {"name": "get_order_status", "call_id": "...", "arguments": "{...}"}
# response.done (status = completed)          -> lúc này client mới gửi kết quả hàm + response.create
# response.audio.delta ... response.done      -> bot đọc kết quả
#
# ── Đọc output ──
# - Có 2 lượt "[xong lượt]" cho 1 câu hỏi: lượt 1 model chỉ yêu cầu gọi hàm, lượt 2 mới nói câu trả lời.
# - Dòng "Bạn :" là bản chép lời chạy song song, có thể hiện muộn hơn câu trả lời.
# - "[câu trả lời bị ngắt]" chỉ hiện khi khách nói chen ngang lúc model chưa tạo xong câu trả lời.
# - File WAV là 24 kHz, mono, 16-bit: khoảng 48 KB mỗi giây.

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Thử hội thoại giọng nói thời gian thực trong New Foundry.
#
# Trước tiên: Bật công tắc "New Foundry" ở banner trên cùng của portal (ON) trước khi làm.
#
# Mục tiêu: Thử speech-to-speech realtime (nói vào → nghe model trả lời bằng giọng).
#
# Chuẩn bị:
#   - Foundry project + model realtime (vd gpt-realtime).
#
# Các bước trên Portal:
#   1. Mở playground
#      New Foundry → Playground → chọn Voice Live / Audio (realtime).
#   2. Cấu hình
#      Chọn model realtime + voice + modality audio.
#   3. Nói & nghe
#      Bật micro → nói → nghe model trả lời bằng giọng (speech-to-speech).
#
# Nghiệm thu: Hội thoại giọng nói 2 chiều hoạt động.
#
# Lưu ý thi: Voice Live hợp nhất STT+LLM+TTS realtime; SDK async (azure-ai-voicelive).
#
# Tham khảo:
#   - Foundry playgrounds (image/video/audio)
#     https://learn.microsoft.com/azure/foundry/concepts/concept-playgrounds
#   - Voice Live
#     https://learn.microsoft.com/azure/ai-services/speech-service/voice-live
