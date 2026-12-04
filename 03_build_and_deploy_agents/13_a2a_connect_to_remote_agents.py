"""
====================================================================
LAB 03/13 · A2A (2/3): kết nối REMOTE AGENT bằng code (A2A client)
--------------------------------------------------------------------
Dịch vụ      : Microsoft Agent Framework + A2A SDK + model trên Foundry
Biến .env    : FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL
               A2A_REMOTE_AGENT_URLS (tuỳ chọn, cách nhau dấu phẩy)
SDK tiền nhiệm: agent_framework.a2a thay cho connector A2A của Semantic Kernel.
Chuẩn bị     : chạy lab 03/12 ở 2 terminal trước (title và outline).
Chạy         : uv run 03_build_and_deploy_agents/13_a2a_connect_to_remote_agents.py
Luồng        : đọc Agent Card -> tạo A2AAgent -> as_tool() -> routing agent tự chọn agent để gọi.
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import asyncio
import os
import sys
from contextlib import AsyncExitStack   # giữ nhiều kết nối, tự đóng hết khi xong

try:
    sys.stdout.reconfigure(encoding="utf-8")   # Windows: in được tiếng Việt
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
from dotenv import load_dotenv

# ── xác thực keyless (Entra ID) ─────────────────────────────────
from azure.identity import DefaultAzureCredential

# ── HTTP client (dùng để tải Agent Card) ────────────────────────
import httpx

# ── SDK A2A ─────────────────────────────────────────────────────
from a2a.client import A2ACardResolver                 # tải /.well-known/agent-card.json

# ── SDK Agent Framework (tiền nhiệm: Semantic Kernel + AutoGen) ──
from agent_framework import Agent
from agent_framework.a2a import A2AAgent               # đại diện cho agent ở xa, dùng như agent thường
from agent_framework.foundry import FoundryChatClient

DEFAULT_REMOTE_AGENT_URLS = "http://localhost:10007/,http://localhost:10008/"   # 2 server của lab 03/12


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


async def connect_remote_agents(urls: list[str], exit_stack: AsyncExitStack) -> list[A2AAgent]:
    """Tìm hiểu (discovery) rồi kết nối tới từng remote agent."""
    remote_agents = []
    async with httpx.AsyncClient(timeout=60) as http_client:
        for url in urls:
            # Discovery: đọc danh thiếp. Card do bên khác viết -> coi là dữ liệu KHÔNG tin cậy.
            card = await A2ACardResolver(httpx_client=http_client, base_url=url).get_agent_card()
            print(f"Tìm thấy: {card.name} - {card.description}")
            # Agent cần auth? Truyền thêm auth_interceptor=... hoặc http_client=... có sẵn header.
            remote_agent = A2AAgent(agent_card=card, url=url)
            remote_agents.append(await exit_stack.enter_async_context(remote_agent))
    return remote_agents


async def main() -> None:
    cfg = require_env("FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL")
    url_setting = os.getenv("A2A_REMOTE_AGENT_URLS") or DEFAULT_REMOTE_AGENT_URLS
    urls = [url.strip() for url in url_setting.split(",") if url.strip()]

    async with AsyncExitStack() as exit_stack:
        try:
            remote_agents = await connect_remote_agents(urls, exit_stack)
        except Exception as exc:
            sys.exit(f"[LỖI] Không kết nối được remote agent. Đã chạy lab 03/12 chưa? ({exc})")

        # ── Cách dùng 1: gọi THẲNG một remote agent ──
        topic = "Học React cho người mới"
        direct_response = await remote_agents[0].run(topic)
        print(f"\n[Gọi thẳng {remote_agents[0].name}] {direct_response.text}")

        # ── Cách dùng 2: routing agent coi mỗi remote agent là 1 TOOL và tự chọn ──
        routing_agent = Agent(
            client=FoundryChatClient(
                project_endpoint=cfg["FOUNDRY_PROJECT_ENDPOINT"],
                model=cfg["FOUNDRY_MODEL"],
                credential=DefaultAzureCredential(),
            ),
            name="RoutingAgent",
            instructions=(
                "Bạn điều phối việc viết blog. Luôn giao việc cho các agent trong tool, không tự viết. "
                "Nếu cần cả tiêu đề và dàn ý: gọi agent tiêu đề trước, rồi đưa tiêu đề cho agent dàn ý."
            ),
            tools=[remote_agent.as_tool() for remote_agent in remote_agents],
        )
        routed_response = await routing_agent.run(f"Tạo tiêu đề và dàn ý cho bài viết: {topic}")
        print(f"\n[Routing agent]\n{routed_response.text}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")
