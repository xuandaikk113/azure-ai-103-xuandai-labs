"""
====================================================================
LAB 01/02 · Deploy model OpenAI: Standard / GlobalStandard / PTU
--------------------------------------------------------------------
Dịch vụ      : Azure OpenAI (management plane / ARM)
Biến .env    : AZURE_SUBSCRIPTION_ID, AZURE_RESOURCE_GROUP, AOAI_ACCOUNT_NAME
SDK tiền nhiệm: thao tác tay trên portal / gọi REST thuần.
Chạy         : uv run 01_foundry_setup_and_deployments/02_deploy_openai_model_standard_and_ptu.py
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

# ── xác thực keyless ────────────────────────────────────────────
from azure.identity import DefaultAzureCredential

# ── SDK quản lý Cognitive Services / Azure OpenAI (ARM) ─────────
# azure-mgmt-cognitiveservices: tạo/liệt kê deployment model (management plane).
from azure.mgmt.cognitiveservices import CognitiveServicesManagementClient
from azure.mgmt.cognitiveservices.models import (
    Deployment, DeploymentProperties, DeploymentModel, Sku,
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
    cfg = require_env("AZURE_SUBSCRIPTION_ID", "AZURE_RESOURCE_GROUP", "AOAI_ACCOUNT_NAME")
    rg = cfg["AZURE_RESOURCE_GROUP"]
    account = cfg["AOAI_ACCOUNT_NAME"]

    credential = DefaultAzureCredential()
    client = CognitiveServicesManagementClient(credential, cfg["AZURE_SUBSCRIPTION_ID"])

    # 1) Tạo/cập nhật deployment.
    #    sku.name quyết định KIỂU triển khai:
    #      - "Standard"          : token-based, giới hạn theo region
    #      - "GlobalStandard"    : token-based, dung lượng toàn cầu
    #      - "ProvisionedManaged": PTU (mua throughput cố định, trả theo giờ)
    #    capacity: với Standard = nghìn-token/phút; với PTU = số PTU.
    deployment_name = "gpt-4o"
    print(f"Đang tạo deployment '{deployment_name}' (GlobalStandard) ...")
    poller = client.deployments.begin_create_or_update(
        rg, account, deployment_name,
        Deployment(
            sku=Sku(name="GlobalStandard", capacity=10),
            properties=DeploymentProperties(
                model=DeploymentModel(format="OpenAI", name="gpt-4o", version="2024-11-20"),
            ),
        ),
    )
    poller.result()
    print("  -> Xong.")

    # 2) Liệt kê deployment + đọc sku/capacity
    print("\nCác deployment hiện có:")
    for d in client.deployments.list(rg, account):
        sku = d.sku
        print(f"  - {d.name}: sku={sku.name}, capacity={sku.capacity}, "
              f"model={d.properties.model.name}:{d.properties.model.version}")

    # 3) (tuỳ chọn) xoá deployment test để khỏi tốn tiền:
    #    client.deployments.begin_delete(rg, account, deployment_name).result()
    print("\nMẹo: xoá deployment test bằng client.deployments.begin_delete(...) để tránh phát sinh phí.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Hướng dẫn trên Microsoft Foundry Portal — giao diện MỚI (New Foundry).
#
# Trước tiên: Bật công tắc "New Foundry" ở banner trên cùng của portal (ON) trước khi làm. Vài tính
# năng cũ như network isolation đầy đủ, Prompt Flow còn nằm ở classic.
#
# Mục tiêu: tạo 1 deployment cho model (vd gpt-4o / gpt-5.1-mini), rồi lấy endpoint + tên deployment
# để code gọi được.
#
# Chuẩn bị:
#   - Có 1 Foundry project (chưa có: ai.azure.com → Create project).
#   - Quyền tạo deployment trên Foundry resource: Foundry Account Owner hoặc Foundry Owner
#     (Owner/Contributor chung cũng tạo được). KHÔNG dùng Azure AI Developer (role đó chỉ cho hub/AML).
#   - Còn quota cho model ở region muốn deploy.
#
# Luồng tổng quan (modern):
#   Bật toggle New Foundry → Discover (góc trên phải) → Models (pane trái) → Chọn model → model card →
#   Deploy (portal tự chọn type) → Deployment Succeeded + endpoint + tên → Code gọi qua tên deployment
#
# Các bước trên Portal (New Foundry):
#   1. Đăng nhập & bật New Foundry
#      Vào ai.azure.com → đảm bảo công tắc New Foundry ở banner trên cùng đang ON → chọn project.
#   2. Mở danh mục model
#      Góc trên phải chọn Discover → pane trái chọn Models.
#   3. Chọn model
#      Tìm gpt-4o → mở model card xem chi tiết → bấm Deploy (hoặc Use this model).
#   4. Xác nhận deployment type — portal tự chọn type theo model + môi trường. Có thể đổi:
#      Deployment type | Khi nào dùng:
#        - Standard (khuyến nghị trong Foundry resource): token-based, theo region
#        - Global Standard: token-based, dung lượng toàn cầu
#        - Provisioned (PTU): throughput cố định, trả theo giờ — tải lớn/ổn định
#   5. Đặt tên + capacity → Deploy
#      Deployment name: gpt-4o · Capacity: vd 10 → Deploy.
#   6. Lấy thông tin cho code
#      Mở deployment → copy Target URI / endpoint và Deployment name vào .env.
#
# Nghiệm thu: deployment trạng thái Succeeded, và chat thử được ở Playground → chọn deployment → gõ
# câu hỏi.
#
# Ví dụ .env sau khi deploy:
#   AZURE_OPENAI_ENDPOINT=https://my-foundry.openai.azure.com/
#   AZURE_OPENAI_CHAT_DEPLOYMENT=gpt-4o        # = Deployment name (KHÔNG phải tên model gốc)
#
# Lưu ý thi: model= trong code là tên deployment. PTU tính tiền theo giờ kể cả khi không gọi — xoá
# deployment test để tránh phí.
#
# Tham khảo:
#   - Deploy Foundry Models (new portal)
#     https://learn.microsoft.com/en-us/azure/foundry/foundry-models/how-to/deploy-foundry-models
#   - Migrate from Foundry (classic) — vị trí nút toggle
#     https://learn.microsoft.com/en-us/azure/foundry/how-to/navigate-from-classic
#   - Quickstart: tạo project + deploy model
#     https://learn.microsoft.com/en-us/azure/foundry/tutorials/quickstart-create-foundry-resources
