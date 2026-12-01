"""
====================================================================
LAB 06/ADV-09 · Analyzer (built-in / ngôn ngữ / custom) + analyze_text + normalizer + synonym map
               + cặp index_analyzer/search_analyzer (edge n-gram "search-as-you-type")
--------------------------------------------------------------------
Dịch vụ      : Azure AI Search (tự tạo index + synonym map TẠM rồi xoá ở cuối)
Biến .env    : AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_API_KEY (admin key)
SDK tiền nhiệm: Azure Cognitive Search -> Azure AI Search (azure-search-documents 12.x).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/advanced_labs/09_analyzers_normalizers_synonyms.py
Trọng tâm    : Analyzer = char filter -> tokenizer -> token filter; chạy lúc INDEX và lúc QUERY trên field SEARCHABLE.
               - analyzer_name: 1 analyzer cho cả index lẫn query (mặc định standard.lucene). Không đổi được sau khi tạo.
               - index_analyzer_name + search_analyzer_name: PHẢI đặt cặp, không dùng chung với analyzer_name,
                 KHÔNG được là analyzer ngôn ngữ. search_analyzer đổi được trên field có sẵn.
               - normalizer_name: cho field filterable/sortable/facetable (filter KHÔNG đi qua analyzer!).
               - synonym_map_names: tối đa 1 synonym map/field, format 'solr', mở rộng từ lúc QUERY.
               ⚠ Bẫy đề: *.microsoft = lemmatization (chính xác hơn, chậm hơn); *.lucene = stemming (nhanh, thô).
               ⚠ Bẫy đề: muốn tìm KHÔNG DẤU tiếng Việt -> standardasciifolding.lucene hoặc custom + asciifolding.
               ⚠ Bẫy đề: muốn filter không phân biệt hoa/thường -> normalizer 'lowercase', KHÔNG phải analyzer.
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường
import sys                      # thoát khi lỗi cấu hình
import time                     # chờ index cập nhật
import uuid                     # tên tạm

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp .env vào os.environ (tiện cho local dev).
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
# AzureKeyCredential: API key admin (keyless: DefaultAzureCredential + RBAC).
from azure.core.credentials import AzureKeyCredential

# ── SDK Azure AI Search (tiền nhiệm: Azure Cognitive Search) ────
from azure.search.documents import SearchClient                 # upload + truy vấn
from azure.search.documents.indexes import SearchIndexClient    # index, synonym map, analyze_text
from azure.search.documents.indexes.models import (
    SearchIndex, SimpleField, SearchableField, SearchFieldDataType,
    # Thành phần analyzer tuỳ biến
    CustomAnalyzer, EdgeNGramTokenFilterV2, CustomNormalizer,
    LexicalAnalyzerName, LexicalTokenizerName, TokenFilterName, CharFilterName, LexicalNormalizerName,
    # Gọi analyzer trực tiếp để xem token
    AnalyzeTextOptions,
    # Synonym map
    SynonymMap,
)

VIETNAMESE_TEXT = "Điện thoại CHỐNG NƯỚC giá rẻ cho người chạy bộ"
ENGLISH_TEXT = "The runners were running quickly with <b>wireless</b> earbuds, e-mail me@shop.com"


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


def build_index(index_name: str, synonym_map_name: str) -> SearchIndex:
    return SearchIndex(
        name=index_name,
        fields=[
            SimpleField(name="id", type=SearchFieldDataType.STRING, key=True),
            # Mặc định standard.lucene (không bỏ dấu, không stemming).
            SearchableField(name="title_standard"),
            # Bỏ dấu tiếng Việt: "chống nước" == "chong nuoc".
            SearchableField(name="title_folded", analyzer_name=LexicalAnalyzerName.STANDARD_ASCII_FOLDING_LUCENE),
            # Analyzer ngôn ngữ tiếng Anh (Microsoft = lemmatization: ran/running -> run).
            SearchableField(name="description_english", analyzer_name=LexicalAnalyzerName.EN_MICROSOFT,
                            synonym_map_names=[synonym_map_name]),
            # Search-as-you-type: INDEX bằng edge n-gram ("lap","lapt","lapto"...), SEARCH bằng standard.
            SearchableField(name="title_prefix", index_analyzer_name="prefix_analyzer",
                            search_analyzer_name=LexicalAnalyzerName.STANDARD_LUCENE),
            # Filter/facet không phân biệt hoa thường + bỏ dấu nhờ normalizer.
            SimpleField(name="brand", type=SearchFieldDataType.STRING, filterable=True, facetable=True,
                        normalizer_name="lower_fold"),
            SimpleField(name="brand_raw", type=SearchFieldDataType.STRING, filterable=True),
        ],
        analyzers=[
            # Custom: bỏ thẻ HTML -> tách từ standard_v2 -> lowercase -> bỏ dấu.
            CustomAnalyzer(name="html_folding", tokenizer_name=LexicalTokenizerName.STANDARD,
                           char_filters=[CharFilterName.HTML_STRIP],
                           token_filters=[TokenFilterName.LOWERCASE, TokenFilterName.ASCII_FOLDING]),
            CustomAnalyzer(name="prefix_analyzer", tokenizer_name=LexicalTokenizerName.STANDARD,
                           token_filters=[TokenFilterName.LOWERCASE, "edge_2_10"]),
        ],
        token_filters=[EdgeNGramTokenFilterV2(name="edge_2_10", min_gram=2, max_gram=10)],
        normalizers=[CustomNormalizer(name="lower_fold",
                                      token_filters=[TokenFilterName.LOWERCASE, TokenFilterName.ASCII_FOLDING])],
    )


def show_tokens(index_client: SearchIndexClient, index_name: str, label: str, text: str, **analyze_options) -> None:
    """analyze_text: xem CHÍNH XÁC token mà analyzer sinh ra (công cụ debug số 1 khi 'tìm không ra')."""
    try:
        result = index_client.analyze_text(index_name, AnalyzeTextOptions(text=text, **analyze_options))
        print(f"   {label:<32} -> {[token.token for token in result.tokens]}")
    except Exception as error:
        print(f"   {label:<32} -> [LỖI] {str(error)[:150]}")


def wait_until_indexed(search_client: SearchClient, expected_count: int) -> None:
    """Chờ tối đa ~15s cho service index xong document vừa upload."""
    for _ in range(15):
        if search_client.get_document_count() >= expected_count:
            return
        time.sleep(1)


def count_hits(search_client: SearchClient, label: str, **search_options) -> None:
    titles = [document["title_standard"] for document in search_client.search(**search_options)]
    print(f"   {label:<55} -> {len(titles)} hit {titles}")


def main() -> None:
    config = require_env("AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_API_KEY")
    credential = AzureKeyCredential(config["AZURE_SEARCH_API_KEY"])
    suffix = uuid.uuid4().hex[:8]
    index_name, synonym_map_name = f"ai103-adv09-{suffix}", f"ai103-adv09-syn-{suffix}"
    index_client = SearchIndexClient(endpoint=config["AZURE_SEARCH_ENDPOINT"], credential=credential)

    # Synonym map phải tồn tại TRƯỚC khi index tham chiếu tới nó.
    # Dòng "a, b, c" = tương đương 2 chiều; "a => b" = chỉ mở rộng a thành b (1 chiều).
    index_client.create_synonym_map(SynonymMap(name=synonym_map_name, synonyms=[
        "laptop, notebook, ultrabook",
        "earbuds => earbuds, earphones, headphones",
    ]))
    index_client.create_index(build_index(index_name, synonym_map_name))
    print(f"Đã tạo index tạm '{index_name}' + synonym map '{synonym_map_name}'.")
    try:
        # ── 1) So sánh analyzer built-in trên cùng 1 câu ──────────────────────────
        print("\n── Built-in analyzer trên câu tiếng Anh")
        for analyzer in (LexicalAnalyzerName.STANDARD_LUCENE, LexicalAnalyzerName.EN_LUCENE,
                         LexicalAnalyzerName.EN_MICROSOFT, LexicalAnalyzerName.SIMPLE,
                         LexicalAnalyzerName.STOP, LexicalAnalyzerName.WHITESPACE,
                         LexicalAnalyzerName.KEYWORD, LexicalAnalyzerName.PATTERN):
            show_tokens(index_client, index_name, analyzer.value, ENGLISH_TEXT, analyzer_name=analyzer)
        show_tokens(index_client, index_name, "custom html_folding", ENGLISH_TEXT, analyzer_name="html_folding")

        print("\n── Analyzer trên câu tiếng Việt (bỏ dấu hay không?)")
        for analyzer in (LexicalAnalyzerName.STANDARD_LUCENE, LexicalAnalyzerName.VI_MICROSOFT,
                         LexicalAnalyzerName.STANDARD_ASCII_FOLDING_LUCENE):
            show_tokens(index_client, index_name, analyzer.value, VIETNAMESE_TEXT, analyzer_name=analyzer)

        print("\n── Tokenizer + token filter rời (chỉ khi KHÔNG truyền analyzer_name)")
        show_tokens(index_client, index_name, "uax_url_email tokenizer", ENGLISH_TEXT,
                    tokenizer_name=LexicalTokenizerName.UAX_URL_EMAIL)
        show_tokens(index_client, index_name, "prefix_analyzer (edge n-gram)", "Laptop", analyzer_name="prefix_analyzer")
        show_tokens(index_client, index_name, "normalizer lowercase", "SAMSUNG Điện",
                    normalizer_name=LexicalNormalizerName.LOWERCASE)

        # ── 2) Tác động thật lên truy vấn ─────────────────────────────────────────
        search_client = SearchClient(config["AZURE_SEARCH_ENDPOINT"], index_name, credential)
        documents = [
            {"id": "1", "title_standard": "Điện thoại chống nước", "title_folded": "Điện thoại chống nước",
             "description_english": "Rugged phone for runners", "title_prefix": "Waterproof phone",
             "brand": "Samsung", "brand_raw": "Samsung"},
            {"id": "2", "title_standard": "Laptop văn phòng", "title_folded": "Laptop văn phòng",
             "description_english": "Lightweight laptop that ran all day", "title_prefix": "Laptop office",
             "brand": "Dell", "brand_raw": "Dell"},
            {"id": "3", "title_standard": "Tai nghe không dây", "title_folded": "Tai nghe không dây",
             "description_english": "Wireless headphones for the gym", "title_prefix": "Headphones",
             "brand": "Sony", "brand_raw": "Sony"},
        ]
        search_client.upload_documents(documents=documents)
        wait_until_indexed(search_client, len(documents))

        print("\n── Tìm KHÔNG DẤU 'chong nuoc' (khách gõ bàn phím không bộ gõ tiếng Việt)")
        count_hits(search_client, "search_fields=title_standard", search_text="chong nuoc",
                   search_fields=["title_standard"])
        count_hits(search_client, "search_fields=title_folded (asciifolding)", search_text="chong nuoc",
                   search_fields=["title_folded"])

        print("\n── en.microsoft lemmatization: 'run' khớp 'runners'/'ran'")
        count_hits(search_client, "search 'run' trong description_english", search_text="run",
                   search_fields=["description_english"])

        print("\n── Synonym map: khách gõ 'notebook' / 'earbuds'")
        count_hits(search_client, "'notebook' -> laptop (synonym 2 chiều)", search_text="notebook",
                   search_fields=["description_english"])
        count_hits(search_client, "'earbuds' -> headphones (synonym 1 chiều =>)", search_text="earbuds",
                   search_fields=["description_english"])

        print("\n── Edge n-gram: gõ dở 'lapt' vẫn ra (search-as-you-type)")
        count_hits(search_client, "'lapt' trên title_prefix", search_text="lapt", search_fields=["title_prefix"])
        count_hits(search_client, "'lapt' trên title_standard (không ra)", search_text="lapt",
                   search_fields=["title_standard"])

        print("\n── Normalizer cho FILTER: brand eq 'samsung' (chữ thường)")
        count_hits(search_client, "filter brand (có normalizer lower_fold)", search_text="*",
                   filter="brand eq 'samsung'")
        count_hits(search_client, "filter brand_raw (không normalizer -> phân biệt hoa thường)",
                   search_text="*", filter="brand_raw eq 'samsung'")
    finally:
        index_client.delete_index(index_name)
        index_client.delete_synonym_map(synonym_map_name)
        print(f"\nĐã xoá index '{index_name}' và synonym map '{synonym_map_name}'.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")
