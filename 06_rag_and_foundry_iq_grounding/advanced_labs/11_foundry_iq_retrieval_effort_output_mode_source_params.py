"""
====================================================================
LAB 06/ADV-11 · Foundry IQ (agentic retrieval): reasoning effort × output mode × messages/intents
               × knowledge_source_params (filter_add_on, reranker_threshold, always_query_source...)
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search — Foundry IQ knowledge base (KB phải TẠO SẴN, có ≥ 1 knowledge source)
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_KNOWLEDGE_BASE
SDK tiền nhiệm: KnowledgeAgent* (preview cũ) -> KnowledgeBase* (module azure.search.documents.knowledgebases).
               ⚠ SDK 12.1.0 (GA, API 2026-10-01) ĐÃ CÓ module knowledgebases — không cần bản beta.
Chạy         : uv run 06_rag_and_foundry_iq_grounding/advanced_labs/11_foundry_iq_retrieval_effort_output_mode_source_params.py
Trọng tâm    : KnowledgeRetrievalReasoningEffortKind (GA): minimal | low | medium   ('auto' chỉ có ở preview API)
                 minimal : KHÔNG dùng LLM lập kế hoạch; TỪ CHỐI 'messages' -> phải gửi 'intents' (semantic intent)
                 low     : 1 lượt LLM lập kế hoạch + chọn nguồn (cần model trong KB)
                 medium  : thêm vòng lặp thứ 2 nếu kết quả chưa đủ (semantic classifier) — region giới hạn
               KnowledgeRetrievalOutputMode: extractiveData (trả đoạn trích cho LLM của bạn tự trả lời)
                                             | answerSynthesis (KB tự tổng hợp câu trả lời có citation — cần model)
               Request ghi đè cấu hình mặc định của KB (retrieval_reasoning_effort, output_mode).
               Quyền: Search Index Data Reader (truy vấn) / Search Service Contributor (sửa KB).
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường
import sys                      # thoát khi lỗi cấu hình

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp .env vào os.environ (tiện cho local dev).
from dotenv import load_dotenv

# ── xác thực (knowledge base khuyến nghị Entra ID keyless) ──────
# azure-identity: DefaultAzureCredential (az login / managed identity).
from azure.identity import DefaultAzureCredential

# ── SDK Foundry IQ trong azure-search-documents ─────────────────
# SearchIndexClient: đọc định nghĩa KB + knowledge source (control plane).
from azure.search.documents.indexes import SearchIndexClient
# KnowledgeBaseRetrievalClient: gọi /knowledgebases/{name}/retrieve (data plane).
from azure.search.documents.knowledgebases import KnowledgeBaseRetrievalClient
from azure.search.documents.knowledgebases.models import (
    KnowledgeBaseRetrievalRequest, KnowledgeBaseMessage, KnowledgeBaseMessageTextContent,
    KnowledgeRetrievalSemanticIntent,                       # truy vấn tự lập (dùng với minimal)
    KnowledgeRetrievalMinimalReasoningEffort,
    KnowledgeRetrievalLowReasoningEffort,
    KnowledgeRetrievalMediumReasoningEffort,
    KnowledgeRetrievalOutputMode,
    SearchIndexKnowledgeSourceParams,                       # tham số runtime cho nguồn kiểu searchIndex
)

QUESTION = "What is the warranty period and does it cover water damage?"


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


def user_message(text: str) -> KnowledgeBaseMessage:
    """1 lượt hội thoại của user (KB nhận cả lịch sử chat để hiểu ngữ cảnh)."""
    return KnowledgeBaseMessage(role="user", content=[KnowledgeBaseMessageTextContent(text=text)])


def describe_knowledge_base(index_client: SearchIndexClient, knowledge_base_name: str) -> list:
    """In cấu hình mặc định của KB; trả về tên các knowledge source kiểu searchIndex."""
    knowledge_base = index_client.get_knowledge_base(knowledge_base_name)
    print(f"KB '{knowledge_base.name}':")
    print(f"  output_mode mặc định          : {knowledge_base.output_mode}")
    print(f"  retrieval_reasoning_effort    : {knowledge_base.retrieval_reasoning_effort}")
    print(f"  models (LLM lập kế hoạch)     : {[model.kind for model in knowledge_base.models or []]}")
    print(f"  retrieval_instructions        : {knowledge_base.retrieval_instructions}")
    print(f"  answer_instructions           : {knowledge_base.answer_instructions}")
    search_index_source_names = []
    for reference in knowledge_base.knowledge_sources:
        knowledge_source = index_client.get_knowledge_source(reference.name)
        print(f"  knowledge source '{reference.name}' kind={knowledge_source.kind}")
        if knowledge_source.kind == "searchIndex":
            search_index_source_names.append(reference.name)
    return search_index_source_names


def retrieve(client: KnowledgeBaseRetrievalClient, scenario: str, request: KnowledgeBaseRetrievalRequest) -> None:
    """Gọi retrieve, in phần trả lời, số reference và các bước activity (query planning, search...)."""
    print(f"\n── {scenario}")
    try:
        result = client.retrieve(request)
        for message in result.response or []:
            for part in message.content or []:
                print(f"   [{message.role}] {str(getattr(part, 'text', part))[:300]}")
        print(f"   references: {len(result.references or [])}")
        for activity in result.activity or []:
            print(f"   activity: type={activity.type} {str(activity)[:120]}")
    except Exception as error:
        print(f"   [LỖI] {type(error).__name__}: {str(error)[:250]}")


def main() -> None:
    config = require_env("AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_KNOWLEDGE_BASE")
    credential = DefaultAzureCredential()
    index_client = SearchIndexClient(endpoint=config["AZURE_SEARCH_ENDPOINT"], credential=credential)
    search_index_source_names = describe_knowledge_base(index_client, config["AZURE_SEARCH_KNOWLEDGE_BASE"])

    with KnowledgeBaseRetrievalClient(
        config["AZURE_SEARCH_ENDPOINT"], credential,
        knowledge_base_name=config["AZURE_SEARCH_KNOWLEDGE_BASE"],
    ) as client:
        # 1) MINIMAL + intents: app tự lập truy vấn (đã có planner riêng), muốn rẻ & nhanh, không gọi LLM.
        retrieve(client, "minimal + intents + extractiveData (không LLM, chi phí thấp nhất)",
                 KnowledgeBaseRetrievalRequest(
                     intents=[KnowledgeRetrievalSemanticIntent(search="warranty period"),
                              KnowledgeRetrievalSemanticIntent(search="water damage coverage")],
                     retrieval_reasoning_effort=KnowledgeRetrievalMinimalReasoningEffort(),
                     output_mode=KnowledgeRetrievalOutputMode.EXTRACTIVE_DATA,
                 ))
        # 2) BẪY: minimal + messages -> bị từ chối.
        retrieve(client, "BẪY: minimal + messages (minimal TỪ CHỐI messages)",
                 KnowledgeBaseRetrievalRequest(
                     messages=[user_message(QUESTION)],
                     retrieval_reasoning_effort=KnowledgeRetrievalMinimalReasoningEffort(),
                 ))
        # 3) LOW + extractiveData: agent/LLM của bạn tự viết câu trả lời từ đoạn trích (kiểm soát prompt).
        retrieve(client, "low + messages + extractiveData",
                 KnowledgeBaseRetrievalRequest(
                     messages=[user_message(QUESTION)],
                     retrieval_reasoning_effort=KnowledgeRetrievalLowReasoningEffort(),
                     output_mode=KnowledgeRetrievalOutputMode.EXTRACTIVE_DATA,
                 ))
        # 4) LOW + answerSynthesis: KB trả luôn câu trả lời có citation (chatbot đơn giản, ít code).
        retrieve(client, "low + answerSynthesis (KB tự tổng hợp câu trả lời)",
                 KnowledgeBaseRetrievalRequest(
                     messages=[user_message(QUESTION)],
                     retrieval_reasoning_effort=KnowledgeRetrievalLowReasoningEffort(),
                     output_mode=KnowledgeRetrievalOutputMode.ANSWER_SYNTHESIS,
                 ))
        # 5) MEDIUM + activity: câu hỏi nhiều vế, chấp nhận chậm/tốn hơn để đủ thông tin; activity để giải trình.
        retrieve(client, "medium + answerSynthesis + include_activity + giới hạn runtime/output",
                 KnowledgeBaseRetrievalRequest(
                     messages=[user_message("We run a call center in Singapore."),
                               user_message(QUESTION)],
                     retrieval_reasoning_effort=KnowledgeRetrievalMediumReasoningEffort(),
                     output_mode=KnowledgeRetrievalOutputMode.ANSWER_SYNTHESIS,
                     include_activity=True,
                     max_runtime_in_seconds=60,        # trần thời gian
                     max_output_documents=10,          # trần số doc trả về
                     max_output_size_in_tokens=5000,   # trần độ dài nội dung đưa vào LLM
                 ))
        # 6) knowledge_source_params: tinh chỉnh TỪNG nguồn lúc runtime (ghi đè base_filter của source).
        if search_index_source_names:
            retrieve(client, "knowledge_source_params: filter + reranker_threshold + always_query_source",
                     KnowledgeBaseRetrievalRequest(
                         messages=[user_message(QUESTION)],
                         retrieval_reasoning_effort=KnowledgeRetrievalLowReasoningEffort(),
                         knowledge_source_params=[SearchIndexKnowledgeSourceParams(
                             knowledge_source_name=search_index_source_names[0],
                             filter_add_on="category eq 'Policy'",    # OData filter thêm (vd theo phòng ban/tenant)
                             reranker_threshold=2.0,                   # chỉ nhận doc reranker_score ≥ 2.0 (thang 0-4)
                             always_query_source=True,                 # bỏ qua bước chọn nguồn, LUÔN truy vấn nguồn này
                             include_references=True,
                             include_reference_source_data=True,       # kèm dữ liệu gốc trong reference
                             max_output_documents=5,
                             fail_on_error=False,                      # nguồn lỗi thì bỏ qua, không fail cả request
                         )],
                     ))
        else:
            print("\n(KB không có knowledge source kiểu searchIndex -> bỏ qua demo knowledge_source_params)")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 06_rag_and_foundry_iq_grounding/advanced_labs/11_foundry_iq_retrieval_effort_output_mode_source_params.py
# KB 'contoso-policy-kb':
#   output_mode mặc định          : extractiveData
#   retrieval_reasoning_effort    : {'kind': 'low'}
#   models (LLM lập kế hoạch)     : ['azureOpenAI']
#   retrieval_instructions        : None
#   answer_instructions           : None
#   knowledge source 'policy-index-source' kind=searchIndex
#
# ── minimal + intents + extractiveData (không LLM, chi phí thấp nhất)
#    [assistant] [{"ref_id":"0","title":"Warranty Policy","terms":"warranty period","content":"All electronics include a twelve month warranty for hardware defects. The warranty starts on the delivery date."},{"ref_id":"1","title":"Warranty Exclusions","terms":"water damage","content":"Water damage, drops, cracked s
#    references: 2
#
# ── BẪY: minimal + messages (minimal TỪ CHỐI messages)
#    [LỖI] HttpResponseError: () 'messages' is not supported with 'minimal' retrieval reasoning effort. Use 'intents' instead.
# Code:
# Message: 'messages' is not supported with 'minimal' retrieval reasoning effort. Use 'intents' instead.
#
# ── low + messages + extractiveData
#    [assistant] [{"ref_id":"0","title":"Warranty Policy","terms":"warranty period","content":"All electronics include a twelve month warranty for hardware defects. The warranty starts on the delivery date."},{"ref_id":"1","title":"Warranty Exclusions","terms":"water damage","content":"Water damage, drops, cracked s
#    references: 2
#
# ── low + answerSynthesis (KB tự tổng hợp câu trả lời)
#    [assistant] The warranty period is twelve months, starting on the delivery date [ref_id:0]. Water damage is not covered [ref_id:1].
#    references: 2
#
# ── medium + answerSynthesis + include_activity + giới hạn runtime/output
#    [assistant] The warranty period is twelve months, starting on the delivery date [ref_id:0]. Water damage is not covered [ref_id:1].
#    references: 2
#    activity: type=modelQueryPlanning {'type': 'modelQueryPlanning', 'id': 0, 'inputTokens': 1458, 'outputTokens': 96, 'elapsedMs': 812}
#    activity: type=searchIndex {'type': 'searchIndex', 'id': 1, 'knowledgeSourceName': 'policy-index-source', 'queryTime': '2026-12-03T08:15:22.114Z',
#    activity: type=searchIndex {'type': 'searchIndex', 'id': 2, 'knowledgeSourceName': 'policy-index-source', 'queryTime': '2026-12-03T08:15:22.214Z',
#    activity: type=agenticReasoning {'type': 'agenticReasoning', 'id': 3, 'retrievalReasoningEffort': {'kind': 'medium'}, 'reasoningTokens': 18240}
#    activity: type=modelAnswerSynthesis {'type': 'modelAnswerSynthesis', 'id': 4, 'inputTokens': 1120, 'outputTokens': 58, 'elapsedMs': 1370}
#
# ── knowledge_source_params: filter + reranker_threshold + always_query_source
#    [assistant] [{"ref_id":"0","title":"Warranty Policy","terms":"warranty period","content":"All electronics include a twelve month warranty for hardware defects. The warranty starts on the delivery date."},{"ref_id":"1","title":"Warranty Exclusions","terms":"water damage","content":"Water damage, drops, cracked s
#    references: 2
#
# ── Dữ liệu thô (rút gọn) ──
# {
#   "type": "searchIndex",
#   "id": "0",
#   "activitySource": 1,
#   "docKey": "policy-0"
# }
#
# ── Đọc output ──
# - extractiveData trả CHUỖI JSON các đoạn trích (bị cắt 300 ký tự khi in); answerSynthesis trả câu trả lời có [ref_id:N] trỏ về references.
# - minimal nhận intents, gửi messages thì bị từ chối (câu lỗi trên là ước đoán).
# - activity chỉ in khi include_activity=True: modelQueryPlanning = LLM lập truy vấn, searchIndex = tìm kiếm, agenticReasoning = token suy luận.
# - reranker_threshold dùng thang 0-4. Learn ghi max_output_documents của TỪNG nguồn là 50-200, nên số 5 ở kịch bản cuối có thể bị lỗi 400; trên đây là kết quả mong muốn.
