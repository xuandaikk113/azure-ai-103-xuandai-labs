"""
====================================================================
LAB 01/04 · Inspect Foundry project: connections & deployments
--------------------------------------------------------------------
Dịch vụ      : Microsoft Foundry project
Biến .env    : FOUNDRY_PROJECT_ENDPOINT
SDK tiền nhiệm: azure-ai-resources / thao tác portal.
Chạy         : uv run 01_foundry_setup_and_deployments/04_inspect_foundry_project_and_connections.py
Lưu ý        : AIProjectClient CHỈ hỗ trợ xác thực Entra ID (không dùng API key).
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

# ── xác thực keyless (bắt buộc với AIProjectClient) ─────────────
from azure.identity import DefaultAzureCredential

# ── SDK Foundry project ─────────────────────────────────────────
# azure-ai-projects (2.x): AIProjectClient là cửa ngõ vào project.
# Gói azure-ai-agents cũ đã GỘP vào đây (agent qua project_client.agents.*).
from azure.ai.projects import AIProjectClient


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
    cfg = require_env("FOUNDRY_PROJECT_ENDPOINT")

    # Khởi tạo client project (endpoint + credential Entra ID)
    project = AIProjectClient(
        endpoint=cfg["FOUNDRY_PROJECT_ENDPOINT"],
        credential=DefaultAzureCredential(),
    )

    # 1) Liệt kê các connection (AI Search, Storage, Key Vault, model provider...)
    #    Mỗi Connection: name, type (ConnectionType), target (URL tài nguyên), is_default.
    print("== Connections ==")
    for conn in project.connections.list():
        print(f"  - {conn.name}  (type={conn.type}, default={conn.is_default})")
        print(f"      target={conn.target}")

    # 2) Liệt kê deployments (các model đã deploy trong project)
    #    Item trả về là ModelDeployment: thêm model_name/model_version/model_publisher/sku.
    #    Bọc try/except vì bề mặt API có thể khác giữa các bản SDK.
    print("\n== Deployments ==")
    try:
        for dep in project.deployments.list():
            # getattr vì Deployment gốc chỉ có name/type; ModelDeployment mới có model_*.
            model_name = getattr(dep, "model_name", "?")
            model_version = getattr(dep, "model_version", "?")
            publisher = getattr(dep, "model_publisher", "?")
            print(f"  - {dep.name}  (type={dep.type}, model={model_name}:{model_version}, publisher={publisher})")
    except Exception as e:
        print(f"  (không liệt kê được deployments: {type(e).__name__} - tra Microsoft Learn nếu API đổi)")

    # 3) Lấy OpenAI client gắn với project để gọi model (Responses/Chat) ngay.
    #    get_openai_client() trả về client openai đã cấu hình sẵn endpoint/auth của project —
    #    khỏi tự dựng base_url .../openai/v1/ + token provider như lab 01/01.
    openai_client = project.get_openai_client()
    print(f"\n== OpenAI client của project ==\n  base_url={openai_client.base_url}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")
