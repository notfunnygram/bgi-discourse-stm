# 52. 그림 4-1(TF-IDF 워드클라우드) 갱신용: 발행연도 2026 문서를 제외한 영문 정책·영문 학술 코퍼스의 TF-IDF 상위 200
# 사양은 32번 스크립트의 top200_en과 동일(min_termfreq=5, min_docfreq=5, max_docfreq=0.5, n=1:2, dfm_tfidf logcount).
# 사용: Rscript 52_워드클라우드용_top200_2026제외.R en_policy | en_academic
# 출력: 결과_2026제외/s3_top200_current_<domain>.csv (rank, term, tfidf)
suppressMessages(library(quanteda))
dom <- commandArgs(trailingOnly = TRUE)[1]
BASE <- "PROJECT_ROOT/STM_분석"
csv <- c(en_policy = "카테고리분리_영문정책_STM입력.csv", en_academic = "카테고리분리_영문학술_STM입력.csv")[[dom]]
n_expect <- c(en_policy = 958, en_academic = 79801)[[dom]]
EN_COMPOUNDS <- list(
  c("nature", "based", "solution"), c("nature", "based", "solutions"),
  c("green", "infrastructure"), c("blue", "infrastructure"),
  c("blue", "green", "infrastructure"), c("low", "impact", "development"),
  c("sponge", "city"), c("sponge", "cities"),
  c("permeable", "pavement"), c("impervious", "surface"), c("impervious", "surfaces"),
  c("ecosystem", "service"), c("ecosystem", "services"),
  c("sustainable", "urban", "drainage"), c("best", "management", "practice"),
  c("best", "management", "practices"), c("water", "sensitive", "urban", "design"),
  c("integrated", "urban", "water", "management"), c("ecological", "infrastructure"),
  c("urban", "heat", "island"), c("blue", "carbon"), c("urban", "forest"),
  c("climate", "change"), c("climate", "crisis"), c("greenhouse", "gas"),
  c("nonpoint", "source", "pollution"), c("stormwater", "runoff"),
  c("rainfall", "runoff"), c("retention", "basin"), c("watershed", "management"),
  c("water", "quality"), c("water", "management"), c("water", "resource")
)   # 32번·46번 스크립트와 동일한 복합어 목록
df <- read.csv(file.path(BASE, "데이터", csv), stringsAsFactors = FALSE)
df <- df[is.na(df$year) | as.numeric(df$year) < 2026, ]
stopifnot(nrow(df) == n_expect)
corp <- corpus(df, docid_field = "doc_id", text_field = "text")
toks <- tokens(corp, remove_punct = TRUE, remove_numbers = TRUE, remove_symbols = TRUE)
toks <- tokens_tolower(toks)
toks <- tokens_compound(toks, pattern = phrase(sapply(EN_COMPOUNDS, paste, collapse = " ")), concatenator = "_")
toks <- tokens_remove(toks, stopwords("en"), padding = FALSE)
toks <- tokens_select(toks, min_nchar = 3)
toks <- tokens_ngrams(toks, n = 1:2, concatenator = "_")
dfmat <- dfm(toks)
dfmat <- dfm_trim(dfmat, min_termfreq = 5, min_docfreq = 5)
dfmat <- dfm_trim(dfmat, max_docfreq = 0.5, docfreq_type = "prop")
tf <- dfm_tfidf(dfmat, scheme_tf = "logcount")
m <- sort(colMeans(tf), decreasing = TRUE)[1:200]
write.csv(data.frame(rank = 1:200, term = names(m), tfidf = as.numeric(m)),
          file.path(BASE, "결과_2026제외", paste0("s3_top200_current_", dom, ".csv")), row.names = FALSE)
cat(dom, "top200 저장 완료, 문서", nrow(df), "\n")
