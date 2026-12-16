# 25. [카테고리분리] 국문정책(국가급+KEI+KRIHS, 79건) 단독 코퍼스 — 토픽수(K) 탐색
# 입력: STM_분석/데이터/카테고리분리_국문정책_STM입력.csv (23번 스크립트 산출물)
# 출력: STM_분석/결과/kr_policy_out.rds, kr_policy_searchK.rds, kr_policy_searchK_diag.csv
# 79건으로 4개 분리모델 중 가장 작은 코퍼스 — K 후보를 작게 잡음(4/6/8/10).
# [2026-09-28] remove_punct=TRUE 추가 — 재실행 후 토픽 상위어에 "."이 섞여있는 것을 발견
# (국문학술·언론 도메인은 0건인데 국문정책만 발생 — 정책문서 특유의 번호매기기("1.", "가.")
# 표기가 Kiwi에서 NNG/NNP/SL 태그로 잘못 분류된 것으로 추정). 15/17번(학술/언론)은 원래도
# remove_punct 없이 문제가 없었으나, 정책 도메인 자체 품질 문제라 이 스크립트에서만 추가.

library(quanteda)
library(stm)

BASE <- "PROJECT_ROOT/STM_분석"

df <- read.csv(file.path(BASE, "데이터/카테고리분리_국문정책_STM입력.csv"), stringsAsFactors = FALSE)
cat('문서 수:', nrow(df), '\n')
print(table(df$source))

corp <- corpus(df, docid_field = 'doc_id', text_field = 'doc_text')
toks <- tokens(corp, remove_punct = TRUE, remove_symbols = TRUE)
dfmat <- dfm(toks)
dfmat <- dfm_trim(dfmat, min_termfreq = 3, min_docfreq = 3)
cat('DFM 차원:', dim(dfmat), '\n')

out <- convert(dfmat, to = 'stm')
out$meta <- docvars(corp)[match(rownames(dfmat), docnames(corp)), ]
out$meta$year <- as.numeric(out$meta$year)
out$meta$source <- as.factor(out$meta$source)

saveRDS(out, file.path(BASE, "결과/kr_policy_out.rds"))
cat('전처리 완료, 어휘수:', length(out$vocab), '\n')

set.seed(42)
kres <- searchK(out$documents, out$vocab, K = c(4, 6, 8, 10),
                 prevalence = ~ source + s(year),
                 data = out$meta, init.type = 'Spectral')
saveRDS(kres, file.path(BASE, "결과/kr_policy_searchK.rds"))

diag <- as.data.frame(lapply(kres$results, unlist))
write.csv(diag, file.path(BASE, "결과/kr_policy_searchK_diag.csv"), row.names = FALSE)
print(diag[, c('K', 'exclus', 'semcoh', 'heldout', 'residual')])
cat('국문정책 searchK 완료\n')
