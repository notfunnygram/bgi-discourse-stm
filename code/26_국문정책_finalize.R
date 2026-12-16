# 26. [카테고리분리] 국문정책 단독 코퍼스 — 최종 K 모델 피팅
# 입력: STM_분석/결과/kr_policy_out.rds (25번 산출물)
# 출력: STM_분석/결과/kr_policy_final.rds, kr_policy_topic_summary.json
# [2026-09-28 재실행] 2만자→20만자 cutoff 상향 이후 재조립된 코퍼스로 searchK 재확인 —
# K=8이 K=6·K=10을 exclus·semcoh·heldout·residual 4개 지표 전부에서 파레토 우위로 압도
# (K=10은 8 대비 4개 지표 전부 악화 — 명확한 과적합 신호). cutoff 수정 전과 동일하게
# K=8 채택, 선정 자체는 바뀌지 않고 재확인된 것.

library(stm)
library(jsonlite)

BASE <- "PROJECT_ROOT/STM_분석"
K_CHOSEN <- 8

out <- readRDS(file.path(BASE, "결과/kr_policy_out.rds"))

set.seed(42)
mod <- stm(out$documents, out$vocab, K = K_CHOSEN,
           prevalence = ~ source + s(year),
           data = out$meta, init.type = 'Spectral',
           gamma.prior = 'L1')
saveRDS(mod, file.path(BASE, "결과/kr_policy_final.rds"))

lab <- labelTopics(mod, n = 10)
prop <- colMeans(mod$theta)
topdocs <- findThoughts(mod, texts = out$meta$title, n = 3)

topic_summary <- list()
for (k in 1:K_CHOSEN) {
  topic_summary[[k]] <- list(
    topic = k,
    prob_terms = paste(lab$prob[k, ], collapse = ', '),
    frex_terms = paste(lab$frex[k, ], collapse = ', '),
    mean_prevalence = prop[k],
    top_docs = topdocs$docs[[k]]
  )
}
write_json(topic_summary, file.path(BASE, "결과/kr_policy_topic_summary.json"),
           auto_unbox = TRUE, force = TRUE)
cat('국문정책 최종모델(K=', K_CHOSEN, ') 완료\n')
