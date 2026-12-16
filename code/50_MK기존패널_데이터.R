# 50. MK 6패널 그림(논문 그림 4-36)에서 2026 제외 재적합의 영향을 받지 않는 패널(국문 정책 T1, 영문 언론 T9)의
#     연도별 평균 θ와 Mann-Kendall/Sen 결과를 기존 모델에서 추출. 48번과 동일한 방법(연도<=2025, Kendall + trend::sens.slope).
# 사용: Rscript 50_MK기존패널_데이터.R <out_dir>
suppressMessages({library(stm); library(Kendall); library(trend)})
args <- commandArgs(trailingOnly = TRUE); odir <- args[1]
BASE <- "PROJECT_ROOT/STM_분석/결과"
one <- function(dom, k, tag) {
  mod <- readRDS(file.path(BASE, paste0(dom, "_final.rds"))); out <- readRDS(file.path(BASE, paste0(dom, "_out.rds")))
  year <- as.numeric(out$meta$year); th <- mod$theta[, k]
  ys <- sort(unique(year[!is.na(year) & year <= 2025]))
  ym <- data.frame(topic = k, year = ys, mean = sapply(ys, function(y) mean(th[year == y])))
  m <- MannKendall(ym$mean)
  mk <- data.frame(topic = k, n = nrow(ym), tau = as.numeric(m$tau), S = as.numeric(m$S), p = as.numeric(m$sl),
                   sen_pp = 100 * as.numeric(sens.slope(ym$mean)$estimates), prev = 100 * mean(th))
  d <- file.path(odir, tag); dir.create(d, recursive = TRUE, showWarnings = FALSE)
  write.csv(ym, file.path(d, "yearly_mean.csv"), row.names = FALSE); write.csv(mk, file.path(d, "mk.csv"), row.names = FALSE)
  print(mk)
}
one("kr_policy", 1, "kr_policy"); one("en_news", 9, "en_news")
# 검증용: 기존 영문 학술·영문 정책 모델의 같은 I 토픽(그림 4-36 원본과 대조)
for (k in c(19, 20)) one("en_academic", k, paste0("old_en_academic_T", k))
for (k in c(6, 8)) one("en_policy", k, paste0("old_en_policy_T", k))
