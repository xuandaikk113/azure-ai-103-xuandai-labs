"""
====================================================================
LAB 09/03 · Trace agent trên Foundry, project ĐÃ connect: KHÔNG cần code trace
--------------------------------------------------------------------
Dịch vụ      : Foundry Agent Service + Application Insights
Biến .env    : FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL
SDK tiền nhiệm: azure-ai-agents -> azure-ai-projects 2.x
Chạy         : uv run 09_observability_and_tracing/03_tracing_connected_project_server_agent.py
====================================================================

FILE NÀY: prompt agent chạy trên Foundry. Project đã connect App Insights trên portal.
  Foundry tự ghi trace, nên file này không có dòng code ghi trace nào.

CHỌN FILE NÀO?
  Agent chạy trên máy bạn, project CHƯA connect App Insights -> 01: code + connection string
  Agent chạy trên Foundry, project ĐÃ connect                -> 03: KHÔNG cần code trace
  Agent chạy trên máy bạn, project ĐÃ connect                -> 04: cần code, không dán chuỗi
  Như 03, nhưng muốn thấy cả phần chạy trong app             -> 05: cần code (preview)
  Agent chạy trên Foundry, project CHƯA connect              -> connect trước, xem cuối file 03
"""

# stdlib
import os
import sys

# Windows: ép console in được tiếng Việt
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# python-dotenv: nạp biến trong file .env
from dotenv import load_dotenv

# azure-identity: đăng nhập không cần key (Entra ID)
from azure.identity import DefaultAzureCredential

# ResourceNotFoundError: ở đây nghĩa là project chưa connect App Insights
from azure.core.exceptions import ResourceNotFoundError

# azure-ai-projects: làm việc với Foundry project. SDK tiền nhiệm: azure-ai-agents (đã gộp vào).
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import PromptAgentDefinition


def require_env(*names: str) -> dict:
    """Đọc các biến trong .env; thiếu biến nào thì báo rõ rồi dừng."""
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        if value:
            values[name] = value
        else:
            missing.append(name)
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


def main() -> None:
    config = require_env("FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL")

    with (
        DefaultAzureCredential() as credential,
        AIProjectClient(endpoint=config["FOUNDRY_PROJECT_ENDPOINT"], credential=credential) as project_client,
    ):
        # Chỉ KIỂM TRA đã connect chưa. Bỏ đoạn này đi thì Foundry vẫn ghi trace.
        try:
            project_client.telemetry.get_application_insights_connection_string()
        except ResourceNotFoundError:
            sys.exit("[CHƯA CONNECT] Làm HƯỚNG DẪN PORTAL ở cuối file rồi chạy lại.")

        agent = project_client.agents.create_version(
            agent_name="ai103-server-traced-agent",
            definition=PromptAgentDefinition(
                model=config["FOUNDRY_MODEL"],
                instructions="Bạn là trợ lý tiếng Việt, trả lời ngắn gọn.",
            ),
        )
        try:
            with project_client.get_openai_client(agent_name=agent.name) as openai_client:
                response = openai_client.responses.create(input="Trace là gì? Nói trong 1 câu.")
                print("Trả lời:", response.output_text)
            input("Đợi vài phút, xem tab Traces. Xong thì nhấn Enter để xoá agent...")
        finally:
            # Dọn dẹp: xoá agent test
            project_client.agents.delete_version(
                agent_name=agent.name, agent_version=agent.version, force=True,
            )
            print("Đã xoá agent test.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 09_observability_and_tracing/03_tracing_connected_project_server_agent.py
# Trả lời: Trace là bản ghi từng bước mà hệ thống đã làm khi xử lý một yêu cầu.
# Đợi vài phút, xem tab Traces. Xong thì nhấn Enter để xoá agent...
# Đã xoá agent test.

# ── HƯỚNG DẪN PORTAL ────────
# Bật công tắc "New Foundry" (ON) trước khi làm.
#
# A. Connect App Insights (làm 1 lần cho mỗi project)
#   1. ai.azure.com → mở project → Build → Agents.
#   2. Chọn Traces ở phía trên → Connect.
#   3. Chọn Application Insights có sẵn, hoặc Create new.
#   Đường khác: Manage → Project details → Connected resources → Add connection → Application Insights.
#
# B. Xem trace
#   Build → Agents → Traces → bấm vào một trace để xem từng span.
#   Quyền xem: Log Analytics Reader trên Application Insights.
#
# THI NHỚ:
#   - Prompt agent: connect là đủ, không sửa code.
#   - Hosted agent: không cần connection string trong code; cài gói openinference-* hợp framework.
#   - Trace cho prompt agent và hosted agent là GA (bản chính thức). Workflow agent còn preview.
#
# Tham khảo:
#   https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/trace-agent-setup
#   https://learn.microsoft.com/en-us/azure/foundry/observability/concepts/trace-agent-concept
