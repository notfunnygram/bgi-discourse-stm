# 15. [카테고리분리] 학술(RISS+KCI) 단독 코퍼스 — 토픽수(K) 탐색
# 입력: STM_분석/데이터/카테고리분리_학술_STM입력.csv (14번 스크립트 산출물)
# 출력: STM_분석/결과/academic_out.rds, academic_searchK.rds, academic_searchK_diag.csv

library(quanteda)
library(stm)

BASE <- "PROJECT_ROOT/STM_분석"

df <- read.csv(file.path(BASE, "데이터/카테고리분리_학술_STM입력.csv"), stringsAsFactors = FALSE)
cat('문서 수:', nrow(df), '\n')
print(table(df$source))

corp <- corpus(df, docid_field = 'doc_id', text_field = 'doc_text')
toks <- tokens(corp)
dfmat <- dfm(toks)
dfmat <- dfm_trim(dfmat, min_termfreq = 3, min_docfreq = 3)
cat('DFM 차원:', dim(dfmat), '\n')

out <- convert(dfmat, to = 'stm')
out$meta <- docvars(corp)[match(rownames(dfmat), docnames(corp)), ]
out$meta$year <- as.numeric(out$meta$year)
out$meta$source <- as.factor(out$meta$source)

saveRDS(out, file.path(BASE, "결과/academic_out.rds"))
cat('전처리 완료, 어휘수:', length(out$vocab), '\n')

set.seed(42)
kres <- searchK(out$documents, out$vocab, K = c(10, 15, 20, 25),
                 prevalence = ~ source + s(year),
                 data = out$meta, init.type = 'Spectral')
saveRDS(kres, file.path(BASE, "결과/academic_searchK.rds"))

diag <- as.data.frame(lapply(kres$results, unlist))
write.csv(diag, file.path(BASE, "결과/academic_searchK_diag.csv"), row.names = FALSE)
print(diag[, c('K', 'exclus', 'semcoh', 'heldout', 'residual')])
cat('학술 searchK 완료\n')
