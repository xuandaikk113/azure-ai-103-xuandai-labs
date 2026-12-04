"""
====================================================================
LAB 03/17 · Ghim version và lùi version trên agent endpoint
--------------------------------------------------------------------
Mục tiêu     : Đổi version đang chạy mà app gọi tới (vd Teams) không phải sửa gì.
Dịch vụ      : Microsoft Foundry Agent Service
Biến .env    : FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL
SDK tiền nhiệm: Agent Application + Deployment (kiểu cũ) -> agent endpoint có sẵn trong agent.
Chạy         : uv run 03_build_and_deploy_agents/17_agent_endpoint_version_pin_and_rollback.py
====================================================================
"""

import os
import sys

# Windows: ép stdout sang UTF-8 để in được tiếng Việt.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# python-dotenv: nạp .env vào os.environ.
from dotenv import load_dotenv

# azure-identity: đăng nhập keyless bằng Entra ID.
from azure.identity import DefaultAzureCredential, get_bearer_token_provider

# azure-ai-projects: quản lý agent trên Foundry (tiền nhiệm: gói riêng azure-ai-agents).
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (
    AgentEndpointConfig,               # cấu hình endpoint của agent
    FixedRatioVersionSelectionRule,    # luật: version nào nhận bao nhiêu % traffic
    PromptAgentDefinition,             # định nghĩa prompt agent
    VersionSelector,                   # gom các luật chọn version
)

# openai: gọi agent qua Responses API (tiền nhiệm: openai<1.0).
from openai import OpenAI

AGENT_NAME = "ai103-rollback-agent"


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


def create_version(project_client: AIProjectClient, model: str, instructions: str) -> str:
    """Tạo một version của agent, trả về số version."""
    agent = project_client.agents.create_version(
        agent_name=AGENT_NAME,
        definition=PromptAgentDefinition(model=model, instructions=instructions),
    )
    return agent.version


def pin_version(project_client: AIProjectClient, version: str) -> None:
    """Dồn 100% traffic vào một version."""
    project_client.agents.update_details(
        agent_name=AGENT_NAME,
        agent_endpoint=AgentEndpointConfig(
            version_selector=VersionSelector(
                version_selection_rules=[
                    FixedRatioVersionSelectionRule(agent_version=version, traffic_percentage=100)
                ]
            )
        ),
    )


def main() -> None:
    config = require_env("FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL")
    with (
        DefaultAzureCredential() as credential,
        AIProjectClient(endpoint=config["FOUNDRY_PROJECT_ENDPOINT"], credential=credential) as project_client,
    ):
        version_one = create_version(project_client, config["FOUNDRY_MODEL"], "Luôn trả lời đúng một từ: MOT")
        try:
            version_two = create_version(project_client, config["FOUNDRY_MODEL"], "Luôn trả lời đúng một từ: HAI")

            # URL này không chứa số version, nên client không phải đổi gì.
            base_url = f"{config['FOUNDRY_PROJECT_ENDPOINT'].rstrip('/')}/agents/{AGENT_NAME}/endpoint/protocols/openai"
            token_provider = get_bearer_token_provider(credential, "https://ai.azure.com/.default")
            with OpenAI(base_url=base_url, api_key=token_provider) as openai_client:
                # Chưa ghim = version mới nhất; ghim 2 = phát hành; ghim 1 = lùi lại.
                print("Chưa ghim      :", openai_client.responses.create(input="Xin chào").output_text)
                for label, version in (("Phát hành", version_two), ("Lùi lại", version_one)):
                    pin_version(project_client, version)
                    answer = openai_client.responses.create(input="Xin chào").output_text
                    print(f"{label} (version {version}): {answer}")
        finally:
            # Dọn: xoá cả agent test.
            project_client.agents.delete(AGENT_NAME, force=True)
            print("Đã xoá agent test.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# 1. Agent > Details > Agent configuration > Active version > Edit.
# 2. Chọn version muốn chạy (chọn version cũ = lùi lại), hoặc Always use latest.
# Tham khảo: https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/configure-agent

# ── THI NHỚ ─────────────────────────────────────────────────────
# - Mặc định endpoint dùng version mới nhất. Muốn kiểm soát lúc phát hành -> ghim version.
# - Lùi version = đổi version_selector; không cần publish lại Teams, không đổi URL.
# - Chỉ gọi agent -> role Foundry Agent Consumer. Tạo / sửa / publish -> Foundry User.
# - Agent endpoint không hỗ trợ API key, chỉ dùng token Entra.
# - Ghi protocol_configuration hoặc authorization_schemes = THAY cả khối, phải liệt kê đủ.
