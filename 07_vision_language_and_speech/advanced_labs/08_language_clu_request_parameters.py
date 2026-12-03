"""
====================================================================
LAB 07/ADV-08 · CLU: mọi tham số của request analyze_conversation
                (projectName/deploymentName, verbose, isLoggingEnabled, stringIndexType,
                 conversationItem.language/participantId/modality, directTarget cho orchestration)
--------------------------------------------------------------------
Dịch vụ       : Azure AI Language - Conversational Language Understanding (CLU)
Biến .env     : LANGUAGE_ENDPOINT, LANGUAGE_API_KEY, CLU_PROJECT_NAME, CLU_DEPLOYMENT_NAME
                (tuỳ chọn) CLU_ORCHESTRATION_PROJECT_NAME, CLU_ORCHESTRATION_DEPLOYMENT_NAME
SDK tiền nhiệm: LUIS (azure-cognitiveservices-language-luis, retire 2025-10-01) -> CLU;
                QnA Maker -> custom question answering (cũng gọi qua orchestration workflow).
Chạy          : uv run 07_vision_language_and_speech/advanced_labs/08_language_clu_request_parameters.py
====================================================================
⚠ SDK FACT: azure-ai-language-conversations 1.1.0 KHÔNG có model class — task là dict JSON
  (camelCase y hệt REST). Client chỉ có analyze_conversation (đồng bộ, CLU/orchestration) và
  begin_conversation_analysis (LRO: conversation summarization, conversation PII).
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường
import sys                      # thoát chương trình khi thiếu cấu hình
import json                     # in kết quả JSON gọn

# Windows: console mặc định cp1252 không in được tiếng Việt -> ép stdout sang UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp file .env vào os.environ.
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
# azure-core: AzureKeyCredential (API key) + HttpResponseError (lỗi HTTP).
from azure.core.credentials import AzureKeyCredential
from azure.core.exceptions import HttpResponseError

# ── SDK CLU ─────────────────────────────────────────────────────
# azure-ai-language-conversations: ConversationAnalysisClient (tiền nhiệm: LUISRuntimeClient của LUIS).
from azure.ai.language.conversations import ConversationAnalysisClient

UTTERANCE = "Đặt 2 vé 👍 bay đi Đà Nẵng ngày mai"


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


def build_clu_task(project_name: str, deployment_name: str, *, verbose: bool,
                   is_logging_enabled: bool, string_index_type: str, language: str) -> dict:
    """Dựng body task 'Conversation' với đầy đủ tham số tuỳ chọn."""
    return {
        "kind": "Conversation",                       # 'Conversation' = CLU/orchestration đồng bộ
        "analysisInput": {
            "conversationItem": {
                "id": "1",                            # id lượt nói (bắt buộc)
                "participantId": "user-42",           # ai nói (bắt buộc) — dùng khi log/phân tích
                "text": UTTERANCE,
                "language": language,                 # ngôn ngữ câu; bỏ trống = ngôn ngữ chính của project
                "modality": "text",                   # 'text' (mặc định) | 'transcript' (từ STT, có thêm itn/lexical)
            }
        },
        "parameters": {
            "projectName": project_name,              # tên project CLU (bắt buộc)
            "deploymentName": deployment_name,        # tên deployment (bắt buộc) -> chọn đúng model đã train/deploy
            "verbose": verbose,                       # True -> entity trả THÊM extraInformation/resolutions
                                                      #   (vd DateTime 'ngày mai' -> 2026-12-02; số '2' -> 2)
            "isLoggingEnabled": is_logging_enabled,   # True -> lưu utterance để xem/label lại trong
                                                      #   Language Studio (active learning). Mặc định False.
            "stringIndexType": string_index_type,     # 'TextElement_V8' (mặc định REST) | 'UnicodeCodePoint' | 'Utf16CodeUnit'
        },
    }


def main() -> None:
    config = require_env("LANGUAGE_ENDPOINT", "LANGUAGE_API_KEY", "CLU_PROJECT_NAME", "CLU_DEPLOYMENT_NAME")
    client = ConversationAnalysisClient(config["LANGUAGE_ENDPOINT"], AzureKeyCredential(config["LANGUAGE_API_KEY"]))

    # ── 1) verbose False vs True ────────────────────────────────
    # False: chỉ category/text/offset/confidence của entity -> đủ cho routing intent.
    # True : thêm resolutions (giá trị chuẩn hoá) -> cần khi đem entity đi gọi API đặt vé thật.
    for verbose in (False, True):
        task = build_clu_task(
            config["CLU_PROJECT_NAME"], config["CLU_DEPLOYMENT_NAME"],
            verbose=verbose, is_logging_enabled=False, string_index_type="UnicodeCodePoint", language="vi",
        )
        try:
            prediction = client.analyze_conversation(task=task)["result"]["prediction"]
        except HttpResponseError as error:
            print(f"verbose={verbose}: LỖI {error.message}")
            continue
        print(f"\n== verbose={verbose} | projectKind={prediction.get('projectKind')} | topIntent={prediction.get('topIntent')}")
        for entity in prediction.get("entities", []):
            print("   entity:", json.dumps(entity, ensure_ascii=False))

    # ── 2) stringIndexType: offset của entity khi câu có emoji ──
    # Python str dùng code point -> chọn 'UnicodeCodePoint' để slice khớp; front-end JS -> 'Utf16CodeUnit'.
    print("\n== stringIndexType ==")
    for string_index_type in ("TextElement_V8", "UnicodeCodePoint", "Utf16CodeUnit"):
        task = build_clu_task(
            config["CLU_PROJECT_NAME"], config["CLU_DEPLOYMENT_NAME"],
            verbose=False, is_logging_enabled=False, string_index_type=string_index_type, language="vi",
        )
        try:
            prediction = client.analyze_conversation(task=task)["result"]["prediction"]
        except HttpResponseError as error:
            print(f"  {string_index_type}: LỖI {error.message}")
            continue
        offsets = [(entity["text"], entity["offset"]) for entity in prediction.get("entities", [])]
        print(f"  {string_index_type:<16} -> {offsets}")

    # ── 3) isLoggingEnabled=True ────────────────────────────────
    # Tình huống: giai đoạn pilot, muốn gom câu thật của người dùng để label thêm & retrain.
    # ⚠ Cân nhắc quyền riêng tư: câu được lưu ở service -> không bật nếu chứa PII chưa che.
    print("\n== isLoggingEnabled=True (pilot/active learning) ==")
    task = build_clu_task(
        config["CLU_PROJECT_NAME"], config["CLU_DEPLOYMENT_NAME"],
        verbose=False, is_logging_enabled=True, string_index_type="UnicodeCodePoint", language="vi",
    )
    try:
        print("  topIntent:", client.analyze_conversation(task=task)["result"]["prediction"]["topIntent"])
    except HttpResponseError as error:
        print(f"  LỖI {error.message}")

    # ── 4) Orchestration workflow + directTarget ────────────────
    # Orchestration project = "router" phía trên nhiều project con (CLU, custom question answering, LUIS cũ).
    # Mặc định: router tự chọn project con theo intent -> prediction.projectKind='Orchestration',
    #   prediction.intents[topIntent].targetProjectKind = 'Conversation' | 'QuestionAnswering'.
    # directTarget='<tên intent trong orchestration>': BỎ QUA bước router, gửi thẳng tới project con đó
    #   (vd đã biết user đang ở màn hình FAQ -> ép vào QnA). targetProjectParameters: tham số riêng cho project con
    #   (vd {'<intent>': {'targetProjectKind':'QuestionAnswering','callingOptions':{'confidence_score_threshold':0.5}}}).
    orchestration_project = os.getenv("CLU_ORCHESTRATION_PROJECT_NAME")
    orchestration_deployment = os.getenv("CLU_ORCHESTRATION_DEPLOYMENT_NAME")
    if orchestration_project and orchestration_deployment:
        task = build_clu_task(
            orchestration_project, orchestration_deployment,
            verbose=True, is_logging_enabled=False, string_index_type="UnicodeCodePoint", language="vi",
        )
        print("\n== Orchestration (router tự chọn) ==")
        prediction = client.analyze_conversation(task=task)["result"]["prediction"]
        top_intent = prediction["topIntent"]
        print(f"  topIntent={top_intent} -> targetProjectKind={prediction['intents'][top_intent].get('targetProjectKind')}")
    else:
        print("\n(bỏ qua orchestration: đặt CLU_ORCHESTRATION_PROJECT_NAME/_DEPLOYMENT_NAME để chạy; "
              "thêm parameters.directTarget='<intent>' để ép route)")


if __name__ == "__main__":
    # Bắt lỗi để khi học thấy thông báo thân thiện thay vì traceback dài.
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/advanced_labs/08_language_clu_request_parameters.py
#
# == verbose=False | projectKind=Conversation | topIntent=BookFlight
#    entity: {"category": "TicketCount", "text": "2", "offset": 4, "length": 1, "confidenceScore": 1}
#    entity: {"category": "Destination", "text": "Đà Nẵng", "offset": 18, "length": 7, "confidenceScore": 1}
#    entity: {"category": "TravelDate", "text": "ngày mai", "offset": 26, "length": 8, "confidenceScore": 1}
#
# == verbose=True | projectKind=Conversation | topIntent=BookFlight
#    entity: {"category": "TicketCount", "text": "2", "offset": 4, "length": 1, "confidenceScore": 1, "resolutions": [{"resolutionKind": "NumberResolution", "numberKind": "Integer", "value": 2}], "extraInformation": [{"extraInformationKind": "EntitySubtype", "value": "quantity.number"}]}
#    entity: {"category": "Destination", "text": "Đà Nẵng", "offset": 18, "length": 7, "confidenceScore": 1}
#    entity: {"category": "TravelDate", "text": "ngày mai", "offset": 26, "length": 8, "confidenceScore": 1, "resolutions": [{"resolutionKind": "DateTimeResolution", "dateTimeSubKind": "Date", "timex": "2026-12-04", "value": "2026-12-04"}], "extraInformation": [{"extraInformationKind": "EntitySubtype", "value": "datetime.date"}]}
#
# == stringIndexType ==
#   TextElement_V8   -> [('2', 4), ('Đà Nẵng', 18), ('ngày mai', 26)]
#   UnicodeCodePoint -> [('2', 4), ('Đà Nẵng', 18), ('ngày mai', 26)]
#   Utf16CodeUnit    -> [('2', 4), ('Đà Nẵng', 19), ('ngày mai', 27)]
#
# == isLoggingEnabled=True (pilot/active learning) ==
#   topIntent: BookFlight
#
# == Orchestration (router tự chọn) ==
#   topIntent=FlightBooking -> targetProjectKind=Conversation
#
# ── Dữ liệu thô (rút gọn) ──
# {"kind": "ConversationResult", "result": {
#    "query": "Đặt 2 vé 👍 bay đi Đà Nẵng ngày mai",
#    "prediction": {"topIntent": "BookFlight", "projectKind": "Conversation",
#       "intents": [{"category": "BookFlight", "confidenceScore": 0.96}, {"category": "None", "confidenceScore": 0.02}],
#       "entities": [ ... như trên ... ]}}}
#
# ── Đọc output ──
# - Tên intent/entity (BookFlight, TravelDate...) là ví dụ: tên thật do project CLU của bạn đặt.
# - verbose=True thêm resolutions: giá trị chuẩn để gọi API (ngày mai -> 2026-12-04 nếu chạy ngày 2026-12-03). Chỉ có với entity prebuilt và ngôn ngữ được hỗ trợ.
# - Emoji 👍 dài 1 code point nhưng 2 đơn vị UTF-16, nên offset sau emoji tăng 1 ở Utf16CodeUnit.
# - Không đặt 2 biến CLU_ORCHESTRATION_* thì phần cuối in dòng "(bỏ qua orchestration: ...)" thay cho router.
