"""
====================================================================
LAB 09/01 · Trace agent trên máy bạn, project CHƯA connect App Insights
--------------------------------------------------------------------
Dịch vụ      : Microsoft Agent Framework + Application Insights
Biến .env    : APPLICATIONINSIGHTS_CONNECTION_STRING, FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL
SDK tiền nhiệm: Semantic Kernel + AutoGen -> Microsoft Agent Framework
Chạy         : uv run 09_observability_and_tracing/01_agent_tracing_opentelemetry.py
====================================================================

TRACE LÀ GÌ?
  Giống camera quay lại MỘT lần agent làm việc: làm bước nào, mất bao lâu, tốn bao nhiêu token.
  - Span  = một bước (một lần gọi model, một lần gọi tool).
  - Trace = tất cả span của một lần chạy.
  - OpenTelemetry = chuẩn mở để ghi span. Application Insights = kho Azure để chứa và xem span.

FILE NÀY: project chưa connect, nên code tự cầm connection string (chuỗi địa chỉ của kho).

CHỌN FILE NÀO?
  Agent chạy trên máy bạn, project CHƯA connect App Insights -> 01: code + connection string
  Agent chạy trên Foundry, project ĐÃ connect                -> 03: KHÔNG cần code trace
  Agent chạy trên máy bạn, project ĐÃ connect                -> 04: cần code, không dán chuỗi
  Như 03, nhưng muốn thấy cả phần chạy trong app             -> 05: cần code (preview)
  Agent chạy trên Foundry, project CHƯA connect              -> connect trước, xem cuối file 03
"""

# stdlib
import asyncio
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

# azure-monitor-opentelemetry: gửi trace lên Application Insights
from azure.monitor.opentelemetry import configure_azure_monitor

# agent-framework: khung viết agent. SDK tiền nhiệm: Semantic Kernel + AutoGen.
from agent_framework import Agent, tool
from agent_framework.foundry import FoundryChatClient
# Agent Framework 1.26 đã BẬT SẴN việc tạo span.
# Gọi hàm này chủ yếu để chọn có ghi nội dung chat hay không.
from agent_framework.observability import enable_instrumentation

# opentelemetry: chuẩn mở để ghi trace; ở đây chỉ dùng để gửi nốt trace (force_flush)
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


@tool
def get_order_status(order_id: str) -> str:
    """Tra trạng thái đơn hàng theo mã đơn."""
    # Dữ liệu giả. Agent có gọi tool thì trace mới có span "execute_tool".
    return f"Đơn {order_id}: đang giao, dự kiến tới ngày mai."


async def main() -> None:
    config = require_env(
        "APPLICATIONINSIGHTS_CONNECTION_STRING", "FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL",
    )

    # Bước 1: chỉ nơi gửi trace. Thiếu bước này thì trace không được gửi đi đâu.
    configure_azure_monitor(connection_string=config["APPLICATIONINSIGHTS_CONNECTION_STRING"])

    # Bước 2: ghi cả câu hỏi và câu trả lời. Chạy thật có dữ liệu riêng tư thì để False.
    enable_instrumentation(enable_sensitive_data=True)

    # Bước 3: tạo agent và chạy. Không cần sửa gì trong agent.
    client = FoundryChatClient(
        project_endpoint=config["FOUNDRY_PROJECT_ENDPOINT"],
        model=config["FOUNDRY_MODEL"],
        credential=DefaultAzureCredential(),
    )
    agent = Agent(
        client=client,
        name="ai103-traced-agent",
        instructions="Bạn là trợ lý tiếng Việt. Hỏi về đơn hàng thì dùng tool get_order_status.",
        tools=[get_order_status],
    )
    result = await agent.run("Đơn A123 tới đâu rồi?")
    print("Trả lời:", result.text)

    # Trace được gom lại rồi gửi theo lô. force_flush = gửi ngay, đừng chờ.
    trace.get_tracer_provider().force_flush()
    print("Đã gửi trace. Đợi vài phút rồi mở Application Insights.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 09_observability_and_tracing/01_agent_tracing_opentelemetry.py
# Trả lời: Đơn A123 đang giao, dự kiến tới ngày mai.
# Đã gửi trace. Đợi vài phút rồi mở Application Insights.
#
# ── Trace trong Application Insights (rút gọn) ──
# invoke_agent ai103-traced-agent        cả lượt chạy
# ├─ chat gpt-4o                         model quyết định gọi tool
# ├─ execute_tool get_order_status       chạy hàm Python
# └─ chat gpt-4o                         model viết câu trả lời
#
# ── Đọc trace ──
# - Span nào lâu nhất thì đó là chỗ làm chậm.
# - gen_ai.usage.input_tokens / output_tokens = số token, tức là tiền.
# - Nội dung chat chỉ có khi enable_sensitive_data=True.

# ── HƯỚNG DẪN PORTAL ────────
# Lấy connection string:
#   portal.azure.com → Application Insights → Overview → Connection String → dán vào .env
#
# Xem trace:
#   Application Insights → Transaction search. Hoặc mở Logs và chạy câu truy vấn:
#     dependencies
#     | where timestamp > ago(1h)
#     | project timestamp, name, duration, success, customDimensions
#     | order by timestamp desc
#   Quyền xem: Log Analytics Reader trên Application Insights.
#
# THI NHỚ: app tự gửi trace = configure_azure_monitor(connection_string=...).
#
# Tham khảo:
#   https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/trace-agent-framework
#   (Trang này dùng gói microsoft-opentelemetry; lab dùng azure-monitor-opentelemetry có sẵn trong repo.)
