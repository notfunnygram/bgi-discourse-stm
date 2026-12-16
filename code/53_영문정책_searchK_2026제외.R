# 53. 영문 정책 searchK 진단(논문 그림 3-6) 재계산: 발행연도 2026 문서 제외 코퍼스(결과_2026제외/en_policy_out.rds)
# 사양은 21번 스크립트와 동일(K=8,12,16,20, prevalence~source+s(year), Spectral, set.seed(42)).
# 출력: 결과_2026제외/en_policy_searchK.rds, en_policy_searchK_diag.csv
library(stm)
BASE <- "PROJECT_ROOT/STM_분석"
out <- readRDS(file.path(BASE, "결과_2026제외/en_policy_out.rds"))
set.seed(42)
kres <- searchK(out$documents, out$vocab, K = c(8, 12, 16, 20), prevalence = ~ source + s(year),
                data = out$meta, init.type = "Spectral")
saveRDS(kres, file.path(BASE, "결과_2026제외/en_policy_searchK.rds"))
diag <- as.data.frame(lapply(kres$results, unlist))
write.csv(diag, file.path(BASE, "결과_2026제외/en_policy_searchK_diag.csv"), row.names = FALSE)
print(diag[, c("K", "exclus", "semcoh", "heldout", "residual")])
cat("영문정책 searchK(2026 제외) 완료\n")
