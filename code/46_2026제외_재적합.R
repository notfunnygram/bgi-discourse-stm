# 46. 발행연도 2026 문서 제외 후 영문 학술·영문 정책 STM 재적합
# 배경: 연구 범위(포함 기준)는 2000.1~2025.12인데 영문 정책 23건, 영문 학술 2건이 발행연도 2026으로
#       들어 있었음(2026-11-04 확인, 사용자 결정으로 제외). 국문 3개 도메인과 영문 언론은 2026 문서 없음.
# 사양: 20_영문학술_finalize.R / 21_영문정책_searchK.R / 22·40_영문정책 재적합과 동일 전처리·모형
#       (영문 학술 K=20, max.em.its=75, trim 10/10; 영문 정책 K=20, trim 5/5; prevalence~source+s(year),
#        init=Spectral, set.seed(42)). 다른 점은 year>=2026 행 제외뿐.
# 사용: Rscript 46_2026제외_재적합.R en_policy | en_academic
# 출력: 결과_2026제외/{domain}_out.rds, {domain}_final.rds, {domain}_topic_summary.json
#       (기존 결과/ 폴더는 건드리지 않음)

library(quanteda)
library(stm)
library(jsonlite)

args <- commandArgs(trailingOnly = TRUE)
dom <- args[1]
stopifnot(dom %in% c("en_policy", "en_academic"))

BASE <- "PROJECT_ROOT/STM_분석"
STAGE <- file.path(BASE, "결과_2026제외")
dir.create(STAGE, showWarnings = FALSE)

cfg <- switch(dom,
  en_policy   = list(csv = "카테고리분리_영문정책_STM입력.csv", trim = 5,  max_em = NULL, n_expect = 958),
  en_academic = list(csv = "카테고리분리_영문학술_STM입력.csv", trim = 10, max_em = 75,   n_expect = 79801))

df <- read.csv(file.path(BASE, "데이터", cfg$csv), stringsAsFactors = FALSE)
cat("원본 문서 수:", nrow(df), "\n")
drop <- !is.na(df$year) & as.numeric(df$year) >= 2026
cat("제외(year>=2026):", sum(drop), "\n")
print(table(df$source[drop]))
df <- df[!drop, ]
stopifnot(nrow(df) == cfg$n_expect)
cat("분석 문서 수:", nrow(df), "  연도범위:", range(as.numeric(df$year), na.rm = TRUE), "\n")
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

corp <- corpus(df, docid_field = "doc_id", text_field = "text")
toks <- tokens(corp, remove_punct = TRUE, remove_numbers = TRUE, remove_symbols = TRUE)
toks <- tokens_tolower(toks)
toks <- tokens_compound(toks, pattern = phrase(sapply(compounds, paste, collapse = " ")), concatenator = "_")
toks <- tokens_remove(toks, stopwords("en"), padding = FALSE)
toks <- tokens_select(toks, min_nchar = 3)

dfmat <- dfm(toks)
dfmat <- dfm_trim(dfmat, min_termfreq = cfg$trim, min_docfreq = cfg$trim)
dfmat <- dfm_trim(dfmat, max_docfreq = 0.5, docfreq_type = "prop")
cat("DFM 차원:", dim(dfmat), "\n")

out <- convert(dfmat, to = "stm")
out$meta <- docvars(corp)[match(rownames(dfmat), docnames(corp)), ]
out$meta$year <- as.numeric(out$meta$year)
out$meta$source <- as.factor(out$meta$source)
saveRDS(out, file.path(STAGE, paste0(dom, "_out.rds")))
cat("전처리 완료, 문서수:", length(out$documents), " 어휘수:", length(out$vocab), "\n")

set.seed(42)
t0 <- Sys.time()
args_stm <- list(out$documents, out$vocab, K = 20, prevalence = ~ source + s(year),
                 data = out$meta, init.type = "Spectral")
if (!is.null(cfg$max_em)) args_stm$max.em.its <- cfg$max_em
mod <- do.call(stm, args_stm)
cat("학습 소요시간(분):", as.numeric(difftime(Sys.time(), t0, units = "mins")), "\n")
saveRDS(mod, file.path(STAGE, paste0(dom, "_final.rds")))

lab <- labelTopics(mod, n = 10)
prop <- colMeans(mod$theta)
topdocs <- findThoughts(mod, texts = out$meta$title, n = 3)
topic_summary <- list()
for (k in 1:20) {
  topic_summary[[k]] <- list(topic = k,
    prob_terms = paste(lab$prob[k, ], collapse = ", "),
    frex_terms = paste(lab$frex[k, ], collapse = ", "),
    mean_prevalence = prop[k], top_docs = topdocs$docs[[k]])
}
write_json(topic_summary, file.path(STAGE, paste0(dom, "_topic_summary.json")), auto_unbox = TRUE, force = TRUE)
cat(dom, "재적합 완료. 수렴:", mod$convergence$converged, " EM iterations:", mod$convergence$its, "\n")
