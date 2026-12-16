# 66. K 민감도(채택 K±5; 국문 정책 ±4) — 범주 비중과 I 토픽 유무 비교 (2026-11-25, 심사위원 의견 10·지도교수 보완방향)
# 사용: Rscript 66_K민감도_재적합.R <domain>
# 방법: 최종 모델과 같은 입력(out)·사양으로 K만 바꿔 재적합 → 새 토픽마다 최종 모델 토픽과 β 코사인 유사도가 가장
#       높은 토픽의 A/M/I/O 코드를 승계(간이 정렬) → 범주 비중 계산. 대응 유사도가 0.5 미만인 토픽은 '신규'로 표시하고
#       상위어에 적응·완화 사전어가 함께 있는지(I 후보)를 함께 기록한다.
#       영문 학술은 79,801건 전체 재적합 대신 15% 무작위 하위표본(seed 2026)으로 K=15/20/25를 적합해 비교한다.
suppressPackageStartupMessages({ library(stm); library(data.table) })
BASE <- "PROJECT_ROOT/STM_분석"; OUT <- file.path(BASE, "결과_K민감도"); dir.create(OUT, showWarnings = FALSE)
dk <- commandArgs(TRUE)[1]
cfg <- list(
  academic    = list(m = "결과/academic_final.rds", o = "결과/academic_out.rds", K = 15, Ks = c(10, 20), f = ~ source + s(year)),
  news        = list(m = "결과/news_final.rds", o = "결과/news_out.rds", K = 16, Ks = c(11, 21), f = ~ s(year)),
  kr_policy   = list(m = "결과_국문정책_최종/kr_policy_final.rds", o = "결과_국문정책_최종/kr_policy_out.rds", K = 8, Ks = c(12), f = ~ source + s(year), L1 = TRUE,
                     ord = c(4, 1, 2, 6, 3, 8, 5, 7)),
  en_policy   = list(m = "결과_2026제외/en_policy_final.rds", o = "결과_2026제외/en_policy_out.rds", K = 20, Ks = c(15, 25), f = ~ source + s(year)),
  en_news     = list(m = "결과/en_news_final.rds", o = "결과/en_news_out.rds", K = 20, Ks = c(15, 25), f = ~ s(year)),
  en_academic = list(m = "결과_2026제외/en_academic_final.rds", o = "결과_2026제외/en_academic_out.rds", K = 20, Ks = c(15, 20, 25), f = ~ source + s(year), sub = 0.15, maxem = 75))[[dk]]
codes <- fread(file.path(BASE, "결과_심사보완/amio_codes_thesis.csv"))[domain == dk][order(topic)]
if (dk == "kr_policy") codes[topic == 4, code := "M"]
ref <- readRDS(file.path(BASE, cfg$m)); out <- readRDS(file.path(BASE, cfg$o))
lb <- ref$beta$logbeta[[1]]
if (!is.null(cfg$ord)) lb <- lb[cfg$ord, ]
if (dk == "en_policy") { mp <- fread(file.path(BASE, "결과_2026제외/compare_topics_en_policy.csv")); lb <- lb[mp[order(old_topic)]$new_topic, ] }
refb <- exp(lb); colnames(refb) <- ref$vocab; code <- setNames(codes$code, paste0("T", codes$topic))
docs <- out$documents; meta <- out$meta
if (!is.null(cfg$sub)) {
  set.seed(2026); ix <- sort(sample(length(docs), round(cfg$sub * length(docs))))
  pd <- prepDocuments(docs[ix], out$vocab, meta[ix, ], verbose = FALSE); docs <- pd$documents; vocab <- pd$vocab; meta <- pd$meta
} else vocab <- out$vocab
meta$year <- as.numeric(meta$year); if (!is.null(meta$source)) meta$source <- as.factor(meta$source)
dA <- c("flood","flooding","stormwater","runoff","drought","heat","adaptation","resilience","inundation","vulnerability","risk","disaster",
        "홍수","침수","폭염","가뭄","열섬","적응","재해","방재","취약성","회복력","재난","배수","유출")
dM <- c("carbon","emission","emissions","mitigation","greenhouse","ghg","co2","sequestration","energy","renewable","neutrality",
        "탄소","온실가스","탄소중립","이산화탄소","흡수원","감축","에너지","배출","재생에너지")
res <- list(); tops <- list()
for (K in cfg$Ks) {
  t0 <- Sys.time(); set.seed(42)
  a <- list(docs, vocab, K = K, prevalence = cfg$f, data = meta, init.type = "Spectral", verbose = FALSE)
  if (isTRUE(cfg$L1)) a$gamma.prior <- "L1"; if (!is.null(cfg$maxem)) a$max.em.its <- cfg$maxem
  m <- do.call(stm, a); saveRDS(m, file.path(OUT, sprintf("%s_K%d.rds", dk, K)))
  nb <- exp(m$beta$logbeta[[1]]); colnames(nb) <- vocab; cv <- intersect(vocab, colnames(refb))
  A <- refb[, cv]; B <- nb[, cv]; S <- (B %*% t(A)) / outer(sqrt(rowSums(B^2)), sqrt(rowSums(A^2)))
  best <- apply(S, 1, which.max); cs <- apply(S, 1, max); nc <- code[best]
  lab <- labelTopics(m, n = 15); prev <- colMeans(m$theta)
  hitA <- apply(lab$prob, 1, function(w) sum(w %in% dA)); hitM <- apply(lab$prob, 1, function(w) sum(w %in% dM))
  tops[[as.character(K)]] <- data.table(domain = dk, K = K, topic = 1:K, prev = round(100 * prev, 2), matched = paste0("T", best), cosine = round(cs, 3),
    code = nc, new_topic = cs < 0.5, dictA = hitA, dictM = hitM, I_candidate = hitA > 0 & hitM > 0,
    prob = apply(lab$prob, 1, paste, collapse = ", "))
  sh <- sapply(c("A","M","I","O"), function(c) 100 * sum(prev[nc == c]))
  res[[as.character(K)]] <- data.table(domain = dk, K = K, n_docs = length(docs), A = sh["A"], M = sh["M"], I = sh["I"], O = sh["O"],
    A_gt_M = sh["A"] > sh["M"], n_I_topics = sum(nc == "I"), n_new_topics = sum(cs < 0.5), n_I_candidates_dict = sum(hitA > 0 & hitM > 0),
    minutes = round(as.numeric(difftime(Sys.time(), t0, units = "mins")), 1))
  print(res[[as.character(K)]])
}
fwrite(rbindlist(res), file.path(OUT, sprintf("%s_요약.csv", dk))); fwrite(rbindlist(tops), file.path(OUT, sprintf("%s_토픽.csv", dk)))
cat("완료", dk, "\n")
