"""
====================================================================
LAB 03/14 · A2A (3/3): Foundry agent gọi REMOTE AGENT qua A2ATool
--------------------------------------------------------------------
Dịch vụ      : Microsoft Foundry Agent Service
Biến .env    : FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL, A2A_CONNECTION_NAME
SDK tiền nhiệm: A2APreviewTool (giao thức 0.3) -> A2ATool (GA, giao thức 1.0).
Chuẩn bị     : Foundry Portal -> Tools -> Connect tool -> Custom -> Agent2Agent (A2A),
               nhập URL của remote agent, chọn kiểu xác thực, đặt tên connection.
Chạy         : uv run 03_build_and_deploy_agents/14_a2a_foundry_agent_tool.py
Lưu ý        : Foundry chạy trên cloud nên KHÔNG thấy localhost của lab 03/12.
               Remote agent phải có URL mà Foundry gọi tới được.
Khác lab 13  : lab 13 = code của bạn gọi A2A; lab này = Foundry gọi A2A thay bạn.
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")   # Windows: in được tiếng Việt
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
from dotenv import load_dotenv

# ── xác thực keyless (Entra ID) ─────────────────────────────────
from azure.identity import DefaultAzureCredential

# ── SDK Foundry agents (tiền nhiệm: azure-ai-agents) ────────────
from azure.ai.projects import AIProjectClient
# A2ATool: tool để agent gọi một agent khác theo giao thức A2A (cần azure-ai-projects >= 2.5).
from azure.ai.projects.models import A2AProtocolVersion, A2ATool, PromptAgentDefinition


def require_env(*names: str) -> dict:
    """Nạp .env rồi đọc các biến bắt buộc; thiếu biến nào thì báo rõ và thoát."""
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        (values.__setitem__(name, value) if value else missing.append(name))
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


def main() -> None:
    cfg = require_env("FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL", "A2A_CONNECTION_NAME")

    with (
        DefaultAzureCredential() as credential,
        AIProjectClient(endpoint=cfg["FOUNDRY_PROJECT_ENDPOINT"], credential=credential) as project,
    ):
        # Connection giữ URL + cách xác thực -> code không chứa secret.
        connection = project.connections.get(cfg["A2A_CONNECTION_NAME"])
        a2a_tool = A2ATool(
            a2a_version=A2AProtocolVersion.V1_0,
            project_connection_id=connection.id,
            # Agent Card cũng cần đăng nhập? Thêm send_credentials_for_agent_card=True.
        )

        agent = project.agents.create_version(
            agent_name="ai103-a2a-agent",
            definition=PromptAgentDefinition(
                model=cfg["FOUNDRY_MODEL"],
                instructions="Dùng remote agent để trả lời người dùng.",
                tools=[a2a_tool],
            ),
        )
        try:
            with project.get_openai_client(agent_name=agent.name) as openai_client:
                response = openai_client.responses.create(
                    input="Remote agent có thể làm gì?",
                    tool_choice="required",   # ép gọi tool; để mặc định thì model có thể bỏ qua
                )
                print("Trả lời:", response.output_text)
        finally:
            # Xoá agent test để dọn tài nguyên
            project.agents.delete_version(agent_name=agent.name, agent_version=agent.version, force=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")
