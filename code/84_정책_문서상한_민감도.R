# 84. 정책 전문 문서당 상한(200,000자) 민감도 — 100,000자·400,000자로 바꿔 재적합 (2026-12-15, 최종심사 심사위원 의견)
# 배경: 상한 200,000자는 영문 정책 문서 길이 중앙값 수준이라 영문 정책 958건 중 466건이 절단되고, 보고서 앞부분(요약·서론)이
#       과대 대표될 수 있다는 지적. 상한만 바꾸고 나머지 사양(전처리·K·사전분포·공변량·seed)은 최종 모형과 같게 재적합한다.
# 방법: 66번(K 민감도)과 같은 간이 정렬 — 새 토픽마다 최종 모형 토픽과 β 코사인 유사도가 가장 높은 토픽의 A/M/I/O 코드를 승계.
#       A−M 차이의 95% 신뢰구간은 문서 단위 부트스트랩 2,000회(표 4-3과 같은 방식).
#  - 영문 정책: 100,000자 = 기존 STM 입력 텍스트의 앞 100,000자, 400,000자 = 원문 텍스트 파일(policy_fulltext·ipcc_fulltext)의 앞 400,000자.
#               전처리는 46번과 같다(복합어, 불용어, 3자 이상, 최소 빈도·문서빈도 5, 문서빈도 50% 상한). K=20, ~source+s(year).
#  - 국문 정책: 81번이 같은 Kiwi로 다시 토큰화한 100,000/200,000/400,000자 입력(최종 모형 어휘로 고정). 64번과 같은 사양
#               (최소 빈도·문서빈도 3, K=8, gamma.prior L1). 200,000자 재토큰화본도 함께 적합해 토크나이저 버전 차이와 상한 효과를 구분한다.
# 출력: 결과_상한민감도/policy_cap_요약.csv, policy_cap_토픽.csv, 모형 rds
suppressPackageStartupMessages({ library(quanteda); library(stm); library(data.table) })
BASE <- "PROJECT_ROOT/STM_분석"; OUT <- file.path(BASE, "결과_상한민감도"); dir.create(OUT, showWarnings = FALSE)
codes_all <- fread(file.path(BASE, "결과_심사보완/amio_codes_thesis.csv"))
EN_COMPOUNDS <- c("nature based solution","nature based solutions","green infrastructure","blue infrastructure","blue green infrastructure",
  "low impact development","sponge city","sponge cities","permeable pavement","impervious surface","impervious surfaces","ecosystem service",
  "ecosystem services","sustainable urban drainage","best management practice","best management practices","water sensitive urban design",
  "integrated urban water management","ecological infrastructure","urban heat island","blue carbon","urban forest","climate change",
  "climate crisis","greenhouse gas","nonpoint source pollution","stormwater runoff","rainfall runoff","retention basin","watershed management",
  "water quality","water management","water resource")
