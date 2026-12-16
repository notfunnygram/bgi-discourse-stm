# 06. STM 전처리(DFM) + 토픽수(K) 탐색
# 입력: STM_분석/데이터/국문_STM입력_전체_260921.csv (05_코퍼스통합_형태소분석.py 산출물)
# 출력: STM_분석/결과/stm_out.rds (전처리된 documents/vocab/meta)
#       STM_분석/결과/stm_searchK.rds, stm_searchK_diag.csv

library(quanteda)
library(stm)

BASE <- "PROJECT_ROOT/STM_분석"

df <- read.csv(file.path(BASE, "데이터/국문_STM입력_전체_260921.csv"), stringsAsFactors = FALSE)
cat('문서 수:', nrow(df), '\n')

corp <- corpus(df, docid_field = 'doc_id', text_field = 'doc_text')
toks <- tokens(corp)  # 이미 형태소분석된 공백구분 토큰이므로 추가 분리만 수행
dfmat <- dfm(toks)
dfmat <- dfm_trim(dfmat, min_termfreq = 3, min_docfreq = 3)
cat('DFM 차원:', dim(dfmat), '\n')

out <- convert(dfmat, to = 'stm')
out$meta <- docvars(corp)[match(rownames(dfmat), docnames(corp)), ]
out$meta$year <- as.numeric(out$meta$year)
out$meta$source <- as.factor(out$meta$source)

saveRDS(out, file.path(BASE, "결과/stm_out.rds"))
cat('전처리 완료, 어휘수:', length(out$vocab), '\n')

set.seed(42)
kres <- searchK(out$documents, out$vocab, K = c(10, 15, 20, 25, 30),
                 prevalence = ~ source + s(year),
                 data = out$meta, init.type = 'Spectral')
saveRDS(kres, file.path(BASE, "결과/stm_searchK.rds"))

diag <- as.data.frame(lapply(kres$results, unlist))
write.csv(diag, file.path(BASE, "결과/stm_searchK_diag.csv"), row.names = FALSE)
print(diag[, c('K', 'exclus', 'semcoh', 'heldout', 'residual')])
cat('searchK 완료\n')
