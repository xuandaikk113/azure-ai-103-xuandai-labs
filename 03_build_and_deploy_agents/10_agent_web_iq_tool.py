"""
====================================================================
LAB 03/10 · Agent + Web IQ tool (agent TỰ tra web qua Web IQ)
--------------------------------------------------------------------
Mục tiêu     : Gắn Web IQ vào prompt agent bằng WebIQPreviewTool.
Dịch vụ      : Microsoft Foundry Agent Service + Microsoft Web IQ
Biến .env    : FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL, WEB_IQ_PROJECT_CONNECTION_ID
SDK tiền nhiệm: BingGroundingTool (03/07) là cách tra web đời trước, VẪN dùng được, không bị thay.
Chạy         : uv run 03_build_and_deploy_agents/10_agent_web_iq_tool.py
Trạng thái   : Dịch vụ Web IQ đã GA (chính thức). Riêng class WebIQPreviewTool còn PREVIEW.
Lưu ý        : Cần Azure subscription TRẢ PHÍ (Azure credits không dùng được). Dữ liệu có thể
               rời khỏi ranh giới tuân thủ Azure -> không gửi thông tin nhạy cảm trong câu hỏi.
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
# azure-identity: đăng nhập không cần key (az login / managed identity).
from azure.identity import DefaultAzureCredential

# ── SDK Foundry agents ──────────────────────────────────────────
# azure-ai-projects: tạo agent (tiền nhiệm: gói riêng azure-ai-agents).
from azure.ai.projects import AIProjectClient
# WebIQPreviewTool: nối agent tới Web IQ qua 1 connection trong project.
from azure.ai.projects.models import PromptAgentDefinition, WebIQPreviewTool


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


def main() -> None:
    config = require_env("FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL", "WEB_IQ_PROJECT_CONNECTION_ID")

    web_iq_tool = WebIQPreviewTool(
        # ID đầy đủ của connection Web IQ trong project (không phải URL, không phải API key).
        project_connection_id=config["WEB_IQ_PROJECT_CONNECTION_ID"],
        # BẪY: bỏ trống thì mặc định là "always" -> agent dừng lại chờ duyệt như MCP (03/04).
        require_approval="never",
    )

    with (
        DefaultAzureCredential() as credential,
        # allow_preview=True: bật tính năng preview trong SDK (mẫu chính thức của Web IQ dùng cờ này).
        AIProjectClient(
            endpoint=config["FOUNDRY_PROJECT_ENDPOINT"], credential=credential, allow_preview=True,
        ) as project_client,
    ):
        agent = project_client.agents.create_version(
            agent_name="ai103-web-iq-agent",
            definition=PromptAgentDefinition(
                model=config["FOUNDRY_MODEL"],
                instructions="Dùng Web IQ để tra thông tin mới trên web. Trả lời ngắn gọn, kèm URL nguồn.",
                tools=[web_iq_tool],
            ),
        )
        try:
            with project_client.get_openai_client(agent_name=agent.name) as openai_client:
                response = openai_client.responses.create(input="Tin công nghệ nổi bật tuần này là gì?")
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

# ── THI NHỚ (theo Microsoft Learn 11-12/2026) ───────────────────
# - {"type": "web_search"} gắn THẲNG vào agent/Responses API -> chạy bằng Web IQ, không cần connection.
# - web_search đặt trong TOOLBOX -> vẫn chạy bằng Grounding with Bing Search.
# - web_search tìm trong domain riêng (custom search) -> vẫn là Grounding with Bing Custom Search.
# - WebIQPreviewTool (lab này) -> dùng resource Web IQ CỦA BẠN qua connection.

# ── HƯỚNG DẪN PORTAL (tạo Web IQ và connection) ────────
# 1. portal.azure.com → tạo "Microsoft Web IQ" → Region: Global → đồng ý điều khoản.
# 2. Mở resource → Go to Web IQ portal → chọn subscription + resource.
# 3. Profile management → copy API key.
# 4. ai.azure.com → mở agent → Tools → Add → Add tools → tab Catalog → tìm "Web IQ".
# 5. Tạo tool: đặt tên, dán API key → Save.
# 6. Đổi approval thành "Always auto-approve all tools" để test nhanh.
# 7. Xem ID của connection vừa tạo:
#    [BẢN MỚI] Manage → Project details → Connected resources.
#    [BẢN CŨ - classic] Management Center → Connected resources.
#    (Bài tập này dùng bản mới. Chưa kiểm tra bản cũ có hiện connection Web IQ hay không.)
#    Ghi vào .env:
#    WEB_IQ_PROJECT_CONNECTION_ID=<resource ID đầy đủ của connection>
#
# Lưu ý: bài tập này ghi tool Web search mặc định chạy bằng Bing. Trang Microsoft Learn 11/2026 ghi
# web_search gắn thẳng vào agent đã chuyển sang Web IQ. Hai nguồn lệch nhau, ưu tiên Microsoft Learn.
#
# Tham khảo:
#   - https://microsoftlearning.github.io/mslearn-ai-agents/Instructions/Exercises/04b-web-iq.html
