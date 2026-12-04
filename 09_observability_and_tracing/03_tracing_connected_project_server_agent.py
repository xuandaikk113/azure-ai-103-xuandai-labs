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
                # Dùng mã này để tìm đúng trace trên portal (BƯỚC 7 ở cuối file)
                print("Response ID:", response.id)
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
# Response ID: resp_abc123
# Đợi vài phút, xem tab Traces. Xong thì nhấn Enter để xoá agent...
# Đã xoá agent test.

# ── HƯỚNG DẪN PORTAL: từ đăng nhập tới đọc trace ────────
#
# BƯỚC 1. Đăng nhập
#   - Mở https://ai.azure.com và đăng nhập bằng tài khoản Azure.
#   - Nhìn banner trên cùng: bật công tắc "New Foundry" (ON).
#     Đang OFF là portal cũ, menu sẽ khác hướng dẫn này.
#
# BƯỚC 2. Mở đúng project
#   - Bấm ô tên project → View all projects → chọn project.
#   - Project phải trùng với FOUNDRY_PROJECT_ENDPOINT trong .env (phần sau /projects/ là tên project).
#
# BƯỚC 3. Mở màn hình Traces
#   - Menu trái: Build → Agents.
#   - Phía trên màn hình Agents: chọn Traces.
#   - Thấy nút Connect ở bên phải → chưa connect, làm BƯỚC 4.
#   - Không thấy nút Connect → kiểm tra ở "đường khác" của BƯỚC 4; đã connect thì sang BƯỚC 5.
#
# BƯỚC 4. Connect Application Insights (làm 1 lần cho mỗi project)
#   - Bấm Connect, rồi chọn một trong hai cách:
#       Đã có Application Insights: chọn nó → Connect.
#       Chưa có: Create new → điền theo màn hình cho tới hết.
#   - Có thông báo thành công là xong.
#   - Đường khác: Manage (góc trên phải) → Project details → tab Connected resources.
#     Đã có Application Insights trong danh sách = đã connect.
#     Chưa có: Add connection → Application Insights.
#
# BƯỚC 5. Cấp quyền xem (làm 1 lần, trên portal.azure.com)
#   - Tìm và mở Application Insights vừa connect → Access control (IAM).
#   - Add → Add role assignment.
#   - Tab Role: tìm và chọn Log Analytics Reader → Next.
#   - Tab Members: User, group, or service principal → Select members → chọn bạn → Select.
#   - Review + assign.
#   - Nút Add role assignment bị mờ = bạn không có quyền cấp, nhờ admin làm.
#
# BƯỚC 6. Tạo trace
#   - Chạy file này. Chép dòng "Response ID" mà code in ra.
#   - KHOAN nhấn Enter. Đợi khoảng 2-5 phút.
#
# BƯỚC 7. Tìm trace
#   - Quay lại màn hình Traces và tải lại trang.
#   - Màn hình là danh sách các lần chạy: lúc nào, mất bao lâu, trạng thái ra sao.
#   - Tìm bằng Response ID vừa chép, rồi chọn Conversation ID hiện ra.
#     Không thấy thì chọn trace có thời gian trùng lúc bạn chạy.
#   - Foundry cho xem trace trong 90 ngày gần nhất.
#
# BƯỚC 8. Đọc trace (bấm vào trace để xem từng span)
#   - Các bước theo thứ tự  → agent đã làm gì trước, làm gì sau, có gọi tool không?
#   - Inputs và outputs     → hỏi gì, trả lời gì?
#   - Response và tokens    → tốn bao nhiêu token?
#   - Agent ở file này không có tool, nên sẽ không có bước gọi tool.
#
# KHÔNG THẤY TRACE?
#   Danh sách trống       → kiểm tra BƯỚC 4, chạy lại file, đợi vài phút rồi tải lại trang.
#   Báo lỗi quyền         → làm BƯỚC 5. Bảng log bị khoá thì thêm role Privileged Monitoring Data Reader.
#   Không thấy mục Traces → xem lại công tắc New Foundry. Trang Learn khác ghi Build → Traces
#                           hoặc Observability → Traces, vì portal có thể đổi chỗ.
#
# Microsoft Learn không ghi tên từng cột, bộ lọc và các ô trong Create new, nên chữ trên màn hình
# có thể hơi khác. Hướng dẫn này viết theo tài liệu, chưa bấm thử.
#
# THI NHỚ:
#   - Prompt agent: connect là đủ, không sửa code.
#   - Hosted agent: không cần connection string trong code; cài gói openinference-* hợp framework.
#   - Trace cho prompt agent và hosted agent là GA (bản chính thức). Workflow agent còn preview.
#
# Tham khảo:
#   https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/trace-agent-setup
#   https://learn.microsoft.com/en-us/azure/foundry/observability/concepts/trace-agent-concept
#   https://learn.microsoft.com/en-us/azure/foundry/how-to/navigate-from-classic
#   https://learn.microsoft.com/en-us/azure/role-based-access-control/role-assignments-portal
