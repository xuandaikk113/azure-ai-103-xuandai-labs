"""
====================================================================
LAB 09/01 · Agent tracing bằng OpenTelemetry -> Application Insights
--------------------------------------------------------------------
Dịch vụ      : Microsoft Agent Framework + Azure Monitor (OpenTelemetry)
Biến .env    : APPLICATIONINSIGHTS_CONNECTION_STRING, FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL
SDK tiền nhiệm: không.
Chạy         : uv run 09_observability_and_tracing/01_agent_tracing_opentelemetry.py
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os
import sys
import asyncio

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
from azure.identity import DefaultAzureCredential

# ── Observability ───────────────────────────────────────────────
# azure-monitor-opentelemetry: nối OpenTelemetry với Application Insights (1 dòng cấu hình).
from azure.monitor.opentelemetry import configure_azure_monitor

# ── SDK Agent Framework ─────────────────────────────────────────
from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
# enable_instrumentation: BẬT Agent Framework phát span OpenTelemetry (nếu không gọi, span agent không sinh ra).
from agent_framework.observability import enable_instrumentation


def require_env(*names: str) -> dict:
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        (values.__setitem__(name, value) if value else missing.append(name))
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


async def main() -> None:
    cfg = require_env(
        "APPLICATIONINSIGHTS_CONNECTION_STRING", "FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL",
    )

    # Bước 1: cấu hình exporter -> Application Insights (gắn OTel vào Azure Monitor).
    configure_azure_monitor(connection_string=cfg["APPLICATIONINSIGHTS_CONNECTION_STRING"])
    # Bước 2: BẬT instrumentation của Agent Framework để nó phát span (agent run, chat, tool call).
    #   enable_sensitive_data=True -> ghi cả nội dung prompt/response (tắt nếu nhạy cảm).
    enable_instrumentation(enable_sensitive_data=True)

    agent = Agent(
        client=FoundryChatClient(
            project_endpoint=cfg["FOUNDRY_PROJECT_ENDPOINT"],
            model=cfg["FOUNDRY_MODEL"],
            credential=DefaultAzureCredential(),
        ),
        name="ai103-traced-agent",
        instructions="Bạn là trợ lý tiếng Việt.",
    )

    result = await agent.run("Giải thích observability trong 1 câu.")
    print("Trả lời:", result.text)
    print("\nTrace đã gửi lên Application Insights: xem token, latency, tool calls, safety signals.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 09_observability_and_tracing/01_agent_tracing_opentelemetry.py
# Trả lời: Observability là khả năng hiểu hệ thống đang chạy ra sao bên trong nhờ log, metric và trace mà nó phát ra.
#
# Trace đã gửi lên Application Insights: xem token, latency, tool calls, safety signals.
#
# ── Dữ liệu thô (rút gọn): 2 span gửi lên Application Insights ──
# invoke_agent ai103-traced-agent            (span cha)
#   gen_ai.operation.name       = invoke_agent
#   gen_ai.agent.name           = ai103-traced-agent
#   gen_ai.provider.name        = microsoft.agent_framework
#   gen_ai.usage.input_tokens   = 42
#   gen_ai.usage.output_tokens  = 33
# chat gpt-4.1-mini                          (span con)
#   gen_ai.operation.name          = chat
#   gen_ai.provider.name           = azure.ai.foundry
#   gen_ai.request.model           = gpt-4.1-mini
#   gen_ai.response.finish_reasons = ["stop"]
#   gen_ai.usage.input_tokens      = 42
#   gen_ai.usage.output_tokens     = 33
#   gen_ai.input.messages          = [{"role": "user", "parts": [{"type": "text", "content": "Giải thích observability trong 1 câu."}]}]
#
# ── Đọc output ──
# - Console không in trace. Trace nằm ở Application Insights (Transaction search / bảng dependencies), thường trễ vài phút.
# - invoke_agent = cả lượt chạy agent; chat = một lần gọi model. Nếu agent dùng tool, có thêm span execute_tool.
# - gen_ai.usage.* là số token. Thời gian của span là latency.
# - gen_ai.input.messages chỉ có vì enable_sensitive_data=True; tắt đi thì trace không chứa nội dung chat.

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Bật tracing cho agent trong New Foundry.
#
# Trước tiên: Bật công tắc "New Foundry" ở banner trên cùng của portal (ON) trước khi làm.
#
# Mục tiêu: Xuất trace (token/latency/tool calls) bằng cách connect Application Insights — không cần
# sửa code.
#
# Chuẩn bị:
#   - Foundry project.
#   - 1 Application Insights resource.
#
# Các bước trên Portal:
#   1. Connect App Insights
#      New Foundry → Observability / Monitoring → connect Application Insights (tracing OFF mặc định,
#      bật khi connect).
#   2. Chạy agent
#      Chạy agent/model → traces xuất tự động (OpenTelemetry).
#   3. Xem trace
#      Tab Tracing → xem span: token, latency, tool calls, safety signals.
#
# Nghiệm thu: Trace của run hiện trong Foundry / Application Insights.
#
# Lưu ý thi: Tracing dùng OpenTelemetry; bật bằng connect App Insights (GA cho prompt/hosted agent).
# Dữ liệu nằm ở App Insights.
#
# Tham khảo:
#   - Trace agent setup (App Insights)
#     https://learn.microsoft.com/azure/foundry/observability/how-to/trace-agent-setup
#   - Agent tracing & observability
#     https://learn.microsoft.com/azure/foundry/observability/concepts/trace-agent-concept
