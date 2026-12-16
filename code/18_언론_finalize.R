# 18. [카테고리분리] 언론(BIGKinds) 단독 코퍼스 — 최종 K 모델 피팅
# 입력: STM_분석/결과/news_out.rds (17번 스크립트 산출물)
# 출력: STM_분석/결과/news_final.rds, news_topic_summary.json
# K 선정 근거: searchK(5/8/12/16/20) 결과 — held-out우도가 K=16에서 최고(-6.713)였다가
# K=20에서 오히려 악화(-6.725, 과적합 신호), 잔차도 K=16에서 1.555로 저점을 찍은 뒤
# K=20에서 사실상 정체(1.556), semcoh도 K=16(-63.41)이 K=12(-68.12)·K=20(-68.15)보다
# 더 좋음 — 4개 지표 중 3개가 K=16을 국소 최적점으로 가리켜 K=16 채택.

library(stm)
library(jsonlite)

BASE <- "PROJECT_ROOT/STM_분석"
K_CHOSEN <- 16

out <- readRDS(file.path(BASE, "결과/news_out.rds"))

set.seed(42)
mod <- stm(out$documents, out$vocab, K = K_CHOSEN,
           prevalence = ~ s(year),
           data = out$meta, init.type = 'Spectral')
saveRDS(mod, file.path(BASE, "결과/news_final.rds"))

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
write_json(topic_summary, file.path(BASE, "결과/news_topic_summary.json"),
           auto_unbox = TRUE, force = TRUE)
cat('언론 최종모델(K=', K_CHOSEN, ') 완료\n')
