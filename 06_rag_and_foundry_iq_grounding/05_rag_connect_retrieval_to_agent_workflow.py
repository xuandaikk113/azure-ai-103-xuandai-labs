"""
====================================================================
LAB 06/05 · Gắn Azure AI Search tool vào agent (RAG agentic có grounding)
--------------------------------------------------------------------
Dịch vụ      : Microsoft Foundry Agent Service + Azure AI Search
Biến .env    : FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL, AI_SEARCH_PROJECT_CONNECTION_ID, AZURE_SEARCH_INDEX
SDK tiền nhiệm: azure-ai-agents -> azure-ai-projects 2.x.
Chạy         : uv run 06_rag_and_foundry_iq_grounding/05_rag_connect_retrieval_to_agent_workflow.py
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

# ── xác thực ────────────────────────────────────────────────────
from azure.identity import DefaultAzureCredential

# ── SDK Foundry agents ──────────────────────────────────────────
from azure.ai.projects import AIProjectClient
# AzureAISearchTool: cho agent truy vấn 1 index AI Search qua connection của project.
from azure.ai.projects.models import (
    PromptAgentDefinition,
    AzureAISearchTool,
    AzureAISearchToolResource,
    AISearchIndexResource,
    AzureAISearchQueryType,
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
    cfg = require_env(
        "FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL",
        "AI_SEARCH_PROJECT_CONNECTION_ID", "AZURE_SEARCH_INDEX",
    )

    tool = AzureAISearchTool(
        azure_ai_search=AzureAISearchToolResource(
            indexes=[
                AISearchIndexResource(
                    project_connection_id=cfg["AI_SEARCH_PROJECT_CONNECTION_ID"],
                    index_name=cfg["AZURE_SEARCH_INDEX"],
                    query_type=AzureAISearchQueryType.SIMPLE,
                ),
            ]
        )
    )

    with (
        DefaultAzureCredential() as credential,
        AIProjectClient(endpoint=cfg["FOUNDRY_PROJECT_ENDPOINT"], credential=credential) as project,
    ):
        agent = project.agents.create_version(
            agent_name="ai103-rag-agent",
            definition=PromptAgentDefinition(
                model=cfg["FOUNDRY_MODEL"],
                # Yêu cầu agent luôn trích dẫn nguồn -> grounding kiểm soát được
                instructions="Trả lời dựa trên AI Search và luôn kèm trích dẫn nguồn.",
                tools=[tool],
            ),
        )
        try:
            with project.get_openai_client(agent_name=agent.name) as openai_client:
                resp = openai_client.responses.create(input="Chính sách đổi trả hàng?")
                print("Trả lời (có grounding):", resp.output_text)
        finally:
            project.agents.delete_version(agent_name=agent.name, agent_version=agent.version, force=True)

    # Đây là RAG "agentic": agent TỰ quyết định truy vấn index khi cần, khác gọi search thủ công (06/01).


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 06_rag_and_foundry_iq_grounding/05_rag_connect_retrieval_to_agent_workflow.py
# Trả lời (có grounding): Bạn được đổi hoặc trả hàng trong vòng 30 ngày kể từ ngày nhận, nếu sản phẩm còn nguyên tem, nhãn và hóa đơn. Hàng lỗi do nhà sản xuất được đổi mới miễn phí. Hàng khuyến mãi và hàng thanh lý không được đổi trả【4:0†source】.
#
# ── Đọc output ──
# - 【4:0†source】 là dấu trích dẫn. Nó cho biết câu trả lời lấy từ document tìm được, không phải model tự nhớ.
# - Link nguồn nằm trong annotations kiểu url_citation của response, lab này không in ra.
# - Có thể không có dấu trích dẫn nếu agent quyết định không gọi tool. Agent bị xoá ở cuối nên không in gì thêm.

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Gắn knowledge base / Azure AI Search tool vào agent trên New Foundry.
#
# Trước tiên: Bật công tắc "New Foundry" ở banner trên cùng của portal (ON) trước khi làm.
#
# Mục tiêu: Cho agent tự truy vấn index / knowledge base khi cần, trả lời có citation (RAG agentic).
#
# Chuẩn bị:
#   - 1 agent (03/01).
#   - 1 knowledge base (06/04) hoặc index + connection AI Search trong project.
#
# Các bước trên Portal:
#   1. Mở Agents
#      New Foundry → Build → tab Agents → tạo/chọn agent.
#   2. Thêm tool tri thức
#      Trong agent → Add tool → chọn Knowledge base (Foundry IQ) hoặc Azure AI Search (trỏ connection
#      + index).
#   3. Yêu cầu trích dẫn
#      Trong Instructions, yêu cầu agent luôn kèm citation nguồn.
#   4. Thử
#      Playground của agent → hỏi câu cần tra tài liệu → xem trả lời + nguồn.
#
# Nghiệm thu: Agent trả lời dựa trên tài liệu và hiển thị citation.
#
# Lưu ý thi: RAG agentic: agent tự quyết định truy vấn. KB expose qua MCP endpoint; agent nối qua MCP
# tool (label 'knowledge-base') hoặc Azure AI Search tool.
#
# Tham khảo:
#   - Connect agents to Foundry IQ knowledge bases
#     https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/foundry-iq-connect
#   - What is Foundry IQ?
#     https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-foundry-iq
