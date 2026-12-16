# 41. 영문 정책 도메인 — 복구된 연도로 H2/H3 재검증
# 입력: 결과/en_policy_final.rds (40번 스크립트 산출물, 연도 복구 반영)
# 출력: 콘솔 리포트만 (논문 본문 수치는 이 출력을 손으로 옮겨 반영함:
#       제4장 제1절 H2/H3 결과 서술, 초록, 표5-1, 제5장)
#
# I(통합) 코딩 토픽 = Topic 6(아시아·SDG·기후경로), Topic 8(NbS 국제금융·투자)
# — 제3장 제1절 토픽 코딩 기준에 따라 연구자가 수동 코딩한 결과이며, 토픽 구조가
# 40번 재적합 전후로 거의 변하지 않았으므로 기존 코딩을 그대로 유지한다.
# A=c(4,13,14,15,16,18,19), M=c(7,9,11,12), I=c(6,8), O=c(1,2,3,5,10,17,20)

library(stm)

BASE <- "PROJECT_ROOT/STM_분석"
mod <- readRDS(file.path(BASE, "결과/en_policy_final.rds"))
out <- readRDS(file.path(BASE, "결과/en_policy_out.rds"))
theta <- mod$theta
year <- out$meta$year
source_vec <- out$meta$source

A <- c(4, 13, 14, 15, 16, 18, 19); I <- c(6, 8); M <- c(7, 9, 11, 12); O <- c(1, 2, 3, 5, 10, 17, 20)

cat("=== A/M/I/O 비중 (연도 복구 후) ===\n")
cat(sprintf("A: %.1f%%  M: %.1f%%  I: %.1f%%  O: %.1f%%\n",
            100 * sum(colMeans(theta)[A]), 100 * sum(colMeans(theta)[M]),
            100 * sum(colMeans(theta)[I]), 100 * sum(colMeans(theta)[O])))

cat("\n=== H2: lm(theta ~ year) for I-coded topics ===\n")
for (k in I) {
  fit <- lm(theta[, k] ~ year)
  co <- summary(fit)$coefficients["year", ]
  cat(sprintf("Topic %d: slope=%.6f (연간 %.3f%%p), p=%.4f, mean=%.4f\n",
              k, co["Estimate"], 100 * co["Estimate"], co["Pr(>|t|)"], mean(theta[, k])))
}

cat("\n=== H3: institutional_region (EPA=국가기관 vs 나머지=국제기구) ===\n")
is_natl <- source_vec == "EPA"
for (grp in c("national", "international")) {
  idx <- if (grp == "national") is_natl else !is_natl
  t <- theta[idx, , drop = FALSE]
  cat(sprintf("%s (n=%d): A=%.1f%% M=%.1f%% I=%.1f%% O=%.1f%%\n", grp, sum(idx),
              100 * sum(colMeans(t)[A]), 100 * sum(colMeans(t)[M]),
              100 * sum(colMeans(t)[I]), 100 * sum(colMeans(t)[O])))
}
