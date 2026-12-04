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

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Tạo knowledge base + agentic retrieval (Foundry IQ) trên Azure AI Search / New Foundry.
#
# Trước tiên: 2 cách tạo: (A) New Foundry → Build → Knowledge, hoặc (B) Azure Portal → search service
# → Agentic retrieval. Tính năng agentic retrieval ở portal hiện còn preview.
#
# Mục tiêu: Tạo 1 knowledge base (Foundry IQ) và chạy agentic retrieval — tự lập kế hoạch truy vấn,
# trả lời có citation.
#
# Chuẩn bị:
#   - Search service: bật RBAC + system-assigned managed identity; gán cho user: Search Service
#     Contributor + Index Data Contributor/Reader.
#   - Foundry resource: gán Cognitive Services User cho managed identity của search service.
#
# Luồng tổng quan:
#   Knowledge source → Knowledge base → Agentic retrieval → Trả lời + citation
#
# Các bước trên Portal:
#   1. (Cách A · Foundry) Knowledge
#      New Foundry → Build (top menu) → tab Knowledge → tạo knowledge base, thêm từng knowledge
#      source, cấu hình retrieval behavior.
#   2. (Cách B · Azure) Knowledge source
#      search service → Agentic retrieval → Knowledge sources → vd Azure blob (Indexed), kind =
#      Microsoft Foundry → chọn subscription/project/embedding.
#   3. (Cách B) Knowledge base
#      Agentic retrieval → Knowledge bases → kind Microsoft Foundry → chọn LLM deployment → attach
#      knowledge source → Create.
#   4. Thử
#      Dùng Search Explorer / API retrieve để test; xem index sinh ra + activity log.
#
# Nghiệm thu: Knowledge base trả câu trả lời có trích dẫn; activity log cho thấy các bước truy vấn.
#
# Lưu ý thi: Foundry IQ chạy trên Azure AI Search; agentic retrieval tự lập kế hoạch đa nguồn.
# Reasoning effort đổi cost/latency; minimal = chỉ semantic (không LLM). Preview: tối đa 10 knowledge
# source/KB.
#
# Tham khảo:
#   - Agentic retrieval trong Azure Portal
#     https://learn.microsoft.com/en-us/azure/search/get-started-portal-agentic-retrieval
#   - What is Foundry IQ?
#     https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-foundry-iq
#   - Agentic retrieval overview (Foundry IQ)
#     https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-overview

# ── HƯỚNG DẪN STORAGE (làm trên portal.azure.com) ────────
# Dùng khi knowledge base lấy tài liệu từ Blob. Lab này chỉ hỏi KB, nên KB phải được tạo trước.
#
# A. Tạo storage account (bỏ qua nếu đã có)
#   1. Vào portal.azure.com → tìm "Storage accounts" → Create.
#   2. Subscription, Resource group: chọn cùng resource group với service của lab này.
#   3. Storage account name: 3-24 ký tự, chỉ chữ thường và số, không trùng với ai trên thế giới.
#   4. Region: cùng region với Foundry project.
#   5. Primary service: Azure Blob Storage or Azure Data Lake Storage Gen 2.
#   6. Performance: Standard.
#   7. Redundancy: Locally-redundant storage (LRS): rẻ nhất, đủ để học.
#   8. Review + create → Create.
#
# B. Tải file lên
#   1. Mở storage account → Upload → tạo container mới tên contosoproducts.
#   2. Tải 3 file PDF mẫu (giải nén trước):
#      https://github.com/MicrosoftLearning/mslearn-ai-agents/raw/main/Labfiles/04-integrate-agent-with-foundry-iq/data/contoso-products.zip
#
# C. Tạo knowledge base từ container
#   1. Search service → Security + networking → Keys → API access control: Both.
#   2. Foundry → Knowledge → Create a knowledge base → Add sources → Azure Blob Storage.
#   3. Name: ks-contosoproducts. Chọn storage account và container contosoproducts.
#   4. Authentication type: API Key. Content extraction mode: minimal.
#   5. Chọn embedding model và chat model → Create.
#   6. Chọn chat model cho KB → Save knowledge base. Đợi knowledge source thành "active".
#   7. Ghi tên KB vào .env: AZURE_SEARCH_KNOWLEDGE_BASE=<tên KB>.
#
# Lưu ý thi: muốn bỏ key thì bật managed identity trên Search service, rồi gán "Storage Blob Data
# Reader" cho identity đó. Chỉ khi service phải GHI ra blob (knowledge store, enrichment cache,
# debug session) mới cần "Storage Blob Data Contributor".
#
# Dọn dẹp: xoá storage account (hoặc cả resource group học tập) khi xong để khỏi tốn tiền.
#
# Tham khảo:
#   - https://microsoftlearning.github.io/mslearn-ai-agents/Instructions/Exercises/04-integrate-agent-with-foundry-iq.html
#   - https://learn.microsoft.com/en-us/azure/search/search-howto-managed-identities-storage
