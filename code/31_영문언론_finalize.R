# 31. [카테고리분리] 영문언론(ProQuest) 단독 코퍼스 — 최종 K 모델 피팅
# 입력: STM_분석/결과/en_news_out.rds (30번 스크립트 산출물)
# 출력: STM_분석/결과/en_news_final.rds, en_news_topic_summary.json
# K 선정 근거: searchK(8/12/16/20) 결과, (semcoh, exclusivity) 좌표 기준 파레토 분석 —
#   K=16은 K=20에 exclusivity(9.524<9.573)·semcoh(-97.60<-96.76)·heldout(-7.302<-7.277) 전부
#   열세라 파레토 열위로 배제. 나머지 실질 후보는 K=8(semcoh -84.10, exclus 9.285)과
#   K=20(semcoh -96.76, exclus 9.573) 양극단뿐 — K=12는 exclus 이득(+0.257)이 8→12 구간에
#   집중되고 12→16 구간은 사실상 정체(exclus 오히려 -0.018)라 파레토 프론티어상 비교우위가
#   약함. 2,389건·26년치 뉴스 담론의 주제 다양성을 K=8로는 충분히 분해하기 어렵다고 판단해
#   K=20 채택(영문학술과 동일 스케일이라 도메인 간 비교 가능성도 유지됨).

library(stm)
library(jsonlite)

BASE <- "PROJECT_ROOT/STM_분석"
K_CHOSEN <- 20

out <- readRDS(file.path(BASE, "결과/en_news_out.rds"))

set.seed(42)
mod <- stm(out$documents, out$vocab, K = K_CHOSEN,
           prevalence = ~ s(year),
           data = out$meta, init.type = 'Spectral')
saveRDS(mod, file.path(BASE, "결과/en_news_final.rds"))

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
write_json(topic_summary, file.path(BASE, "결과/en_news_topic_summary.json"),
           auto_unbox = TRUE, force = TRUE)
cat('영문언론 최종모델(K=', K_CHOSEN, ') 완료\n')
