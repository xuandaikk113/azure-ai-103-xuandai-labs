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
⚠ Phiên bản  : Agentic retrieval nằm ở BẢN PREVIEW/beta của azure-search-documents (bản GA 12.1.x
               CHƯA có module 'knowledgebases'); REST API query planning/answer synthesis đã GA 2026-10-01.
               Cài beta: uv add "azure-search-documents>=12.2.0b1" (đối chiếu PyPI cho bản mới nhất).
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
            # Lấy lớp effort tương ứng từ knowledgebases.models rồi gán vào đây — đối chiếu Learn.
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
