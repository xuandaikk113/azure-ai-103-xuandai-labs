"""
====================================================================
LAB 01/03 · Gọi model NON-OpenAI (Llama/Mistral/DeepSeek/Cohere) qua OpenAI /v1
--------------------------------------------------------------------
Dịch vụ      : Microsoft Foundry Models (Serverless API / MaaS)
Biến .env    : FOUNDRY_MODELS_ENDPOINT (dạng .../openai/v1/), FOUNDRY_MODELS_API_KEY, FOUNDRY_NON_OPENAI_MODEL
SDK tiền nhiệm: azure-ai-inference (ChatCompletionsClient) ĐÃ DEPRECATED/retire 2026-08-26 -> nay dùng openai SDK /v1.
Chạy         : uv run 01_foundry_setup_and_deployments/03_deploy_non_openai_model_serverless_maas.py
Ghi chú      : phần "deploy" serverless làm trên portal/mgmt; file này tập trung GỌI model.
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

# ── SDK ─────────────────────────────────────────────────────────
# openai (lớp OpenAI thuần, KHÔNG phải AzureOpenAI): trỏ base_url tới endpoint OpenAI /v1 của Foundry.
# Cùng một API này phục vụ cả model OpenAI lẫn non-OpenAI trong catalog Foundry.
from openai import OpenAI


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
    cfg = require_env("FOUNDRY_MODELS_ENDPOINT", "FOUNDRY_MODELS_API_KEY", "FOUNDRY_NON_OPENAI_MODEL")

    # Client OpenAI trỏ về endpoint /v1 của Foundry.
    # Keyless thay thế: lấy token Entra ID (scope https://ai.azure.com/.default) rồi truyền vào api_key.
    client = OpenAI(
        base_url=cfg["FOUNDRY_MODELS_ENDPOINT"],   # ví dụ: https://<res>.openai.azure.com/openai/v1/
        api_key=cfg["FOUNDRY_MODELS_API_KEY"],
    )

    # Gọi chat completion với model non-OpenAI (vd mistral-large-4-latest; tên catalog đổi theo thời gian)
    print(f"Hỏi model: {cfg['FOUNDRY_NON_OPENAI_MODEL']}")
    resp = client.chat.completions.create(
        model=cfg["FOUNDRY_NON_OPENAI_MODEL"],
        messages=[
            {"role": "system", "content": "Bạn là trợ lý trả lời ngắn gọn bằng tiếng Việt."},
            {"role": "user", "content": "Nêu 1 ưu điểm của serverless API (MaaS)."},
        ],
    )
    print("Trả lời:", resp.choices[0].message.content)
    # usage: số token tiêu thụ (để ước lượng chi phí)
    if resp.usage:
        print(f"Token: prompt={resp.usage.prompt_tokens}, completion={resp.usage.completion_tokens}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Deploy Llama/Mistral/DeepSeek/Cohere trên New Foundry Portal.
#
# Trước tiên: Bật công tắc "New Foundry" ở banner trên cùng của portal (ON) trước khi làm.
#
# Mục tiêu: Deploy 1 model non-OpenAI theo kiểu Serverless (MaaS) rồi lấy endpoint /openai/v1 để gọi
# bằng OpenAI SDK.
#
# Chuẩn bị:
#   - Foundry project + quyền Azure AI Developer.
#   - Region có hỗ trợ model serverless muốn dùng.
#
# Các bước trên Portal:
#   1. Mở Models
#      Bật New Foundry → Discover (góc trên phải) → Models (pane trái).
#   2. Lọc model non-OpenAI
#      Lọc theo nhà cung cấp (Meta/Mistral/DeepSeek/Cohere) hoặc Deployment option = Serverless API.
#   3. Deploy
#      Mở model card → Deploy → chọn type Serverless → đặt tên → Deploy.
#   4. Lấy endpoint
#      Mở deployment → copy Target URI (dạng .../openai/v1/) và API key/dùng keyless.
#
# Nghiệm thu: Deployment Succeeded; thử chat ngay trong Playground.
#
# Ví dụ:
#   FOUNDRY_MODELS_ENDPOINT=https://my-foundry.openai.azure.com/openai/v1/
#   FOUNDRY_NON_OPENAI_MODEL=mistral-large-4-latest   # tên catalog đổi theo thời gian
#
# Lưu ý thi: Foundry Models dùng chung endpoint OpenAI /v1 → gọi bằng openai SDK (KHÔNG dùng
# azure-ai-inference đã retire).
#
# Tham khảo:
#   - Deploy Foundry Models (new portal)
#     https://learn.microsoft.com/en-us/azure/foundry/foundry-models/how-to/deploy-foundry-models
#   - Migrate from classic — vị trí nút toggle
#     https://learn.microsoft.com/en-us/azure/foundry/how-to/navigate-from-classic
