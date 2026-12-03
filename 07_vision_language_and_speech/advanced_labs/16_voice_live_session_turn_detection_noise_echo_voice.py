"""
====================================================================
LAB 07/ADV-16 · Voice Live: mọi tuỳ chọn session.update
                modalities, voice (openai / azure-standard / azure-custom / azure-personal / realtime-native),
                turn_detection (server_vad / azure_semantic_vad / _en / _multilingual + EOU),
                input_audio_noise_reduction, input_audio_echo_cancellation, input_audio_transcription,
                audio format/sampling rate, temperature, max_response_output_tokens, timestamps
--------------------------------------------------------------------
Dịch vụ       : Azure AI Voice Live (Microsoft Foundry resource)
Biến .env     : VOICE_LIVE_ENDPOINT (https://<foundry-resource>.services.ai.azure.com/)
                (tuỳ chọn) VOICE_LIVE_API_KEY — không đặt thì dùng keyless DefaultAzureCredential
                (tuỳ chọn) VOICE_LIVE_MODEL   — mặc định 'gpt-realtime'
SDK tiền nhiệm: tự ghép Speech SDK (STT) + Azure OpenAI (LLM) + Speech SDK (TTS), hoặc Azure OpenAI
                Realtime API -> azure-ai-voicelive (1 websocket, thêm Azure VAD/noise/echo/voice).
Chạy          : uv run 07_vision_language_and_speech/advanced_labs/16_voice_live_session_turn_detection_noise_echo_voice.py
====================================================================
Lab KHÔNG cần micro: áp từng cấu hình bằng session.update, đọc lại session.updated để xem service
chấp nhận gì, rồi gửi 1 câu TEXT và nhận trả lời TEXT (modalities=[TEXT]) để chứng minh phiên chạy.
⚠ SDK FACT (1.3.1): AudioNoiseReduction.type gợi ý 'azure_deep_noise_suppression' | 'near_field' | 'far_field';
  docs 2026 bổ sung 'azure_deep_noise_suppression_headset' | 'azure_personal_noise_suppression' (truyền str được).
  near_field/far_field là kiểu của Azure OpenAI Realtime API.
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường
import sys                      # thoát chương trình khi thiếu cấu hình
import asyncio                  # Voice Live SDK là async-only (websocket)

# Windows: console mặc định cp1252 không in được tiếng Việt -> ép stdout sang UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp file .env vào os.environ.
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
# azure-core: AzureKeyCredential (API key). azure-identity.aio: DefaultAzureCredential bản ASYNC (keyless,
# role Cognitive Services User + Foundry User, scope https://ai.azure.com/.default).
from azure.core.credentials import AzureKeyCredential
from azure.identity.aio import DefaultAzureCredential

# ── SDK Voice Live ──────────────────────────────────────────────
# azure-ai-voicelive[aiohttp] (tiền nhiệm: Azure OpenAI Realtime API qua openai SDK / ghép STT+LLM+TTS).
from azure.ai.voicelive.aio import connect
from azure.ai.voicelive.models import (
    RequestSession,                 # cấu hình phiên
    Modality,                       # text | audio | animation | avatar
    ServerEventType,                # loại event server gửi về
    ServerVad,                      # turn detection theo NĂNG LƯỢNG âm thanh
    AzureSemanticVad,               # turn detection theo NGỮ NGHĨA (chủ yếu tiếng Anh)
    AzureSemanticVadMultilingual,   # semantic VAD đa ngôn ngữ (en, es, fr, it, de, ja, pt, zh, ko, hi)
    AzureSemanticDetection,         # end-of-utterance (EOU) detection: chờ người nói nói XONG ý
    AudioNoiseReduction,            # khử ồn phía server
    AudioEchoCancellation,          # khử vọng (echo) giọng bot từ loa lọt vào micro
    AudioInputTranscriptionOptions, # model chép lời input (azure-speech, gpt-4o-transcribe, whisper-1...)
    AzureStandardVoice,             # giọng Azure neural/HD prebuilt
    OpenAIVoice,                    # giọng OpenAI (alloy, ash, coral... — chỉ với model gpt-realtime)
    InputAudioFormat,               # pcm16 | g711_ulaw | g711_alaw
    OutputAudioFormat,              # pcm16 | pcm16_8000hz | pcm16_16000hz | g711_ulaw | g711_alaw
    UserMessageItem,                # item hội thoại của user
    InputTextContentPart,           # nội dung text trong item
)

# Mỗi cấu hình = 1 tình huống thực tế. (Các giá trị mặc định ghi trong comment.)
SESSION_SCENARIOS = [
    (
        "Kiosk ồn ở sảnh, khách đứng XA micro, loa ngoài",
        RequestSession(
            modalities=[Modality.TEXT],                                  # demo text; app thật: [TEXT, AUDIO]
            # server_vad (MẶC ĐỊNH): dựa năng lượng âm thanh. threshold [0.01,1) mặc định 0.5 — TĂNG khi ồn
            # để tiếng ồn không bị coi là giọng nói. silence_duration_ms mặc định 500. prefix_padding_ms 400.
            turn_detection=ServerVad(threshold=0.7, silence_duration_ms=600, prefix_padding_ms=400),
            # Khử ồn mạnh, ưu tiên người gần micro.
            input_audio_noise_reduction=AudioNoiseReduction(type="azure_deep_noise_suppression"),
            # Echo cancellation phía server: loa ngoài phát giọng bot -> micro thu lại -> bot tự "nghe chính mình".
            # reference_source='server' + channels=1 (mặc định) | 'client' + channels=2 (Live-Reference AEC).
            input_audio_echo_cancellation=AudioEchoCancellation(),
        ),
    ),
    (
        "Tổng đài CSKH tiếng Việt: khách hay ngập ngừng 'ờ... à...', không muốn bot chen ngang",
        RequestSession(
            modalities=[Modality.TEXT],
            # azure_semantic_vad*: dùng NGỮ NGHĨA để biết người nói đã xong ý chưa (dùng được với MỌI model).
            # remove_filler_words=True: bỏ qua 'umm, ah...' khi bot đang nói -> giảm barge-in nhầm (mặc định False).
            # interrupt_response (mặc định True): cho phép người dùng cắt lời bot (barge-in).
            # end_of_utterance_detection: model EOU chờ hết câu; threshold_level low|medium|high|default, timeout_ms.
            turn_detection=AzureSemanticVadMultilingual(
                languages=["vi", "en"],
                remove_filler_words=True,
                silence_duration_ms=800,
                interrupt_response=True,
                end_of_utterance_detection=AzureSemanticDetection(threshold_level="low", timeout_ms=1500),
            ),
            # Chép lời input bằng Azure Speech (hỗ trợ phrase_list + custom_speech endpoint).
            input_audio_transcription=AudioInputTranscriptionOptions(
                model="azure-speech", language="vi-VN", phrase_list=["Contoso", "XQ-900"],
            ),
            voice=AzureStandardVoice(name="vi-VN-HoaiMyNeural", rate="1.1"),   # rate 0.5..1.5
        ),
    ),
    (
        "Trợ lý tiếng Anh trên headset (không echo), cần phản hồi nhanh, giọng OpenAI",
        RequestSession(
            modalities=[Modality.TEXT],
            turn_detection=AzureSemanticVad(silence_duration_ms=400, remove_filler_words=True),
            voice=OpenAIVoice(name="alloy"),        # chỉ hợp lệ với model gpt-realtime/gpt-realtime-mini
            temperature=0.6,                         # độ ngẫu nhiên (SDK doc: 0.0-1.0, mặc định 0.7)
            max_response_output_tokens=200,          # giới hạn độ dài trả lời (mặc định 'inf')
        ),
    ),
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


async def wait_for_event(connection, wanted_types: set, timeout_seconds: float = 20.0):
    """Đọc event tới khi gặp 1 loại trong wanted_types (hoặc ERROR) rồi trả về event đó."""
    async def read_until_match():
        while True:
            event = await connection.recv()      # đọc 1 event server (typed ServerEvent)
            if event.type in wanted_types or event.type == ServerEventType.ERROR:
                return event
    return await asyncio.wait_for(read_until_match(), timeout=timeout_seconds)


async def main() -> None:
    config = require_env("VOICE_LIVE_ENDPOINT")
    api_key = os.getenv("VOICE_LIVE_API_KEY")
    model = os.getenv("VOICE_LIVE_MODEL", "gpt-realtime")
    credential = AzureKeyCredential(api_key) if api_key else DefaultAzureCredential()

    async with connect(endpoint=config["VOICE_LIVE_ENDPOINT"], credential=credential, model=model) as connection:
        # Lần update ĐẦU: chốt định dạng audio — input_audio_format / input_audio_sampling_rate /
        # echo reference_source / channels KHÔNG đổi được giữa phiên.
        #   input pcm16 + 24000Hz (mặc định) cho app web/mobile; g711_ulaw/alaw + 8000Hz cho tổng đài SIP/PSTN.
        await connection.session.update(session=RequestSession(
            input_audio_format=InputAudioFormat.PCM16,
            input_audio_sampling_rate=24000,
            output_audio_format=OutputAudioFormat.PCM16,
            output_audio_timestamp_types=["word"],   # trả mốc thời gian từng từ của audio bot (phụ đề)
            instructions="Bạn là trợ lý ngắn gọn. Trả lời tối đa 1 câu.",
        ))
        await wait_for_event(connection, {ServerEventType.SESSION_UPDATED})

        for scenario, session in SESSION_SCENARIOS:
            print(f"\n== {scenario}")
            await connection.session.update(session=session)
            event = await wait_for_event(connection, {ServerEventType.SESSION_UPDATED})
            if event.type == ServerEventType.ERROR:
                print(f"   LỖI cấu hình: {event.error.message}")
                continue
            applied = event.session
            print(f"   turn_detection = {applied.get('turn_detection')}")
            print(f"   noise_reduction = {applied.get('input_audio_noise_reduction')} | "
                  f"echo = {applied.get('input_audio_echo_cancellation')}")
            print(f"   voice = {applied.get('voice')}")

        # Chứng minh phiên chạy: gửi 1 câu TEXT, nhận trả lời TEXT.
        await connection.conversation.item.create(
            item=UserMessageItem(content=[InputTextContentPart(text="Chào bạn, Voice Live là gì?")]),
        )
        await connection.response.create()
        print("\n== Trả lời của model:")

        async def print_response() -> None:
            while True:
                event = await connection.recv()
                if event.type == ServerEventType.RESPONSE_TEXT_DELTA:
                    print(event.delta, end="", flush=True)
                elif event.type in (ServerEventType.RESPONSE_DONE, ServerEventType.ERROR):
                    print("\n[xong]" if event.type == ServerEventType.RESPONSE_DONE else f"\n[lỗi] {event.error.message}")
                    return

        await asyncio.wait_for(print_response(), timeout=30)

    if isinstance(credential, DefaultAzureCredential):
        await credential.close()   # dọn tài nguyên credential async

    # Tham chiếu nhanh các voice type khác (không chạy):
    #   AzureCustomVoice(name='<tên CNV>', endpoint_id='<deployment id>')    -> giọng thương hiệu Custom Neural Voice.
    #   AzurePersonalVoice(name='<speakerProfileId>', model='DragonLatestNeural') -> personal voice (clone có consent).
    #   AzureRealtimeNativeVoice(name='ava') -> chỉ với model 'azure-realtime'.
    #   AzureStandardVoice(name='en-US-Ava:DragonHDLatestNeural', temperature=0.8) -> HD voice (temperature riêng cho HD).


if __name__ == "__main__":
    # Bắt lỗi để khi học thấy thông báo thân thiện thay vì traceback dài.
    try:
        asyncio.run(main())
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/advanced_labs/16_voice_live_session_turn_detection_noise_echo_voice.py
#
# == Kiosk ồn ở sảnh, khách đứng XA micro, loa ngoài
#    turn_detection = {'threshold': 0.7, 'silence_duration_ms': 600, 'prefix_padding_ms': 400, 'type': 'server_vad'}
#    noise_reduction = {'type': 'azure_deep_noise_suppression'} | echo = {'type': 'server_echo_cancellation'}
#    voice = {'name': 'alloy', 'type': 'openai'}
#
# == Tổng đài CSKH tiếng Việt: khách hay ngập ngừng 'ờ... à...', không muốn bot chen ngang
#    turn_detection = {'languages': ['vi', 'en'], 'remove_filler_words': True, 'silence_duration_ms': 800, 'interrupt_response': True, 'end_of_utterance_detection': {'threshold_level': 'low', 'timeout_ms': 1500, 'model': 'semantic_detection_v1'}, 'type': 'azure_semantic_vad_multilingual'}
#    noise_reduction = {'type': 'azure_deep_noise_suppression'} | echo = {'type': 'server_echo_cancellation'}
#    voice = {'name': 'vi-VN-HoaiMyNeural', 'rate': '1.1', 'type': 'azure-standard'}
#
# == Trợ lý tiếng Anh trên headset (không echo), cần phản hồi nhanh, giọng OpenAI
#    turn_detection = {'silence_duration_ms': 400, 'remove_filler_words': True, 'type': 'azure_semantic_vad'}
#    noise_reduction = {'type': 'azure_deep_noise_suppression'} | echo = {'type': 'server_echo_cancellation'}
#    voice = {'name': 'alloy', 'type': 'openai'}
#
# == Trả lời của model:
# Voice Live là dịch vụ của Azure giúp tạo trợ lý giọng nói trò chuyện theo thời gian thực.
# [xong]
#
# ── Đọc output ──
# - Service thật thường in thêm các field mặc định (vd create_response) và thứ tự field có thể khác.
# - So 'type' của turn_detection: server_vad nghe âm lượng; azure_semantic_vad hiểu nghĩa câu; bản multilingual cho nhiều ngôn ngữ.
# - session.update chỉ đổi field được gửi: noise/echo của tình huống 1 vẫn còn ở tình huống 2 và 3 (dự kiến). Giọng ở tình huống 1 là mặc định, có thể khác.
# - threshold 0.7 (cao) = khó bị tiếng ồn kích hoạt. silence_duration_ms = im lặng bao lâu thì coi là nói xong. Lab chỉ nhận text, không tạo file.
