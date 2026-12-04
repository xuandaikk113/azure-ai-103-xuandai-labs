"""
====================================================================
LAB 06/06 · Agent + Work IQ tool dựng sẵn (hỏi về mail, lịch, Teams, file)
--------------------------------------------------------------------
Mục tiêu     : Cho agent dùng dữ liệu công việc Microsoft 365 bằng WorkIQPreviewTool.
Dịch vụ      : Microsoft Foundry Agent Service + Work IQ (Microsoft 365)
Biến .env    : FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL, WORK_IQ_PROJECT_CONNECTION_ID
SDK tiền nhiệm: không có (Work IQ là dịch vụ mới năm 2026).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/06_agent_work_iq_tool.py
Trạng thái   : WorkIQPreviewTool còn PREVIEW. Bên dưới nó gọi Work IQ bằng giao thức A2A.
Cần trước    : (1) Global Administrator bật Work IQ và đồng ý quyền WorkIQAgent.Ask (làm 1 lần).
               (2) Tenant bật trả tiền theo lượng dùng (Copilot Credits).
               (3) Connection Work IQ trong project (cần role Foundry Project Manager để tạo).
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
# WorkIQPreviewTool: nối agent tới Work IQ qua 1 connection trong project.
from azure.ai.projects.models import PromptAgentDefinition, WorkIQPreviewTool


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


def main() -> None:
    config = require_env("FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL", "WORK_IQ_PROJECT_CONNECTION_ID")

    # Chỉ có 1 tham số. Đăng nhập (OAuth) nằm ở connection, không nằm trong code.
    work_iq_tool = WorkIQPreviewTool(project_connection_id=config["WORK_IQ_PROJECT_CONNECTION_ID"])

    with (
        AzureCliCredential() as credential,
        AIProjectClient(endpoint=config["FOUNDRY_PROJECT_ENDPOINT"], credential=credential) as project_client,
    ):
        agent = project_client.agents.create_version(
            agent_name="ai103-work-iq-agent",
            definition=PromptAgentDefinition(
                model=config["FOUNDRY_MODEL"],
                instructions="Dùng Work IQ để trả lời câu hỏi về công việc của người dùng. Trả lời ngắn gọn.",
                tools=[work_iq_tool],
            ),
        )
        try:
            with project_client.get_openai_client(agent_name=agent.name) as openai_client:
                question = "Tóm tắt các cuộc họp của tôi hôm nay."
                response = openai_client.responses.create(input=question)
                # Lần đầu: Work IQ đòi người dùng đồng ý. Đồng ý xong thì hỏi lại.
                if print_consent_links(response):
                    input("Đồng ý xong thì nhấn Enter... ")
                    response = openai_client.responses.create(input=question)
                    if print_consent_links(response):
                        sys.exit("[LỖI] Vẫn chưa có quyền. Kiểm tra admin consent WorkIQAgent.Ask.")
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
# - Work IQ = cách mọi người LÀM VIỆC (mail, lịch, Teams, file).
# - Foundry IQ = tài liệu và chính sách công ty. Fabric IQ = dữ liệu kinh doanh. Web IQ = web công khai.
# - Work IQ luôn chạy thay mặt NGƯỜI DÙNG (delegated). Không chạy được kiểu app-only.
# - Nhận oauth_consent_request = đang chờ người dùng đồng ý, CHƯA phải là đã lấy được dữ liệu.
