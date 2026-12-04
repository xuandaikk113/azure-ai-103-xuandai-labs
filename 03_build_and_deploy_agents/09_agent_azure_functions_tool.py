"""
====================================================================
LAB 03/09 · Agent + Azure Functions tool (logic serverless qua Storage Queue)
--------------------------------------------------------------------
Dịch vụ      : Microsoft Foundry Agent Service + Azure Functions + Storage Queue
Biến .env    : FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL,
               STORAGE_QUEUE_SERVICE_ENDPOINT, STORAGE_INPUT_QUEUE_NAME, STORAGE_OUTPUT_QUEUE_NAME
SDK tiền nhiệm: azure-ai-agents -> azure-ai-projects 2.x.
Chạy         : uv run 03_build_and_deploy_agents/09_agent_azure_functions_tool.py
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
from azure.identity import DefaultAzureCredential

# ── SDK Foundry agents ──────────────────────────────────────────
from azure.ai.projects import AIProjectClient
# Azure Functions tool: agent kích hoạt function serverless qua hàng đợi (queue) input/output.
from azure.ai.projects.models import (
    PromptAgentDefinition,
    AzureFunctionTool,
    AzureFunctionDefinition,
    AzureFunctionDefinitionFunction,
    AzureFunctionBinding,
    AzureFunctionStorageQueue,
)


def require_env(*names: str) -> dict:
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        (values.__setitem__(name, value) if value else missing.append(name))
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


def main() -> None:
    cfg = require_env(
        "FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL",
        "STORAGE_QUEUE_SERVICE_ENDPOINT", "STORAGE_INPUT_QUEUE_NAME", "STORAGE_OUTPUT_QUEUE_NAME",
    )
    endpoint_queue = cfg["STORAGE_QUEUE_SERVICE_ENDPOINT"]

    tool = AzureFunctionTool(
        azure_function=AzureFunctionDefinition(
            # input_binding: agent đẩy yêu cầu vào queue này
            input_binding=AzureFunctionBinding(
                storage_queue=AzureFunctionStorageQueue(
                    queue_name=cfg["STORAGE_INPUT_QUEUE_NAME"],
                    queue_service_endpoint=endpoint_queue,
                )
            ),
            # output_binding: function trả kết quả qua queue này
            output_binding=AzureFunctionBinding(
                storage_queue=AzureFunctionStorageQueue(
                    queue_name=cfg["STORAGE_OUTPUT_QUEUE_NAME"],
                    queue_service_endpoint=endpoint_queue,
                )
            ),
            function=AzureFunctionDefinitionFunction(
                name="queue_trigger",
                description="Lấy thời tiết cho 1 địa điểm.",
                parameters={
                    "type": "object",
                    "properties": {"location": {"type": "string", "description": "địa điểm"}},
                },
            ),
        )
    )

    with (
        DefaultAzureCredential() as credential,
        AIProjectClient(endpoint=cfg["FOUNDRY_PROJECT_ENDPOINT"], credential=credential) as project,
    ):
        agent = project.agents.create_version(
            agent_name="ai103-func-agent",
            definition=PromptAgentDefinition(
                model=cfg["FOUNDRY_MODEL"],
                instructions="Dùng Azure Function để lấy thời tiết.",
                tools=[tool],
            ),
        )
        try:
            with project.get_openai_client(agent_name=agent.name) as openai_client:
                resp = openai_client.responses.create(input="Thời tiết Đà Nẵng?")
                print("Trả lời:", resp.output_text)
        finally:
            project.agents.delete_version(agent_name=agent.name, agent_version=agent.version, force=True)

    # Khác custom function (03/02, chạy in-process): Azure Functions tool chạy SERVERLESS, async qua queue.


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Gắn Azure Function (serverless) làm tool cho agent trong New Foundry.
#
# Trước tiên: Bật công tắc "New Foundry" ở banner trên cùng của portal (ON) trước khi làm.
#
# Mục tiêu: Agent kích hoạt logic serverless qua Azure Function (input/output queue).
#
# Chuẩn bị:
#   - 1 agent.
#   - 1 Azure Function (queue trigger) + storage queue input/output.
#
# Các bước trên Portal:
#   1. Chuẩn bị Function + queue
#      Deploy Azure Function + tạo storage queue input/output.
#   2. Thêm tool
#      Build → Agents → agent → Tools → Azure Functions → khai báo function + queue endpoints.
#   3. Test
#      Hỏi câu kích hoạt function → nhận kết quả qua output queue.
#
# Nghiệm thu: Agent kích hoạt function và nhận kết quả.
#
# Lưu ý thi: Khác custom function (in-process): Azure Functions tool chạy serverless, async qua queue.
#
# Tham khảo:
#   - Agent tools overview
#     https://learn.microsoft.com/azure/ai-foundry/agents/how-to/tools/overview

# ── HƯỚNG DẪN STORAGE (làm trên portal.azure.com) ────────
# Lab này dùng QUEUE (hàng đợi tin nhắn), không dùng blob container.
#
# A. Tạo storage account (bỏ qua nếu đã có)
#   1. Vào portal.azure.com → tìm "Storage accounts" → Create.
#   2. Subscription, Resource group: chọn cùng resource group với service của lab này.
#   3. Storage account name: 3-24 ký tự, chỉ chữ thường và số, không trùng với ai trên thế giới.
#   4. Region: cùng region với service sẽ đọc file.
#   5. Primary service: Azure Blob Storage or Azure Data Lake Storage Gen 2.
#   6. Performance: Standard.
#   7. Redundancy: Locally-redundant storage (LRS): rẻ nhất, đủ để học.
#   8. Review + create → Create.
#
# B. Tạo 2 queue
#   1. Storage account → Data storage → Queues → + Queue.
#   2. Tạo agent-input (agent gửi yêu cầu) và agent-output (function gửi kết quả).
#   3. Ghi vào .env:
#      STORAGE_QUEUE_SERVICE_ENDPOINT=https://<tên account>.queue.core.windows.net
#      STORAGE_INPUT_QUEUE_NAME=agent-input
#      STORAGE_OUTPUT_QUEUE_NAME=agent-output
#
# C. Cấp quyền: storage account → Access Control (IAM) → role "Storage Queue Data Contributor" cho:
#   - managed identity của Foundry project (gửi yêu cầu, đọc kết quả),
#   - managed identity của Function app (đọc yêu cầu, ghi kết quả),
#   - tài khoản của bạn, nếu chạy function trên máy mình với queue trên Azure.
#
# BẪY THI: queue cần role "Storage QUEUE Data ...". Role "Storage BLOB Data ..." không có tác dụng.
#
# Dọn dẹp: xoá storage account (hoặc cả resource group học tập) khi xong để khỏi tốn tiền.
#
# Tham khảo:
#   - https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/azure-functions
