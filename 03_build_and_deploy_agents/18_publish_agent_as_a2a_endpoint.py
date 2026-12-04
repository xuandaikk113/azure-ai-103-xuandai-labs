"""
====================================================================
LAB 03/18 · Mở agent cho agent khác gọi qua A2A
--------------------------------------------------------------------
Mục tiêu     : Bật A2A trên agent Foundry rồi gọi thử bằng A2A client.
Dịch vụ      : Microsoft Foundry Agent Service
Biến .env    : FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL
SDK tiền nhiệm: không. (Lab 04 là chiều ngược lại: agent của mình đi gọi agent khác.)
Chạy         : uv run 03_build_and_deploy_agents/18_publish_agent_as_a2a_endpoint.py
====================================================================
"""

import os
import sys
import asyncio

# Windows: ép stdout sang UTF-8 để in được tiếng Việt.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# python-dotenv: nạp .env vào os.environ.
from dotenv import load_dotenv

# azure-identity: đăng nhập keyless bằng Entra ID.
from azure.identity import DefaultAzureCredential

# azure-ai-projects: quản lý agent trên Foundry (tiền nhiệm: gói riêng azure-ai-agents).
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (
    A2AProtocolConfiguration,         # bật giao thức A2A
    AgentCard,                        # "danh thiếp" để agent khác biết agent này làm gì
    AgentCardSkill,                   # một kỹ năng ghi trên danh thiếp
    AgentEndpointConfig,              # cấu hình endpoint của agent
    PromptAgentDefinition,            # định nghĩa prompt agent
    ProtocolConfiguration,            # danh sách giao thức được bật
    ResponsesProtocolConfiguration,   # A2A cần có Responses đi kèm
)

# httpx: HTTP client bất đồng bộ, dùng để gắn token.
import httpx

# a2a-sdk: client chuẩn A2A, gọi được agent của mọi hãng.
from a2a.client import A2ACardResolver, ClientConfig, create_client
from a2a.helpers import get_stream_response_text, new_text_message
from a2a.types.a2a_pb2 import Role, SendMessageRequest

AGENT_NAME = "ai103-a2a-agent"


def require_env(*names: str) -> dict:
    """Đọc các biến .env bắt buộc; thiếu thì báo rõ rồi thoát."""
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        (values.__setitem__(name, value) if value else missing.append(name))
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


async def ask_agent_with_a2a(base_url: str, token: str, question: str) -> str:
    """Đọc agent card rồi gửi một câu hỏi qua A2A."""
    async with httpx.AsyncClient(headers={"Authorization": f"Bearer {token}"}, timeout=120) as http_client:
        # Foundry KHÔNG đặt card ở .well-known, nên phải chỉ rõ đường dẫn v1.0.
        resolver = A2ACardResolver(
            httpx_client=http_client, base_url=base_url, agent_card_path="agentCard/v1.0",
        )
        agent_card = await resolver.get_agent_card()
        print("Kỹ năng trên card:", [skill.name for skill in agent_card.skills])

        # A2A của Foundry chưa hỗ trợ streaming.
        client = await create_client(
            agent=agent_card, client_config=ClientConfig(streaming=False, httpx_client=http_client),
        )
        try:
            request = SendMessageRequest(message=new_text_message(question, role=Role.ROLE_USER))
            answers = [get_stream_response_text(response) async for response in client.send_message(request)]
            return "\n".join(answers)
        finally:
            await client.close()


def main() -> None:
    config = require_env("FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL")
    with (
        DefaultAzureCredential() as credential,
        AIProjectClient(endpoint=config["FOUNDRY_PROJECT_ENDPOINT"], credential=credential) as project_client,
    ):
        project_client.agents.create_version(
            agent_name=AGENT_NAME,
            definition=PromptAgentDefinition(
                model=config["FOUNDRY_MODEL"],
                instructions="Bạn chuyên giải thích quy định nghỉ phép, trả lời tiếng Việt ngắn gọn.",
            ),
        )
        try:
            # Bật A2A và khai báo card (portal chưa làm được bước này).
            project_client.agents.update_details(
                agent_name=AGENT_NAME,
                agent_endpoint=AgentEndpointConfig(
                    protocol_configuration=ProtocolConfiguration(
                        responses=ResponsesProtocolConfiguration(),
                        a2a=A2AProtocolConfiguration(),
                    )
                ),
                agent_card=AgentCard(
                    version="1.0",
                    description="Trả lời câu hỏi về nghỉ phép.",
                    skills=[AgentCardSkill(
                        id="leave-policy", name="Leave policy", description="Giải thích quy định nghỉ phép.",
                    )],
                ),
            )
            base_url = f"{config['FOUNDRY_PROJECT_ENDPOINT'].rstrip('/')}/agents/{AGENT_NAME}/endpoint/protocols/a2a"
            token = credential.get_token("https://ai.azure.com/.default").token
            print("Trả lời:", asyncio.run(ask_agent_with_a2a(base_url, token, "Bạn giúp được gì?")))
        finally:
            project_client.agents.delete(AGENT_NAME, force=True)
            print("Đã xoá agent test.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── THI NHỚ ─────────────────────────────────────────────────────
# - Người dùng trong Teams -> Activity. Agent khác -> A2A. App tự viết -> Responses.
# - Bên gọi cần role Foundry Agent Consumer và token scope https://ai.azure.com/.default.
# - Không ghi version thì Foundry dùng A2A v0.3 (preview); nên chọn rõ v1.0 (GA).
# - A2A của Foundry: chỉ text, không streaming, không API key.
