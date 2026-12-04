"""
====================================================================
LAB 06/07 · Agent + Work IQ qua MCP (có bước duyệt)
--------------------------------------------------------------------
Mục tiêu     : Gọi Work IQ bằng MCPTool, khoá chỉ còn tool "ask" và duyệt từng lần gọi.
Dịch vụ      : Microsoft Foundry Agent Service + Work IQ MCP server
Biến .env    : FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL, WORK_IQ_MCP_CONNECTION_ID
SDK tiền nhiệm: không có. Cách dựng sẵn (preview) nằm ở lab 06/06.
Chạy         : uv run 06_rag_and_foundry_iq_grounding/07_agent_work_iq_mcp_tool.py
Trạng thái   : Đường MCP đã GA (chính thức). Riêng tool "retrieve" của server còn PREVIEW.
Cần trước    : như lab 06/06, nhưng connection tạo từ mục "Work IQ MCP" trong catalog,
               OAuth scope: api://workiq.svc.cloud.microsoft/WorkIQAgent.Ask offline_access
Lưu ý        : Câu trả lời in ra có thể chứa mail/lịch thật của bạn. Đừng commit kết quả.
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường
import sys                      # thoát khi lỗi

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp .env vào os.environ.
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
# azure-identity: đăng nhập bằng tài khoản NGƯỜI DÙNG của `az login` (lab này cần người dùng thật).
from azure.identity import AzureCliCredential

# ── SDK Foundry agents ──────────────────────────────────────────
# azure-ai-projects: tạo agent (tiền nhiệm: gói riêng azure-ai-agents, đã gộp vào đây).
from azure.ai.projects import AIProjectClient
# MCPTool: nối agent tới 1 MCP server từ xa (giống lab 03/04).
from azure.ai.projects.models import PromptAgentDefinition, MCPTool

# McpApprovalResponse: message trả lời "cho phép / không cho phép" gọi tool MCP.
from openai.types.responses.response_input_param import McpApprovalResponse

WORK_IQ_MCP_URL = "https://workiq.svc.cloud.microsoft/mcp"
# Server có cả tool GHI dữ liệu (create_entity, delete_entity, do_action...) -> chỉ mở tool đọc.
ALLOWED_TOOL = "ask"


def require_env(*names: str) -> dict:
    """Đọc các biến BẮT BUỘC; thiếu biến nào thì báo rõ và thoát."""
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        (values.__setitem__(name, value) if value else missing.append(name))
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


def print_consent_links(response) -> bool:
    """In link xin phép (nếu có). True = người dùng CHƯA cấp quyền, phải cấp rồi mới hỏi lại được."""
    links = [item.consent_link for item in response.output if item.type == "oauth_consent_request"]
    for link in links:
        print("Mở link này để đăng nhập và đồng ý:", link)
    return bool(links)


def ask_approval(item) -> bool:
    """Chỉ cho phép khi đúng server, đúng tool VÀ người dùng gõ y."""
    if item.server_label != "workiq" or item.name != ALLOWED_TOOL:
        print(f"Từ chối tool lạ: {item.server_label}/{item.name}")
        return False
    print(f"Agent muốn gọi {item.name} với: {item.arguments}")
    return input("Cho phép? (y/n) ").strip().lower() == "y"


def main() -> None:
    config = require_env("FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL", "WORK_IQ_MCP_CONNECTION_ID")

    work_iq_mcp_tool = MCPTool(
        server_label="workiq",
        server_url=WORK_IQ_MCP_URL,
        project_connection_id=config["WORK_IQ_MCP_CONNECTION_ID"],   # nơi giữ cấu hình OAuth
        allowed_tools=[ALLOWED_TOOL],      # giới hạn TÊN tool, không giới hạn nguồn dữ liệu
        require_approval="always",         # mỗi lần gọi đều phải duyệt
    )

    with (
        AzureCliCredential() as credential,
        AIProjectClient(endpoint=config["FOUNDRY_PROJECT_ENDPOINT"], credential=credential) as project_client,
    ):
        agent = project_client.agents.create_version(
            agent_name="ai103-work-iq-mcp-agent",
            definition=PromptAgentDefinition(
                model=config["FOUNDRY_MODEL"],
                instructions="Dùng tool ask của workiq để trả lời câu hỏi về công việc của người dùng.",
                tools=[work_iq_mcp_tool],
            ),
        )
        try:
            with project_client.get_openai_client(agent_name=agent.name) as openai_client:
                response = openai_client.responses.create(input="Tóm tắt mail gần đây của tôi.")

                # ── Vòng lặp: agent xin phép -> ta trả lời -> agent chạy tiếp ──
                while True:
                    if print_consent_links(response):
                        sys.exit("Đồng ý ở link trên rồi chạy lại lab.")
                    approvals = [
                        McpApprovalResponse(
                            type="mcp_approval_response",
                            approval_request_id=item.id,
                            approve=ask_approval(item),
                        )
                        for item in response.output
                        if item.type == "mcp_approval_request"
                    ]
                    if not approvals:
                        break
                    response = openai_client.responses.create(
                        input=approvals, previous_response_id=response.id,
                    )
                print("Trả lời:", response.output_text)
        finally:
            # Dọn agent test.
            project_client.agents.delete_version(
                agent_name=agent.name, agent_version=agent.version, force=True,
            )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── THI NHỚ (theo Microsoft Learn 11/2026) ──────────────────────
# - Cần bản GA -> MCPTool. Muốn tool dựng sẵn, chấp nhận preview -> WorkIQPreviewTool (lab 06/06).
# - ask = Work IQ tự viết câu trả lời. retrieve (preview) = trả về đoạn nguồn để bạn tự xử lý.
# - Muốn giới hạn site SharePoint: dùng tham số capabilities của retrieve; allowed_tools không làm được.
