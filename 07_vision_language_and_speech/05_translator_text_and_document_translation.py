"""
====================================================================
LAB 07/05 · Translator: dịch text + (ghi chú) dịch document
--------------------------------------------------------------------
Dịch vụ      : Azure AI Translator
Biến .env    : TRANSLATOR_ENDPOINT, TRANSLATOR_API_KEY, TRANSLATOR_REGION
SDK tiền nhiệm: không (azure-ai-translation-text là SDK hiện hành, GA 2.0).
Chạy         : uv run 07_vision_language_and_speech/05_translator_text_and_document_translation.py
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
from azure.core.credentials import AzureKeyCredential

# ── SDK Translator ──────────────────────────────────────────────
from azure.ai.translation.text import TextTranslationClient            # dịch text (đồng bộ)
from azure.ai.translation.document import DocumentTranslationClient     # dịch document (async qua blob)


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
    cfg = require_env("TRANSLATOR_ENDPOINT", "TRANSLATOR_API_KEY", "TRANSLATOR_REGION")

    client = TextTranslationClient(
        endpoint=cfg["TRANSLATOR_ENDPOINT"],
        credential=AzureKeyCredential(cfg["TRANSLATOR_API_KEY"]),
        region=cfg["TRANSLATOR_REGION"],       # region bắt buộc với key đa vùng
    )
    # ── Alternative KEYLESS (Entra ID, khuyến nghị production) — thay cho AzureKeyCredential ──
    #   from azure.identity import DefaultAzureCredential
    #   client = TextTranslationClient(
    #       endpoint=cfg["TRANSLATOR_ENDPOINT"],
    #       credential=DefaultAzureCredential(),
    #       region=cfg["TRANSLATOR_REGION"],   # vẫn cần region khi dùng token Entra ID
    #   )
    #   (keyless chạy được khi principal có đúng RBAC data-plane role cho service này —
    #    vd Cognitive Services User trên resource Translator; xem lab 00/04)

    # Dịch 1 câu sang NHIỀU ngôn ngữ đích cùng lúc (text = đồng bộ, trả ngay)
    result = client.translate(body=["Xin chào, hôm nay bạn thế nào?"], to_language=["en", "ja"])
    for item in result:
        print(f"Phát hiện ngôn ngữ nguồn: {item.detected_language.language}")
        for translation in item.translations:
            # SDK 2.0.0 (API 2026-06-06): mã ngôn ngữ đích nằm ở '.language' (bản 1.x cũ dùng '.to').
            print(f"  -> {translation.language}: {translation.text}")

    # Dịch DOCUMENT (hàng loạt, giữ định dạng) — chạy khi có đủ SAS URL nguồn/đích.
    translate_documents()


def translate_documents() -> None:
    """Dịch cả container tài liệu từ blob NGUỒN -> blob ĐÍCH (async/long-running).

    Khác dịch text: đọc file trong blob (giữ layout), là tác vụ chờ lâu -> begin_translation().result().
    Cần endpoint Document Translation riêng (dạng https://<name>.cognitiveservices.azure.com/)
    và 2 SAS URL container (nguồn có quyền đọc/list, đích có quyền ghi/list).
    """
    config = {name: os.getenv(name) for name in (
        "TRANSLATOR_DOCUMENT_ENDPOINT",
        "DOC_TRANSLATION_SOURCE_SAS_URL",   # SAS container chứa file nguồn
        "DOC_TRANSLATION_TARGET_SAS_URL",   # SAS container ghi file đã dịch
        "DOC_TRANSLATION_TARGET_LANGUAGE",  # mã ngôn ngữ đích, vd 'en'
    )}
    if not all(config.values()):
        print("\n(bỏ qua document translation: cần TRANSLATOR_DOCUMENT_ENDPOINT + 2 SAS URL + target language)")
        return

    document_client = DocumentTranslationClient(
        endpoint=config["TRANSLATOR_DOCUMENT_ENDPOINT"],
        credential=AzureKeyCredential(os.environ["TRANSLATOR_API_KEY"]),
    )
    poller = document_client.begin_translation(
        config["DOC_TRANSLATION_SOURCE_SAS_URL"],
        config["DOC_TRANSLATION_TARGET_SAS_URL"],
        config["DOC_TRANSLATION_TARGET_LANGUAGE"],
    )
    print("\nDocument translation đang chạy (chờ xong)...")
    for document_status in poller.result():   # mỗi file 1 trạng thái
        if document_status.status == "Succeeded":
            print(f"  OK: {document_status.source_document_url} -> {document_status.translated_document_url}")
        else:
            print(f"  LỖI ({document_status.status}): {document_status.error.message if document_status.error else '?'}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/05_translator_text_and_document_translation.py
# Phát hiện ngôn ngữ nguồn: vi
#   -> en: Hello, how are you today?
#   -> ja: こんにちは、今日はお元気ですか?
#
# (bỏ qua document translation: cần TRANSLATOR_DOCUMENT_ENDPOINT + 2 SAS URL + target language)
#
# ── Đọc output ──
# - Không truyền from_language nên service tự đoán nguồn: 'vi'. Một lần gọi trả về mỗi ngôn ngữ đích một bản dịch.
# - Dòng '(bỏ qua ...)' hiện khi thiếu 1 trong 4 biến của document translation.
# - Nếu đủ biến, thay dòng đó bằng: 'Document translation đang chạy (chờ xong)...' rồi mỗi file một dòng '  OK: <url nguồn> -> <url đích>' hoặc '  LỖI (Failed): ...'.
# - Dịch text trả ngay. Dịch document là tác vụ dài: phải chờ và kết quả nằm trong blob đích.
