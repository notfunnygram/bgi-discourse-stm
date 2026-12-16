# 34. searchK 진단 그래프(Held-Out Likelihood/Residuals/Semantic Coherence/Lower Bound, K별)
# 5개 도메인(searchK를 실제 탐색한 곳) 대상 — 영문학술은 K=20 직접 적용(탐색 생략)이라 해당 없음.
BASE <- "PROJECT_ROOT/STM_분석"
OUTDIR <- file.path(BASE, "결과/그래프")

DOMAINS <- list(
  list(csv = "academic_searchK_diag.csv", chosen = 15, title = "국문 학술(RISS+KCI) searchK 진단", file = "07_국문학술_searchK진단.png"),
  list(csv = "news_searchK_diag.csv", chosen = 16, title = "국문 언론(BIGKinds) searchK 진단", file = "08_국문언론_searchK진단.png"),
  list(csv = "kr_policy_searchK_diag.csv", chosen = 8, title = "국문 정책(국가급+KEI+KRIHS) searchK 진단", file = "09_국문정책_searchK진단.png"),
  list(csv = "en_policy_searchK_diag.csv", chosen = 20, title = "영문 정책(5개기관+IPCC) searchK 진단", file = "10_영문정책_searchK진단.png"),
  list(csv = "en_news_searchK_diag.csv", chosen = 20, title = "영문 언론(ProQuest) searchK 진단", file = "11_영문언론_searchK진단.png")
)

for (d in DOMAINS) {
  diag <- read.csv(file.path(BASE, "결과", d$csv))
  quartz(file = file.path(OUTDIR, d$file), type = "png", width = 9, height = 7.3, dpi = 150)
  par(mfrow = c(2, 2), oma = c(0, 0, 3.5, 0), mar = c(4, 4.5, 2, 1), family = "AppleGothic")

  plot(diag$K, diag$heldout, type = "b", pch = 19, xlab = "Number of Topics (K)",
       ylab = "Held-Out Likelihood", main = "Held-Out Likelihood", family = "AppleGothic")
  points(d$chosen, diag$heldout[diag$K == d$chosen], col = "red", pch = 1, cex = 2.5, lwd = 2)

  plot(diag$K, diag$residual, type = "b", pch = 19, xlab = "Number of Topics (K)",
       ylab = "Residuals", main = "Residuals", family = "AppleGothic")
  points(d$chosen, diag$residual[diag$K == d$chosen], col = "red", pch = 1, cex = 2.5, lwd = 2)

  plot(diag$K, diag$semcoh, type = "b", pch = 19, xlab = "Number of Topics (K)",
       ylab = "Semantic Coherence", main = "Semantic Coherence", family = "AppleGothic")
  points(d$chosen, diag$semcoh[diag$K == d$chosen], col = "red", pch = 1, cex = 2.5, lwd = 2)

  plot(diag$K, diag$exclus, type = "b", pch = 19, xlab = "Number of Topics (K)",
       ylab = "Exclusivity", main = "Exclusivity", family = "AppleGothic")
  points(d$chosen, diag$exclus[diag$K == d$chosen], col = "red", pch = 1, cex = 2.5, lwd = 2)

  title(main = paste0("Diagnostic Values by Number of Topics — ", d$title), outer = TRUE, line = 1.3, cex.main = 1.1, family = "AppleGothic")
  dev.off()
  cat("저장:", d$file, "\n")
}
cat("\nsearchK 진단그래프 5종 생성 완료\n")
