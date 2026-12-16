# 16. [카테고리분리] 학술(RISS+KCI) 단독 코퍼스 — 최종 K 모델 피팅
# 입력: STM_분석/결과/academic_out.rds (15번 스크립트 산출물)
# 출력: STM_분석/결과/academic_final.rds, academic_topic_summary.json
# K 선정 근거: searchK(10/15/20/25) 결과 — exclusivity 개선폭이 10→15에서 +0.182로
# 크다가 15→20에서 +0.032로 거의 정체(전체 구간 중 가장 작은 증가폭), semcoh는
# 15→20 구간에서 -2.77 악화(10→15의 -5.33보다는 완만하지만 계속 나빠짐). 1,536건으로
# 통합모델(2,083건)보다 문서수가 적은 점도 고려해 K=15를 채택.

library(stm)
library(jsonlite)

BASE <- "PROJECT_ROOT/STM_분석"
K_CHOSEN <- 15

out <- readRDS(file.path(BASE, "결과/academic_out.rds"))

set.seed(42)
mod <- stm(out$documents, out$vocab, K = K_CHOSEN,
           prevalence = ~ source + s(year),
           data = out$meta, init.type = 'Spectral')
saveRDS(mod, file.path(BASE, "결과/academic_final.rds"))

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
write_json(topic_summary, file.path(BASE, "결과/academic_topic_summary.json"),
           auto_unbox = TRUE, force = TRUE)
cat('학술 최종모델(K=', K_CHOSEN, ') 완료\n')
