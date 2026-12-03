"""
====================================================================
LAB 06/04 · Foundry IQ: Agentic Retrieval (knowledge base)
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search — Foundry IQ (knowledge base + knowledge source)
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_KNOWLEDGE_BASE
SDK tiền nhiệm: RAG tự viết query -> Foundry IQ TỰ lập kế hoạch truy vấn (agentic).
               ⚠ ĐỔI TÊN 2026: 'KnowledgeAgent*' (module .agent) ĐÃ RETIRE ->
               'KnowledgeBase*' (module azure.search.documents.knowledgebases).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/04_rag_foundry_iq_agentic_retrieval.py
Phiên bản    : Bản GA azure-search-documents 12.1.0 (REST 2026-10-01) ĐÃ có module 'knowledgebases'
               -> không cần cài beta. Reasoning effort GA: minimal / low / medium ('auto' chỉ có ở preview).
               Tên class dưới đây theo quickstart "Agentic retrieval" trên Microsoft Learn (11/2026).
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

# ── xác thực (knowledge base dùng Entra ID keyless) ─────────────
from azure.identity import DefaultAzureCredential

# ── SDK agentic retrieval (azure-search-documents PREVIEW) ──────
# KnowledgeBaseRetrievalClient: client truy hồi từ 1 knowledge base của Foundry IQ.
from azure.search.documents.knowledgebases import KnowledgeBaseRetrievalClient
from azure.search.documents.knowledgebases.models import (
    KnowledgeBaseRetrievalRequest,     # yêu cầu truy hồi (gồm hội thoại + tuỳ chọn)
    KnowledgeBaseMessage,              # 1 message trong hội thoại (role + content)
    KnowledgeBaseMessageTextContent,   # nội dung dạng text của message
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


def main() -> None:
    cfg = require_env("AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_KNOWLEDGE_BASE")

    # Client trỏ tới 1 knowledge base (đã tạo trước trên Azure AI Search / Foundry IQ,
    # gom nhiều knowledge source như index/blob/SharePoint sau 1 endpoint có phân quyền).
    with KnowledgeBaseRetrievalClient(
        endpoint=cfg["AZURE_SEARCH_ENDPOINT"],
        knowledge_base_name=cfg["AZURE_SEARCH_KNOWLEDGE_BASE"],
        credential=DefaultAzureCredential(),
    ) as client:
        # Agentic retrieval: gửi câu hỏi dạng hội thoại; Foundry IQ TỰ lập kế hoạch truy vấn
        # đa nguồn, áp quyền người dùng, rồi trả câu trả lời có citation.
        request = KnowledgeBaseRetrievalRequest(
            messages=[
                KnowledgeBaseMessage(
                    role="user",
                    content=[KnowledgeBaseMessageTextContent(text="Chính sách bảo hành sản phẩm?")],
                )
            ],
            include_activity=True,   # trả thêm 'activity' = các bước truy vấn KB đã lập (để debug/giải trình)
            # Tuỳ chọn: retrieval_reasoning_effort điều chỉnh độ sâu suy luận (đổi cost/latency).
            # 'minimal' ~ chỉ semantic (không LLM); cao hơn thì truy vấn kỹ hơn.
            # Lưu ý: 'minimal' KHÔNG nhận 'messages' (phải dùng 'intents'). Ví dụ đầy đủ các mức effort
            # -> advanced_labs/11_foundry_iq_retrieval_effort_output_mode_source_params.py.
        )
        result = client.retrieve(retrieval_request=request)

        # result.response: nội dung đã grounding (list message, mỗi content block có .text)
        print("== Trả lời (grounded) ==")
        for message in getattr(result, "response", None) or []:
            for part in getattr(message, "content", None) or []:
                print(getattr(part, "text", part))

        # result.references: các nguồn trích dẫn; result.activity: kế hoạch truy vấn đã chạy
        references = getattr(result, "references", None)
        if references:
            print(f"\n== Nguồn trích dẫn ({len(references)}) ==")
            for reference in references:
                print(reference)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 06_rag_and_foundry_iq_grounding/04_rag_foundry_iq_agentic_retrieval.py
# == Trả lời (grounded) ==
# Thời gian bảo hành tiêu chuẩn là 12 tháng kể từ ngày mua, áp dụng cho lỗi kỹ thuật từ nhà sản xuất [ref_id:0]. Bảo hành không áp dụng cho hư hỏng do rơi vỡ, vào nước hoặc tự ý sửa chữa [ref_id:0].
#
# == Nguồn trích dẫn (1) ==
# {'type': 'searchIndex', 'id': '0', 'activitySource': 1, 'docKey': 'chinh_sach_bao_hanh-0', 'rerankerScore': 2.91, 'sourceData': None}
#
# ── Dữ liệu thô (rút gọn) ──
# result.activity (code có xin nhưng không in):
# [{"type": "modelQueryPlanning", "id": 0, "inputTokens": 1350, "outputTokens": 90, "elapsedMs": 1100},
#  {"type": "searchIndex", "id": 1, "knowledgeSourceName": "contoso-policy-source", "count": 1, "elapsedMs": 420,
#   "searchIndexArguments": {"search": "chính sách bảo hành sản phẩm"}},
#  {"type": "agenticReasoning", "id": 2, "reasoningTokens": 2100}]
#
# ── Đọc output ──
# - Giả định: KB có 1 knowledge source là index của 06/01b, và KB đặt output mode là answerSynthesis.
# - Nếu KB để extractiveData, phần trả lời sẽ là các đoạn trích (chuỗi JSON), không phải câu văn do LLM viết.
# - [ref_id:0] khớp với id='0' ở phần nguồn. activitySource=1 chỉ bước tìm kiếm có id 1 trong activity.
# - print(reference) in ra dict thô với tên khoá kiểu camelCase của REST. rerankerScore có thang 0-4.
