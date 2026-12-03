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

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 06_rag_and_foundry_iq_grounding/advanced_labs/09_analyzers_normalizers_synonyms.py
# Đã tạo index tạm 'ai103-adv09-a1b2c3d4' + synonym map 'ai103-adv09-syn-a1b2c3d4'.
#
# ── Built-in analyzer trên câu tiếng Anh
#    standard.lucene                  -> ['the', 'runners', 'were', 'running', 'quickly', 'with', 'b', 'wireless', 'b', 'earbuds', 'e', 'mail', 'me', 'shop.com']
#    en.lucene                        -> ['runner', 'were', 'run', 'quickli', 'b', 'wireless', 'b', 'earbud', 'e', 'mail', 'me', 'shop.com']
#    en.microsoft                     -> ['the', 'runners', 'runner', 'were', 'be', 'running', 'run', 'quickly', 'with', 'b', 'wireless', 'b', 'earbuds', 'earbud', 'e-mail', 'email', 'me', 'shop.com']
#    simple                           -> ['the', 'runners', 'were', 'running', 'quickly', 'with', 'b', 'wireless', 'b', 'earbuds', 'e', 'mail', 'me', 'shop', 'com']
#    stop                             -> ['runners', 'were', 'running', 'quickly', 'b', 'wireless', 'b', 'earbuds', 'e', 'mail', 'me', 'shop', 'com']
#    whitespace                       -> ['The', 'runners', 'were', 'running', 'quickly', 'with', '<b>wireless</b>', 'earbuds,', 'e-mail', 'me@shop.com']
#    keyword                          -> ['The runners were running quickly with <b>wireless</b> earbuds, e-mail me@shop.com']
#    pattern                          -> ['the', 'runners', 'were', 'running', 'quickly', 'with', 'b', 'wireless', 'b', 'earbuds', 'e', 'mail', 'me', 'shop', 'com']
#    custom html_folding              -> ['the', 'runners', 'were', 'running', 'quickly', 'with', 'wireless', 'earbuds', 'e', 'mail', 'me', 'shop.com']
#
# ── Analyzer trên câu tiếng Việt (bỏ dấu hay không?)
#    standard.lucene                  -> ['điện', 'thoại', 'chống', 'nước', 'giá', 'rẻ', 'cho', 'người', 'chạy', 'bộ']
#    vi.microsoft                     -> ['điện', 'thoại', 'chống', 'nước', 'giá', 'rẻ', 'cho', 'người', 'chạy', 'bộ']
#    standardasciifolding.lucene      -> ['dien', 'thoai', 'chong', 'nuoc', 'gia', 're', 'cho', 'nguoi', 'chay', 'bo']
#
# ── Tokenizer + token filter rời (chỉ khi KHÔNG truyền analyzer_name)
#    uax_url_email tokenizer          -> ['The', 'runners', 'were', 'running', 'quickly', 'with', 'b', 'wireless', 'b', 'earbuds', 'e', 'mail', 'me@shop.com']
#    prefix_analyzer (edge n-gram)    -> ['la', 'lap', 'lapt', 'lapto', 'laptop']
#    normalizer lowercase             -> ['samsung điện']
#
# ── Tìm KHÔNG DẤU 'chong nuoc' (khách gõ bàn phím không bộ gõ tiếng Việt)
#    search_fields=title_standard                            -> 0 hit []
#    search_fields=title_folded (asciifolding)               -> 1 hit ['Điện thoại chống nước']
#
# ── en.microsoft lemmatization: 'run' khớp 'runners'/'ran'
#    search 'run' trong description_english                  -> 1 hit ['Laptop văn phòng']
#
# ── Synonym map: khách gõ 'notebook' / 'earbuds'
#    'notebook' -> laptop (synonym 2 chiều)                  -> 1 hit ['Laptop văn phòng']
#    'earbuds' -> headphones (synonym 1 chiều =>)            -> 1 hit ['Tai nghe không dây']
#
# ── Edge n-gram: gõ dở 'lapt' vẫn ra (search-as-you-type)
#    'lapt' trên title_prefix                                -> 1 hit ['Laptop văn phòng']
#    'lapt' trên title_standard (không ra)                   -> 0 hit []
#
# ── Normalizer cho FILTER: brand eq 'samsung' (chữ thường)
#    filter brand (có normalizer lower_fold)                 -> 1 hit ['Điện thoại chống nước']
#    filter brand_raw (không normalizer -> phân biệt hoa thường) -> 0 hit []
#
# Đã xoá index 'ai103-adv09-a1b2c3d4' và synonym map 'ai103-adv09-syn-a1b2c3d4'.
#
# ── Đọc output ──
# - whitespace giữ nguyên hoa thường và dấu phẩy; keyword giữ cả câu thành 1 token; html_folding bỏ thẻ <b>.
# - standard.lucene giữ dấu tiếng Việt nên 'chong nuoc' ra 0 hit; asciifolding bỏ dấu nên ra 1 hit.
# - 'run' chỉ khớp 'ran' (dạng của động từ run). 'runners' về 'runner' (danh từ), thường KHÔNG khớp 'run'. Token của *.microsoft là ước đoán, hãy xem bằng analyze_text.
# - Filter so khớp nguyên chuỗi: có normalizer thì 'samsung' khớp 'Samsung', không có thì 0 hit. Cặp này hay ra đề.
