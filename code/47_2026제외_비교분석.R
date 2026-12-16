# 47. 2026 제외 재적합(46번) 결과 vs 기존 모델 비교 + A/M/I/O 코딩 이전 + H1/H2/H3 재계산
# 입력: 결과/{en_academic,en_policy}_{final,out}.rds (기존), 결과_2026제외/*(신규)
# 출력: 결과_2026제외/compare_*.csv, 콘솔 리포트
# 코딩 이전 원칙: 신규 토픽을 기존 토픽과 단어분포(beta) 코사인 유사도로 1:1 대응시켜 기존 A/M/I/O 코딩을
#                 그대로 이전하되, 유사도가 낮은 토픽은 사람이 재검토하도록 표시한다.

suppressMessages({library(stm); library(Kendall); library(trend)})
BASE <- "PROJECT_ROOT/STM_분석"
OLD <- file.path(BASE, "결과"); NEW <- file.path(BASE, "결과_2026제외")

CODING <- list(
  en_academic = list(A = c(4,10,5,1,11), M = c(7,6), I = c(20,19), O = c(16,2,9,14,17,15,8,12,13,18,3)),
  en_policy   = list(A = c(19,13,16,18,14,15,4), M = c(7,11,12,9), I = c(6,8), O = c(20,17,1,5,3,10,2)))
code_of <- function(dom) { v <- character(20); for (c in names(CODING[[dom]])) v[CODING[[dom]][[c]]] <- c; v }

cosine <- function(a, b) sum(a * b) / sqrt(sum(a^2) * sum(b^2))

match_topics <- function(mo, mn) {
  sh <- intersect(mo$vocab, mn$vocab)
  bo <- exp(mo$beta$logbeta[[1]][, match(sh, mo$vocab)])
  bn <- exp(mn$beta$logbeta[[1]][, match(sh, mn$vocab)])
  K <- nrow(bo)
  S <- matrix(0, K, K)
  for (i in 1:K) for (j in 1:K) S[i, j] <- cosine(bn[i, ], bo[j, ])   # 행=신규, 열=기존
  # 탐욕적 1:1 대응(유사도 큰 쌍부터)
  assign <- rep(NA_integer_, K); used <- rep(FALSE, K)
  ord <- order(S, decreasing = TRUE)
  for (idx in ord) {
    i <- (idx - 1) %% K + 1; j <- (idx - 1) %/% K + 1
    if (is.na(assign[i]) && !used[j]) { assign[i] <- j; used[j] <- TRUE }
  }
  list(S = S, assign = assign, cos = sapply(1:K, function(i) S[i, assign[i]]),
       nshared = length(sh), nold = length(mo$vocab), nnew = length(mn$vocab))
}

mk_sen <- function(theta_k, year, ymax = 2025) {
  keep <- year <= ymax
  yrs <- sort(unique(year[keep]))
  ser <- sapply(yrs, function(y) mean(theta_k[keep & year == y]))
  mk <- MannKendall(ser)
  n <- length(ser)
  list(n = n, tau = as.numeric(mk$tau), S = as.numeric(mk$S), p = as.numeric(mk$sl),
       sen_pp = 100 * as.numeric(sens.slope(ser)$estimates), yrs = yrs, ser = ser)
}

amio_share <- function(theta, codes) sapply(c("A", "M", "I", "O"), function(c) 100 * sum(colMeans(theta)[codes == c]))

for (dom in c("en_policy", "en_academic")) {
  cat("\n==================== ", dom, " ====================\n")
  mo <- readRDS(file.path(OLD, paste0(dom, "_final.rds"))); oo <- readRDS(file.path(OLD, paste0(dom, "_out.rds")))
  nf <- file.path(NEW, paste0(dom, "_final.rds"))
  if (!file.exists(nf)) { cat("신규 모델 없음 — 건너뜀\n"); next }
  mn <- readRDS(nf); on <- readRDS(file.path(NEW, paste0(dom, "_out.rds")))
  cat(sprintf("문서 %d → %d, 어휘 %d → %d, 수렴(신규): %s (EM %d회)\n", length(oo$documents), length(on$documents),
              length(oo$vocab), length(on$vocab), mn$convergence$converged, mn$convergence$its))
  m <- match_topics(mo, mn)
  K <- 20
  codes_old <- code_of(dom)
  codes_new <- codes_old[m$assign]
  po <- colMeans(mo$theta); pn <- colMeans(mn$theta)
  lab <- labelTopics(mn, n = 6)
  tab <- data.frame(new_topic = 1:K, old_topic = m$assign, cosine = round(m$cos, 3),
                    code = codes_new, prev_old = round(100 * po[m$assign], 2), prev_new = round(100 * pn, 2),
                    frex_new = apply(lab$frex, 1, paste, collapse = ", "),
                    prob_new = apply(lab$prob, 1, paste, collapse = ", "))
  tab$delta <- round(tab$prev_new - tab$prev_old, 2)
  tab <- tab[order(tab$old_topic), ]
  write.csv(tab, file.path(NEW, paste0("compare_topics_", dom, ".csv")), row.names = FALSE)
  print(tab[, c("old_topic", "new_topic", "cosine", "code", "prev_old", "prev_new", "delta")], row.names = FALSE)
  cat("\n유사도 < 0.90 토픽:", paste0("new T", tab$new_topic[tab$cosine < 0.9], "(cos=", tab$cosine[tab$cosine < 0.9], ")"), "\n")
  cat("토픽 번호 변화:", sum(tab$old_topic != tab$new_topic), "개\n")

  so <- amio_share(mo$theta, codes_old); sn <- amio_share(mn$theta, codes_new)
  cat("\nA/M/I/O 비중(%)  기존:", sprintf("%.1f", so), "\n                 신규:", sprintf("%.1f", sn), "\n")

  cat("\n--- H2: I코딩 토픽 Mann-Kendall (연도<=2025) ---\n")
  for (k in which(codes_old == "I")) {                       # 기존 번호
    r_old <- mk_sen(mo$theta[, k], as.numeric(oo$meta$year))
    knew <- which(m$assign == k)
    r_new <- mk_sen(mn$theta[, knew], as.numeric(on$meta$year))
    cat(sprintf("기존 T%d: n=%d tau=%.3f S=%.0f p=%.4f Sen=%.4f%%p/yr | 신규 T%d: n=%d tau=%.3f S=%.0f p=%.4f Sen=%.4f%%p/yr\n",
                k, r_old$n, r_old$tau, r_old$S, r_old$p, r_old$sen_pp, knew, r_new$n, r_new$tau, r_new$S, r_new$p, r_new$sen_pp))
  }

  if (dom == "en_policy") {
    cat("\n--- H3: institutional_region (EPA vs 그 외) ---\n")
    for (nm in c("old", "new")) {
      th <- if (nm == "old") mo$theta else mn$theta; src <- if (nm == "old") oo$meta$source else on$meta$source
      cd <- if (nm == "old") codes_old else codes_new
      for (g in c("EPA", "국제기구")) {
        idx <- if (g == "EPA") src == "EPA" else src != "EPA"
        pm <- colMeans(th[idx, , drop = FALSE])
        cat(sprintf("%s %s (n=%d): A=%.1f M=%.1f I=%.1f O=%.1f\n", nm, g, sum(idx),
                    100 * sum(pm[cd == "A"]), 100 * sum(pm[cd == "M"]), 100 * sum(pm[cd == "I"]), 100 * sum(pm[cd == "O"])))
      }
    }
  }
}
cat("\n완료\n")
