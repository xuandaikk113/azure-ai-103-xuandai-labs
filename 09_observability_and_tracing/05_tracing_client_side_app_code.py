"""
====================================================================
LAB 09/05 · Trace cả code app của bạn khi gọi agent trên Foundry (preview)
--------------------------------------------------------------------
Dịch vụ      : Foundry Agent Service + Application Insights
Biến .env    : FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL
SDK tiền nhiệm: azure-ai-agents -> azure-ai-projects 2.x
Chạy         : uv run 09_observability_and_tracing/05_tracing_client_side_app_code.py
====================================================================

FILE NÀY: agent chạy trên Foundry như file 03, nhưng bạn muốn thấy cả phần chạy trong APP.
  File 03: thấy việc agent làm.
  File 05: thấy thêm việc app làm, ví dụ kiểm tra câu hỏi trước khi gọi agent.
  Đây là tính năng PREVIEW (bản thử), tên span có thể đổi.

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

# azure-ai-projects: làm việc với Foundry project. SDK tiền nhiệm: azure-ai-agents (đã gộp vào).
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import PromptAgentDefinition
# AIProjectInstrumentor: tự tạo span mỗi khi app gọi Responses API
from azure.ai.projects.telemetry import AIProjectInstrumentor

# azure-monitor-opentelemetry: gửi trace lên Application Insights
from azure.monitor.opentelemetry import configure_azure_monitor

# opentelemetry: tự tạo span cho code của mình
from opentelemetry import trace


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

    # Bước 1: bật tính năng preview. Đặt TRƯỚC instrument(), nếu không instrument() không làm gì.
    os.environ["AZURE_EXPERIMENTAL_ENABLE_GENAI_TRACING"] = "true"

    with (
        DefaultAzureCredential() as credential,
        AIProjectClient(endpoint=config["FOUNDRY_PROJECT_ENDPOINT"], credential=credential) as project_client,
    ):
        # Bước 2: hỏi project connection string rồi gửi trace tới đó.
        # Project chưa connect thì dòng này báo lỗi ResourceNotFoundError.
        configure_azure_monitor(
            connection_string=project_client.telemetry.get_application_insights_connection_string(),
        )
        # Bước 3: tự tạo span cho lời gọi agent. True = ghi cả nội dung chat.
        AIProjectInstrumentor().instrument(enable_content_recording=True)

        agent = project_client.agents.create_version(
            agent_name="ai103-client-traced-agent",
            definition=PromptAgentDefinition(
                model=config["FOUNDRY_MODEL"],
                instructions="Bạn là trợ lý tiếng Việt, trả lời ngắn gọn.",
            ),
        )
        try:
            tracer = trace.get_tracer(__name__)
            # Bước 4: span cha bọc việc của app; span tạo bên trong tự thành span con.
            with tracer.start_as_current_span("handle_customer_question"):
                with tracer.start_as_current_span("validate_question"):
                    question = "  Span là gì? Nói trong 1 câu.  ".strip()
                with project_client.get_openai_client(agent_name=agent.name) as openai_client:
                    response = openai_client.responses.create(input=question)
            print("Trả lời:", response.output_text)
        finally:
            # Dọn dẹp: xoá agent test và gửi nốt trace
            project_client.agents.delete_version(
                agent_name=agent.name, agent_version=agent.version, force=True,
            )
            trace.get_tracer_provider().force_flush()
            print("Đã xoá agent test và gửi trace.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 09_observability_and_tracing/05_tracing_client_side_app_code.py
# Trả lời: Span là bản ghi của một bước trong quá trình xử lý.
# Đã xoá agent test và gửi trace.
#
# ── Trace (rút gọn) ──
# handle_customer_question               span cha do bạn tạo
# ├─ validate_question                   việc của app
# └─ (span gọi agent)                    do AIProjectInstrumentor tạo

# ── THI NHỚ ────────
# - Server-side trace = Foundry ghi. Client-side trace = app của bạn ghi. Dùng chung được.
# - Nội dung chat mặc định KHÔNG ghi. Bật bằng enable_content_recording=True, hoặc biến
#   OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=true.
# - Quyền: Contributor trở lên trên project + Log Analytics Reader trên Application Insights.
#
# Tham khảo:
#   https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/trace-agent-client-side
