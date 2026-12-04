"""
====================================================================
LAB 07/03b · PII: che bằng placeholder theo tài liệu -> gửi LLM -> KHÔI PHỤC lại cho UI
--------------------------------------------------------------------
Bối cảnh     : RAG lấy về nhiều chunk từ NHIỀU tài liệu, chunk nào cũng có thể có tên người, SĐT, email...
               Lab 07/03 dùng `redacted_text` (mỗi ký tự thành '*') -> MẤT dữ liệu, không trả lại được.
               Lab này thay PII bằng placeholder CÓ NHÃN THEO TÀI LIỆU, ví dụ [DOC_1_PERSON_1], [DOC_2_PERSON_1],
               giữ bảng map placeholder -> giá trị gốc Ở PHÍA SERVER, LLM chỉ thấy placeholder,
               rồi thay ngược lại trước khi hiển thị lên UI.
Dịch vụ      : Azure AI Language (PII detection) + Azure OpenAI (endpoint OpenAI /v1)
Biến .env    : LANGUAGE_ENDPOINT, LANGUAGE_API_KEY,
               AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, AZURE_OPENAI_CHAT_DEPLOYMENT
SDK tiền nhiệm: azure-cognitiveservices-language-textanalytics -> azure-ai-textanalytics;
               azure-ai-inference (DEPRECATED, retire 2026-08-26) -> openai SDK trỏ /openai/v1/.
Chạy         : uv run 07_vision_language_and_speech/03b_language_pii_pseudonymize_restore_multi_doc.py
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os
import re   # regex: tìm placeholder trong câu trả lời của LLM
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
from dotenv import load_dotenv

# ── xác thực (API key) ──────────────────────────────────────────
from azure.core.credentials import AzureKeyCredential

# ── SDK Language (PII) — tiền nhiệm: Text Analytics cũ, nay nằm trong Azure AI Language ──
from azure.ai.textanalytics import TextAnalyticsClient

# ── SDK OpenAI — gọi Azure OpenAI qua endpoint /openai/v1/ (thay azure-ai-inference đã deprecated) ──
from openai import OpenAI

# Mẫu placeholder: [DOC_<số tài liệu>_<LOẠI PII>_<số thứ tự>], vd [DOC_2_PHONENUMBER_1]
PLACEHOLDER_PATTERN = re.compile(r"\[DOC_\d+_[A-Z]+_\d+\]")


def require_env(*names: str) -> dict:
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        (values.__setitem__(name, value) if value else missing.append(name))
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


def pseudonymize_chunk(text: str, entities: list, document_number: int, placeholder_to_original: dict) -> str:
    """Thay từng PII trong 1 chunk bằng placeholder [DOC_n_CATEGORY_k]; ghi map vào placeholder_to_original.

    entities: list có .offset, .length, .category, .text (đúng kiểu PiiEntity của SDK).
    - Cùng giá trị trong CÙNG tài liệu -> cùng placeholder (LLM hiểu "Nam" ở 2 câu là 1 người).
    - Cùng giá trị ở 2 tài liệu KHÁC nhau -> 2 placeholder khác nhau (DOC_1_PERSON_1 vs DOC_2_PERSON_1).
      ponytail: phạm vi theo tài liệu để khôi phục không nhập nhằng; muốn gộp người trùng tên giữa các
      tài liệu thì dùng key (category, text) thay vì (document_number, category, text).
    """
    # Tìm placeholder đã cấp cho tài liệu này (để tái dùng) và đếm số đã cấp theo từng loại
    original_to_placeholder = {}
    counter_by_category = {}
    prefix = f"[DOC_{document_number}_"
    for placeholder, (category, original) in placeholder_to_original.items():
        if placeholder.startswith(prefix):
            original_to_placeholder[(category, original)] = placeholder
            counter_by_category[category] = counter_by_category.get(category, 0) + 1

    # Bỏ entity CHỒNG LẤN (service đôi khi trả 2 loại cho cùng 1 đoạn) — giữ cái xuất hiện trước
    kept_entities, last_end = [], -1
    for entity in sorted(entities, key=lambda item: (item.offset, -item.length)):
        if entity.offset >= last_end:
            kept_entities.append(entity)
            last_end = entity.offset + entity.length

    # Cấp placeholder theo thứ tự xuất hiện (đọc từ trái sang phải cho số thứ tự dễ hiểu)
    replacements = []
    for entity in kept_entities:
        category = re.sub(r"[^A-Z]", "", str(entity.category).upper())   # "PhoneNumber" -> "PHONENUMBER"
        key = (category, entity.text)
        if key not in original_to_placeholder:
            counter_by_category[category] = counter_by_category.get(category, 0) + 1
            placeholder = f"[DOC_{document_number}_{category}_{counter_by_category[category]}]"
            original_to_placeholder[key] = placeholder
            placeholder_to_original[placeholder] = key
        replacements.append((entity.offset, entity.length, original_to_placeholder[key]))

    # Thay từ CUỐI lên ĐẦU để offset của các entity phía trước không bị lệch
    for offset, length, placeholder in reversed(replacements):
        text = text[:offset] + placeholder + text[offset + length:]
    return text


def restore_text(text: str, placeholder_to_original: dict) -> str:
    """Thay placeholder trong câu trả lời của LLM về giá trị gốc (bước cuối, ngay trước khi trả UI)."""
    def replace_one(match: re.Match) -> str:
        placeholder = match.group(0)
        if placeholder not in placeholder_to_original:
            # LLM bịa ra placeholder không có trong map -> để nguyên + cảnh báo, KHÔNG đoán
            print(f"  [cảnh báo] placeholder lạ: {placeholder}")
            return placeholder
        return placeholder_to_original[placeholder][1]
    return PLACEHOLDER_PATTERN.sub(replace_one, text)


def self_check() -> None:
    """Kiểm tra logic che/khôi phục KHÔNG cần Azure (entity giả)."""
    class FakeEntity:
        def __init__(self, text, category, offset):
            self.text, self.category, self.offset, self.length = text, category, offset, len(text)

    mapping = {}
    chunk_1 = "Nam gọi Lan. Nam rất vui."
    chunk_2 = "Nam ở Hà Nội."
    masked_1 = pseudonymize_chunk(chunk_1, [FakeEntity("Nam", "Person", 0), FakeEntity("Lan", "Person", 8),
                                            FakeEntity("Nam", "Person", 13)], 1, mapping)
    masked_2 = pseudonymize_chunk(chunk_2, [FakeEntity("Nam", "Person", 0)], 2, mapping)
    assert masked_1 == "[DOC_1_PERSON_1] gọi [DOC_1_PERSON_2]. [DOC_1_PERSON_1] rất vui.", masked_1
    assert masked_2 == "[DOC_2_PERSON_1] ở Hà Nội.", masked_2
    assert restore_text(masked_1, mapping) == chunk_1
    assert restore_text("Hỏi [DOC_2_PERSON_1] và [DOC_9_PERSON_1]", mapping) == "Hỏi Nam và [DOC_9_PERSON_1]"


def main() -> None:
    self_check()
    cfg = require_env(
        "LANGUAGE_ENDPOINT", "LANGUAGE_API_KEY",
        "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY", "AZURE_OPENAI_CHAT_DEPLOYMENT",
    )
    language_client = TextAnalyticsClient(cfg["LANGUAGE_ENDPOINT"], AzureKeyCredential(cfg["LANGUAGE_API_KEY"]))
    # OpenAI /v1: base_url = <endpoint>/openai/v1/, KHÔNG cần api_version
    openai_client = OpenAI(
        base_url=cfg["AZURE_OPENAI_ENDPOINT"].rstrip("/") + "/openai/v1/",
        api_key=cfg["AZURE_OPENAI_API_KEY"],
    )

    # 1) Giả lập kết quả RAG: các chunk đến từ NHIỀU tài liệu, tài liệu nào cũng có người tên "Nam"
    retrieved_chunks = [
        {"source": "hop_dong_A.pdf", "text": "Hợp đồng A do ông Nguyễn Văn Nam ký, liên hệ 0901234567."},
        {"source": "bien_ban_B.docx", "text": "Biên bản B: ông Trần Văn Nam phản đối điều khoản 3, email nam.tran@example.com."},
        {"source": "hop_dong_A.pdf", "text": "Phụ lục: ông Nguyễn Văn Nam đồng ý gia hạn 12 tháng."},
    ]
    # Đánh số tài liệu theo TÊN NGUỒN (2 chunk cùng hop_dong_A.pdf -> cùng DOC_1)
    document_numbers = {}
    for chunk in retrieved_chunks:
        document_numbers.setdefault(chunk["source"], len(document_numbers) + 1)

    # 2) Gọi PII 1 lần cho cả batch (mỗi chunk = 1 document). Lưu ý offset:
    #    SDK Python mặc định string_index_type="UnicodeCodePoint" -> khớp với cách cắt chuỗi của Python.
    pii_results = language_client.recognize_pii_entities(
        [chunk["text"] for chunk in retrieved_chunks], language="vi",
    )

    placeholder_to_original = {}   # map BÍ MẬT: chỉ nằm ở server, KHÔNG gửi LLM, KHÔNG log ra production
    masked_context_lines = []
    for chunk, result in zip(retrieved_chunks, pii_results):
        if result.is_error:   # lỗi 1 chunk -> bỏ chunk đó, KHÔNG gửi text gốc cho LLM
            print(f"  [lỗi] {chunk['source']}: {result.error.code} - {result.error.message}")
            continue
        document_number = document_numbers[chunk["source"]]
        masked_text = pseudonymize_chunk(chunk["text"], result.entities, document_number, placeholder_to_original)
        masked_context_lines.append(f"(DOC_{document_number} · {chunk['source']}) {masked_text}")

    masked_context = "\n".join(masked_context_lines)
    print("== Context đã che (thứ LLM nhìn thấy) ==")
    print(masked_context)
    print("\n== Bảng map (giữ ở server) ==")
    for placeholder, (category, original) in placeholder_to_original.items():
        print(f"  {placeholder} -> {original}")

    # 3) Gọi LLM với context đã che. Dặn KỸ: giữ nguyên placeholder y hệt, không dịch, không sửa.
    response = openai_client.chat.completions.create(
        model=cfg["AZURE_OPENAI_CHAT_DEPLOYMENT"],
        messages=[
            {"role": "system", "content": (
                "Bạn trả lời dựa trên context. Context có placeholder dạng [DOC_n_LOAI_k] thay cho thông tin cá nhân. "
                "Giữ NGUYÊN placeholder (kể cả dấu ngoặc vuông), không đoán giá trị thật, không tạo placeholder mới. "
                "Placeholder khác DOC là người/thông tin khác nhau."
            )},
            {"role": "user", "content": f"Context:\n{masked_context}\n\nCâu hỏi: Ai ký hợp đồng A, ai phản đối ở biên bản B, liên hệ thế nào?"},
        ],
        temperature=0,   # 0 -> ổn định, ít "sáng tạo" làm hỏng placeholder
    )
    masked_answer = response.choices[0].message.content
    print("\n== Câu trả lời của LLM (còn placeholder) ==")
    print(masked_answer)

    # 4) Khôi phục trước khi trả về UI
    print("\n== Hiển thị trên UI (đã khôi phục) ==")
    print(restore_text(masked_answer, placeholder_to_original))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/03b_language_pii_pseudonymize_restore_multi_doc.py
# == Context đã che (thứ LLM nhìn thấy) ==
# (DOC_1 · hop_dong_A.pdf) Hợp đồng A do ông [DOC_1_PERSON_1] ký, liên hệ [DOC_1_PHONENUMBER_1].
# (DOC_2 · bien_ban_B.docx) Biên bản B: ông [DOC_2_PERSON_1] phản đối điều khoản 3, email [DOC_2_EMAIL_1].
# (DOC_1 · hop_dong_A.pdf) Phụ lục: ông [DOC_1_PERSON_1] đồng ý gia hạn 12 tháng.
#
# == Bảng map (giữ ở server) ==
#   [DOC_1_PERSON_1] -> Nguyễn Văn Nam
#   [DOC_1_PHONENUMBER_1] -> 0901234567
#   [DOC_2_PERSON_1] -> Trần Văn Nam
#   [DOC_2_EMAIL_1] -> nam.tran@example.com
#
# == Câu trả lời của LLM (còn placeholder) ==
# [DOC_1_PERSON_1] ký hợp đồng A (liên hệ [DOC_1_PHONENUMBER_1]); [DOC_2_PERSON_1] phản đối ở biên bản B (email [DOC_2_EMAIL_1]).
#
# == Hiển thị trên UI (đã khôi phục) ==
# Nguyễn Văn Nam ký hợp đồng A (liên hệ 0901234567); Trần Văn Nam phản đối ở biên bản B (email nam.tran@example.com).
#
# ── Đọc output ──
# - Chunk 1 và 3 cùng file hop_dong_A.pdf nên cùng DOC_1 -> "Nguyễn Văn Nam" chỉ có 1 placeholder.
# - Hai ông "Nam" ở 2 tài liệu khác nhau có placeholder khác nhau -> LLM không trộn 2 người làm một.
# - redacted_text (lab 07/03) là che MỘT CHIỀU; lab này là PSEUDONYMIZE (che có thể đảo ngược nhờ bảng map).
#
# ── Lưu ý thi / thực tế ──
# - PII entity có offset + length -> tự thay được; redacted_text chỉ có dấu '*'.
# - Bảng map là dữ liệu nhạy cảm: giữ trong bộ nhớ theo request (hoặc kho có mã hoá), xoá sau khi trả lời.
# - Nếu stream câu trả lời: placeholder có thể bị cắt giữa 2 token -> gom buffer đến dấu ']' rồi mới khôi phục.
