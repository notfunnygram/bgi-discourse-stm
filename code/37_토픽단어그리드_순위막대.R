# 37. Fig 4.7 스타일(토픽별 대표단어 확률 그리드) + Fig 4.9 스타일(출현율 순위 막대+대표단어) 생성
library(stm)
BASE <- "PROJECT_ROOT/STM_분석"
OUTDIR <- file.path(BASE, "결과/그래프")

DOMAINS <- list(
  list(final = "academic_final.rds", K = 15, ncol = 4, title = "국문 학술(K=15)",
       f_grid = "23_국문학술_토픽단어그리드.png", f_rank = "29_국문학술_출현율순위막대.png"),
  list(final = "news_final.rds", K = 16, ncol = 4, title = "국문 언론(K=16)",
       f_grid = "24_국문언론_토픽단어그리드.png", f_rank = "30_국문언론_출현율순위막대.png"),
  list(final = "kr_policy_final.rds", K = 8, ncol = 4, title = "국문 정책(K=8)",
       f_grid = "25_국문정책_토픽단어그리드.png", f_rank = "31_국문정책_출현율순위막대.png"),
  list(final = "en_academic_final.rds", K = 20, ncol = 5, title = "영문 학술(K=20)",
       f_grid = "26_영문학술_토픽단어그리드.png", f_rank = "32_영문학술_출현율순위막대.png"),
  list(final = "en_policy_final.rds", K = 20, ncol = 5, title = "영문 정책(K=20)",
       f_grid = "27_영문정책_토픽단어그리드.png", f_rank = "33_영문정책_출현율순위막대.png"),
  list(final = "en_news_final.rds", K = 20, ncol = 5, title = "영문 언론(K=20)",
       f_grid = "28_영문언론_토픽단어그리드.png", f_rank = "34_영문언론_출현율순위막대.png")
)

pal <- colorRampPalette(c("#4E79A7", "#F28E2B", "#59A14F", "#E15759", "#76B7B2",
                           "#EDC948", "#B07AA1", "#FF9DA7", "#9C755F", "#BAB0AC"))

for (d in DOMAINS) {
  mod <- readRDS(file.path(BASE, "결과", d$final))
  K <- d$K
  vocab <- mod$vocab
  logbeta <- mod$beta$logbeta[[1]]
  prop <- colMeans(mod$theta)
  cols <- pal(K)

  # ---- Fig 4.7 스타일: 토픽별 대표단어(확률순) 소그리드 ----
  nrow_grid <- ceiling(K / d$ncol)
  quartz(file = file.path(OUTDIR, d$f_grid), type = "png",
         width = d$ncol * 2.2, height = nrow_grid * 2.3 + 0.7, dpi = 150)
  par(mfrow = c(nrow_grid, d$ncol), oma = c(0, 0, 2.3, 0), mar = c(2.5, 5.5, 1.8, 0.8), family = "AppleGothic")
  for (k in 1:K) {
    probs <- exp(logbeta[k, ])
    ord <- order(probs, decreasing = TRUE)[1:8]
    top_words <- vocab[ord]
    top_probs <- probs[ord]
    barplot(rev(top_probs), horiz = TRUE, names.arg = rev(top_words), las = 1,
            col = cols[k], border = NA, cex.names = 0.62, cex.axis = 0.6,
            main = paste0("Topic", k), cex.main = 0.85, family = "AppleGothic")
  }
  title(main = paste0(d$title, " — 토픽별 대표단어(확률순)"), outer = TRUE, line = 0.6,
        cex.main = 1.05, family = "AppleGothic")
  dev.off()

  # ---- Fig 4.9 스타일: 출현율 순위 막대 + 대표단어(전체 K개 한 그래프) ----
  ord2 <- order(prop, decreasing = TRUE)
  quartz(file = file.path(OUTDIR, d$f_rank), type = "png",
         width = 12.5, height = max(4, K * 0.42 + 1), dpi = 150)
  par(mar = c(4, 1, 2.5, 20), family = "AppleGothic")
  bp <- barplot(rev(prop[ord2]), horiz = TRUE, col = rev(cols[ord2]), border = NA,
                names.arg = rep("", K), xlab = "Expected Topic Proportion",
                main = paste0(d$title, " — 토픽별 출현율과 대표단어"), family = "AppleGothic",
                xlim = c(0, max(prop) * 1.15))
  for (i in 1:K) {
    k <- ord2[K - i + 1]
    words <- vocab[order(exp(logbeta[k, ]), decreasing = TRUE)[1:6]]
    label <- paste0("Topic", k, ": ", paste(words, collapse = ", "))
    text(x = max(prop) * 1.18, y = bp[i], labels = label, adj = 0, cex = 0.62, xpd = TRUE, family = "AppleGothic")
    text(x = prop[k] + max(prop) * 0.01, y = bp[i], labels = sprintf("%.1f%%", prop[k] * 100),
         adj = 0, cex = 0.65, xpd = TRUE, family = "AppleGothic")
  }
  dev.off()

  cat("완료:", d$title, "\n")
}
cat("\n토픽단어그리드 + 출현율순위막대 6개 도메인 완료\n")
