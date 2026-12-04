"""
====================================================================
LAB 09/04 · Trace agent trên máy bạn, project ĐÃ connect App Insights
--------------------------------------------------------------------
Dịch vụ      : Microsoft Agent Framework + Foundry project + Application Insights
Biến .env    : FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL   (KHÔNG cần connection string)
SDK tiền nhiệm: Semantic Kernel + AutoGen -> Microsoft Agent Framework
Chạy         : uv run 09_observability_and_tracing/04_tracing_connected_project_local_agent.py
====================================================================

FILE NÀY: bạn đã connect trên portal, nhưng agent chạy trên MÁY BẠN.
  Portal không với tới máy bạn, nên VẪN cần code.
  Điểm lợi: code tự hỏi project connection string, bạn không phải dán vào .env.

KHÁC FILE 01: một dòng client.configure_azure_monitor() thay cho hai bước cấu hình.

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
# ResourceNotFoundError: lỗi "không tìm thấy", ở đây nghĩa là project chưa connect
from azure.core.exceptions import ResourceNotFoundError

# agent-framework: khung viết agent. SDK tiền nhiệm: Semantic Kernel + AutoGen.
from agent_framework import Agent, tool
from agent_framework.foundry import FoundryChatClient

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
    config = require_env("FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL")

    client = FoundryChatClient(
        project_endpoint=config["FOUNDRY_PROJECT_ENDPOINT"],
        model=config["FOUNDRY_MODEL"],
        credential=DefaultAzureCredential(),
    )

    # Bước 1: kiểm tra đã connect chưa. Nếu chưa, hàm ở bước 2 chỉ cảnh báo rồi chạy tiếp,
    # rất dễ tưởng là đã có trace.
    try:
        await client.project_client.telemetry.get_application_insights_connection_string()
    except ResourceNotFoundError:
        sys.exit("[CHƯA CONNECT] Connect Application Insights vào project, hoặc dùng file 01.")

    # Bước 2: lấy connection string từ project và gửi trace tới đó.
    # enable_sensitive_data=True: ghi cả nội dung chat.
    await client.configure_azure_monitor(enable_sensitive_data=True)

    # Bước 3: tạo agent và chạy.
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
# $ uv run 09_observability_and_tracing/04_tracing_connected_project_local_agent.py
# Trả lời: Đơn A123 đang giao, dự kiến tới ngày mai.
# Đã gửi trace. Đợi vài phút rồi mở Application Insights.
#
# Span của agent giống file 01. Chỉ khác cách lấy connection string.

# ── THI NHỚ ────────
# "Project đã connect rồi, sao agent trên máy tôi không có trace?"
#   → Connect chỉ giúp agent chạy trên Foundry. Agent trên máy bạn phải tự gửi trace.
#
# Trang Learn dưới đây có một câu chung nói "không cần thêm code". Nhưng phần riêng cho agent
# chạy NGOÀI Foundry lại yêu cầu cấu hình gửi trace. Lab theo phần riêng đó.
#
# Cách connect trên portal: xem cuối file 03.
#
# Tham khảo:
#   https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/trace-agent-framework
