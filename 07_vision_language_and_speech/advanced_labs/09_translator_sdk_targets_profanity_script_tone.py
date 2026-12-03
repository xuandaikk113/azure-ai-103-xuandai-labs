"""
====================================================================
LAB 07/ADV-09 · Translator SDK 2.0 (API 2026-06-06): TranslateInputItem + TranslationTarget
                -> language/script, text_type Plain/Html, profanity_action × profanity_marker,
                   deployment_name (NMT 'general' / LLM / custom), allow_fallback, tone, gender
                + transliterate + get_supported_languages(scope)
--------------------------------------------------------------------
Dịch vụ       : Azure AI Translator - Text translation
Biến .env     : TRANSLATOR_ENDPOINT, TRANSLATOR_API_KEY, TRANSLATOR_REGION
                (tuỳ chọn) TRANSLATOR_LLM_DEPLOYMENT  — tên deployment LLM (vd gpt-4o-mini) gắn với Translator
                (tuỳ chọn) TRANSLATOR_CUSTOM_CATEGORY_ID — category id của model Custom Translator
SDK tiền nhiệm: azure-ai-translation-text 1.x (API v3.0, translate(to_language=..., profanity_action=...,
                include_alignment=...)) -> 2.0 (API 2026-06-06, cấu hình theo TỪNG target).
Chạy          : uv run 07_vision_language_and_speech/advanced_labs/09_translator_sdk_targets_profanity_script_tone.py
====================================================================
⚠ SDK FACT (2.0.0): - kết quả dùng translation.language (KHÔNG còn translation.to như 1.x);
  - KHÔNG còn include_alignment / include_sentence_length / suggested_from / category ở SDK,
    và không có dictionary lookup / break sentence -> các tham số v3.0 này xem lab ADV-10 (REST v3.0).
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường
import sys                      # thoát chương trình khi thiếu cấu hình

# Windows: console mặc định cp1252 không in được tiếng Việt -> ép stdout sang UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp file .env vào os.environ.
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
# azure-core: AzureKeyCredential (API key) + HttpResponseError (lỗi HTTP).
from azure.core.credentials import AzureKeyCredential
from azure.core.exceptions import HttpResponseError

# ── SDK Translator text ─────────────────────────────────────────
# azure-ai-translation-text 2.0 (tiền nhiệm: gọi REST v3.0 tay / SDK 1.x; trước nữa là Bing Translator API v2).
from azure.ai.translation.text import TextTranslationClient
# Models: TranslateInputItem (1 đoạn input + nhiều target), TranslationTarget (cấu hình từng ngôn ngữ đích),
# enum TextType (Plain/Html), ProfanityAction (NoAction/Marked/Deleted), ProfanityMarker (Asterisk/Tag),
# TranslationTone (neutral/formal/informal), TranslationGender (neutral/male/female).
from azure.ai.translation.text.models import (
    TranslateInputItem,
    TranslationTarget,
    TextType,
    ProfanityAction,
    ProfanityMarker,
    TranslationTone,
    TranslationGender,
)

# Câu có từ tục để thấy profanity xử lý thế nào (từ 'damn' đủ để service đánh dấu).
PROFANE_TEXT = "This is a damn good idea."


def require_env(*names: str) -> dict:
    """Nạp .env rồi đọc các biến BẮT BUỘC; thiếu biến nào thì báo rõ và thoát."""
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        (values.__setitem__(name, value) if value else missing.append(name))
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


def translate_and_print(client: TextTranslationClient, label: str, input_items: list) -> None:
    """Gọi translate với list TranslateInputItem rồi in từng bản dịch."""
    print(f"\n-- {label}")
    try:
        for item in client.translate(body=input_items):
            if item.detected_language:   # chỉ có khi KHÔNG truyền language nguồn (auto-detect)
                print(f"   (auto-detect nguồn: {item.detected_language.language}, score={item.detected_language.score})")
            for translation in item.translations:
                print(f"   -> [{translation.language}] {translation.text}")
    except HttpResponseError as error:
        print(f"   LỖI: {error.message}")


def main() -> None:
    config = require_env("TRANSLATOR_ENDPOINT", "TRANSLATOR_API_KEY", "TRANSLATOR_REGION")
    # region BẮT BUỘC khi dùng key của resource regional/multi-service (header Ocp-Apim-Subscription-Region).
    # Keyless: credential=DefaultAzureCredential() + region + resource_id (SDK báo lỗi nếu thiếu resource_id).
    client = TextTranslationClient(
        endpoint=config["TRANSLATOR_ENDPOINT"],
        credential=AzureKeyCredential(config["TRANSLATOR_API_KEY"]),
        region=config["TRANSLATOR_REGION"],
    )

    # ── 1) Cách gọi ngắn: list[str] + to_language/from_language ──
    # SDK tự đổi sang TranslateInputItem với target mặc định. from_language=None -> auto-detect.
    print("== 1) list[str] + to_language (nhiều đích 1 call) ==")
    for item in client.translate(body=["Xin chào thế giới"], to_language=["en", "ja", "fr"]):
        print(f"   nguồn auto-detect={item.detected_language.language if item.detected_language else '?'}: "
              + " | ".join(f"{translation.language}: {translation.text}" for translation in item.translations))

    # ── 2) profanity_action × profanity_marker ──────────────────
    # NoAction (mặc định): giữ nguyên từ tục.      -> phụ đề phim cho người lớn, dịch tài liệu pháp lý nguyên văn.
    # Marked + Asterisk (marker mặc định): '***'.  -> chat game cho mọi lứa tuổi.
    # Marked + Tag: bọc <profanity>...</profanity> -> app tự hậu xử lý (đổi màu, cho người lớn bấm xem).
    # Deleted: xoá hẳn.                            -> nội dung trẻ em, biển quảng cáo.
    # ⚠ Bẫy: profanity_marker CHỈ có tác dụng khi profanity_action=Marked.
    translate_and_print(client, "2) profanity (mỗi target 1 cấu hình khác nhau, cùng 1 call)", [
        TranslateInputItem(
            text=PROFANE_TEXT,
            language="en",
            targets=[
                TranslationTarget(language="de", profanity_action=ProfanityAction.NO_ACTION),
                TranslationTarget(language="de", profanity_action=ProfanityAction.MARKED,
                                  profanity_marker=ProfanityMarker.ASTERISK),
                TranslationTarget(language="de", profanity_action=ProfanityAction.MARKED,
                                  profanity_marker=ProfanityMarker.TAG),
                TranslationTarget(language="de", profanity_action=ProfanityAction.DELETED),
            ],
        )
    ])

    # ── 3) text_type Plain vs Html ──────────────────────────────
    # Plain (mặc định): coi '<b>' là chữ -> có thể dịch/hỏng tag.
    # Html: giữ nguyên tag, chỉ dịch nội dung; class="notranslate" -> đoạn đó KHÔNG dịch (tên sản phẩm, code).
    html_text = '<p>Buy the <span class="notranslate">Contoso Surface</span> today and <b>save 20%</b>.</p>'
    for text_type in (TextType.PLAIN, TextType.HTML):
        translate_and_print(client, f"3) text_type={text_type.value}", [
            TranslateInputItem(text=html_text, language="en", text_type=text_type,
                               targets=[TranslationTarget(language="vi")]),
        ])

    # ── 4) script: dịch + chuyển hệ chữ trong 1 bước ────────────
    # TranslationTarget.script (toScript cũ): dịch sang tiếng Nhật nhưng hiển thị bằng chữ Latinh (romaji)
    # cho người học chưa đọc được Kanji. TranslateInputItem.script (fromScript cũ): input viết bằng hệ chữ
    # khác thường lệ (vd tiếng Hindi gõ bằng chữ Latinh).
    translate_and_print(client, "4) script đích = Latn", [
        TranslateInputItem(text="Good morning, how are you?", language="en", targets=[
            TranslationTarget(language="ja"),
            TranslationTarget(language="ja", script="Latn"),
        ]),
    ])

    # ── 5) transliterate: CHỈ đổi hệ chữ, KHÔNG dịch nghĩa ─────
    # language + from_script + to_script đều BẮT BUỘC. Tình huống: in tên khách Nhật lên vé máy bay (Latinh).
    print("\n== 5) transliterate ja Jpan -> Latn ==")
    for transliterated in client.transliterate(body=["こんにちは", "東京"], language="ja", from_script="Jpan", to_script="Latn"):
        print(f"   {transliterated.text} (script={transliterated.script})")

    # ── 6) deployment_name / allow_fallback / tone / gender ─────
    # deployment_name: 'general' (mặc định = NMT chuẩn) | '<tên deployment LLM>' (gpt-4o/gpt-4o-mini gắn vào
    #   Translator) | '<category id Custom Translator>' (model NMT tự train theo ngành).
    # allow_fallback: True (mặc định) -> custom/LLM không có/lỗi thì rơi về hệ thống chung;
    #   False -> CHỈ dùng hệ thống chỉ định, không có thì lỗi 400 (dịch y khoa/pháp lý cần đúng thuật ngữ).
    # tone (formal/informal/neutral) + gender (male/female/neutral): CHỈ áp dụng khi dịch bằng LLM.
    #   vd thư gửi khách hàng Nhật -> formal; app chat bạn bè -> informal; người nói là nữ -> gender=female.
    llm_deployment = os.getenv("TRANSLATOR_LLM_DEPLOYMENT")
    custom_category = os.getenv("TRANSLATOR_CUSTOM_CATEGORY_ID")
    targets = [TranslationTarget(language="ja", deployment_name="general")]
    if llm_deployment:
        targets += [
            TranslationTarget(language="ja", deployment_name=llm_deployment, tone=TranslationTone.FORMAL,
                              gender=TranslationGender.FEMALE),
            TranslationTarget(language="ja", deployment_name=llm_deployment, tone=TranslationTone.INFORMAL),
        ]
    if custom_category:
        targets.append(TranslationTarget(language="ja", deployment_name=custom_category, allow_fallback=False))
    translate_and_print(client, "6) NMT general vs LLM (tone/gender) vs Custom Translator (allow_fallback=False)", [
        TranslateInputItem(text="I am happy to help you with your order.", language="en", targets=targets),
    ])
    if not (llm_deployment or custom_category):
        print("   (đặt TRANSLATOR_LLM_DEPLOYMENT / TRANSLATOR_CUSTOM_CATEGORY_ID để so sánh thêm LLM/custom)")

    # ── 7) get_supported_languages(scope) ───────────────────────
    # scope: 'translation' | 'transliteration' | 'models' (danh sách LLM) — ghép bằng dấu phẩy.
    # Không cần key (endpoint công khai). accept_language: ngôn ngữ hiển thị tên ngôn ngữ.
    supported = client.get_supported_languages(scope="translation,transliteration", accept_language="vi")
    print(f"\n== 7) Hỗ trợ: {len(supported.translation or {})} ngôn ngữ dịch, "
          f"{len(supported.transliteration or {})} ngôn ngữ chuyển chữ; 'vi' tên hiển thị = "
          f"{supported.translation['vi'].name if supported.translation and 'vi' in supported.translation else '?'}")


if __name__ == "__main__":
    # Bắt lỗi để khi học thấy thông báo thân thiện thay vì traceback dài.
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/advanced_labs/09_translator_sdk_targets_profanity_script_tone.py
# == 1) list[str] + to_language (nhiều đích 1 call) ==
#    nguồn auto-detect=vi: en: Hello world | ja: こんにちは世界 | fr: Bonjour le monde
#
# -- 2) profanity (mỗi target 1 cấu hình khác nhau, cùng 1 call)
#    -> [de] Das ist eine verdammt gute Idee.
#    -> [de] Das ist eine *** gute Idee.
#    -> [de] Das ist eine <profanity>verdammt</profanity> gute Idee.
#    -> [de] Das ist eine gute Idee.
#
# -- 3) text_type=Plain
#    -> [vi] <p>Mua <span class="không dịch">Bề mặt Contoso</span> hôm nay và <b>tiết kiệm 20%</b>.</p>
#
# -- 3) text_type=Html
#    -> [vi] <p>Mua <span class="notranslate">Contoso Surface</span> ngay hôm nay và <b>tiết kiệm 20%</b>.</p>
#
# -- 4) script đích = Latn
#    -> [ja] おはようございます、お元気ですか？
#    -> [ja] Ohayō gozaimasu, ogenki desu ka?
#
# == 5) transliterate ja Jpan -> Latn ==
#    konnichiwa (script=Latn)
#    tōkyō (script=Latn)
#
# -- 6) NMT general vs LLM (tone/gender) vs Custom Translator (allow_fallback=False)
#    -> [ja] ご注文のお手伝いをさせていただきます。
#    (đặt TRANSLATOR_LLM_DEPLOYMENT / TRANSLATOR_CUSTOM_CATEGORY_ID để so sánh thêm LLM/custom)
#
# == 7) Hỗ trợ: 137 ngôn ngữ dịch, 42 ngôn ngữ chuyển chữ; 'vi' tên hiển thị = Tiếng Việt
#
# ── Đọc output ──
# - Mục 2: thứ tự dòng = thứ tự targets: NoAction, Marked+Asterisk, Marked+Tag, Deleted. Service có thể không coi "damn" là từ tục; khi đó cả 4 dòng giống nhau.
# - Mục 3: Plain coi thẻ HTML như chữ nên có thể làm hỏng; Html giữ thẻ và giữ nguyên đoạn class="notranslate".
# - Mục 4 dịch RỒI đổi chữ; mục 5 chỉ đổi chữ, không dịch nghĩa.
# - Mục 6 có LLM: thêm 2 dòng [ja] (formal, informal). Số ngôn ngữ ở mục 7 thay đổi theo thời gian.
