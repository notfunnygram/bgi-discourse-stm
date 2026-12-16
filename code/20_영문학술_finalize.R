# 20. [카테고리분리] 영문 학술(Scopus+OpenAlex) 단독 코퍼스 — K=20 모델 피팅
# 입력: STM_분석/데이터/카테고리분리_영문학술_STM입력.csv (19번 스크립트 산출물)
# 출력: STM_분석/결과/en_academic_out.rds, en_academic_final.rds, en_academic_topic_summary.json
#
# 08번과 동일하게 searchK 생략, K=20 직접 적용(79,803건 규모에서 K탐색은 시간이 매우
# 오래 걸림 + 국문/기존 통합영문 모델과의 K 비교가능성 유지 목적). 전처리(compound
# 사전·트리밍 기준)도 08번과 완전히 동일하게 재사용 — 정책 988건만 빠진 차이.

library(quanteda)
library(stm)
library(jsonlite)

BASE <- "PROJECT_ROOT/STM_분석"

df <- read.csv(file.path(BASE, "데이터/카테고리분리_영문학술_STM입력.csv"), stringsAsFactors = FALSE)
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
dfmat <- dfm_trim(dfmat, min_termfreq = 10, min_docfreq = 10)
dfmat <- dfm_trim(dfmat, max_docfreq = 0.5, docfreq_type = 'prop')
cat('DFM 차원:', dim(dfmat), '\n')

out <- convert(dfmat, to = 'stm')
out$meta <- docvars(corp)[match(rownames(dfmat), docnames(corp)), ]
out$meta$year <- as.numeric(out$meta$year)
out$meta$source <- as.factor(out$meta$source)
saveRDS(out, file.path(BASE, "결과/en_academic_out.rds"))
cat('전처리 완료, 어휘수:', length(out$vocab), '\n')

set.seed(42)
t0 <- Sys.time()
mod <- stm(out$documents, out$vocab, K = 20,
           prevalence = ~ source + s(year),
           data = out$meta, init.type = 'Spectral',
           max.em.its = 75)
cat('학습 소요시간(분):', as.numeric(difftime(Sys.time(), t0, units = 'mins')), '\n')
saveRDS(mod, file.path(BASE, "결과/en_academic_final.rds"))

lab <- labelTopics(mod, n = 10)
prop <- colMeans(mod$theta)
topdocs <- findThoughts(mod, texts = out$meta$title, n = 3)

topic_summary <- list()
for (k in 1:20) {
  topic_summary[[k]] <- list(
    topic = k,
    prob_terms = paste(lab$prob[k, ], collapse = ', '),
    frex_terms = paste(lab$frex[k, ], collapse = ', '),
    mean_prevalence = prop[k],
    top_docs = topdocs$docs[[k]]
  )
}
write_json(topic_summary, file.path(BASE, "결과/en_academic_topic_summary.json"),
           auto_unbox = TRUE, force = TRUE)
cat('영문학술 최종모델(K=20) 완료\n')
