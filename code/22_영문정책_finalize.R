# 22. [카테고리분리] 영문 정책(5개기관+IPCC) 단독 코퍼스 — 최종 K 모델 피팅
# 입력: STM_분석/결과/en_policy_out.rds (21번 스크립트 산출물)
# 출력: STM_분석/결과/en_policy_final.rds, en_policy_topic_summary.json
# [2026-09-28 재선정] 2만자→20만자 cutoff 상향(+ 인니어 문서 wb_28/wb_32 제외) 이후
# searchK(8/12/16/20) 재확인 — 어휘수가 훨씬 풍부해지며(37,927 terms) 기존과 다른 패턴 등장:
# exclusivity·heldout·residual이 K=20까지 전 구간 계속 개선, semcoh 악화폭은 오히려
# 8→12(-7.05)→12→16(-4.27)→16→20(-2.94)로 점점 완만해짐(기존엔 마지막 구간에서 급가속
# 했었음 — cutoff 수정 전 작은 어휘집합의 인공물이었던 것으로 추정). {semcoh,heldout,residual}
# 중 2개 이상이 동시 악화하는 구간이 8~20 전체에 없어(semcoh만 항상 악화, 나머지 둘은 계속
# 개선) 과적합 신호가 나타나지 않음 — K=20이 4개 지표 중 3개에서 파레토 우위, 다른 영문
# 도메인(학술 K=20)과 스케일도 맞아 K=20 채택.

library(stm)
library(jsonlite)

BASE <- "PROJECT_ROOT/STM_분석"
K_CHOSEN <- 20

out <- readRDS(file.path(BASE, "결과/en_policy_out.rds"))

set.seed(42)
mod <- stm(out$documents, out$vocab, K = K_CHOSEN,
           prevalence = ~ source + s(year),
           data = out$meta, init.type = 'Spectral')
saveRDS(mod, file.path(BASE, "결과/en_policy_final.rds"))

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
write_json(topic_summary, file.path(BASE, "결과/en_policy_topic_summary.json"),
           auto_unbox = TRUE, force = TRUE)
cat('영문정책 최종모델(K=', K_CHOSEN, ') 완료\n')
