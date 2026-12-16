# 68. 통합(I) 토픽의 estimateEffect(s(year)) 연도 효과와 MK 교차 제시 + 영문 학술 T19·T20 대표문헌 10편 (2026-11-25, 심사위원 의견 4·8⑤)
suppressPackageStartupMessages({ library(stm); library(data.table) })
BASE <- "PROJECT_ROOT/STM_분석"; OUT <- file.path(BASE, "결과_심사보완_최종"); dir.create(OUT, showWarnings = FALSE)
mp <- fread(file.path(BASE, "결과_2026제외/compare_topics_en_policy.csv"))
spec <- list(
  list(dk = "kr_policy", lab = "국문 정책", m = "결과_국문정책_최종/kr_policy_final.rds", o = "결과_국문정책_최종/kr_policy_out.rds", f = ~ source + s(year), T = c(T1 = 4)),
  list(dk = "en_academic", lab = "영문 학술", m = "결과_2026제외/en_academic_final.rds", o = "결과_2026제외/en_academic_out.rds", f = ~ source + s(year), T = c(T19 = 19, T20 = 20)),
  list(dk = "en_policy", lab = "영문 정책", m = "결과_2026제외/en_policy_final.rds", o = "결과_2026제외/en_policy_out.rds", f = ~ source + s(year),
       T = c(T6 = mp[old_topic == 6]$new_topic, T8 = mp[old_topic == 8]$new_topic)),
  list(dk = "en_news", lab = "영문 언론", m = "결과/en_news_final.rds", o = "결과/en_news_out.rds", f = ~ s(year), T = c(T9 = 9)))
res <- list(); curves <- list()
for (s in spec) {
  m <- readRDS(file.path(BASE, s$m)); o <- readRDS(file.path(BASE, s$o)); meta <- o$meta
  meta$year <- as.numeric(meta$year); if (!is.null(meta$source)) meta$source <- as.factor(meta$source)
  set.seed(42)
  ee <- estimateEffect(as.formula(paste("c(", paste(s$T, collapse = ","), ")", paste(deparse(s$f), collapse = ""))), m, metadata = meta, uncertainty = "Global", nsims = 25)
  yrs <- range(meta$year[meta$year <= 2025], na.rm = TRUE)
  pdf(NULL)
  pe <- plot(ee, "year", method = "continuous", topics = unname(s$T), omit.plot = TRUE, npoints = yrs[2] - yrs[1] + 1)
  dev.off()
  for (j in seq_along(s$T)) {
    x <- pe$x; mu <- pe$means[[j]]; ci <- pe$ci[[j]]
    cv <- data.table(domain = s$lab, topic = names(s$T)[j], year = x, est = 100 * mu, lo = 100 * ci[1, ], hi = 100 * ci[2, ])
    curves[[length(curves) + 1]] <- cv
    first <- cv[1]; last <- cv[.N]
    res[[length(res) + 1]] <- data.table(domain = s$lab, topic = names(s$T)[j], years = paste(yrs, collapse = "-"),
      start_est = first$est, start_lo = first$lo, start_hi = first$hi, end_est = last$est, end_lo = last$lo, end_hi = last$hi,
      change = last$est - first$est, end_above_start_CI = last$lo > first$hi)
  }
  if (s$dk == "en_academic") {
    tt <- fread(file.path(BASE, "데이터/카테고리분리_영문학술_STM입력.csv"), select = c("doc_id", "title", "year"))
    tt <- tt[match(names(o$documents), tt$doc_id)]
    rd <- rbindlist(lapply(c(19, 20), function(k) { ix <- order(-m$theta[, k])[1:10]
      data.table(topic = paste0("T", k), rank = 1:10, theta = round(m$theta[ix, k], 3), year = tt$year[ix], title = tt$title[ix]) }))
    fwrite(rd, file.path(OUT, "10_영문학술_T19T20_대표문헌10.csv")); print(rd)
  }
}
res <- rbindlist(res); fwrite(res, file.path(OUT, "11_통합토픽_estimateEffect.csv")); fwrite(rbindlist(curves), file.path(OUT, "11_통합토픽_estimateEffect_곡선.csv"))
print(res)
