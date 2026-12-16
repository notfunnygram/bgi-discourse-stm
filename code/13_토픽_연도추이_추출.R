# 13. 토픽별 연도 추이(estimateEffect) 추출 — 시각화용 데이터 생성
# 입력: STM_분석/결과/{stm,en_stm}_out.rds, {stm,en_stm}_final_k20.rds
# 출력: STM_분석/결과/{kr,en}_topic_trend.json (연도별 예측 비중 + 95% CI)

library(stm)
library(jsonlite)

BASE <- "PROJECT_ROOT/STM_분석"

# Rscript(헤드리스) 세션에는 기본 그래픽 디바이스가 없어 plot.estimateEffect()의
# 내부 그리기 호출이 죽을 수 있음 — 화면에 띄우지 않는 pdf(NULL) 디바이스를 열어 우회
pdf(NULL)

extract_trend <- function(out_path, mod_path, out_json, K = 20, year_range = NULL) {
  out <- readRDS(out_path)
  mod <- readRDS(mod_path)
  # estimateEffect()는 formula를 재구성해 별도 환경에서 평가하므로, 함수 지역변수
  # K가 그 환경에서 보이지 않아 "객체 'K'를 찾을 수 없습니다" 에러 발생 — 리터럴로 대체
  form <- as.formula(paste0("1:", K, " ~ source + s(year)"))
  ee <- estimateEffect(form, mod, meta = out$meta)

  if (is.null(year_range)) {
    year_range <- seq(min(out$meta$year), max(out$meta$year), length.out = 30)
  }

  result <- list()
  for (k in 1:K) {
    pr <- plot(ee, "year", method = "continuous", topics = k,
               model = mod, printlegend = FALSE, xlim = range(year_range))
    result[[k]] <- list(
      topic = k,
      years = as.numeric(pr$x),
      mean = as.numeric(pr$means[[1]]),
      ci_lo = as.numeric(pr$ci[[1]][1, ]),
      ci_hi = as.numeric(pr$ci[[1]][2, ])
    )
  }
  write_json(result, out_json, auto_unbox = TRUE, force = TRUE, digits = 6)
  cat('저장 완료:', out_json, '\n')
}

# 영문(이미 완료된 모델)
extract_trend(
  file.path(BASE, "결과/en_stm_out.rds"),
  file.path(BASE, "결과/en_stm_final_k20.rds"),
  file.path(BASE, "결과/en_topic_trend.json")
)

# 국문(06/07 재검증 완료 후 실행 — stm_out.rds/stm_final_k20.rds가 최신본인지 확인 필요)
extract_trend(
  file.path(BASE, "결과/stm_out.rds"),
  file.path(BASE, "결과/stm_final_k20.rds"),
  file.path(BASE, "결과/kr_topic_trend.json")
)
