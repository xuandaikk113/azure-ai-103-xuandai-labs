"""
====================================================================
LAB 03/15 · Publish agent thẳng lên Teams & Microsoft 365 Copilot
--------------------------------------------------------------------
Mục tiêu     : Gọi SDK để Foundry đăng ký bot và đưa agent vào Teams.
Dịch vụ      : Microsoft Foundry Agent Service
Biến .env    : FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL
SDK tiền nhiệm: Agent Application (kiểu publish cũ) -> publish thẳng từ agent.
Chạy         : uv run 03_build_and_deploy_agents/15_publish_agent_to_teams_direct.py
Dọn dẹp      : thêm --delete vào lệnh chạy
Lưu ý        : lab này tạo app THẬT trong Microsoft 365 (mặc định chỉ mình bạn thấy).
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
from azure.identity import DefaultAzureCredential

# azure-ai-projects: quản lý agent trên Foundry (tiền nhiệm: gói riêng azure-ai-agents).
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import PromptAgentDefinition   # định nghĩa prompt agent

AGENT_NAME = "ai103-teams-agent"
# Shared = chỉ bạn (chia sẻ bằng link), không cần duyệt.
# Tenant = cả công ty, quản trị viên Microsoft 365 phải duyệt.
PUBLISH_SCOPE = "Shared"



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

        # 4) Publish thật.
        result = project_client.agents.publish_to_microsoft365(AGENT_NAME, build_publish_request(app_version))
        print(f"Đã publish app {app_version}: title_id={result.title_id}, teams_app_id={result.teams_app_id}")

        # 5) Xem trạng thái duyệt và kiểu đăng nhập mà publish vừa đặt.
        details = project_client.agents.get(AGENT_NAME)
        agent_endpoint = details.agent_endpoint
        if agent_endpoint:
            print("Trạng thái duyệt:", agent_endpoint.publish_approval_status or "(chưa rõ)")
            print("Kiểu xác thực  :", [scheme.type for scheme in agent_endpoint.authorization_schemes or []])
        print("Mở Teams > Apps > 'Your agents', chọn agent rồi nhắn thử 1 câu.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Chuẩn bị: agent kiểu mới đã chạy thử tốt; role Foundry User trên project;
#           tài khoản có Teams; project cho phép truy cập mạng công khai.
# 1. Chọn version : Agent > Details > Agent configuration > Active version > Edit.
# 2. Mở publish   : Publish > Teams and Microsoft Copilot.
# 3. Điền thông tin: Name, Publish version (vd 1.0.0), Short description, Description, Developer.
# 4. Chọn cách    : Direct publish (giống lab này) hoặc Download & customize (xem lab 16).
# 5. Chọn phạm vi : Just you hoặc People in your organization.
# 6. Thử          : Teams > Apps > Your agents > chọn agent > nhắn 1 câu (có thể hiện chậm khoảng 1 giờ).
# Nghiệm thu: agent trả lời bạn trong Teams.
#
# Portal                        | API    | Admin duyệt? | Xác thực         | Thấy ở đâu
# Just you                      | Shared | Không        | BotServiceRbac   | Your agents
# People in your organization   | Tenant | Có           | BotServiceTenant | Built by your org
#
# Lỗi hay gặp:
# - "App version already exists"         -> tăng version của app.
# - Agent chat được, tool lỗi quyền      -> cấp quyền cho danh tính của agent (Search, Storage...).
# - Cả công ty không thấy agent          -> kiểm tra admin Microsoft 365 đã duyệt chưa.
# - 403 khi mạng công khai bị tắt        -> dùng API, bật enable_m365_public_endpoint.
# Tham khảo:
# - https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/publish-copilot
# - https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/publish-copilot-virtual-network
# - https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/troubleshoot-publish-copilot

# ── THI NHỚ (Microsoft Learn 11-12/2026) ────────────────────────
# - Shared -> BotServiceRbac, không cần duyệt. Tenant -> BotServiceTenant, admin M365 duyệt.
# - Teams nói chuyện với agent qua giao thức Activity; app tự viết thường dùng Responses.
# - Agent có danh tính Entra riêng: cấp quyền cho danh tính ĐÓ trên Search, Storage...
# - Không ghim version thì Teams luôn dùng version agent mới nhất (xem lab 17).
# - appVersion (app Teams) KHÁC version của agent.
# - Người publish cần role Foundry User trên project. Tài khoản khách (guest) không chat được.
# - Teams/M365 chưa hiện trích dẫn (citations) của agent đã publish.
# - Upload file và tạo ảnh: dùng được trong Teams, không dùng được trong Microsoft 365 Copilot.
# - Project tắt mạng công khai: không publish từ portal được; dùng API và bật
#   activity.enable_m365_public_endpoint = true.
