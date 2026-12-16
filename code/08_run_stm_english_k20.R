# 08. 영문 STM 전처리(DFM) + K=20 모델 피팅
# 입력: STM_분석/데이터/영문_STM입력_전체_260921.csv (12_영문코퍼스_조립.py 산출물)
# 출력: STM_분석/결과/en_stm_out.rds, en_stm_final_k20.rds, en_stm_topic_summary.json
#
# 국문(06/07번)과 달리 이 스크립트는 searchK를 거치지 않고 바로 K=20으로 피팅함 —
# 82,000~163,000건 규모에서 K=10~30 5개 값을 전부 탐색하면 시간이 매우 오래 걸려서,
# 국문 파일럿에서 이미 K=20이 exclusivity-semantic coherence 트레이드오프의 합리적
# 지점임을 확인한 것을 그대로 적용(동일 연구의 국문/영문 파일럿 간 K 비교가능성 확보
# 목적도 있음). 엄밀한 K 탐색이 필요하면 06번처럼 searchK()를 먼저 돌려볼 것.
#
# 이 스크립트가 나오기까지 실제로는 4차례 재학습이 있었음(자세한 경위는 상세 작업
# 로그·프로토콜 v28~v31 참고) — 매 차례 결과를 검토하며 collision 5종(permeab*/
# BMP/LID/SUDS/NbS)을 순차 발견해 11_영문_term_density_스크리닝.py를 수정했고,
# 이 스크립트 자체는 그 수정된 최종 코퍼스를 한 번에 학습하는 버전임. 즉 이 스크립트를
# 그대로 실행하면 4차례 반복 없이 바로 최종(v5) 결과가 재현됨.

library(quanteda)
library(stm)
library(jsonlite)

BASE <- "PROJECT_ROOT/STM_분석"

df <- read.csv(file.path(BASE, "데이터/영문_STM입력_전체_260921.csv"), stringsAsFactors = FALSE)
cat('문서 수:', nrow(df), '\n')

# BGI 복합어 사전(분해 방지용 compound phrase 목록) — Kiwi 사용자사전(05번 스크립트)의
# 영문판 역할. quanteda tokens_compound()로 공백구분 다중어를 밑줄(_) 결합 단일토큰화.
compounds <- list(
  c("nature", "based", "solution"), c("nature", "based", "solutions"),
  c("green", "infrastructure"), c("blue", "infrastructure"),
  c("blue", "green", "infrastructure"), c("low", "impact", "development"),
  c("sponge", "city"), c("sponge", "cities"),
  c("permeable", "pavement"), c("impervious", "surface"), c("impervious", "surfaces"),
  c("ecosystem", "service"), c("ecosystem", "services"),
  c("sustainable", "urban", "drainage"), c("best", "management", "practice"),
  c("best", "management", "practices"), c("water", "sensitive", "urban", "design"),
  c("integrated", "urban", "water", "management"), c("ecological", "infrastructure"),
  c("urban", "heat", "island"), c("blue", "carbon"), c("urban", "forest"),
  c("climate", "change"), c("climate", "crisis"), c("greenhouse", "gas"),
  c("nonpoint", "source", "pollution"), c("stormwater", "runoff"),
  c("rainfall", "runoff"), c("retention", "basin"), c("watershed", "management"),
  c("water", "quality"), c("water", "management"), c("water", "resource")
)

corp <- corpus(df, docid_field = 'doc_id', text_field = 'text')
toks <- tokens(corp, remove_punct = TRUE, remove_numbers = TRUE, remove_symbols = TRUE)
toks <- tokens_tolower(toks)
toks <- tokens_compound(toks, pattern = phrase(sapply(compounds, paste, collapse = ' ')), concatenator = '_')
toks <- tokens_remove(toks, stopwords('en'), padding = FALSE)
toks <- tokens_select(toks, min_nchar = 3)

dfmat <- dfm(toks)
dfmat <- dfm_trim(dfmat, min_termfreq = 10, min_docfreq = 10)
dfmat <- dfm_trim(dfmat, max_docfreq = 0.5, docfreq_type = 'prop')
cat('DFM 차원:', dim(dfmat), '\n')

out <- convert(dfmat, to = 'stm')
out$meta <- docvars(corp)[match(rownames(dfmat), docnames(corp)), ]
out$meta$year <- as.numeric(out$meta$year)
out$meta$source <- as.factor(out$meta$source)
saveRDS(out, file.path(BASE, "결과/en_stm_out.rds"))
cat('전처리 완료, 어휘수:', length(out$vocab), '\n')

set.seed(42)
t0 <- Sys.time()
mod <- stm(out$documents, out$vocab, K = 20,
           prevalence = ~ source + s(year),
           data = out$meta, init.type = 'Spectral',
           max.em.its = 75)
cat('학습 소요시간(분):', as.numeric(difftime(Sys.time(), t0, units = 'mins')), '\n')
saveRDS(mod, file.path(BASE, "결과/en_stm_final_k20.rds"))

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
write_json(topic_summary, file.path(BASE, "결과/en_stm_topic_summary.json"),
           auto_unbox = TRUE, force = TRUE)
cat('완료\n')
