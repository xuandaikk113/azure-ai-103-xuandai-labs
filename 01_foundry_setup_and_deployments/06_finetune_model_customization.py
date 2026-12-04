"""
====================================================================
LAB 01/06 · Fine-tuning (model customization)
--------------------------------------------------------------------
Dịch vụ      : Azure OpenAI fine-tuning (+ ARM để deploy model đã fine-tune)
Biến .env    : AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY (v1: bỏ api_version),
               AZURE_SUBSCRIPTION_ID, AZURE_RESOURCE_GROUP, AOAI_ACCOUNT_NAME
SDK tiền nhiệm: fine-tune qua REST/portal.
Chạy         : uv run 01_foundry_setup_and_deployments/06_finetune_model_customization.py
Lưu ý        : job fine-tune chạy rất lâu (hàng giờ). File minh hoạ đủ các bước, poll có giới hạn.
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os
import sys
import time                     # chờ giữa các lần poll trạng thái job

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
from dotenv import load_dotenv

# ── SDK ─────────────────────────────────────────────────────────
from openai import OpenAI   # client v1 (khuyến nghị); fine_tuning.jobs dùng y hệt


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
    cfg = require_env("AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY")

    # Cách KHUYẾN NGHỊ (v1): base_url trỏ /openai/v1/, không cần api_version.
    client = OpenAI(
        base_url=cfg["AZURE_OPENAI_ENDPOINT"].rstrip("/") + "/openai/v1/",
        api_key=cfg["AZURE_OPENAI_API_KEY"],
    )

    # 1) Upload file train (JSONL: mỗi dòng 1 ví dụ hội thoại {"messages":[...]})
    #    Đặt file mẫu ở assets/finetune_train.jsonl
    train_path = os.path.join("assets", "finetune_train.jsonl")
    if not os.path.exists(train_path):
        sys.exit(f"[THIẾU DỮ LIỆU] Tạo file train JSONL tại: {train_path}")
    train_file = client.files.create(file=open(train_path, "rb"), purpose="fine-tune")
    print(f"Đã upload train file: {train_file.id}")

    # 2) Tạo fine-tuning job (model gốc hỗ trợ fine-tune, vd gpt-4o-mini)
    job = client.fine_tuning.jobs.create(
        training_file=train_file.id,
        model="gpt-4o-mini-2024-07-18",   # base model cho fine-tune
    )
    print(f"Đã tạo job: {job.id} (status={job.status})")

    # 3) Poll trạng thái (giới hạn vài vòng để minh hoạ — thực tế có thể vài giờ)
    for _ in range(3):
        time.sleep(10)
        job = client.fine_tuning.jobs.retrieve(job.id)
        print(f"  status={job.status}")
        if job.status in ("succeeded", "failed", "cancelled"):
            break

    # 4) Khi 'succeeded', job.fine_tuned_model là tên model mới -> deploy qua ARM
    #    (azure-mgmt-cognitiveservices, giống lab 01/02 nhưng model.name = job.fine_tuned_model)
    print("\nKhi succeeded: deploy job.fine_tuned_model qua azure-mgmt-cognitiveservices (xem lab 01/02).")
    print("Nhớ: fine-tuned model có chi phí HOSTING riêng theo giờ.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── HƯỚNG DẪN PORTAL (làm tay trên web, cùng việc với code ở trên) ────────
# Tạo fine-tuning job trên New Foundry Portal.
#
# Trước tiên: Bật công tắc "New Foundry" ở banner trên cùng của portal (ON) trước khi làm.
#
# Mục tiêu: Fine-tune 1 model cho domain riêng: upload dữ liệu JSONL → chạy job → deploy model đã
# customize.
#
# Chuẩn bị:
#   - Foundry project.
#   - File train/validation định dạng JSONL (mỗi dòng 1 ví dụ hội thoại).
#
# Các bước trên Portal:
#   1. Mở Fine-tuning
#      Bật New Foundry → pane trái tìm Fine-tuning (trải nghiệm mới từ Ignite 2025).
#   2. Tạo job
#      Create / + Fine-tune → chọn base model hỗ trợ fine-tune (vd gpt-4o-mini, Llama, Mistral).
#   3. Upload dữ liệu
#      Tải file training (+ validation) JSONL → chọn kỹ thuật (SFT / DPO / RFT nếu hỗ trợ) → Submit.
#   4. Theo dõi & deploy
#      Chờ job Succeeded → Deploy model fine-tuned → lấy tên deployment để gọi.
#
# Nghiệm thu: Job trạng thái Succeeded; model fine-tuned deploy được và chat thử trong Playground.
#
# Lưu ý thi: Fine-tune ≠ RAG ≠ prompt. Cần JSONL. Model fine-tuned có chi phí HOSTING riêng theo giờ.
# Một số AI-service fine-tune còn ở classic (toggle OFF).
#
# Tham khảo:
#   - Fine-tuning overview (Foundry)
#     https://learn.microsoft.com/azure/ai-foundry/concepts/fine-tuning-overview
#   - Migrate from classic — vị trí nút toggle
#     https://learn.microsoft.com/en-us/azure/foundry/how-to/navigate-from-classic
