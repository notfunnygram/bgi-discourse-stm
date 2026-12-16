# 44. 영문언론(ProQuest) 중복 문서 제거 후 재적합
# 배경: 부록 A 점검 중 영문언론 도메인에서 제목+본문 앞 300자가 모두 일치하는
#       진짜 중복(신디케이션/재전재) 71개 그룹·158건을 발견(원본 2,389건 중).
#       그룹별로 본문이 가장 긴 1건만 남기고 87건 제거(261003_dedup.py 로직).
#       제거 전 원본은 데이터/_backup_261003_dedup/에 보관.
# 입력: 데이터/카테고리분리_영문언론_STM입력.csv (제거 반영 후, 2,302건)
# 출력: 결과/en_news_out.rds, en_news_final.rds, en_news_topic_summary.json
#       (기존 2,389건 기준 산출물은 결과/_backup_261003_dedup/에 보관)
# 사양: 30/31번 스크립트와 완전히 동일(K=20, set.seed(42), prevalence~s(year),
#       동일 compound 사전·트리밍 기준). K는 중복 제거가 전체의 3.6%에 불과한
#       소폭 변경이므로 searchK 재탐색 없이 기존 K=20을 그대로 유지.

suppressPackageStartupMessages({
  library(quanteda)
  library(stm)
  library(jsonlite)
})

BASE <- "PROJECT_ROOT/STM_분석"

# 기존 산출물 백업
backup_dir <- file.path(BASE, "결과/_backup_261003_dedup")
dir.create(backup_dir, showWarnings = FALSE)
for (f in c("en_news_out.rds", "en_news_final.rds", "en_news_topic_summary.json",
            "en_news_searchK.rds", "en_news_searchK_diag.csv")) {
  src <- file.path(BASE, "결과", f)
  if (file.exists(src)) file.copy(src, file.path(backup_dir, f), overwrite = TRUE)
}

df <- read.csv(file.path(BASE, "데이터/카테고리분리_영문언론_STM입력.csv"), stringsAsFactors = FALSE)
cat('문서 수(중복제거 후):', nrow(df), '\n')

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
saveRDS(out, file.path(BASE, "결과/en_news_out.rds"))
cat('전처리 완료, 어휘수:', length(out$vocab), '\n')

K_CHOSEN <- 20
set.seed(42)
mod <- stm(out$documents, out$vocab, K = K_CHOSEN,
           prevalence = ~ s(year),
           data = out$meta, init.type = 'Spectral')
saveRDS(mod, file.path(BASE, "결과/en_news_final.rds"))

lab <- labelTopics(mod, n = 10)
prop <- colMeans(mod$theta)
topdocs <- findThoughts(mod, texts = out$meta$title, n = 3)

topic_summary <- list()
for (k in 1:K_CHOSEN) {
  topic_summary[[k]] <- list(
    topic = k,
    prob_terms = paste(lab$prob[k, ], collapse = ', '),
    frex_terms = paste(lab$frex[k, ], collapse = ', '),
    mean_prevalence = prop[k],
    top_docs = topdocs$docs[[k]]
  )
}
write_json(topic_summary, file.path(BASE, "결과/en_news_topic_summary.json"),
           auto_unbox = TRUE, force = TRUE)
cat('영문언론 중복제거 재적합(K=', K_CHOSEN, ') 완료\n')
