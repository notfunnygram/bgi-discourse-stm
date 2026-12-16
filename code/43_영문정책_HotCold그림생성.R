BASE <- "PROJECT_ROOT/STM_분석"
OUTDIR <- file.path(BASE, "결과/그래프")

mod <- readRDS(file.path(BASE, "결과/en_policy_final.rds"))
out <- readRDS(file.path(BASE, "결과/en_policy_out.rds"))
theta <- mod$theta
year <- as.numeric(out$meta$year)
K <- 20
ncol_grid <- 5
nrow_grid <- ceiling(K / ncol_grid)

results <- data.frame(topic = 1:K, slope = NA, pvalue = NA, class = NA)

quartz(file = file.path(OUTDIR, "17_영문정책_HotCold연도추이.png"), type = "png",
       width = ncol_grid * 2.3, height = nrow_grid * 2.3 + 0.8, dpi = 150)
par(mfrow = c(nrow_grid, ncol_grid), oma = c(0, 0, 2.5, 0), mar = c(3, 3.2, 1.8, 0.8), family = "AppleGothic")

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
title(main = "영문 정책(K=20) — 토픽별 연도추이(연 단위 단순회귀) 및 Hot/Cold 분류",
      outer = TRUE, line = 0.8, cex.main = 1.05, family = "AppleGothic")
dev.off()

write.csv(results, file.path(BASE, "결과/hotcold_영문정책.csv"), row.names = FALSE)
cat(sprintf("영문정책: Hot=%d Cold=%d 무의미=%d\n",
            sum(results$class == "Hot"), sum(results$class == "Cold"), sum(results$class == "-")))
