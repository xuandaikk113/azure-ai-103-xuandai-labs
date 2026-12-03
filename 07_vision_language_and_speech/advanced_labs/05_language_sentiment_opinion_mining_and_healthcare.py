"""
====================================================================
LAB 07/ADV-05 · Sentiment: show_opinion_mining False vs True
                + Text Analytics for Health (entity, assertion, relation)
--------------------------------------------------------------------
Dịch vụ       : Azure AI Language - Sentiment analysis + Text Analytics for health
Biến .env     : LANGUAGE_ENDPOINT, LANGUAGE_API_KEY
SDK tiền nhiệm: azure-cognitiveservices-language-textanalytics -> azure-ai-textanalytics 5.4.
Chạy          : uv run 07_vision_language_and_speech/advanced_labs/05_language_sentiment_opinion_mining_and_healthcare.py
====================================================================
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
# azure-core: AzureKeyCredential (API key).
from azure.core.credentials import AzureKeyCredential

# ── SDK Azure AI Language ───────────────────────────────────────
# azure-ai-textanalytics (tiền nhiệm: azure-cognitiveservices-language-textanalytics; Text Analytics
# for Health trước đây là container/preview riêng, nay là 1 hàm LRO trong SDK).
from azure.ai.textanalytics import TextAnalyticsClient

REVIEWS = [
    "The room was spotless but the breakfast was cold and the staff were rude.",
    "Great price. Terrible wifi.",
]
CLINICAL_NOTE = [
    "Patient denies chest pain. Prescribed 100mg ibuprofen twice daily for 5 days. "
    "Mother has a history of diabetes. Possible pneumonia, rule out COVID-19.",
]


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


def main() -> None:
    config = require_env("LANGUAGE_ENDPOINT", "LANGUAGE_API_KEY")
    client = TextAnalyticsClient(config["LANGUAGE_ENDPOINT"], AzureKeyCredential(config["LANGUAGE_API_KEY"]))

    # ── 1) show_opinion_mining ──────────────────────────────────
    # False (mặc định): chỉ có sentiment cấp document + câu (positive/neutral/negative/MIXED)
    #   + confidence_scores. Đủ cho dashboard "bao nhiêu % review tiêu cực".
    # True: thêm mined_opinions cho từng câu = (target 'breakfast' -> assessments 'cold').
    #   Dùng khi cần biết KHÍA CẠNH NÀO bị chê (aspect-based sentiment) để giao đúng bộ phận.
    # ⚠ Bẫy: 'mixed' chỉ xuất hiện ở cấp DOCUMENT (câu có cả khen + chê), không phải cấp target.
    for show_opinion_mining in (False, True):
        print(f"\n== analyze_sentiment(show_opinion_mining={show_opinion_mining}) ==")
        for document in client.analyze_sentiment(REVIEWS, language="en", show_opinion_mining=show_opinion_mining):
            if document.is_error:
                print(f"  lỗi: {document.error.code}")
                continue
            scores = document.confidence_scores
            print(f"  doc: {document.sentiment} (pos={scores.positive:.2f} neu={scores.neutral:.2f} neg={scores.negative:.2f})")
            for sentence in document.sentences:
                print(f"    câu: {sentence.sentiment} | {sentence.text}")
                for opinion in sentence.mined_opinions:   # rỗng khi show_opinion_mining=False
                    assessments = ", ".join(
                        f"'{assessment.text}'({assessment.sentiment}{', PHỦ ĐỊNH' if assessment.is_negated else ''})"
                        for assessment in opinion.assessments
                    )
                    print(f"       target '{opinion.target.text}' -> {opinion.target.sentiment}: {assessments}")

    # ── 2) Text Analytics for Health ────────────────────────────
    # Hàm LRO (begin_...). Trả: entity y khoa (MedicationName, Dosage, Diagnosis, SymptomOrSign...),
    # data_sources (liên kết UMLS/ICD...), relation (DosageOfMedication...), và ASSERTION:
    #   certainty  : positive / positivePossible / neutralPossible / negativePossible / negative
    #                ('denies chest pain' -> negative; 'possible pneumonia' -> positivePossible)
    #   conditionality: hypothetical / conditional
    #   association: subject / other ('Mother has diabetes' -> other = người khác, không phải bệnh nhân)
    # disable_service_logs mặc định = True cho hàm này (dữ liệu y tế).
    # ⚠ Bẫy: health KHÔNG che PII — muốn che bệnh án thì kết hợp PII domain_filter='phi' (lab ADV-04).
    print("\n== begin_analyze_healthcare_entities ==")
    poller = client.begin_analyze_healthcare_entities(CLINICAL_NOTE, language="en", display_name="adv05-health")
    for document in poller.result():
        if document.is_error:
            print(f"  lỗi: {document.error.code} {document.error.message}")
            continue
        for entity in document.entities:
            assertion = entity.assertion
            assertion_text = (
                f" | assertion: certainty={assertion.certainty}, conditionality={assertion.conditionality}, "
                f"association={assertion.association}" if assertion else ""
            )
            print(f"  {entity.text:<14} -> {entity.category}{assertion_text}")
        for relation in document.entity_relations:
            roles = " + ".join(f"{role.name}='{role.entity.text}'" for role in relation.roles)
            print(f"  relation {relation.relation_type}: {roles}")


if __name__ == "__main__":
    # Bắt lỗi để khi học thấy thông báo thân thiện thay vì traceback dài.
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/advanced_labs/05_language_sentiment_opinion_mining_and_healthcare.py
#
# == analyze_sentiment(show_opinion_mining=False) ==
#   doc: negative (pos=0.02 neu=0.01 neg=0.97)
#     câu: negative | The room was spotless but the breakfast was cold and the staff were rude.
#   doc: mixed (pos=0.50 neu=0.00 neg=0.50)
#     câu: positive | Great price.
#     câu: negative | Terrible wifi.
#
# == analyze_sentiment(show_opinion_mining=True) ==
#   doc: negative (pos=0.02 neu=0.01 neg=0.97)
#     câu: negative | The room was spotless but the breakfast was cold and the staff were rude.
#        target 'room' -> positive: 'spotless'(positive)
#        target 'breakfast' -> negative: 'cold'(negative)
#        target 'staff' -> negative: 'rude'(negative)
#   doc: mixed (pos=0.50 neu=0.00 neg=0.50)
#     câu: positive | Great price.
#        target 'price' -> positive: 'Great'(positive)
#     câu: negative | Terrible wifi.
#        target 'wifi' -> negative: 'Terrible'(negative)
#
# == begin_analyze_healthcare_entities ==
#   chest pain     -> SymptomOrSign | assertion: certainty=negative, conditionality=None, association=None
#   100mg          -> Dosage
#   ibuprofen      -> MedicationName
#   twice daily    -> Frequency
#   5 days         -> Time
#   Mother         -> FamilyRelation
#   diabetes       -> Diagnosis | assertion: certainty=None, conditionality=None, association=other
#   pneumonia      -> Diagnosis | assertion: certainty=positivePossible, conditionality=None, association=None
#   COVID-19       -> Diagnosis | assertion: certainty=neutralPossible, conditionality=None, association=None
#   relation DosageOfMedication: Dosage='100mg' + Medication='ibuprofen'
#   relation FrequencyOfMedication: Frequency='twice daily' + Medication='ibuprofen'
#   relation TimeOfMedication: Time='5 days' + Medication='ibuprofen'
#
# ── Đọc output ──
# - False và True cho cùng sentiment. True chỉ thêm dòng target: khách sạn bị chê vì breakfast và staff, được khen về room.
# - 'Great price. Terrible wifi.' có 1 câu khen + 1 câu chê nên cả văn bản là mixed.
# - assertion: certainty=negative là KHÔNG bị; positivePossible là có thể bị; association=other là của người khác (mẹ). None nghĩa là service không gắn nhãn đó.
# - relation nối liều, tần suất và thời gian với thuốc ibuprofen.
