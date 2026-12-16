# 27. 5개 도메인분리 STM 모델 결과 그래프(토픽비중 요약) 생성
# 출력: STM_분석/결과/그래프/*.png
# 국문 모델은 한글 렌더링을 위해 quartz() 디바이스(macOS 네이티브) + family="AppleGothic" 사용 —
# 기본 png() 디바이스는 한글이 빈 사각형으로 깨지는 것을 확인(폰트 접근 불가), quartz()는 정상 렌더링됨.

BASE <- "PROJECT_ROOT/STM_분석"
OUTDIR <- file.path(BASE, "결과/그래프")
dir.create(OUTDIR, showWarnings = FALSE)

library(stm)

make_summary_plot <- function(rds_path, out_png, main_title, is_korean, n_topics, width_in = 9, height_in) {
  mod <- readRDS(rds_path)
  if (missing(height_in)) height_in <- max(4, n_topics * 0.38 + 0.6)
  if (is_korean) {
    # plot.STM의 family= 인자가 토픽 라벨 렌더링은 처리하지만 main= 제목은 별도 처리 필요 —
    # quartz() 디바이스 + family="AppleGothic"로 한글 라벨 정상 렌더링 확인(27번 스크립트 개발 중 테스트).
    quartz(file = out_png, type = "png", width = width_in, height = height_in, dpi = 150)
    plot(mod, type = "summary", main = "", xlab = "Expected Topic Proportion", family = "AppleGothic")
    title(main = main_title, family = "AppleGothic")
  } else {
    png(out_png, width = width_in * 150, height = height_in * 150, res = 150)
    plot(mod, type = "summary", main = main_title, xlab = "Expected Topic Proportion")
  }
  dev.off()
  cat("저장:", out_png, "\n")
}

make_summary_plot(file.path(BASE, "결과/academic_final.rds"),
                   file.path(OUTDIR, "01_국문학술_K15_토픽비중.png"),
                   "국문 학술(RISS+KCI) K=15 토픽 비중", TRUE, 15)

make_summary_plot(file.path(BASE, "결과/news_final.rds"),
                   file.path(OUTDIR, "02_국문언론_K16_토픽비중.png"),
                   "국문 언론(BIGKinds) K=16 토픽 비중", TRUE, 16)

make_summary_plot(file.path(BASE, "결과/kr_policy_final.rds"),
                   file.path(OUTDIR, "03_국문정책_K8_토픽비중.png"),
                   "국문 정책(국가급+KEI+KRIHS) K=8 토픽 비중", TRUE, 8)

make_summary_plot(file.path(BASE, "결과/en_academic_final.rds"),
                   file.path(OUTDIR, "04_영문학술_K20_토픽비중.png"),
                   "English Academic (Scopus+OpenAlex) K=20 Topic Proportions", FALSE, 20)

make_summary_plot(file.path(BASE, "결과/en_policy_final.rds"),
                   file.path(OUTDIR, "05_영문정책_K20_토픽비중.png"),
                   "English Policy (5 Agencies+IPCC) K=20 Topic Proportions", FALSE, 20)

make_summary_plot(file.path(BASE, "결과/en_news_final.rds"),
                   file.path(OUTDIR, "06_영문언론_K20_토픽비중.png"),
                   "English News (ProQuest Global Newsstream) K=20 Topic Proportions", FALSE, 20)

cat("\n전체 그래프 생성 완료\n")
