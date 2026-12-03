"""
====================================================================
LAB 06/ADV-16 · CHUNKING (d') Recursive character splitting + sliding window — thuật toán CỤC BỘ
--------------------------------------------------------------------
Dịch vụ      : KHÔNG gọi Azure (chạy offline, miễn phí)
Biến .env    : không cần
SDK tiền nhiệm: không có (thuật toán; LangChain gọi là RecursiveCharacterTextSplitter).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/advanced_labs/16_chunking_recursive_character_local.py
Tình huống   : README / tài liệu Markdown / code: muốn ưu tiên cắt ở ranh giới "to" (đoạn văn) trước,
               chỉ khi đoạn vẫn quá dài mới cắt nhỏ hơn (dòng -> câu -> từ -> ký tự).
Trọng tâm    : Thứ bậc separator: "\\n\\n" (đoạn) > "\\n" (dòng) > ". " (câu) > " " (từ) > "" (ký tự).
               So sánh với SLIDING WINDOW (cửa sổ cố định trượt với bước < kích thước = overlap).
               Trong Azure AI Search KHÔNG có skill recursive splitter -> dùng SplitSkill (pages, gần giống:
               cố gắng dừng ở cuối câu) hoặc đóng gói hàm này thành custom skill (WebApiSkill + Azure Function).
Ưu điểm      : Giữ đoạn văn nguyên vẹn khi có thể; không cần model; nhanh.
Nhược điểm   : Vẫn dựa vào ký tự phân cách, không hiểu nghĩa; chất lượng phụ thuộc định dạng nguồn.
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import sys                      # thoát khi lỗi

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

SEPARATORS = ["\n\n", "\n", ". ", " ", ""]

SAMPLE_MARKDOWN = """# Return Policy

You can return any product within 30 days of delivery. The product must be in its original box.

## Laptops
Laptops must be returned unopened. Opened laptops are only accepted when they are defective on arrival. A technician checks every returned laptop before the refund is approved.

## Refunds
Refunds go back to the original payment method within 5 business days. Bank transfers can take up to 10 days depending on the bank.

## Exceptions
Software licenses, gift cards and personalized items cannot be returned."""


def recursive_split(text: str, chunk_size: int, separators: list = SEPARATORS) -> list:
    """Cắt đệ quy: thử separator lớn nhất; mảnh nào vẫn > chunk_size thì cắt tiếp bằng separator nhỏ hơn.
    Sau đó GỘP các mảnh nhỏ liền kề lại cho tới gần chunk_size."""
    if len(text) <= chunk_size:
        return [text] if text.strip() else []
    separator, *smaller_separators = separators
    if separator == "":
        # Hết separator: cắt cứng theo ký tự.
        return [text[start:start + chunk_size] for start in range(0, len(text), chunk_size)]
    pieces = [piece for piece in text.split(separator) if piece.strip()]
    chunks, current = [], ""
    for piece in pieces:
        candidate = f"{current}{separator}{piece}" if current else piece
        if len(candidate) <= chunk_size:
            current = candidate
            continue
        if current:
            chunks.append(current)
        # Mảnh đơn lẻ vẫn quá to -> đệ quy với separator nhỏ hơn.
        if len(piece) > chunk_size:
            chunks.extend(recursive_split(piece, chunk_size, smaller_separators))
            current = ""
        else:
            current = piece
    if current:
        chunks.append(current)
    return chunks


def sliding_window(text: str, window_size: int, overlap: int) -> list:
    """Cửa sổ cố định, bước = window_size - overlap (giống SplitSkill pages + page_overlap_length nhưng không né câu)."""
    step = window_size - overlap
    return [text[start:start + window_size] for start in range(0, max(len(text) - overlap, 1), step)]


def self_check() -> None:
    """Kiểm tra tối thiểu: không chunk nào vượt kích thước và không mất nội dung chữ."""
    for size in (60, 150, 400):
        chunks = recursive_split(SAMPLE_MARKDOWN, size)
        assert all(len(chunk) <= size for chunk in chunks), size
        # Separator ". " bị bỏ ở ranh giới chunk -> so sánh sau khi bỏ dấu chấm.
        assert " ".join(chunks).replace(".", "").split() == SAMPLE_MARKDOWN.replace(".", "").split(), size
    windows = sliding_window("abcdefghij", 4, 1)
    assert windows[0] == "abcd" and windows[1] == "defg", windows


def main() -> None:
    self_check()
    print(f"Văn bản gốc {len(SAMPLE_MARKDOWN)} ký tự.\n")
    for chunk_size in (400, 150):
        chunks = recursive_split(SAMPLE_MARKDOWN, chunk_size)
        print(f"══ RECURSIVE chunk_size={chunk_size} -> {len(chunks)} chunk")
        for chunk in chunks:
            print(f"   ({len(chunk):>3}) {chunk[:90]!r}")
        print()
    windows = sliding_window(SAMPLE_MARKDOWN, 150, 30)
    print(f"══ SLIDING WINDOW 150 / overlap 30 -> {len(windows)} chunk (chú ý: cắt giữa từ/câu)")
    for window in windows[:5]:
        print(f"   ({len(window):>3}) {window[:90]!r}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (chạy thật, offline) ──
# $ uv run 06_rag_and_foundry_iq_grounding/advanced_labs/16_chunking_recursive_character_local.py
# Văn bản gốc 533 ký tự.
#
# ══ RECURSIVE chunk_size=400 -> 2 chunk
#    (301) '# Return Policy\n\nYou can return any product within 30 days of delivery. The product must b'
#    (230) '## Refunds\nRefunds go back to the original payment method within 5 business days. Bank tra'
#
# ══ RECURSIVE chunk_size=150 -> 6 chunk
#    (112) '# Return Policy\n\nYou can return any product within 30 days of delivery. The product must b'
#    ( 10) '## Laptops'
#    (102) 'Laptops must be returned unopened. Opened laptops are only accepted when they are defectiv'
#    ( 72) 'A technician checks every returned laptop before the refund is approved.'
#    (142) '## Refunds\nRefunds go back to the original payment method within 5 business days. Bank tra'
#    ( 86) '## Exceptions\nSoftware licenses, gift cards and personalized items cannot be returned.'
#
# ══ SLIDING WINDOW 150 / overlap 30 -> 5 chunk (chú ý: cắt giữa từ/câu)
#    (150) '# Return Policy\n\nYou can return any product within 30 days of delivery. The product must b'
#    (150) 'tops\nLaptops must be returned unopened. Opened laptops are only accepted when they are def'
#    (150) 'n checks every returned laptop before the refund is approved.\n\n## Refunds\nRefunds go back '
#    (150) ' within 5 business days. Bank transfers can take up to 10 days depending on the bank.\n\n## '
#    ( 53) 'gift cards and personalized items cannot be returned.'
#
# ── Đọc output ──
# - Số trong ngoặc là độ dài chunk (ký tự); luôn <= chunk_size.
# - RECURSIVE giữ trọn đoạn/câu nên chunk dài ngắn khác nhau; chunk quá dài mới bị cắt sâu hơn.
# - SLIDING WINDOW bước 120 (150 - 30), cắt giữa từ: 'tops' là đuôi của 'Laptops'.
# - Chữ in ra bị cắt ở 90 ký tự, chunk thật dài hơn.
