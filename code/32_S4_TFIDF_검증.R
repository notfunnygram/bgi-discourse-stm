# 32. S4 — 코퍼스 기반 TF-IDF 검증 (사전등록 프로토콜 §3)
# 대상: 6개 STM 도메인 전체(국문 학술/언론/정책 + 영문 학술/정책/언론) — 사용자 확정(2026-09-28,
# §1.3 원문이 지칭하던 NTIS+PRISM 과제 코퍼스는 이미 v8에서 폐기되어 현재의 실제 분석 코퍼스로 대체).
# 파라미터(§3 원안 그대로 적용): min_df=5, max_df=0.5, n-gram=1~2, TF-IDF(sublinear tf) —
#   quanteda dfm_tfidf(scheme_tf='logcount')가 1+log(tf) 가중치로 sublinear tf에 해당.
# 판정: 대기 중인 18개 키워드 각각이 6개 도메인 중 하나 이상에서 TF-IDF 평균가중치 상위 200위
#   이내(§3 "후보 산출" 기준)에 들면 S4=✔. 한글 키워드는 국문 3개 도메인에서 unigram(이미
#   등록된 복합어) 또는 bigram(형태소분리된 경우, 예: "옥상"+"녹화") 형태로, 영문 키워드는
#   세미콜론으로 구분된 모든 이형태를 영문 3개 도메인에서 동일하게 검사.

library(quanteda)

BASE <- "PROJECT_ROOT/STM_분석"
OUT_DIR <- file.path(BASE, "결과")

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
)

top200_kr <- function(csv_path) {
  df <- read.csv(csv_path, stringsAsFactors = FALSE)
  corp <- corpus(df, docid_field = 'doc_id', text_field = 'doc_text')
  toks <- tokens(corp)  # 이미 Kiwi로 형태소분석·공백분리된 텍스트 그대로 사용
  toks <- tokens_ngrams(toks, n = 1:2, concatenator = '_')
  dfmat <- dfm(toks)
  dfmat <- dfm_trim(dfmat, min_termfreq = 5, min_docfreq = 5)
  dfmat <- dfm_trim(dfmat, max_docfreq = 0.5, docfreq_type = 'prop')
  tfidf <- dfm_tfidf(dfmat, scheme_tf = 'logcount')
  means <- colMeans(tfidf)
  sort(means, decreasing = TRUE)[1:200]
}

top200_en <- function(csv_path) {
  df <- read.csv(csv_path, stringsAsFactors = FALSE)
  corp <- corpus(df, docid_field = 'doc_id', text_field = 'text')
  toks <- tokens(corp, remove_punct = TRUE, remove_numbers = TRUE, remove_symbols = TRUE)
  toks <- tokens_tolower(toks)
  toks <- tokens_compound(toks, pattern = phrase(sapply(EN_COMPOUNDS, paste, collapse = ' ')), concatenator = '_')
  toks <- tokens_remove(toks, stopwords('en'), padding = FALSE)
  toks <- tokens_select(toks, min_nchar = 3)
  toks <- tokens_ngrams(toks, n = 1:2, concatenator = '_')
  dfmat <- dfm(toks)
  dfmat <- dfm_trim(dfmat, min_termfreq = 5, min_docfreq = 5)
  dfmat <- dfm_trim(dfmat, max_docfreq = 0.5, docfreq_type = 'prop')
  tfidf <- dfm_tfidf(dfmat, scheme_tf = 'logcount')
  means <- colMeans(tfidf)
  sort(means, decreasing = TRUE)[1:200]
}

cat('=== 국문학술 top200 계산 중 ===\n')
kr_academic <- top200_kr(file.path(BASE, "데이터/카테고리분리_학술_STM입력.csv"))
cat('=== 국문언론 top200 계산 중 ===\n')
kr_news <- top200_kr(file.path(BASE, "데이터/카테고리분리_언론_STM입력.csv"))
cat('=== 국문정책 top200 계산 중 ===\n')
kr_policy <- top200_kr(file.path(BASE, "데이터/카테고리분리_국문정책_STM입력.csv"))
cat('=== 영문학술 top200 계산 중(79,803건, 시간 소요) ===\n')
en_academic <- top200_en(file.path(BASE, "데이터/카테고리분리_영문학술_STM입력.csv"))
cat('=== 영문정책 top200 계산 중 ===\n')
en_policy <- top200_en(file.path(BASE, "데이터/카테고리분리_영문정책_STM입력.csv"))
cat('=== 영문언론 top200 계산 중 ===\n')
en_news <- top200_en(file.path(BASE, "데이터/카테고리분리_영문언론_STM입력.csv"))

save(kr_academic, kr_news, kr_policy, en_academic, en_policy, en_news,
     file = file.path(OUT_DIR, "s4_top200_전도메인.RData"))

# 도메인별 top200을 CSV로도 저장(수동 검토·감사용)
for (nm in c('kr_academic', 'kr_news', 'kr_policy', 'en_academic', 'en_policy', 'en_news')) {
  v <- get(nm)
  write.csv(data.frame(rank = 1:200, term = names(v), tfidf = as.numeric(v)),
            file.path(OUT_DIR, paste0('s4_top200_', nm, '.csv')), row.names = FALSE)
}
cat('전체 도메인 top200 저장 완료\n')
