"""
====================================================================
LAB 00/01 · Provision Storage Blob — tạo storage account + container bằng code
--------------------------------------------------------------------
Dịch vụ      : Azure Storage (ARM / management plane)
Biến .env    : AZURE_SUBSCRIPTION_ID, AZURE_RESOURCE_GROUP, STORAGE_ACCOUNT_NAME, AZURE_LOCATION
SDK tiền nhiệm: không (azure-mgmt-storage là SDK quản lý ARM hiện hành)
Chạy         : uv run 00_azure_foundations/01_provision_storage_blob.py
Blob dùng cho: RAG ingest (06/03), dịch document (07/05), dữ liệu fine-tune (01/06).
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường
import sys                      # thoát khi thiếu cấu hình

# Windows: console cp1252 không in được tiếng Việt -> ép UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
from dotenv import load_dotenv  # python-dotenv: nạp .env vào os.environ (tiện cho dev local)

# ── xác thực keyless ────────────────────────────────────────────
# azure-identity: lấy token Entra ID; cần role "Owner"/"Contributor" trên RG để tạo tài nguyên.
from azure.identity import DefaultAzureCredential

# ── SDK quản lý Storage (ARM) ───────────────────────────────────
# azure-mgmt-storage: tạo/sửa/xoá storage account & container (management plane).
# (Khác azure-storage-blob là SDK data plane dùng để ĐỌC/GHI blob.)
from azure.mgmt.storage import StorageManagementClient
from azure.mgmt.storage.models import StorageAccountCreateParameters, Sku, BlobContainer


def require_env(*names: str) -> dict:
    """Nạp .env và đọc các biến bắt buộc; thiếu thì báo rõ rồi thoát."""
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        (values.__setitem__(name, value) if value else missing.append(name))
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


def main() -> None:
    # 1) Đọc cấu hình
    cfg = require_env(
        "AZURE_SUBSCRIPTION_ID", "AZURE_RESOURCE_GROUP",
        "STORAGE_ACCOUNT_NAME", "AZURE_LOCATION",
    )

    # 2) Khởi tạo client quản lý (keyless)
    credential = DefaultAzureCredential()
    client = StorageManagementClient(credential, cfg["AZURE_SUBSCRIPTION_ID"])

    # 3) Tạo storage account (long-running operation -> .result() để chờ xong)
    print(f"Đang tạo storage account '{cfg['STORAGE_ACCOUNT_NAME']}' ...")
    account_poller = client.storage_accounts.begin_create(
        cfg["AZURE_RESOURCE_GROUP"],
        cfg["STORAGE_ACCOUNT_NAME"],
        StorageAccountCreateParameters(
            sku=Sku(name="Standard_LRS"),   # rẻ nhất, nhân bản nội vùng
            kind="StorageV2",               # loại khuyến nghị (hỗ trợ blob/queue/table)
            location=cfg["AZURE_LOCATION"],
            allow_blob_public_access=False,  # tắt truy cập ẩn danh (bảo mật)
        ),
    )
    account = account_poller.result()
    # In vài field hữu ích để kiểm chứng (SDK 25.x cho phép đọc phẳng, tự ánh xạ vào properties).
    print("  -> Đã tạo storage account:")
    print(f"       name              = {account.name}")
    print(f"       sku / kind        = {account.sku.name} / {account.kind}")
    print(f"       location          = {account.location}")
    print(f"       provisioningState = {account.provisioning_state}")
    print(f"       blob endpoint     = {account.primary_endpoints.blob}")

    # 4) Tạo container 'documents' để chứa dữ liệu ingest
    print("Đang tạo container 'documents' ...")
    container = client.blob_containers.create(
        cfg["AZURE_RESOURCE_GROUP"],
        cfg["STORAGE_ACCOUNT_NAME"],
        "documents",
        BlobContainer(),                    # mặc định access private
    )
    print(f"  -> Container sẵn sàng: {container.name}")

    # 5) Gợi ý bước tiếp: cấp quyền data-plane bằng role (xem lab 00/02)
    print("\nMẹo: để đọc/ghi blob keyless, gán role 'Storage Blob Data Contributor' (lab 00/02).")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Hướng dẫn trên Azure Portal.
#
# Trước tiên: ℹ️ Đây là Azure Portal (portal.azure.com), KHÔNG phải Foundry portal — không có nút
# toggle "New Foundry". Làm theo điều hướng Azure Portal bên dưới.
#
# Mục tiêu: Tạo 1 storage account + container documents để chứa dữ liệu RAG / dịch document /
# fine-tune.
#
# Chuẩn bị:
#   - Có subscription + quyền tạo tài nguyên (Contributor/Owner trên resource group).
#
# Luồng tổng quan:
#   portal.azure.com → Create a resource → Storage account → Review + create → Containers → +
#   Container 'documents'
#
# Các bước trên Portal:
#   1. Tạo storage account
#      portal.azure.com → Create a resource → tìm Storage account → Create.
#   2. Cấu hình cơ bản
#      Subscription + Resource group + Storage account name (duy nhất toàn cầu) + Region + Redundancy
#      LRS → Review + create → Create.
#   3. Tạo container
#      Mở storage account → Data storage → Containers → + Container → tên documents → Anonymous
#      access level: Private → Create.
#   4. Cấp quyền keyless (khuyến nghị)
#      Tab Access Control (IAM) → Add role assignment → Storage Blob Data Contributor → gán cho
#      user/managed identity.
#
# Nghiệm thu: Container documents xuất hiện trong danh sách Containers.
#
# Ví dụ:
#   BLOB_CONNECTION_STRING=<Access keys → Connection string>
#   STORAGE_ACCOUNT_NAME=mystorage123
#
# Lưu ý thi: Connection string nằm ở Access keys (là bí mật). Ưu tiên keyless qua role Storage Blob
# Data Contributor thay vì key.
#
# Tham khảo:
#   - Tạo blob container trên Azure Portal
#     https://learn.microsoft.com/azure/storage/blobs/storage-quickstart-blobs-portal
#   - Assign roles (Access control/IAM)
#     https://learn.microsoft.com/azure/role-based-access-control/role-assignments-portal
#   - Lab tham khảo:
#     https://learn.microsoft.com/en-us/azure/foundry-classic/how-to/evaluations-storage-account

# ── HƯỚNG DẪN STORAGE (làm trên portal.azure.com) ────────
# Các bước tạo account và container xem ở phần HƯỚNG DẪN PORTAL ngay trên. Phần này bổ sung kiến thức thi.
#
# Làm bằng Azure CLI (cùng kết quả với code):
#   az storage account create --name <ten> --resource-group <rg> --location <region> --sku Standard_LRS --kind StorageV2 --allow-blob-public-access false
#   az storage container create --account-name <ten> --name documents --auth-mode login
#   az storage blob upload-batch --account-name <ten> -d documents -s ./assets/rag_docs --auth-mode login
#   (2 lệnh cuối cần role "Storage Blob Data Contributor".)
#
# Chọn Redundancy (số bản sao dữ liệu):
#   - LRS: 3 bản trong 1 nơi. Rẻ nhất. Hầu hết bài lab dùng loại này.
#   - ZRS: 3 bản ở 3 zone khác nhau trong cùng region. Một zone hỏng vẫn chạy.
#   - GRS: LRS + thêm bản sao ở region khác. Tài liệu "evaluations storage account" chọn loại này.
#   - RA-GRS: GRS + được đọc bản sao ở region kia.
#
# Chọn cách cho phép truy cập:
#   - Managed identity / Entra ID + role: an toàn nhất, không có mật khẩu. Nên chọn trước tiên.
#   - SAS: link có quyền và hạn dùng. Hợp khi cho service hoặc người ngoài dùng tạm.
#   - Access key / connection string: toàn quyền trên cả account. Chỉ nên dùng khi học.
#
# BẪY THI: role "Owner"/"Contributor" quản lý được account, nhưng KHÔNG tự cho đọc blob bằng Entra ID.
# Muốn đọc phải có "Storage Blob Data Reader"; muốn đọc + ghi phải có "Storage Blob Data Contributor".
#
# Dọn dẹp: xoá storage account (hoặc cả resource group học tập) khi xong để khỏi tốn tiền.
#
# Tham khảo:
#   - https://learn.microsoft.com/en-us/azure/storage/common/storage-account-create
#   - https://learn.microsoft.com/en-us/azure/storage/common/storage-redundancy
#   - https://learn.microsoft.com/en-us/azure/foundry-classic/how-to/evaluations-storage-account
#   - https://microsoftlearning.github.io/mslearn-ai-information-extraction/Instructions/Exercises/04-knowledge-mining.html
