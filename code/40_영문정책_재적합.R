# 40. 영문 정책 도메인 — 복구된 연도로 STM 재적합
# 배경: 39번 스크립트로 복구한 실제 발행연도(결과/en_policy_out.rds의 meta$year에
#       이미 반영됨)를 사용해 22_영문정책_finalize.R과 동일한 사양으로 재적합한다.
#       기존 모델은 연도가 978/981건 동일값(2022)으로 사실상 무정보 공변량이었던
#       반면, 이번 모델은 2000~2026년에 걸친 실제 분포(25개 고유연도)를 반영한다.
# 결과: 토픽의 단어 구성·평균비중은 기존 모델과 거의 동일(토픽별 비중 차이
#       대부분 0.1%p 이내) — 즉 A/M/I/O 코딩은 그대로 유지. 달라진 것은 s(year)
#       추정이 실제로 의미를 가지게 되었다는 점이며, 이는 41번 스크립트의 H2
#       재검증에서 사용된다.
# 입력: 결과/en_policy_out.rds (연도 복구 반영됨)
# 출력: 결과/en_policy_final.rds, 결과/en_policy_topic_summary.json (둘 다 교체됨,
#       교체 전 원본은 결과/_backup_YYMMDD_HHMMSS/ 에 보관)

library(stm)
library(jsonlite)

BASE <- "PROJECT_ROOT/STM_분석"
K_CHOSEN <- 20

out <- readRDS(file.path(BASE, "결과/en_policy_out.rds"))
cat("year table (recovered):\n")
print(table(out$meta$year))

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
cat('영문정책 재적합(연도 복구) 완료, K=', K_CHOSEN, '\n')
