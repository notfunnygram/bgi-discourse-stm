# 36. 토픽 간 상관관계 히트맵(stm::topicCorr) — 6개 도메인 전체
BASE <- "PROJECT_ROOT/STM_분석"
OUTDIR <- file.path(BASE, "결과/그래프")
library(stm)

DOMAINS <- list(
  list(final = "academic_final.rds", K = 15, title = "국문 학술(K=15)", file = "17_국문학술_토픽상관.png"),
  list(final = "news_final.rds", K = 16, title = "국문 언론(K=16)", file = "18_국문언론_토픽상관.png"),
  list(final = "kr_policy_final.rds", K = 8, title = "국문 정책(K=8)", file = "19_국문정책_토픽상관.png"),
  list(final = "en_academic_final.rds", K = 20, title = "영문 학술(K=20)", file = "20_영문학술_토픽상관.png"),
  list(final = "en_policy_final.rds", K = 20, title = "영문 정책(K=20)", file = "21_영문정책_토픽상관.png"),
  list(final = "en_news_final.rds", K = 20, title = "영문 언론(K=20)", file = "22_영문언론_토픽상관.png")
)

for (d in DOMAINS) {
  mod <- readRDS(file.path(BASE, "결과", d$final))
  cor_res <- topicCorr(mod, cutoff = 0.01)
  cmat <- cor_res$cor
  K <- d$K

  quartz(file = file.path(OUTDIR, d$file), type = "png", width = 7.5, height = 7.2, dpi = 150)
  par(mar = c(4, 4, 4, 6), family = "AppleGothic")

  col_fun <- colorRampPalette(c("#2166AC", "#F7F7F7", "#B2182B"))(100)
  image(1:K, 1:K, t(cmat[K:1, ]), col = col_fun, zlim = c(-1, 1), axes = FALSE,
        xlab = "", ylab = "", family = "AppleGothic")
  title(main = paste0(d$title, " — 토픽 간 상관관계 히트맵"), line = 2.3, family = "AppleGothic")
  axis(1, at = 1:K, labels = paste0("T", 1:K), las = 2, cex.axis = 0.6, family = "AppleGothic")
  axis(2, at = 1:K, labels = paste0("T", K:1), las = 2, cex.axis = 0.6, family = "AppleGothic")
  box()

  legend_y <- seq(1, K, length.out = 100)
  rect(K + 1.3, legend_y[-100], K + 2.3, legend_y[-1], col = col_fun, border = NA, xpd = TRUE)
  text(K + 3.3, c(1, K / 2, K), labels = c("-1", "0", "+1"), xpd = TRUE, cex = 0.7, family = "AppleGothic")
  dev.off()

  n_edges <- sum(cmat[upper.tri(cmat)] > 0.01)
  cat(sprintf("%s: 유의 상관쌍(>0.01) %d개 (저장: %s)\n", d$title, n_edges, d$file))
}
cat("\n토픽 상관관계 히트맵 6개 도메인 완료\n")
