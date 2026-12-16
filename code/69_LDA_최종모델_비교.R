# 69. LDA–STM 구조 비교(삼각검증용) — 최종 모델 기준 (2026-11-25)
# 국문 정책(최종 63건)·영문 정책(2026 제외 958건)은 42번과 같은 사양으로 LDA를 다시 적합한다
# (alpha=50/K, delta=0.1, Gibbs iter 2000, burnin 500, seed 2025). 나머지 4개 도메인은 42번 LDA를 그대로 쓰되,
# 영문 학술은 LDA 적합 당시와 같은 문서 집합인 결과/en_academic_final.rds(2026 제외 모델과 토픽 코사인 1.000)와 비교.
# 지표: STM 토픽별로 LDA 토픽들과의 문서 수준 Spearman 상관 중 최댓값. 논문 토픽 번호·A/M/I/O 코드를 함께 기록.
suppressPackageStartupMessages({ library(topicmodels); library(slam); library(tm); library(data.table) })
BASE <- "PROJECT_ROOT/STM_분석"
src <- readLines(file.path(BASE, "코드/42_LDA_전체도메인_적합.R")); eval(parse(text = src[grep("^stm_to_dtm", src):(grep("^fit_lda", src) - 1)]))
fitL <- function(o, k) LDA(stm_to_dtm(o), k = k, method = "Gibbs", control = list(alpha = 50 / k, delta = 0.1, iter = 2000, burnin = 500, seed = 2025, verbose = 0))
OUT <- file.path(BASE, "결과_심사보완_최종")
kp_o <- readRDS(file.path(BASE, "결과_국문정책_최종/kr_policy_out.rds"))
f <- file.path(BASE, "결과_국문정책_최종/lda_kr_policy.rds"); if (!file.exists(f)) saveRDS(fitL(kp_o, 8), f)
ep_o <- readRDS(file.path(BASE, "결과_2026제외/en_policy_out.rds"))
f2 <- file.path(BASE, "결과_2026제외/lda_en_policy.rds"); if (!file.exists(f2)) saveRDS(fitL(ep_o, 20), f2)
codes <- fread(file.path(BASE, "결과_심사보완/amio_codes_thesis.csv")); codes[domain == "kr_policy" & topic == 4, code := "M"]
mp <- fread(file.path(BASE, "결과_2026제외/compare_topics_en_policy.csv"))
cfg <- list(
  academic = list(lab = "국문 학술", s = "결과/academic_final.rds", l = "결과/lda_academic.rds", ord = NULL),
  news = list(lab = "국문 언론", s = "결과/news_final.rds", l = "결과/lda_news.rds", ord = NULL),
  kr_policy = list(lab = "국문 정책", s = "결과_국문정책_최종/kr_policy_final.rds", l = "결과_국문정책_최종/lda_kr_policy.rds", ord = c(4, 1, 2, 6, 3, 8, 5, 7)),
  en_academic = list(lab = "영문 학술", s = "결과/en_academic_final.rds", l = "결과/lda_en_academic.rds", ord = NULL),
  en_policy = list(lab = "영문 정책", s = "결과_2026제외/en_policy_final.rds", l = "결과_2026제외/lda_en_policy.rds", ord = mp[order(old_topic)]$new_topic),
  en_news = list(lab = "영문 언론", s = "결과/en_news_final.rds", l = "결과/lda_en_news.rds", ord = NULL))
rows <- list(); top <- list()
for (k in names(cfg)) {
  c <- cfg[[k]]; th <- readRDS(file.path(BASE, c$s))$theta; g <- posterior(readRDS(file.path(BASE, c$l)))$topics
  stopifnot(nrow(th) == nrow(g)); if (!is.null(c$ord)) th <- th[, c$ord]
  best <- apply(cor(g, th, method = "spearman"), 2, max); cd <- codes[domain == k][order(topic)]$code
  top[[k]] <- data.table(domain = c$lab, topic = paste0("T", seq_along(best)), code = cd, max_spearman = round(best, 3))
  rows[[k]] <- data.table(domain = c$lab, K = length(best), mean = mean(best), median = median(best), min = min(best),
    n_ge_0.5 = sum(best >= 0.5), I_topics = paste(sprintf("T%d=%.2f", which(cd == "I"), best[cd == "I"]), collapse = "; "),
    mean_A = mean(best[cd == "A"]), mean_M = if (any(cd == "M")) mean(best[cd == "M"]) else NA)
}
r <- rbindlist(rows); fwrite(r, file.path(OUT, "12_LDA_STM_비교.csv")); fwrite(rbindlist(top), file.path(OUT, "12_LDA_STM_토픽별.csv")); print(r)
