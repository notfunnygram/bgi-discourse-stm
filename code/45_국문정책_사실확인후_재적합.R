# 45. 국문정책 부록B 사실확인 반영 후 재적합
# 배경: 부록 B-1 점검 중 발행연도 오류 6건(국가기록원·국가물관리위원회·국토연구원 공식
#       출처로 확인)과 BGI 맥락에 맞지 않는 문서 2건(도로교통 그린인프라성능지수 보고서 —
#       실제 내용은 전기차·연비 등 교통부문 탄소감축 정책)을 발견. 전자는 연도 수정, 후자는
#       코퍼스에서 제외(261004 부록 사실확인).
# 입력: 데이터/카테고리분리_국문정책_STM입력.csv (수정 반영 후, 79→77건)
# 출력: 결과/kr_policy_out.rds, kr_policy_final.rds, kr_policy_topic_summary.json
#       (기존 산출물은 결과/_backup_261004_policy_fact_check/에 보관)
# 사양: 25/26번과 완전히 동일(min_termfreq=3, min_docfreq=3, remove_punct=TRUE,
#       remove_symbols=TRUE, K=8, set.seed(42), prevalence~source+s(year), gamma.prior='L1')

suppressPackageStartupMessages({
  library(quanteda)
  library(stm)
  library(jsonlite)
})

BASE <- "PROJECT_ROOT/STM_분석"

backup_dir <- file.path(BASE, "결과/_backup_261004_policy_fact_check")
dir.create(backup_dir, showWarnings = FALSE)
for (f in c("kr_policy_out.rds", "kr_policy_final.rds", "kr_policy_topic_summary.json",
            "kr_policy_searchK.rds", "kr_policy_searchK_diag.csv")) {
  src <- file.path(BASE, "결과", f)
  if (file.exists(src)) file.copy(src, file.path(backup_dir, f), overwrite = TRUE)
}

df <- read.csv(file.path(BASE, "데이터/카테고리분리_국문정책_STM입력.csv"), stringsAsFactors = FALSE)
cat('문서 수(사실확인 반영 후):', nrow(df), '\n')
print(table(df$source))

corp <- corpus(df, docid_field = 'doc_id', text_field = 'doc_text')
toks <- tokens(corp, remove_punct = TRUE, remove_symbols = TRUE)
dfmat <- dfm(toks)
dfmat <- dfm_trim(dfmat, min_termfreq = 3, min_docfreq = 3)
cat('DFM 차원:', dim(dfmat), '\n')

out <- convert(dfmat, to = 'stm')
out$meta <- docvars(corp)[match(rownames(dfmat), docnames(corp)), ]
out$meta$year <- as.numeric(out$meta$year)
out$meta$source <- as.factor(out$meta$source)
saveRDS(out, file.path(BASE, "결과/kr_policy_out.rds"))
cat('전처리 완료, 어휘수:', length(out$vocab), '\n')

K_CHOSEN <- 8
set.seed(42)
mod <- stm(out$documents, out$vocab, K = K_CHOSEN,
           prevalence = ~ source + s(year),
           data = out$meta, init.type = 'Spectral',
           gamma.prior = 'L1')
saveRDS(mod, file.path(BASE, "결과/kr_policy_final.rds"))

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
write_json(topic_summary, file.path(BASE, "결과/kr_policy_topic_summary.json"),
           auto_unbox = TRUE, force = TRUE)
cat('국문정책 사실확인 반영 재적합(K=', K_CHOSEN, ') 완료\n')
