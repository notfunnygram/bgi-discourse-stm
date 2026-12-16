# 80. 단어빈도(TF) 상위 100개 어휘 — 6개 도메인 최종 STM 입력(out$documents) 기준 (2026-12-15, 최종심사 심사위원 의견)
# 3장 제2절 1(탐색적 분석) "TF 상위 100개 용어"의 결과. STM에 실제로 들어간 문서-단어 행렬에서 어휘별 총 출현 빈도와
# 문서빈도를 센다. 어휘는 각 도메인 STM 입력 어휘(문서빈도 하한·50% 상한, 불용어 제외 적용 후)이다.
# 출력: 결과_TF_연관어/tf_top100_<domain>.csv, vocab_<domain>.txt(연관어 분석용 어휘 목록)
suppressPackageStartupMessages(library(data.table))
BASE <- "PROJECT_ROOT/STM_분석"; OUT <- file.path(BASE, "결과_TF_연관어"); dir.create(OUT, showWarnings = FALSE)
src <- c(kr_academic = "결과/academic_out.rds", kr_news = "결과/news_out.rds", kr_policy = "결과_국문정책_최종/kr_policy_out.rds",
         en_academic = "결과_2026제외/en_academic_out.rds", en_policy = "결과_2026제외/en_policy_out.rds", en_news = "결과/en_news_out.rds")
EXCL_EN_POLICY <- c("accessed","annex","appendix","authorized","cent","disclosure","epa","epa’s","fao","ipcc","iucn","ministry","oecd","programmes","tribal","u.s","unep","page","pages","per_cent","case_study","environment_programme","federal_agencies","nations_environment","protection_agency","u.s_environmental")
for (d in names(src)) {
  out <- readRDS(file.path(BASE, src[[d]]))
  V <- length(out$vocab); tf <- numeric(V); dfq <- numeric(V)
  for (doc in out$documents) { tf[doc[1, ]] <- tf[doc[1, ]] + doc[2, ]; dfq[doc[1, ]] <- dfq[doc[1, ]] + 1 }
  dt <- data.table(term = out$vocab, tf = tf, docfreq = dfq)[order(-tf)]
  # 영문 정책은 그림 4-5(TF-IDF)와 같은 기관명·서식어 제외 목록을 적용한다(82번 연관어 후보와 동일, 2026-12-15 추가)
  if (d == "en_policy") dt <- dt[!term %in% EXCL_EN_POLICY]
  dt[, rank := .I]; dt[, share_per1k := round(1000 * tf / sum(tf), 2)]
  fwrite(dt[1:100, .(rank, term, tf, docfreq, share_per1k)], file.path(OUT, sprintf("tf_top100_%s.csv", d)))
  writeLines(out$vocab, file.path(OUT, sprintf("vocab_%s.txt", d)))
  cat(sprintf("%-12s 문서 %6d  어휘 %6d  총토큰 %10.0f  상위10: %s\n", d, length(out$documents), V, sum(tf), paste(dt$term[1:10], collapse = ", ")))
}
