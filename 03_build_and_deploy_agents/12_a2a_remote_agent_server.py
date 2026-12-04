"""
====================================================================
LAB 03/12 · A2A (1/3): biến agent thành REMOTE AGENT (A2A server)
--------------------------------------------------------------------
Dịch vụ      : Microsoft Agent Framework + A2A SDK + model trên Foundry
Biến .env    : FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL
SDK tiền nhiệm: a2a-sdk 0.3 (A2AStarletteApplication) -> 1.x (create_*_routes).
Chạy         : mở 2 terminal, mỗi terminal 1 agent
  uv run 03_build_and_deploy_agents/12_a2a_remote_agent_server.py --agent-type title
  uv run 03_build_and_deploy_agents/12_a2a_remote_agent_server.py --agent-type outline
Test         : curl http://localhost:10007/.well-known/agent-card.json
Làm tiếp     : lab 03/13 (client gọi 2 agent này).
Lưu ý        : chạy local, KHÔNG có xác thực. Đưa ra internet phải thêm HTTPS + auth.
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import argparse                 # đọc tham số --agent-type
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

# ── SDK Agent Framework (tiền nhiệm: Semantic Kernel + AutoGen) ──
from agent_framework import Agent
from agent_framework.a2a import A2AExecutor            # cầu nối: tin nhắn A2A -> agent.run() -> kết quả A2A
from agent_framework.foundry import FoundryChatClient

# ── SDK A2A (chuẩn mở Agent2Agent) ──────────────────────────────
from a2a.server.request_handlers import DefaultRequestHandler          # xử lý các method của giao thức A2A
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore                         # lưu trạng thái task trong RAM
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill

# ── web server ──────────────────────────────────────────────────
import uvicorn                                         # ASGI server
from starlette.applications import Starlette           # web framework nhẹ

# Cấu hình 2 remote agent: cùng code, khác vai trò và cổng.
AGENT_SETTINGS = {
    "title": {
        "name": "TitleAgent",
        "port": 10007,
        "instructions": "Nghĩ MỘT tiêu đề blog hấp dẫn cho chủ đề được đưa. Chỉ trả về tiêu đề.",
        "description": "Writes a blog post title for a topic.",
        "skill_id": "generate_blog_title",
    },
    "outline": {
        "name": "OutlineAgent",
        "port": 10008,
        "instructions": "Viết dàn ý blog 4-6 mục, mỗi mục 5-10 từ, theo tiêu đề được đưa.",
        "description": "Writes a short outline for a blog post title or topic.",
        "skill_id": "generate_blog_outline",
    },
}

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


def build_agent_card(settings: dict) -> AgentCard:
    """Agent Card = "danh thiếp" JSON: agent là ai, làm được gì, gọi ở đâu."""
    return AgentCard(
        name=settings["name"],
        description=settings["description"],   # agent gọi sẽ đọc mô tả này để quyết định có gọi hay không
        version="1.0.0",
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        capabilities=AgentCapabilities(streaming=True),
        # Nơi gọi agent + kiểu truyền (JSONRPC) + phiên bản giao thức
        supported_interfaces=[AgentInterface(
            url=f"http://localhost:{settings['port']}/",
            protocol_binding="JSONRPC",
            protocol_version="1.0",
        )],
        # Skill = một việc cụ thể mà agent làm được
        skills=[AgentSkill(
            id=settings["skill_id"],
            name=settings["name"],
            description=settings["description"],
            tags=["blog"],
        )],
    )


def build_app(agent: Agent, agent_card: AgentCard) -> Starlette:
    """Ghép agent + agent card thành web app nói giao thức A2A."""
    request_handler = DefaultRequestHandler(
        agent_executor=A2AExecutor(agent, stream=True),
        task_store=InMemoryTaskStore(),
        agent_card=agent_card,
    )
    return Starlette(routes=[
        *create_agent_card_routes(agent_card),          # GET /.well-known/agent-card.json (discovery)
        *create_jsonrpc_routes(request_handler, "/"),   # POST / (nhận tin nhắn A2A)
    ])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent-type", choices=AGENT_SETTINGS, required=True)
    settings = AGENT_SETTINGS[parser.parse_args().agent_type]
    cfg = require_env("FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL")

    agent = Agent(
        client=FoundryChatClient(
            project_endpoint=cfg["FOUNDRY_PROJECT_ENDPOINT"],
            model=cfg["FOUNDRY_MODEL"],
            credential=DefaultAzureCredential(),
        ),
        name=settings["name"],
        instructions=settings["instructions"],
    )
    app = build_app(agent, build_agent_card(settings))

    print(f"{settings['name']}: http://localhost:{settings['port']}/  (Ctrl+C để dừng)")
    uvicorn.run(app, host="localhost", port=settings["port"])   # chỉ nghe ở máy này


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")
