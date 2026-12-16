# 07. K=20 최종 모델 피팅 + 토픽 라벨/대표문서 추출
# 입력: STM_분석/결과/stm_out.rds (06 스크립트 산출물)
# 출력: STM_분석/결과/stm_final_k20.rds, stm_topic_summary.json
#
# K=20 선택 근거: searchK 결과 K가 커질수록 exclusivity는 계속 상승, semantic
# coherence는 계속 하락하는 전형적 트레이드오프 곡선의 굴절 지점에 위치하면서,
# 실제 토픽 내용 검토 결과 도시침수·생태계서비스지불제·블루카본 등 세분화된
# 정책 이슈를 충분히 구분하는 동시에 지나치게 잘게 쪼개지지는 않았음.

library(stm)
library(jsonlite)

BASE <- "PROJECT_ROOT/STM_분석"
out <- readRDS(file.path(BASE, "결과/stm_out.rds"))

set.seed(42)
mod <- stm(out$documents, out$vocab, K = 20,
           prevalence = ~ source + s(year),
           data = out$meta, init.type = 'Spectral')
saveRDS(mod, file.path(BASE, "결과/stm_final_k20.rds"))

lab <- labelTopics(mod, n = 10)
prop <- colMeans(mod$theta)
topdocs <- findThoughts(mod, texts = out$meta$title, n = 3)

topic_summary <- list()
for (k in 1:20) {
  topic_summary[[k]] <- list(
    topic = k,
    prob_terms = paste(lab$prob[k, ], collapse = ', '),
    frex_terms = paste(lab$frex[k, ], collapse = ', '),
    mean_prevalence = prop[k],
    top_docs = topdocs$docs[[k]]
  )
}
write_json(topic_summary, file.path(BASE, "결과/stm_topic_summary.json"),
           auto_unbox = TRUE, force = TRUE)
cat('완료\n')
