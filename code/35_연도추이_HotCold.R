# 35. 토픽별 연도추이 회귀분석 + Hot/Cold Topic 분류·시각화
# 방법: 토픽별 lm(theta ~ year) 단순선형회귀(RE100 참고논문 Table 4.8/Fig 4.10과 동일 방식).
# 영문정책은 연도 메타데이터 결측(986건 중 984건이 중앙값 대체)으로 제외(논문 5.2절 한계 기술과 일치).
BASE <- "PROJECT_ROOT/STM_분석"
OUTDIR <- file.path(BASE, "결과/그래프")

DOMAINS <- list(
  list(final = "academic_final.rds", out = "academic_out.rds", K = 15, ncol = 4,
       title = "국문 학술(K=15)", file = "12_국문학술_HotCold연도추이.png", tbl = "hotcold_국문학술.csv"),
  list(final = "news_final.rds", out = "news_out.rds", K = 16, ncol = 4,
       title = "국문 언론(K=16)", file = "13_국문언론_HotCold연도추이.png", tbl = "hotcold_국문언론.csv"),
  list(final = "kr_policy_final.rds", out = "kr_policy_out.rds", K = 8, ncol = 4,
       title = "국문 정책(K=8)", file = "14_국문정책_HotCold연도추이.png", tbl = "hotcold_국문정책.csv"),
  list(final = "en_academic_final.rds", out = "en_academic_out.rds", K = 20, ncol = 5,
       title = "영문 학술(K=20)", file = "15_영문학술_HotCold연도추이.png", tbl = "hotcold_영문학술.csv"),
  list(final = "en_news_final.rds", out = "en_news_out.rds", K = 20, ncol = 5,
       title = "영문 언론(K=20)", file = "16_영문언론_HotCold연도추이.png", tbl = "hotcold_영문언론.csv")
)

for (d in DOMAINS) {
  mod <- readRDS(file.path(BASE, "결과", d$final))
  out <- readRDS(file.path(BASE, "결과", d$out))
  theta <- mod$theta
  year <- as.numeric(out$meta$year)
  K <- d$K
  nrow_grid <- ceiling(K / d$ncol)

  results <- data.frame(topic = 1:K, slope = NA, pvalue = NA, class = NA)

  quartz(file = file.path(OUTDIR, d$file), type = "png",
         width = d$ncol * 2.3, height = nrow_grid * 2.3 + 0.8, dpi = 150)
  par(mfrow = c(nrow_grid, d$ncol), oma = c(0, 0, 2.5, 0), mar = c(3, 3.2, 1.8, 0.8), family = "AppleGothic")

  for (k in 1:K) {
    fit <- lm(theta[, k] ~ year)
    sl <- coef(fit)[2]
    pv <- summary(fit)$coefficients[2, 4]
    cls <- if (pv < 0.05 & sl > 0) "Hot" else if (pv < 0.05 & sl < 0) "Cold" else "-"
    results$slope[k] <- sl
    results$pvalue[k] <- pv
    results$class[k] <- cls

    col <- if (cls == "Hot") "red" else if (cls == "Cold") "blue" else "grey40"
    yr_range <- range(year, na.rm = TRUE)
    pred <- predict(fit, newdata = data.frame(year = yr_range), se.fit = TRUE)
    pred_x <- seq(yr_range[1], yr_range[2], length.out = 50)
    pred_line <- predict(fit, newdata = data.frame(year = pred_x))
    pred_se <- predict(fit, newdata = data.frame(year = pred_x), se.fit = TRUE)$se.fit
    ylim <- range(c(pred_line - 1.96 * pred_se, pred_line + 1.96 * pred_se, 0))
    plot(yr_range, ylim, type = "n", ylim = ylim,
         xlab = "", ylab = "Expected Topic Proportion", main = paste0("Topic", k, " (", cls, ")"),
         col.main = col, cex.main = 0.95, cex.lab = 0.7, family = "AppleGothic")
    polygon(c(pred_x, rev(pred_x)), c(pred_line - 1.96 * pred_se, rev(pred_line + 1.96 * pred_se)),
            col = adjustcolor(col, alpha.f = 0.15), border = NA)
    lines(pred_x, pred_line, col = col, lwd = 2)
    box(col = col, lwd = if (cls == "-") 1 else 2)
  }
  title(main = paste0(d$title, " — 토픽별 연도추이(연 단위 단순회귀) 및 Hot/Cold 분류"),
        outer = TRUE, line = 0.8, cex.main = 1.05, family = "AppleGothic")
  dev.off()

  write.csv(results, file.path(BASE, "결과", d$tbl), row.names = FALSE)
  cat(sprintf("%s: Hot=%d Cold=%d 무의미=%d (저장: %s, %s)\n", d$title,
              sum(results$class == "Hot"), sum(results$class == "Cold"),
              sum(results$class == "-"), d$file, d$tbl))
}
cat("\nHot/Cold 연도추이 분석 5개 도메인 완료\n")
