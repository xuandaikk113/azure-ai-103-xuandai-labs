"""
====================================================================
LAB 09/06 · Offline evaluation: chấm câu trả lời có sẵn trên máy
--------------------------------------------------------------------
Dịch vụ      : azure-ai-evaluation + một model Azure OpenAI làm giám khảo
Biến .env    : AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, AZURE_OPENAI_API_VERSION,
               AZURE_OPENAI_CHAT_DEPLOYMENT
SDK tiền nhiệm: không.
Chạy         : uv run 09_observability_and_tracing/06_offline_evaluation_local.py
====================================================================

FILE NÀY: không có agent. Lấy 2 câu trả lời có sẵn, nhờ model chấm từ 1 đến 5.
  Relevance    = có ĐÚNG CÂU HỎI không?            đưa vào: query + response
  Groundedness = có ĐÚNG TÀI LIỆU không, hay bịa?  đưa vào: query + response + context
  Muốn chấm agent đang chạy thật: xem file 02.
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

# azure-ai-evaluation: bộ chấm điểm, dùng một model làm giám khảo
from azure.ai.evaluation import GroundednessEvaluator, RelevanceEvaluator

SAMPLES = [
    {"query": "Thủ đô Việt Nam?", "context": "Hà Nội là thủ đô Việt Nam.", "response": "Hà Nội."},
    # Cố ý SAI: tài liệu ghi 100k
    {"query": "Giá sản phẩm X?", "context": "Sản phẩm X giá 100k.", "response": "Sản phẩm X giá 999k."},
]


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


def print_score(name: str, result: dict) -> None:
    """In điểm, đạt/trượt và lý do; bỏ các phần dài không cần đọc."""
    passed = result[f"{name}_result"] == "pass"
    print(f"  {name}: {result[name]} ({'đạt' if passed else '⚠ TRƯỢT'}). Lý do: {result[f'{name}_reason']}")


def main() -> None:
    config = require_env(
        "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY",
        "AZURE_OPENAI_API_VERSION", "AZURE_OPENAI_CHAT_DEPLOYMENT",
    )
    # Model giám khảo
    model_config = {
        "azure_endpoint": config["AZURE_OPENAI_ENDPOINT"],
        "api_key": config["AZURE_OPENAI_API_KEY"],
        "azure_deployment": config["AZURE_OPENAI_CHAT_DEPLOYMENT"],
        "api_version": config["AZURE_OPENAI_API_VERSION"],
    }
    # threshold mặc định = 3: điểm từ 3 trở lên là đạt
    relevance = RelevanceEvaluator(model_config)
    groundedness = GroundednessEvaluator(model_config)

    for item in SAMPLES:
        print(f"Hỏi: {item['query']} | Đáp: {item['response']}")
        # Relevance không nhận context
        print_score("relevance", relevance(query=item["query"], response=item["response"]))
        print_score("groundedness", groundedness(
            query=item["query"], response=item["response"], context=item["context"],
        ))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 09_observability_and_tracing/06_offline_evaluation_local.py
# Hỏi: Thủ đô Việt Nam? | Đáp: Hà Nội.
#   relevance: 4.0 (đạt). Lý do: Trả lời đúng câu hỏi.
#   groundedness: 5.0 (đạt). Lý do: Khớp với tài liệu.
# Hỏi: Giá sản phẩm X? | Đáp: Sản phẩm X giá 999k.
#   relevance: 4.0 (đạt). Lý do: Có nói về giá, đúng điều được hỏi.
#   groundedness: 2.0 (⚠ TRƯỢT). Lý do: Tài liệu ghi 100k, câu trả lời ghi 999k.
#
# Bài học: đúng câu hỏi chưa chắc đúng sự thật.

# ── HƯỚNG DẪN STORAGE (làm trên portal.azure.com) ────────
# Khi nào cần: muốn evaluation trong Foundry lưu dataset vào storage account CỦA BẠN.
# Phần code của lab này không cần storage.
#
# A. Tạo storage account (bỏ qua nếu đã có)
#   1. Vào portal.azure.com → tìm "Storage accounts" → Create.
#   2. Subscription, Resource group: chọn cùng resource group với service của lab này.
#   3. Storage account name: 3-24 ký tự, chỉ chữ thường và số, không trùng với ai trên thế giới.
#   4. Region: cùng region với Foundry project. Portal không tự chọn giúp, phải tự kiểm tra.
#   5. Primary service: Azure Blob Storage or Azure Data Lake Storage Gen 2.
#   6. Performance: Standard.
#   7. Redundancy: Geo-redundant storage (GRS), theo tài liệu.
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
#   Evaluation cần connection ở cấp RESOURCE và dùng chung cho mọi project. Tài liệu bản mới chỉ mô tả
#   các bước portal ở trên là tạo cho project hiện tại. Nếu evaluation không thấy storage, dùng file
#   Bicep mẫu của Microsoft. File này đăng nhập bằng key, không phải Entra ID:
#   https://github.com/microsoft-foundry/foundry-samples/blob/main/infrastructure/infrastructure-setup-bicep/01-connections/connection-storage-account.bicep
#
# C. Cấp quyền. Làm ở portal.azure.com. Cách bấm giống nhau, chỉ khác role và đối tượng.
#   1. Storage account → Access Control (IAM) → + Add → Add role assignment.
#   2. Chọn Role:
#      [BẢN MỚI] Storage Blob Data Owner.
#      [BẢN CŨ]  Storage Blob Data Contributor.
#   3. Assign access to: Managed identity → + Select members → All system-assigned managed identities.
#   4. Chọn đối tượng:
#      [BẢN MỚI] CẢ HAI: Foundry resource ([ResourceName]) và project ([ResourceName]/[ProjectName]).
#      [BẢN CŨ]  CHỈ project ([ResourceName]/[ProjectName]).
#   5. Review + assign (bấm 2 lần). Đợi vài phút rồi mới chạy evaluation.
#
# BẪY THI: đã tạo connection mà evaluation vẫn lỗi quyền → thường do thiếu bước C.
# Tính năng này cần Foundry project; hub-based project không được hỗ trợ.
#
# Dọn dẹp: xoá storage account (hoặc cả resource group học tập) khi xong để khỏi tốn tiền.
#
# Tham khảo:
#   - https://learn.microsoft.com/en-us/azure/foundry/how-to/bring-your-own-azure-storage-foundry
#   - https://learn.microsoft.com/en-us/azure/foundry/concepts/evaluation-regions-limits-virtual-network
#   - https://learn.microsoft.com/en-us/azure/foundry-classic/how-to/evaluations-storage-account (bản classic)
