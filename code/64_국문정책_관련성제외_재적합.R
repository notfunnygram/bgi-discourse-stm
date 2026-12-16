# 64. 국문정책 — BGI 관련성 제외 기준 적용 후 재적합 (2026-11-25, 최종심사 보완: 심사위원 의견 1, 지도교수 보완방향)
# 제외 기준(두 조건 모두 충족): (1) 주제가 BGI 관련 담론 영역(물·녹지 기반 시설과 공간계획, 생태계서비스의
#   공간적 평가·관리, 국가 기후 적응·완화 계획) 밖 — 환경의식 조사, 협약 이행사업 운영, 시설 건립계획,
#   재생에너지 입지, 토양, 환경 전반의 경제가치 추정; (2) BGI 핵심어 밀도 < 2.5/1,000토큰
#   (결과_심사보완/09_국문정책_77건_관련성점검.csv). 해당 16건 제외 → 79건 중 63건.
# 입력 : 데이터/카테고리분리_국문정책_STM입력_v2_국가문서정정.csv (61번, 79건)
# 출력 : 데이터/카테고리분리_국문정책_STM입력_v3_관련성제외.csv, 결과_국문정책_최종/kr_policy_{out,final}.rds,
#        결과_심사보완/12_국문정책_관련성제외_토픽대응.csv
# 사양 : 45번과 동일(min_termfreq=3, min_docfreq=3, K=8, seed 42, Spectral, L1, prevalence ~ source + s(year))
suppressPackageStartupMessages({ library(quanteda); library(stm); library(jsonlite) })
BASE <- "PROJECT_ROOT/STM_분석"
OUT  <- file.path(BASE, "결과_국문정책_최종"); dir.create(OUT, showWarnings = FALSE)
EXCL <- c("KEI_732910","KEI_726258","KEI_726152","KEI_721894","KEI_721734","KEI_715812","KEI_707839","KEI_707836",
          "KEI_707818","KEI_733516","KEI_740941","KEI_700175","KEI_697029","KEI_696595","KEI_745376","KEI_721735")
df <- read.csv(file.path(BASE, "데이터/카테고리분리_국문정책_STM입력_v2_국가문서정정.csv"), stringsAsFactors = FALSE)
stopifnot(all(EXCL %in% df$doc_id))
df <- df[!df$doc_id %in% EXCL, ]
write.csv(df, file.path(BASE, "데이터/카테고리분리_국문정책_STM입력_v3_관련성제외.csv"), row.names = FALSE, fileEncoding = "UTF-8")
cat("문서 수:", nrow(df), "\n"); print(table(df$source))
corp <- corpus(df, docid_field = "doc_id", text_field = "doc_text")
dfmat <- dfm_trim(dfm(tokens(corp, remove_punct = TRUE, remove_symbols = TRUE)), min_termfreq = 3, min_docfreq = 3)
out <- convert(dfmat, to = "stm")
out$meta <- docvars(corp)[match(rownames(dfmat), docnames(corp)), ]
out$meta$year <- as.numeric(out$meta$year); out$meta$source <- as.factor(out$meta$source)
saveRDS(out, file.path(OUT, "kr_policy_out.rds"))
K <- 8; set.seed(42)
mod <- stm(out$documents, out$vocab, K = K, prevalence = ~ source + s(year), data = out$meta,
           init.type = "Spectral", gamma.prior = "L1", verbose = FALSE)
saveRDS(mod, file.path(OUT, "kr_policy_final.rds"))
lab <- labelTopics(mod, n = 10); prop <- colMeans(mod$theta); td <- findThoughts(mod, texts = out$meta$title, n = 5)
write_json(lapply(1:K, function(k) list(topic = k, prob_terms = paste(lab$prob[k, ], collapse = ", "),
  frex_terms = paste(lab$frex[k, ], collapse = ", "), mean_prevalence = prop[k], top_docs = td$docs[[k]])),
  file.path(OUT, "kr_policy_topic_summary.json"), auto_unbox = TRUE, force = TRUE)
# 기존(논문) 모델과 대응
old_mod <- readRDS(file.path(BASE, "결과/kr_policy_final.rds")); old_out <- readRDS(file.path(BASE, "결과/kr_policy_out.rds"))
cv <- intersect(old_out$vocab, out$vocab)
bo <- exp(old_mod$beta$logbeta[[1]])[, match(cv, old_out$vocab)]; bn <- exp(mod$beta$logbeta[[1]])[, match(cv, out$vocab)]
S <- (bo %*% t(bn)) / outer(sqrt(rowSums(bo^2)), sqrt(rowSums(bn^2)))
write.csv(round(S, 3), file.path(BASE, "결과_심사보완/12_국문정책_관련성제외_코사인행렬.csv"), fileEncoding = "UTF-8")
best_old <- apply(S, 2, which.max)
res <- data.frame(new_topic = 1:K, prev = round(100 * prop, 2), best_old = best_old, cosine = round(apply(S, 2, max), 3),
                  prob = apply(lab$prob, 1, paste, collapse = ", "), frex = apply(lab$frex, 1, paste, collapse = ", "),
                  top_docs = sapply(1:K, function(k) paste(td$docs[[k]], collapse = " / ")))
write.csv(res, file.path(BASE, "결과_심사보완/12_국문정책_관련성제외_토픽대응.csv"), row.names = FALSE, fileEncoding = "UTF-8")
print(res[, 1:4]); print(round(S, 2))
