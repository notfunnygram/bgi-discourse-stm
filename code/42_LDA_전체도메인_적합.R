# 42. 6개 도메인 LDA 기준모델 적합 + STM 구조 민감도 비교
# 배경: 제3장 제1절은 "예비분석 단계에서 LDA를 공변량 없는 기준 모델로 병행
#       적용"했다고 서술하지만, 실제로는 어느 스크립트에서도 LDA가 실행된 적이
#       없었다(코드파일 및 엑셀자료/R/03_lda_baseline.R은 "스켈레톤 — 실행 검증
#       안 함" 주석이 달린 미실행 골격 코드였음). 이 스크립트가 그 공백을 메운다.
# 방법: 각 도메인의 최종 STM과 동일한 K, 동일한 문서-단어 행렬(해당 도메인의
#       결과/*_out.rds)을 사용해 topicmodels::LDA(method="Gibbs")로 적합한다.
#       하이퍼파라미터는 (구) 03_lda_baseline.R 스켈레톤에 명시된 사양을 그대로
#       따른다: alpha=50/K, delta(=beta)=0.1, iter=2000, burnin=500, seed=2025.
# 출력: 결과/lda_{domain}.rds (6개), 결과/lda_stm_structure_comparison.rds
#       (도메인별 LDA-STM 토픽 상관행렬에서 STM 토픽별 최댓값 벡터)
# 소요시간(참고, M-series Mac 1코어 기준): kr_policy(N=79) 25초, news(N=537) 12초,
#   academic(N=1536) 22초, en_policy(N=981) 636초, en_news(N=2389) 25초,
#   en_academic(N=79,803) 약 2~3시간.

suppressPackageStartupMessages({
  library(topicmodels)
  library(slam)
  library(tm)
})

BASE <- "PROJECT_ROOT/STM_분석/결과"

stm_to_dtm <- function(stm_out) {
  docs <- stm_out$documents
  vocab <- stm_out$vocab
  i_list <- integer(0); j_list <- integer(0); v_list <- integer(0)
  for (d in seq_along(docs)) {
    m <- docs[[d]]
    i_list <- c(i_list, rep(d, ncol(m)))
    j_list <- c(j_list, m[1, ])
    v_list <- c(v_list, m[2, ])
  }
  triplet <- slam::simple_triplet_matrix(i = i_list, j = j_list, v = v_list,
                                          nrow = length(docs), ncol = length(vocab),
                                          dimnames = list(as.character(seq_along(docs)), vocab))
  tm::as.DocumentTermMatrix(triplet, weighting = tm::weightTf)
}

fit_lda <- function(domain_name, outfile, k, seed = 2025, iter = 2000, burnin = 500) {
  stm_out <- readRDS(outfile)
  dtm <- stm_to_dtm(stm_out)
  t0 <- Sys.time()
  control <- list(alpha = 50 / k, delta = 0.1, iter = iter, burnin = burnin, seed = seed, verbose = 0)
  fit <- topicmodels::LDA(dtm, k = k, method = "Gibbs", control = control)
  cat(domain_name, "done in", round(as.numeric(difftime(Sys.time(), t0, units = "secs")), 1),
      "sec | N=", nrow(dtm), "K=", k, "\n")
  saveRDS(fit, file.path(BASE, paste0("lda_", domain_name, ".rds")))
  fit
}

domains <- list(
  academic  = list(out = file.path(BASE, "academic_out.rds"),  k = 15),
  news      = list(out = file.path(BASE, "news_out.rds"),      k = 16),
  kr_policy = list(out = file.path(BASE, "kr_policy_out.rds"), k = 8),
  en_policy = list(out = file.path(BASE, "en_policy_out.rds"), k = 20),
  en_news   = list(out = file.path(BASE, "en_news_out.rds"),   k = 20),
  en_academic = list(out = file.path(BASE, "en_academic_out.rds"), k = 20)
)

for (name in names(domains)) {
  d <- domains[[name]]
  outfile <- file.path(BASE, paste0("lda_", name, ".rds"))
  if (file.exists(outfile)) {
    cat(name, "already fitted, skipping\n")
    next
  }
  fit_lda(name, d$out, k = d$k)
}

# --- STM과의 토픽 구조 상관 비교 (문서-토픽 분포 간 Spearman 상관) ---
cat("\n=== LDA vs STM 구조 비교 ===\n")
stm_files <- list(
  academic = "academic_final.rds", news = "news_final.rds",
  kr_policy = "kr_policy_final.rds", en_policy = "en_policy_final.rds",
  en_news = "en_news_final.rds", en_academic = "en_academic_final.rds"
)
results <- list()
for (name in names(stm_files)) {
  stm_mod <- readRDS(file.path(BASE, stm_files[[name]]))
  lda_mod <- readRDS(file.path(BASE, paste0("lda_", name, ".rds")))
  stm_theta <- stm_mod$theta
  lda_gamma <- topicmodels::posterior(lda_mod)$topics
  if (nrow(stm_theta) != nrow(lda_gamma)) next
  corr <- cor(lda_gamma, stm_theta, method = "spearman")
  best <- apply(corr, 2, max)
  cat(sprintf("%s: N=%d, mean=%.3f, median=%.3f, min=%.3f, max=%.3f\n",
              name, nrow(stm_theta), mean(best), median(best), min(best), max(best)))
  results[[name]] <- best
}
saveRDS(results, file.path(BASE, "lda_stm_structure_comparison.rds"))