shares <- function(theta, code, B = 2000) {
  agg <- sapply(c("A","M","I","O"), function(c) rowSums(theta[, code == c, drop = FALSE]))
  set.seed(7); n <- nrow(agg); bs <- replicate(B, { ix <- sample.int(n, n, TRUE); mean(agg[ix, "A"]) - mean(agg[ix, "M"]) })
  data.table(A = 100 * mean(agg[, "A"]), M = 100 * mean(agg[, "M"]), I = 100 * mean(agg[, "I"]), O = 100 * mean(agg[, "O"]),
             AmM = 100 * (mean(agg[, "A"]) - mean(agg[, "M"])), lo = 100 * quantile(bs, .025), hi = 100 * quantile(bs, .975))
}
align <- function(m, vocab, refb, code) {
  nb <- exp(m$beta$logbeta[[1]]); colnames(nb) <- vocab; cv <- intersect(vocab, colnames(refb))
  A <- refb[, cv]; Bm <- nb[, cv]; S <- (Bm %*% t(A)) / outer(sqrt(rowSums(Bm^2)), sqrt(rowSums(A^2)))
  list(best = apply(S, 1, which.max), cos = apply(S, 1, max), code = code[apply(S, 1, which.max)])
}
run <- function(dom, label, out, K, f, L1 = FALSE, refb, code, ntr = NA) {
  t0 <- Sys.time(); set.seed(42)
  a <- list(out$documents, out$vocab, K = K, prevalence = f, data = out$meta, init.type = "Spectral", verbose = FALSE)
  if (L1) a$gamma.prior <- "L1"
  m <- do.call(stm, a); saveRDS(m, file.path(OUT, sprintf("%s_%s.rds", dom, label)))
  al <- align(m, out$vocab, refb, code); sh <- shares(m$theta, al$code)
  lab <- labelTopics(m, n = 8)
  tp <- data.table(domain = dom, cap = label, topic = 1:K, prev = round(100 * colMeans(m$theta), 2), matched = paste0("T", al$best),
                   cosine = round(al$cos, 3), code = al$code, prob = apply(lab$prob, 1, paste, collapse = ", "))
  sm <- cbind(data.table(domain = dom, cap = label, n_docs = length(out$documents), n_vocab = length(out$vocab), n_truncated = ntr), sh,
              data.table(n_I_topics = sum(al$code == "I"), mean_cos = round(mean(al$cos), 3), min_cos = round(min(al$cos), 3),
                         n_matched_unique = uniqueN(al$best), minutes = round(as.numeric(difftime(Sys.time(), t0, units = "mins")), 1)))
  print(sm); list(sm = sm, tp = tp)
}
doms <- commandArgs(TRUE); if (!length(doms)) doms <- c("kr_policy", "en_policy")
res <- list(); tops <- list()
if ("kr_policy" %in% doms) {
  ref <- readRDS(file.path(BASE, "결과_국문정책_최종/kr_policy_final.rds")); rout <- readRDS(file.path(BASE, "결과_국문정책_최종/kr_policy_out.rds"))
  lb <- ref$beta$logbeta[[1]][c(4, 1, 2, 6, 3, 8, 5, 7), ]; refb <- exp(lb); colnames(refb) <- rout$vocab
  cd <- codes_all[domain == "kr_policy"][order(topic)]; cd[topic == 4, code := "M"]; code <- setNames(cd$code, paste0("T", cd$topic))
  th <- ref$theta[, c(4, 1, 2, 6, 3, 8, 5, 7)]
  base <- cbind(data.table(domain = "kr_policy", cap = "최종(200000)", n_docs = nrow(th), n_vocab = length(rout$vocab), n_truncated = NA), shares(th, code),
                data.table(n_I_topics = sum(code == "I"), mean_cos = 1, min_cos = 1, n_matched_unique = 8, minutes = 0)); print(base); res[["kb"]] <- base
  nch <- fread(file.path(BASE, "결과_TF_연관어/kr_policy_원문길이.csv"))
  for (cap in c(100000, 200000, 400000)) {
    df <- fread(file.path(BASE, sprintf("결과_TF_연관어/kr_policy_cap%d.csv", cap)), encoding = "UTF-8")
    corp <- corpus(df, docid_field = "doc_id", text_field = "doc_text")
    dfmat <- dfm_trim(dfm(tokens(corp, remove_punct = TRUE, remove_symbols = TRUE)), min_termfreq = 3, min_docfreq = 3)
    out <- convert(dfmat, to = "stm"); out$meta <- docvars(corp)[match(rownames(dfmat), docnames(corp)), ]
    out$meta$year <- as.numeric(out$meta$year); out$meta$source <- as.factor(out$meta$source)
    r <- run("kr_policy", sprintf("재토큰화_%d", cap), out, 8, ~ source + s(year), L1 = TRUE, refb, code, ntr = sum(nch$nchar > cap))
    res[[paste0("k", cap)]] <- r$sm; tops[[paste0("k", cap)]] <- r$tp
  }
}
if ("en_policy" %in% doms) {
  ref <- readRDS(file.path(BASE, "결과_2026제외/en_policy_final.rds")); rout <- readRDS(file.path(BASE, "결과_2026제외/en_policy_out.rds"))
  mp <- fread(file.path(BASE, "결과_2026제외/compare_topics_en_policy.csv")); perm <- mp[order(old_topic)]$new_topic
  refb <- exp(ref$beta$logbeta[[1]][perm, ]); colnames(refb) <- rout$vocab
  cd <- codes_all[domain == "en_policy"][order(topic)]; code <- setNames(cd$code, paste0("T", cd$topic))
  base <- cbind(data.table(domain = "en_policy", cap = "최종(200000)", n_docs = nrow(ref$theta), n_vocab = length(rout$vocab), n_truncated = NA),
                shares(ref$theta[, perm], code), data.table(n_I_topics = sum(code == "I"), mean_cos = 1, min_cos = 1, n_matched_unique = 20, minutes = 0))
  print(base); res[["eb"]] <- base
  df <- fread(file.path(BASE, "데이터/카테고리분리_영문정책_STM입력.csv"), encoding = "UTF-8"); setnames(df, 1, "doc_id")
  df <- df[is.na(year) | as.numeric(year) < 2026]; stopifnot(nrow(df) == 958)
  full <- sapply(df$doc_id, function(id) { p <- file.path(BASE, "데이터/policy_fulltext", paste0(id, ".txt"))
    if (!file.exists(p)) p <- file.path(BASE, "데이터/ipcc_fulltext", paste0(id, ".txt"))
    paste(readLines(p, warn = FALSE, encoding = "UTF-8"), collapse = "\n") })
  nfull <- nchar(full, type = "chars", allowNA = TRUE); nfull[is.na(nfull)] <- nchar(full[is.na(nfull)], type = "bytes")
  for (cap in c(100000, 400000)) {
    d2 <- copy(df); d2[, text := if (cap < 200000) substr(text, 1, cap) else substr(full, 1, cap)]
    corp <- corpus(d2, docid_field = "doc_id", text_field = "text")
    toks <- tokens(corp, remove_punct = TRUE, remove_numbers = TRUE, remove_symbols = TRUE) |> tokens_tolower() |>
      tokens_compound(pattern = phrase(EN_COMPOUNDS), concatenator = "_") |> tokens_remove(stopwords("en"), padding = FALSE) |> tokens_select(min_nchar = 3)
    dfmat <- dfm(toks) |> dfm_trim(min_termfreq = 5, min_docfreq = 5) |> dfm_trim(max_docfreq = 0.5, docfreq_type = "prop")
    out <- convert(dfmat, to = "stm"); out$meta <- docvars(corp)[match(rownames(dfmat), docnames(corp)), ]
    out$meta$year <- as.numeric(out$meta$year); out$meta$source <- as.factor(out$meta$source)
    r <- run("en_policy", sprintf("%d", cap), out, 20, ~ source + s(year), FALSE, refb, code, ntr = sum(nfull > cap))
    res[[paste0("e", cap)]] <- r$sm; tops[[paste0("e", cap)]] <- r$tp
  }
}
f1 <- file.path(OUT, "policy_cap_요약.csv"); f2 <- file.path(OUT, "policy_cap_토픽.csv")
s <- rbindlist(res, fill = TRUE); t <- rbindlist(tops, fill = TRUE)
if (file.exists(f1)) { s <- rbind(fread(f1)[!domain %in% doms], s, fill = TRUE); t <- rbind(fread(f2)[!domain %in% doms], t, fill = TRUE) }
fwrite(s, f1); fwrite(t, f2); cat("완료\n")
