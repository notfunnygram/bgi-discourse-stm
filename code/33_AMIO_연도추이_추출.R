# 33. A/M/I/O 코딩 결과를 6개 도메인 최종모델에 적용해 연도별 추이 추출(H2 검증용)
# 입력: STM_분석/결과/{kr_academic,news,kr_policy,en_academic,en_policy,en_news}_final.rds
# 출력: STM_분석/결과/amio_연도추이.json
# 방법: 각 도메인 최종모델에서 I(통합)코딩 토픽에 estimateEffect(~s(year)) 실행,
#       2021년 이전/이후 평균 theta도 직접 계산(해석 보조용, 공식 통계량은 estimateEffect 결과가 1차 근거).
#       A/M 카테고리 집계토픽(코딩된 토픽들의 theta 합)에 대해서도 동일하게 연도 추이 계산.

library(stm)
library(jsonlite)

BASE <- "PROJECT_ROOT/STM_분석"

# 도메인별 (파일명, 토픽#: 카테고리) 매핑 — 본문 A/M/I/O 코딩 결과
DOMAINS <- list(
  kr_academic = list(
    file = "academic_final.rds",
    A = c(7,5,6,11,14,2,1,10), M = c(9,3), I = c(), O = c(13,8,4,15,12)
  ),
  kr_news = list(
    file = "news_final.rds",
    A = c(3,7,12,16,1,8,5,13), M = c(11), I = c(), O = c(14,9,10,6,2,4,15)
  ),
  kr_policy = list(
    file = "kr_policy_final.rds",
    # T4(자연기반해법·탄소중립·해상풍력·CBD)는 당초 I로 코딩되었으나, theta 상위
    # 대표문헌(최대 30편)을 직접 재검토한 결과 적응을 명시한 문헌이 없고 CBD 생물
    # 다양성협약 이행지원+완화(NDC·탄소중립·해상풍력) 문헌만 확인되어 O로 재코딩함
    # (261003 A/M/I/O 독립검증).
    A = c(5,1,2), M = c(6), I = c(), O = c(8,7,3,4)
  ),
  en_academic = list(
    file = "en_academic_final.rds",
    # T11은 당초 "도시녹지 계획"으로 라벨링되어 O였으나, FREX(uhi, urban_heat_island,
    # cooling, lst, suhi, thermal comfort)와 대표문헌(Cooling Effects on Urban Heat
    # Islands 등)이 명백히 도시열섬 저감 주제여서 A로 재코딩함(261003 A/O 코딩검증).
    A = c(4,10,5,1,11), M = c(7,6), I = c(20,19), O = c(16,2,9,14,17,15,8,12,13,18,3)
  ),
  en_policy = list(
    file = "en_policy_final.rds",
    # 40/41번 스크립트의 연도복구 재적합(set.seed(42))으로 토픽 번호가 재배열되어
    # 이 리스트는 더 이상 유효하지 않았음 — 261003 재적합 모델 기준으로 교정.
    A = c(19,13,16,18,14,15,4), M = c(7,11,12,9), I = c(6,8), O = c(20,17,1,5,3,10,2)
  ),
  en_news = list(
    file = "en_news_final.rds",
    A = c(4,18,2,13,5,20,16,6,11,12), M = c(14,9), I = c(15), O = c(10,8,17,19,7,3,1)
  )
)

results <- list()

for (dom_name in names(DOMAINS)) {
  spec <- DOMAINS[[dom_name]]
  cat("\n===", dom_name, "===\n")
  mod <- readRDS(file.path(BASE, "결과", spec$file))
  meta <- mod$settings$covariates$X  # 실패시 대체 경로 사용
  # meta는 estimateEffect용 data가 필요 — out 객체를 별도 보관 안 했으므로 mod$settings$covariates 사용 불가할 수 있음.
  # 대신 원본 out$meta를 각 도메인 out.rds에서 로드.
  out_file <- switch(dom_name,
    kr_academic = "academic_out.rds",
    kr_news = "news_out.rds",
    kr_policy = "kr_policy_out.rds",
    en_academic = "en_academic_out.rds",
    en_policy = "en_policy_out.rds",
    en_news = "en_news_out.rds"
  )
  out <- readRDS(file.path(BASE, "결과", out_file))
  meta_df <- out$meta
  theta <- mod$theta
  years <- as.numeric(meta_df$year)

  cat_result <- list()
  for (cat_name in c("A", "M", "I")) {
    topics <- spec[[cat_name]]
    if (length(topics) == 0) {
      cat_result[[cat_name]] <- list(topics = c(), note = "해당 카테고리 토픽 없음")
      next
    }
    # 집계 비중(문서별 A/M/I 토픽 theta 합)
    agg_theta <- if (length(topics) == 1) theta[, topics] else rowSums(theta[, topics])
    pre2021 <- mean(agg_theta[years < 2021], na.rm = TRUE)
    post2021 <- mean(agg_theta[years >= 2021], na.rm = TRUE)
    n_pre <- sum(years < 2021, na.rm = TRUE)
    n_post <- sum(years >= 2021, na.rm = TRUE)

    # 통합(I) 카테고리는 토픽이 1~2개뿐이라 estimateEffect로 공식 스플라인 추정도 실행
    ee_summary <- NULL
    if (cat_name == "I" && length(topics) >= 1) {
      tryCatch({
        ee <- estimateEffect(as.formula(paste0("c(", paste(topics, collapse=","), ") ~ s(year)")),
                              mod, meta = meta_df, uncertainty = "Global")
        s <- summary(ee)
        ee_summary <- "estimated"
      }, error = function(e) {
        ee_summary <<- paste("실패:", conditionMessage(e))
      })
    }

    cat_result[[cat_name]] <- list(
      topics = topics,
      pre2021_mean_theta = pre2021, post2021_mean_theta = post2021,
      change = post2021 - pre2021, pct_change = (post2021 - pre2021) / pre2021 * 100,
      n_docs_pre2021 = n_pre, n_docs_post2021 = n_post,
      estimateEffect_status = if (is.null(ee_summary)) "미실행(토픽 없음)" else ee_summary
    )
    cat(sprintf("  %s(topics=%s): 2021이전=%.4f 2021이후=%.4f 변화=%.1f%%\n",
                cat_name, paste(topics, collapse=","), pre2021, post2021,
                (post2021 - pre2021) / pre2021 * 100))
  }
  results[[dom_name]] <- cat_result
}

write_json(results, file.path(BASE, "결과/amio_연도추이.json"), auto_unbox = TRUE, force = TRUE, digits = 5)
cat("\n저장 완료: amio_연도추이.json\n")
