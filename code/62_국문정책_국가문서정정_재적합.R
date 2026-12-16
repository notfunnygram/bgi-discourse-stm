# 62. 국문정책 — 국가문서 정정(NP_03·NP_14 추가, NP_05 재추출, NP_07 메타 정정, NP_23 국문본) 후 재적합 및 기존 모델과 비교 (2026-11-23)
# 입력 : 데이터/카테고리분리_국문정책_STM입력_v2_국가문서정정.csv (61번 출력, 79건)
# 출력 : 결과_국가문서정정/kr_policy_out.rds, kr_policy_final.rds, kr_policy_topic_summary.json
#        결과_심사보완/11_국문정책_국가문서정정_토픽대응.csv
# 사양 : 45번과 완전히 동일(min_termfreq=3, min_docfreq=3, K=8, set.seed(42),
#        prevalence ~ source + s(year), Spectral, gamma.prior='L1'). 기존 결과/ 산출물은 건드리지 않음.

suppressPackageStartupMessages({ library(quanteda); library(stm); library(jsonlite) })
BASE <- "PROJECT_ROOT/STM_분석"
OUT  <- file.path(BASE, "결과_국가문서정정"); dir.create(OUT, showWarnings = FALSE)

df <- read.csv(file.path(BASE, "데이터/카테고리분리_국문정책_STM입력_v2_국가문서정정.csv"), stringsAsFactors = FALSE)
cat("문서 수:", nrow(df), "\n")
corp <- corpus(df, docid_field = "doc_id", text_field = "doc_text")
toks <- tokens(corp, remove_punct = TRUE, remove_symbols = TRUE)
dfmat <- dfm_trim(dfm(toks), min_termfreq = 3, min_docfreq = 3)
cat("DFM 차원:", dim(dfmat), "\n")
out <- convert(dfmat, to = "stm")
out$meta <- docvars(corp)[match(rownames(dfmat), docnames(corp)), ]
out$meta$year <- as.numeric(out$meta$year)
out$meta$source <- as.factor(out$meta$source)
saveRDS(out, file.path(OUT, "kr_policy_out.rds"))

K <- 8
set.seed(42)
mod <- stm(out$documents, out$vocab, K = K, prevalence = ~ source + s(year),
           data = out$meta, init.type = "Spectral", gamma.prior = "L1", verbose = FALSE)
saveRDS(mod, file.path(OUT, "kr_policy_final.rds"))

lab <- labelTopics(mod, n = 10); prop <- colMeans(mod$theta)
td  <- findThoughts(mod, texts = out$meta$title, n = 3)
write_json(lapply(1:K, function(k) list(topic = k,
  prob_terms = paste(lab$prob[k, ], collapse = ", "), frex_terms = paste(lab$frex[k, ], collapse = ", "),
  mean_prevalence = prop[k], top_docs = td$docs[[k]])),
  file.path(OUT, "kr_policy_topic_summary.json"), auto_unbox = TRUE, force = TRUE)

# ---- 기존 모델과 토픽 대응(공통 어휘 beta 코사인 유사도, 헝가리안 대신 탐욕적 1:1) ----
old_mod <- readRDS(file.path(BASE, "결과/kr_policy_final.rds"))
old_out <- readRDS(file.path(BASE, "결과/kr_policy_out.rds"))
cv <- intersect(old_out$vocab, out$vocab)
bo <- exp(old_mod$beta$logbeta[[1]])[, match(cv, old_out$vocab)]
bn <- exp(mod$beta$logbeta[[1]])[, match(cv, out$vocab)]
cosm <- function(a, b) (a %*% t(b)) / outer(sqrt(rowSums(a^2)), sqrt(rowSums(b^2)))
S <- cosm(bo, bn)                      # 행 = 기존 토픽, 열 = 새 토픽
map <- rep(NA_integer_, K); Sx <- S
for (i in 1:K) { ij <- which(Sx == max(Sx), arr.ind = TRUE)[1, ]; map[ij[1]] <- ij[2]; Sx[ij[1], ] <- -1; Sx[, ij[2]] <- -1 }
old_lab <- labelTopics(old_mod, n = 7)
res <- data.frame(old_topic = 1:K, new_topic = map,
                  cosine = round(S[cbind(1:K, map)], 3),
                  old_prev = round(100 * colMeans(old_mod$theta), 2),
                  new_prev = round(100 * prop[map], 2),
                  old_prob = apply(old_lab$prob, 1, paste, collapse = ", "),
                  new_prob = apply(lab$prob[map, , drop = FALSE], 1, paste, collapse = ", "),
                  new_top_docs = sapply(map, function(k) paste(td$docs[[k]], collapse = " / ")))
print(res[, 1:5])
write.csv(res, file.path(BASE, "결과_심사보완/11_국문정책_국가문서정정_토픽대응.csv"), row.names = FALSE, fileEncoding = "UTF-8")

# NP_05·NP_23 문서의 새 theta
idx <- match(c("NP_03", "NP_05", "NP_07", "NP_14", "NP_23"), rownames(dfmat))
th <- round(mod$theta[idx, map], 3); dimnames(th) <- list(c("NP_03", "NP_05", "NP_07", "NP_14", "NP_23"), paste0("oldT", 1:K))
print(th)
cat("완료\n")
