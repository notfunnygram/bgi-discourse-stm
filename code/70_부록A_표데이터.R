# 70. 부록 A-3(국문 정책 최종)·A-5(영문 정책 2026 제외) 표 데이터 — 논문 토픽 번호 기준 (2026-11-25)
suppressPackageStartupMessages({ library(stm); library(data.table) })
BASE <- "PROJECT_ROOT/STM_분석"; OUT <- file.path(BASE, "결과_심사보완_최종")
codes <- fread(file.path(BASE, "결과_심사보완/amio_codes_thesis.csv")); codes[domain == "kr_policy" & topic == 4, code := "M"]
mp <- fread(file.path(BASE, "결과_2026제외/compare_topics_en_policy.csv"))
mk <- function(dk, m, o, titles, ord) {
  mod <- readRDS(file.path(BASE, m)); out <- readRDS(file.path(BASE, o))
  lab <- labelTopics(mod, n = 8); td <- findThoughts(mod, texts = titles, n = 3)
  rbindlist(lapply(seq_along(ord), function(t) { k <- ord[t]
    data.table(domain = dk, topic = t, prev = 100 * mean(mod$theta[, k]), code = codes[domain == dk & topic == t]$code,
               prob = paste(lab$prob[k, ], collapse = ", "), frex = paste(lab$frex[k, ], collapse = ", "),
               docs = paste(sprintf("%s %s", c("①","②","③"), substr(td$docs[[k]], 1, 90)), collapse = " ")) }))
}
kp <- readRDS(file.path(BASE, "결과_국문정책_최종/kr_policy_out.rds"))
a3 <- mk("kr_policy", "결과_국문정책_최종/kr_policy_final.rds", "결과_국문정책_최종/kr_policy_out.rds", kp$meta$title, c(4, 1, 2, 6, 3, 8, 5, 7))
ep <- readRDS(file.path(BASE, "결과_2026제외/en_policy_out.rds"))
et <- fread(file.path(BASE, "데이터/카테고리분리_영문정책_STM입력.csv"), select = c("doc_id", "title"))
a5 <- mk("en_policy", "결과_2026제외/en_policy_final.rds", "결과_2026제외/en_policy_out.rds", et$title[match(names(ep$documents), et$doc_id)], mp[order(old_topic)]$new_topic)
res <- rbind(a3, a5)[order(domain, -prev)]; res[, rank := seq_len(.N), by = domain]
fwrite(res, file.path(OUT, "13_부록A3_A5_표데이터.csv")); print(res[, .(domain, rank, topic, prev = round(prev, 2), code)])
