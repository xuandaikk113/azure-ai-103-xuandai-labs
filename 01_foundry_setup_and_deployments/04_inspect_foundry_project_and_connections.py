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

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Xem project + quản lý connection (AI Search/Storage/Key Vault) trên New Foundry Portal.
#
# Trước tiên: Bật công tắc "New Foundry" ở banner trên cùng của portal (ON) trước khi làm.
#
# Mục tiêu: Xem cấu hình project và thêm/kiểm tra connection tới các tài nguyên (AI Search, Storage,
# Key Vault, model provider).
#
# Chuẩn bị:
#   - Foundry project + quyền Azure AI Developer.
#
# Các bước trên Portal:
#   1. Mở Project details
#      Bật New Foundry → Manage (góc trên phải) → Project details (pane trái).
#   2. Xem Connected resources
#      Tab Connected resources → danh sách các connection hiện có + loại.
#   3. Thêm connection
#      Add connection → chọn loại (vd Azure AI Search) → nhập resource + cách auth → Add.
#   4. Xem phần quản lý khác
#      Tất cả project: bấm tên project → View all projects. Người dùng: Manage → Project details → Users.
#
# Nghiệm thu: Connection mới hiện trong tab Connected resources và dùng được từ code
# (project.connections.list()).
#
# Lưu ý thi: Project là trung tâm; connection ưu tiên Entra ID. Management center (Connected
# resources) là đường dẫn CLASSIC.
#
# Tham khảo:
#   - Add a connection (new portal)
#     https://learn.microsoft.com/en-us/azure/foundry/how-to/connections-add
#   - Migrate from classic — vị trí nút toggle
#     https://learn.microsoft.com/en-us/azure/foundry/how-to/navigate-from-classic

# ── HƯỚNG DẪN STORAGE (làm trên portal.azure.com) ────────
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
# ⚠ CÓ 2 BẢN PORTAL. Công tắc "New Foundry" ở banner trên cùng: ON = bản mới, OFF = bản cũ (classic).
#   Đề thi có thể dùng tên của một trong hai bản, nên nhớ cả hai.
#
# B. Nối storage account vào Foundry
#   [BẢN MỚI]
#     1. ai.azure.com → bật New Foundry → Manage (góc trên phải) → Project details (bên trái).
#     2. Tab Connected resources → Add connection → Azure Storage.
#     3. Chọn account → Authentication: Microsoft Entra ID → Add connection.
#   [BẢN CŨ - classic]
#     1. ai.azure.com → mở project → Management Center (góc dưới trái).
#     2. Connected Resources ở phần RESOURCE (không phải phần Project) → New connection → Storage account.
#     3. Chọn account → Authentication method: Microsoft Entra ID → Add Connection.
#
# C. Cho project quyền đọc/ghi (tạo connection KHÔNG tự cấp quyền). Làm ở portal.azure.com.
#   1. Storage account → Access Control (IAM) → + Add → Add role assignment.
#   2. Role: Storage Blob Data Contributor.
#   3. Assign access to: Managed identity → chọn PROJECT, tên dạng [ResourceName]/[ProjectName].
#   4. Review + assign → đợi vài phút.
#   Riêng EVALUATION, hai bản ghi role khác nhau:
#     [BẢN MỚI] Storage Blob Data Owner, gán cho CẢ Foundry resource và project.
#     [BẢN CŨ]  Storage Blob Data Contributor, chỉ gán cho project.
#     Xem chi tiết ở lab 09/02.
#
# Dọn dẹp: xoá storage account (hoặc cả resource group học tập) khi xong để khỏi tốn tiền.
#
# Tham khảo:
#   - https://learn.microsoft.com/en-us/azure/foundry/how-to/bring-your-own-azure-storage-foundry
#   - https://learn.microsoft.com/en-us/azure/foundry-classic/how-to/evaluations-storage-account (bản classic)
