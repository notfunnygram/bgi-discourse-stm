# 38. 영문정책 institutional_region(국가기관/국제기구) 기술 분석
# 배경: 지도교수 피드백("institutional_region 변수 구성")에 대해 저자가 2단계(국가기관/
#      국제기구), 영문정책 전용, 기술정보 목적(STM 공변량 아님)으로 범위 확정(2026-09-29).
#      6개 기관 중 EPA만 미국 국가기관이고 나머지(World Bank·UNEP·OECD·EEA·IPCC)는
#      국제기구·다자기구라는, 4장 H3 해석에 이미 서술되어 있던 비대칭을 정식 변수로
#      코딩해 실제로 수치화한다. STM 재적합은 필요 없음 — 이미 적합된 en_policy_final.rds의
#      theta와 out$meta$source만으로 사후 계산 가능.
# 입력: STM_분석/결과/en_policy_final.rds, en_policy_out.rds
# 출력: STM_분석/결과/en_policy_institutional_region.csv (문서별 institutional_region 라벨 +
#       A/M/I/O 비중), 콘솔에 기관유형별 요약 출력(논문 4.5절 H3 재해석에 사용된 수치)
library(stm)

BASE <- "PROJECT_ROOT/STM_분석"
mod <- readRDS(file.path(BASE, "결과/en_policy_final.rds"))
out <- readRDS(file.path(BASE, "결과/en_policy_out.rds"))
theta <- mod$theta

# 2026-09-29 en_policy_final.rds 재적합(언어정합성 수정, 20토픽) 기준 A/M/I/O 코딩.
# 코딩 기준은 3.7절과 동일: 적응=기존 위험대응형 공학·정책, 완화=배출저감·흡수,
# 통합=적응·완화가 토픽 내 명시적으로 결합, 기타=기후축과 직접 연결되지 않는 나머지.
coding <- c('O','O','O','A','O','I','M','I','M','O',
            'M','M','A','A','A','A','O','A','A','O')
names(coding) <- as.character(1:20)

institutional_region <- ifelse(out$meta$source == 'EPA', '국가기관', '국제기구')

amio_share <- function(cat) {
  topics <- as.integer(names(coding)[coding == cat])
  rowSums(theta[, topics, drop = FALSE])
}

df <- data.frame(
  source = out$meta$source,
  institutional_region = institutional_region,
  year = out$meta$year,
  A = amio_share('A'), M = amio_share('M'), I = amio_share('I'), O = amio_share('O')
)
write.csv(df, file.path(BASE, "결과/en_policy_institutional_region.csv"), row.names = FALSE)

cat('문서 수 (institutional_region별):\n')
print(table(df$institutional_region))
cat('\ninstitutional_region별 A/M/I/O 평균 비중(%):\n')
print(round(aggregate(cbind(A, M, I, O) ~ institutional_region, df, mean)[, -1] * 100, 1))
cat('\n(참고) source별 세부:\n')
print(round(aggregate(cbind(A, M, I, O) ~ source, df, mean)[, -1] * 100, 1))
cat('\n저장 완료: en_policy_institutional_region.csv\n')
