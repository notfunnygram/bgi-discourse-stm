# 67. searchK 격자 확장(K=24, 28, 32) — 영문 정책·영문 언론 (2026-11-25, 심사위원 의견 10)
# 기존 탐색(K=8,12,16,20)과 같은 사양으로 상한 위 격자를 추가해, 채택 K=20 이후 지표가 꺾이는지 확인.
# 사용: Rscript 67_searchK_격자확장.R <en_policy|en_news>
suppressPackageStartupMessages({ library(stm) })
BASE <- "PROJECT_ROOT/STM_분석"; dk <- commandArgs(TRUE)[1]
o <- if (dk == "en_policy") "결과_2026제외/en_policy_out.rds" else "결과/en_news_out.rds"
f <- if (dk == "en_policy") ~ source + s(year) else ~ s(year)
old <- read.csv(file.path(BASE, if (dk == "en_policy") "결과_2026제외/en_policy_searchK_diag.csv" else "결과/en_news_searchK_diag.csv"))
out <- readRDS(file.path(BASE, o)); out$meta$year <- as.numeric(out$meta$year)
if (!is.null(out$meta$source)) out$meta$source <- as.factor(out$meta$source)
set.seed(42)
kres <- searchK(out$documents, out$vocab, K = c(24, 28, 32), prevalence = f, data = out$meta, init.type = "Spectral", verbose = FALSE)
d <- as.data.frame(lapply(kres$results, unlist))
all <- rbind(old[, intersect(names(old), names(d))], d[, intersect(names(old), names(d))])
dir.create(file.path(BASE, "결과_K민감도"), showWarnings = FALSE)
write.csv(all, file.path(BASE, "결과_K민감도", paste0(dk, "_searchK_확장.csv")), row.names = FALSE)
print(all[, c("K", "exclus", "semcoh", "heldout", "residual")])
