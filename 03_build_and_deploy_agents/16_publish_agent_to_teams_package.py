"""
====================================================================
LAB 03/16 · Tải gói ZIP của agent để tự upload lên Teams
--------------------------------------------------------------------
Mục tiêu     : Tạo gói app Teams từ agent mà không publish thẳng.
Dịch vụ      : Microsoft Foundry Agent Service
Biến .env    : FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL
SDK tiền nhiệm: không.
Chạy         : uv run 03_build_and_deploy_agents/16_publish_agent_to_teams_package.py
Dọn dẹp      : thêm --delete vào lệnh chạy
Lưu ý        : ZIP lưu ở thư mục hiện tại; upload tay trong Teams. Đừng commit file này.
====================================================================
"""

import os
import sys
import json
import zipfile
from pathlib import Path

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
from azure.ai.projects.models import PromptAgentDefinition   # định nghĩa prompt agent

AGENT_NAME = "ai103-teams-agent"
# Shared = chỉ bạn (chia sẻ bằng link), không cần duyệt.
# Tenant = cả công ty, quản trị viên Microsoft 365 phải duyệt.
PUBLISH_SCOPE = "Shared"

PACKAGE_PATH = Path("ai103-teams-agent.zip")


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

def build_publish_request(app_version: str) -> dict:
    """Thông tin app hiện trong Teams (dùng dict vì SDK chưa có tham số performBotRegistration)."""
    return {
        "agentDisplayName": "AI-103 Helpdesk",
        "performBotRegistration": True,     # mặc định False; True = Foundry tự đăng ký bot
        "publishScope": PUBLISH_SCOPE,
        "appVersion": app_version,          # chỉ số và dấu chấm, không bắt đầu bằng 0
        "shortDescription": "Trợ lý thử nghiệm AI-103",
        "fullDescription": "Agent Foundry dùng để học cách publish lên Teams.",
        "developerName": "AI-103 Labs",     # tối đa 32 ký tự
        "developerWebsiteUrl": "https://azure.microsoft.com",   # phải là https
        "privacyUrl": "https://privacy.microsoft.com",
        "termsOfUseUrl": "https://www.microsoft.com/legal/terms-of-use",
    }


def main() -> None:
    config = require_env("FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL")
    with (
        DefaultAzureCredential() as credential,
        AIProjectClient(endpoint=config["FOUNDRY_PROJECT_ENDPOINT"], credential=credential) as project_client,
    ):
        # Chạy với --delete để xoá agent khi học xong (app trong Teams phải gỡ riêng).
        if "--delete" in sys.argv:
            project_client.agents.delete(AGENT_NAME)
            print("Đã xoá agent trên Foundry. Nhớ gỡ app trong Teams.")
            return

        # 1) Tạo version mới. KHÔNG xoá ở cuối: Teams cần agent này còn sống.
        agent = project_client.agents.create_version(
            agent_name=AGENT_NAME,
            definition=PromptAgentDefinition(
                model=config["FOUNDRY_MODEL"],
                instructions="Bạn là trợ lý nội bộ, trả lời tiếng Việt ngắn gọn.",
            ),
        )
        print(f"Agent: {agent.name}, version {agent.version}")

        # 2) Agent kiểu cũ không có danh tính riêng thì không publish được.
        details = project_client.agents.get(AGENT_NAME)
        if details.instance_identity is None:
            sys.exit("[DỪNG] Agent kiểu cũ, chưa có danh tính riêng. Hãy đổi AGENT_NAME để tạo agent mới.")

        # 3) Hỏi Foundry số version app kế tiếp (trùng số cũ sẽ bị lỗi).
        defaults = project_client.agents.get_microsoft365_publish_defaults(AGENT_NAME)
        app_version = defaults.recommended_next_app_version or "1.0.0"

        # 4) Tải gói ZIP (hàm trả về từng khúc bytes). Bước này chưa publish.
        package_chunks = project_client.agents.get_microsoft365_package(
            AGENT_NAME, build_publish_request(app_version)
        )
        PACKAGE_PATH.write_bytes(b"".join(package_chunks))

        # 5) Mở gói ra xem: manifest.json + 2 icon.
        with zipfile.ZipFile(PACKAGE_PATH) as package:
            print("Trong gói có:", package.namelist())
            manifest = json.loads(package.read("manifest.json"))
        # Các id này nối app với agent: KHÔNG được sửa.
        print("id app :", manifest.get("id"))
        print("bot id :", [bot.get("botId") for bot in manifest.get("bots", [])])
        print(f"Đã lưu {PACKAGE_PATH.resolve()}")
        print("Upload: Teams > Apps > Manage your apps > Upload an app.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# 1. Agent > Publish > Teams and Microsoft Copilot > điền thông tin app.
# 2. Chọn Download & customize để tải ZIP.
# 3. Sửa tên, mô tả, icon nếu cần (không sửa các id).
# 4. Teams > Apps > Manage your apps > Upload an app > chọn ZIP.
# Tham khảo: https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/publish-copilot

# ── THI NHỚ ─────────────────────────────────────────────────────
# - Cần sửa tên, icon, mô tả trước khi đưa lên -> tải gói ZIP. Muốn nhanh -> publish thẳng (lab 15).
# - Không sửa: id, bots[0].botId, webApplicationInfo.id, copilotAgents.customEngineAgents[0].id.
# - Icon màu 192x192 PNG, icon viền 32x32 PNG.
# - Không thấy nút upload trong Teams -> admin đang chặn upload app tuỳ chỉnh.
