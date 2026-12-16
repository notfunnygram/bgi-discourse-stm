# 21. [카테고리분리] 영문 정책(5개기관+IPCC) 단독 코퍼스 — 토픽수(K) 탐색
# 입력: STM_분석/데이터/카테고리분리_영문정책_STM입력.csv (19번 스크립트 산출물)
# 출력: STM_분석/결과/en_policy_out.rds, en_policy_searchK.rds, en_policy_searchK_diag.csv
# 988건으로 국문 정책(9건)과 달리 자체 K 탐색이 통계적으로 가능한 규모.

library(quanteda)
library(stm)

BASE <- "PROJECT_ROOT/STM_분석"

df <- read.csv(file.path(BASE, "데이터/카테고리분리_영문정책_STM입력.csv"), stringsAsFactors = FALSE)
cat('문서 수:', nrow(df), '\n')
print(table(df$source))

compounds <- list(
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

corp <- corpus(df, docid_field = 'doc_id', text_field = 'text')
toks <- tokens(corp, remove_punct = TRUE, remove_numbers = TRUE, remove_symbols = TRUE)
toks <- tokens_tolower(toks)
toks <- tokens_compound(toks, pattern = phrase(sapply(compounds, paste, collapse = ' ')), concatenator = '_')
toks <- tokens_remove(toks, stopwords('en'), padding = FALSE)
toks <- tokens_select(toks, min_nchar = 3)

dfmat <- dfm(toks)
dfmat <- dfm_trim(dfmat, min_termfreq = 5, min_docfreq = 5)
dfmat <- dfm_trim(dfmat, max_docfreq = 0.5, docfreq_type = 'prop')
cat('DFM 차원:', dim(dfmat), '\n')

out <- convert(dfmat, to = 'stm')
out$meta <- docvars(corp)[match(rownames(dfmat), docnames(corp)), ]
out$meta$year <- as.numeric(out$meta$year)
out$meta$source <- as.factor(out$meta$source)
saveRDS(out, file.path(BASE, "결과/en_policy_out.rds"))
cat('전처리 완료, 어휘수:', length(out$vocab), '\n')

set.seed(42)
kres <- searchK(out$documents, out$vocab, K = c(8, 12, 16, 20),
                 prevalence = ~ source + s(year),
                 data = out$meta, init.type = 'Spectral')
saveRDS(kres, file.path(BASE, "결과/en_policy_searchK.rds"))

diag <- as.data.frame(lapply(kres$results, unlist))
write.csv(diag, file.path(BASE, "결과/en_policy_searchK_diag.csv"), row.names = FALSE)
print(diag[, c('K', 'exclus', 'semcoh', 'heldout', 'residual')])
cat('영문정책 searchK 완료\n')
