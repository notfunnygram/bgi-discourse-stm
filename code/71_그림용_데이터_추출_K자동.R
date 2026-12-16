# 71. (48번 복사, K 자동) 논문 그림(영문 정책·영문 학술) 재생성용 데이터 추출 — 그림은 49_그림_재생성.py 가 그린다.
# 사용: Rscript 48_그림용_데이터_추출.R <model_dir> <domain> <out_dir> [renumber]
#   renumber: model_dir/compare_topics_<domain>.csv(47번 산출)의 대응표로 신규 토픽을 기존 논문 번호(old_topic)로 바꿔 출력하고
#             코딩도 그 표의 code 열을 사용한다. (본문·표·부록의 토픽 번호 참조를 유지하기 위함)
#   model_dir: 결과 (기존) 또는 결과_2026제외 (신규)    domain: en_policy | en_academic
#   out_dir/coding_<domain>.csv (topic,code)가 있으면 그 코딩을, 없으면 기존 코딩(33번 스크립트)을 사용한다.
# 출력(out_dir/<domain>/): prev.csv grid.csv year_effect.csv source_effect.csv corr.csv yearly_mean.csv mk.csv

suppressMessages({library(stm); library(Kendall); library(trend)})
args <- commandArgs(trailingOnly = TRUE)
mdir <- args[1]; dom <- args[2]; odir <- args[3]
dir.create(file.path(odir, dom), recursive = TRUE, showWarnings = FALSE)
K <- NA
renum <- length(args) >= 4 && args[4] == "renumber"
mod0 <- readRDS(file.path(mdir, paste0(dom, "_final.rds"))); K <- mod0$settings$dim$K
lab_of <- 1:K
if (renum) { cmp <- read.csv(file.path(mdir, paste0("compare_topics_", dom, ".csv"))); lab_of[cmp$new_topic] <- cmp$old_topic }
W <- function(x, f) { if ("topic" %in% names(x)) x$topic <- lab_of[x$topic]; write.csv(x, file.path(odir, dom, f), row.names = FALSE) }

mod <- readRDS(file.path(mdir, paste0(dom, "_final.rds")))
out <- readRDS(file.path(mdir, paste0(dom, "_out.rds")))
theta <- mod$theta
year <- as.numeric(out$meta$year)

# ---- 코딩
cf <- file.path(odir, paste0("coding_", dom, ".csv"))
if (renum) {
  code <- rep("O", K); code[cmp$new_topic] <- cmp$code
} else if (file.exists(cf)) {
  cod <- read.csv(cf, stringsAsFactors = FALSE); code <- cod$code[order(cod$topic)]
} else {
  old <- list(en_academic = list(A = c(4,10,5,1,11), M = c(7,6), I = c(20,19)),
              en_policy = list(A = c(19,13,16,18,14,15,4), M = c(7,11,12,9), I = c(6,8)))[[dom]]
  code <- rep("O", K); for (c in names(old)) code[old[[c]]] <- c
}

# ---- 비중 / 대표단어
beta <- exp(mod$beta$logbeta[[1]]); vocab <- mod$vocab
prev <- colMeans(theta)
top <- t(sapply(1:K, function(k) vocab[order(beta[k, ], decreasing = TRUE)[1:8]]))
W(data.frame(topic = 1:K, code = code, prev = prev, w1 = top[, 1], w2 = top[, 2], w3 = top[, 3]), "prev.csv")
g <- do.call(rbind, lapply(1:K, function(k) {
  o <- order(beta[k, ], decreasing = TRUE)[1:8]
  data.frame(topic = k, rank = 1:8, word = vocab[o], beta = beta[k, o])
}))
W(g, "grid.csv")

# ---- 공변량 효과 (estimateEffect, Global uncertainty)
set.seed(42)
has_src <- !is.null(out$meta$source) && length(unique(out$meta$source)) > 1
if (has_src) out$meta$source <- as.factor(out$meta$source)
out$meta$year <- as.numeric(out$meta$year)
ee <- estimateEffect(if (has_src) 1:K ~ source + s(year) else 1:K ~ s(year), mod, meta = out$meta, uncertainty = "Global")
pdf(NULL)
ye <- do.call(rbind, lapply(1:K, function(k) {
  r <- plot(ee, covariate = "year", method = "continuous", topics = k, model = mod, printlegend = FALSE,
            xlim = c(2000, 2025), npoints = 100, ci.level = 0.95)
  data.frame(topic = k, year = r$x, mean = r$means[[1]], lo = r$ci[[1]][1, ], hi = r$ci[[1]][2, ])
}))
W(ye, "year_effect.csv")
se <- if (!has_src) data.frame(topic = integer(0)) else do.call(rbind, lapply(1:K, function(k) {
  r <- plot(ee, covariate = "source", method = "pointestimate", topics = k, model = mod, printlegend = FALSE,
            ci.level = 0.95)
  data.frame(topic = k, source = as.character(r$uvals), mean = as.numeric(r$means[[1]]),
             lo = r$cis[[1]][1, ], hi = r$cis[[1]][2, ])   # uvals 순서 = WorldBank, UNEP, EPA, OECD, EEA, IPCC
}))
W(se, "source_effect.csv")
invisible(dev.off())

# ---- 토픽 상관
cr <- topicCorr(mod, cutoff = 0.01)
Cn <- matrix(NA_real_, K, K); Cn[lab_of, lab_of] <- cr$cor
write.csv(Cn, file.path(odir, dom, "corr.csv"), row.names = FALSE)

# ---- I 토픽 연도별 평균 + Mann-Kendall (연도<=2025)
ys <- sort(unique(year[year <= 2025]))
ym <- do.call(rbind, lapply(which(code == "I"), function(k)
  data.frame(topic = k, year = ys, mean = sapply(ys, function(y) mean(theta[year == y, k])))))
W(ym, "yearly_mean.csv")
mk <- do.call(rbind, lapply(which(code == "I"), function(k) {
  d <- ym[ym$topic == k, ]; m <- MannKendall(d$mean); n <- nrow(d)
  data.frame(topic = k, n = n, tau = as.numeric(m$tau), S = as.numeric(m$S), p = as.numeric(m$sl),
             sen_pp = 100 * as.numeric(sens.slope(d$mean)$estimates), prev = prev[k] * 100)
}))
W(mk, "mk.csv")
cat(dom, "추출 완료 (", mdir, ")\n")
