"""
====================================================================
LAB 06/09 · Agent + Fabric IQ tool (hỏi dữ liệu kinh doanh)
--------------------------------------------------------------------
Mục tiêu     : Cho agent hỏi dữ liệu trong Microsoft Fabric bằng FabricIQPreviewTool.
Dịch vụ      : Microsoft Foundry Agent Service + Microsoft Fabric IQ
Biến .env    : FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL, FABRIC_IQ_PROJECT_CONNECTION_ID
SDK tiền nhiệm: không có (Fabric IQ là dịch vụ mới).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/09_agent_fabric_iq_tool.py
Trạng thái   : PREVIEW.
Cần trước    : License Fabric và quyền đọc item (ontology, semantic model hoặc data agent).
               Data agent cần capacity trả phí F2+ (hoặc Power BI Premium P1+) và đã publish.
Lưu ý        : Đổi câu hỏi mẫu cho khớp dữ liệu Fabric của bạn.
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
# FabricIQPreviewTool: nối agent tới 1 item Fabric qua connection trong project.
from azure.ai.projects.models import PromptAgentDefinition, FabricIQPreviewTool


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
    config = require_env("FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL", "FABRIC_IQ_PROJECT_CONNECTION_ID")

    fabric_iq_tool = FabricIQPreviewTool(
        project_connection_id=config["FABRIC_IQ_PROJECT_CONNECTION_ID"],
        # BẪY: bỏ trống thì mặc định là "always" -> agent dừng lại chờ duyệt (cách duyệt: lab 06/07).
        require_approval="never",
        # server_url: bỏ trống thì lấy URL có sẵn trong connection.
    )

    with (
        AzureCliCredential() as credential,
        AIProjectClient(endpoint=config["FOUNDRY_PROJECT_ENDPOINT"], credential=credential) as project_client,
    ):
        agent = project_client.agents.create_version(
            agent_name="ai103-fabric-iq-agent",
            definition=PromptAgentDefinition(
                model=config["FOUNDRY_MODEL"],
                instructions="Dùng Fabric IQ để trả lời câu hỏi về dữ liệu kinh doanh. Không tự đoán số liệu.",
                tools=[fabric_iq_tool],
            ),
        )
        try:
            with project_client.get_openai_client(agent_name=agent.name) as openai_client:
                response = openai_client.responses.create(
                    input="Khách hàng nào có đơn hàng trên 10.000 USD trong quý trước?",
                )
                if print_consent_links(response):
                    sys.exit("Đồng ý ở link trên rồi chạy lại lab.")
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
# - Hỏi doanh thu, đơn hàng, khách hàng -> Fabric IQ. Hỏi mail, họp, Teams -> Work IQ.
# - Hỏi chính sách, tài liệu nội bộ -> Foundry IQ. Hỏi tin trên web công khai -> Web IQ.
# - Chỉ data agent hỗ trợ background mode (câu hỏi chạy lâu); ontology và semantic model thì không.
