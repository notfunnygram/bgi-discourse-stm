# 65. 최종 점검분석 — 국문 정책 최종 모델(국가문서 정정 + 관련성 제외 16건, 63건; 결과_국문정책_최종) 반영 (2026-11-25)
#     국문 정책 토픽은 64번 대응표로 논문 번호에 맞춰 재배열. T4는 제외 후 내용이 자연기반해법·탄소흡수원으로 정리되어 O→M(규칙 적용).
#     추가: 9. 시기별 A–M 토픽 상관(topicCorr 대용, 2000–2012 vs 2013–2025)
# (이전) 63. 60번 점검분석 재실행 — 국문 정책 국가문서 정정 모델
#     토픽 번호는 11_국문정책_국가문서정정_토픽대응.csv로 기존 논문 번호에 맞춰 재배열. 나머지 5개 도메인은 60번과 동일.
# (원본 헤더) 60. 최종심사 보완 점검 분석 (2026-11-22)
# 원칙: 재적합 없이 최종 모델의 theta와 A/M/I/O 코딩만 재활용한다.
# 최종 모델: 국문 3개 도메인·영문 언론 = 결과/, 영문 정책·영문 학술 = 결과_2026제외/ (2026 발행 문서 제외 재적합)
# 출력: 결과_심사보완/*.csv
suppressPackageStartupMessages({ library(data.table); library(modifiedmk); library(Kendall) })
set.seed(2026)
BASE <- "PROJECT_ROOT/STM_분석"
OUT  <- file.path(BASE, "결과_심사보완_최종"); dir.create(OUT, showWarnings = FALSE)
CODE_DIR <- file.path(BASE, "결과_심사보완")
B    <- 2000      # 부트스트랩 반복
NPERM <- 5000     # 순열검정 반복

dom <- data.table(
  dk    = c("academic","news","kr_policy","en_academic","en_policy","en_news"),
  label = c("국문 학술","국문 언론","국문 정책","영문 학술","영문 정책","영문 언론"),
  lang  = c("국문","국문","국문","영문","영문","영문"),
  arena = c("학술","언론","정책","학술","정책","언론"),
  model = c("결과/academic_final.rds","결과/news_final.rds","결과_국문정책_최종/kr_policy_final.rds",
            "결과_2026제외/en_academic_final.rds","결과_2026제외/en_policy_final.rds","결과/en_news_final.rds"),
  outf  = c("결과/academic_out.rds","결과/news_out.rds","결과_국문정책_최종/kr_policy_out.rds",
            "결과_2026제외/en_academic_out.rds","결과_2026제외/en_policy_out.rds","결과/en_news_out.rds"),
  csv   = c("카테고리분리_학술_STM입력.csv","카테고리분리_언론_STM입력.csv","카테고리분리_국문정책_STM입력_v3_관련성제외.csv",
            "카테고리분리_영문학술_STM입력.csv","카테고리분리_영문정책_STM입력.csv","카테고리분리_영문언론_STM입력.csv"))

codes <- fread(file.path(CODE_DIR, "amio_codes_thesis.csv"))
codes[domain == "kr_policy" & topic == 4, code := "M"]   # 64번: 제외 후 T4 = 자연기반해법·탄소흡수원
# 영문 정책 재적합 모델: 원시 토픽 번호(new) -> 논문 번호(old)
mp <- fread(file.path(BASE, "결과_2026제외/compare_topics_en_policy.csv"))

# ---------- 데이터 적재 ----------
D <- list()
for (i in seq_len(nrow(dom))) {
  k <- dom$dk[i]
  m <- readRDS(file.path(BASE, dom$model[i])); o <- readRDS(file.path(BASE, dom$outf[i]))
  th <- m$theta
  if (k == "en_policy") {             # 열 순서를 논문 번호로 재배열
    ord <- mp[order(old_topic)]$new_topic; th <- th[, ord]
  }
  if (k == "kr_policy") {
    ord <- c(4, 1, 2, 6, 3, 8, 5, 7); th <- th[, ord]   # 논문 T1..T8 <- 64번 새 토픽 번호
  }
  colnames(th) <- paste0("T", seq_len(ncol(th)))
  meta <- as.data.table(o$meta); meta[, doc_id := names(o$documents)]
  meta[, year := as.numeric(year)]
  D[[k]] <- list(theta = th, meta = meta,
                 code = setNames(codes[domain == k][order(topic)]$code, paste0("T", codes[domain == k][order(topic)]$topic)))
  cat(k, nrow(th), "docs, K=", ncol(th), "\n")
}

# ---------- 공통 함수 ----------
shares <- function(th, code) {                 # 범주별 비중(토픽 평균 비중 합)
  mu <- colMeans(th); sapply(c("A","M","I","O"), function(c) 100 * sum(mu[names(code)[code == c]]))
}
catsum <- function(th, code, c) { cols <- names(code)[code == c]; if (!length(cols)) return(rep(0, nrow(th))); rowSums(th[, cols, drop = FALSE]) }
boot_mean <- function(x, B) { n <- length(x); r <- replicate(B, mean(x[sample.int(n, n, TRUE)])); quantile(r, c(.025, .975)) }
boot_diff <- function(x, y, B) { r <- replicate(B, mean(x[sample.int(length(x), replace = TRUE)]) - mean(y[sample.int(length(y), replace = TRUE)])); quantile(r, c(.025, .975)) }
perm_p <- function(x, y, N) {
  obs <- mean(x) - mean(y); z <- c(x, y); nx <- length(x)
  cnt <- 0; for (j in seq_len(N)) { s <- sample.int(length(z), nx); if (abs(mean(z[s]) - mean(z[-s])) >= abs(obs)) cnt <- cnt + 1 }
  (cnt + 1) / (N + 1)
}
mk_all <- function(yr, v, label) {             # 연도별 평균 시계열 -> MK(원래), Hamed–Rao, Sen
  s <- data.table(year = yr, v = v)[!is.na(year) & year <= 2025, .(v = mean(v), n = .N), by = year][order(year)]
  x <- s$v
  if (length(x) < 5 || var(x) == 0) return(data.table(series = label, n_years = length(x)))
  mk <- mkttest(x); hr <- tryCatch(mmkh(x), error = function(e) rep(NA, 10))
  sen <- unname(mk["Sen's slope"])
  data.table(series = label, n_years = length(x), years = paste0(min(s$year), "-", max(s$year)),
             docs_per_year_min = min(s$n), docs_per_year_median = median(s$n),
             tau = unname(mk["Tau"]), S = unname(mk["S"]), p_MK = unname(mk["P-value"]),
             p_HamedRao = unname(hr["new P-value"]), sen_slope = sen,
             cum_change = sen * (max(s$year) - min(s$year)))
}

# ================= 1. 경계 토픽 민감도 시나리오 =================
boundary <- data.table(
  domain = c("academic","academic","academic","academic","en_academic","en_academic","kr_policy","kr_policy","en_policy","en_policy","en_academic","en_academic","en_news"),
  topic  = c("T9","T6","T14","T1","T19","T20","T1","T4","T6","T8","T17","T2","T19"),
  S1     = c("O","O","O","O","O","A","O","O","O","O",NA,NA,NA),     # 보수적: 경계 토픽을 O(또는 I 엄격)
  S2     = c(NA,NA,NA,NA,NA,NA,NA,NA,NA,NA,"M","M","M"))          # 관대: O 중 완화 성격 토픽을 M
recode <- function(sc) { lapply(setNames(names(D), names(D)), function(k) {
  cd <- D[[k]]$code; b <- boundary[domain == k & !is.na(get(sc))]
  if (nrow(b)) cd[b$topic] <- b[[sc]]; cd }) }
SC <- list(S0 = lapply(D, `[[`, "code"), S1 = recode("S1"), S2 = recode("S2"))
SC$S3 <- recode("S1"); for (k in names(D)) { b <- boundary[domain == k & !is.na(S2)]; if (nrow(b)) SC$S3[[k]][b$topic] <- b$S2 }  # 최악: S1+S2(완화 최대·적응 최소)
sens <- rbindlist(lapply(names(SC), function(s) rbindlist(lapply(seq_len(nrow(dom)), function(i) {
  k <- dom$dk[i]; sh <- shares(D[[k]]$theta, SC[[s]][[k]])
  data.table(scenario = s, domain = dom$label[i], lang = dom$lang[i], A = sh["A"], M = sh["M"], I = sh["I"], O = sh["O"])
}))))
sens[, AminusM := A - M]
summ <- sens[, .(A_gt_M = sum(A > M), KR_I = mean(I[lang == "국문"]), EN_I = mean(I[lang == "영문"])), by = scenario]
fwrite(sens, file.path(OUT, "01_민감도_시나리오별_AMIO.csv")); fwrite(summ, file.path(OUT, "01_민감도_시나리오_요약.csv"))
# one-at-a-time
oat <- rbindlist(lapply(seq_len(nrow(boundary)), function(j) {
  b <- boundary[j]; alt <- ifelse(is.na(b$S1), b$S2, b$S1); k <- b$domain
  cd <- D[[k]]$code; cur <- cd[b$topic]; cd[b$topic] <- alt
  s0 <- shares(D[[k]]$theta, D[[k]]$code); s1 <- shares(D[[k]]$theta, cd)
  data.table(domain = dom[dk == k]$label, topic = b$topic, current = cur, alternative = alt,
             topic_share = round(100 * mean(D[[k]]$theta[, b$topic]), 1),
             A0 = s0["A"], M0 = s0["M"], I0 = s0["I"], A1 = s1["A"], M1 = s1["M"], I1 = s1["I"], A_gt_M_after = s1["A"] > s1["M"])
}))
fwrite(oat, file.path(OUT, "01_민감도_one_at_a_time.csv"))
cat("[1] 민감도 완료\n"); print(summ)

# ================= 2. H1: 도메인별 A−M 부트스트랩 CI (시나리오별) =================
h1 <- rbindlist(lapply(c("S0","S1","S3"), function(s) rbindlist(lapply(seq_len(nrow(dom)), function(i) {
  k <- dom$dk[i]; cd <- SC[[s]][[k]]
  d <- catsum(D[[k]]$theta, cd, "A") - catsum(D[[k]]$theta, cd, "M")
  ci <- boot_mean(d, B)
  data.table(scenario = s, domain = dom$label[i], n_docs = length(d), AminusM = 100 * mean(d), CI_low = 100 * ci[1], CI_high = 100 * ci[2])
}))))
fwrite(h1, file.path(OUT, "02_H1_부트스트랩CI.csv")); cat("[2] H1 완료\n"); print(h1[scenario == "S0"])

# ================= 3. 문서 수준 통합지수 + 사전 기반 동시언급 =================
# (a) 통합지수 = θA합 × θM합, 보조로 min(θA합, θM합)
# (b) 사전: 문서 내 적응어 1개 이상 AND 완화어 1개 이상 (토픽모형·코딩과 독립)
dicA_en <- c("flood","floods","flooding","stormwater runoff","inundation","heatwave","heat wave","heat waves","drought","droughts",
             "climate adaptation","adaptation","resilience","sea level rise","sea-level rise","storm surge","urban heat island",
             "heat stress","disaster risk","climate risk","vulnerability","extreme rainfall","extreme precipitation")
dicM_en <- c("climate change mitigation","climate mitigation","mitigation of climate","carbon sequestration","carbon storage","carbon stock",
             "carbon sink","greenhouse gas","greenhouse gases","ghg","co2","carbon dioxide","emission reduction","emissions reduction",
             "net zero","net-zero","carbon neutral","carbon neutrality","blue carbon","decarbonization","decarbonisation","renewable energy","low-carbon","low carbon")
dicA_kr <- c("홍수","침수","폭염","가뭄","열섬","기후변화적응","적응","재해","방재","해수면","취약성","회복력","집중호우","극한호우","열환경")
dicM_kr <- c("탄소","온실가스","탄소중립","이산화탄소","블루카본","흡수원","넷제로","재생에너지","저탄소","탈탄소","배출권","감축목표")
rx <- function(v) paste0("(?<![a-z])(", paste(gsub("([.+*?^$(){}|\\[\\]\\\\-])", "\\\\\\1", v), collapse = "|"), ")(?![a-z])")
txt <- list()
for (i in seq_len(nrow(dom))) {
  k <- dom$dk[i]; f <- fread(file.path(BASE, "데이터", dom$csv[i]), encoding = "UTF-8", select = NULL)
  tcol <- intersect(c("doc_text", "text"), names(f))[1]
  f <- f[, .(doc_id, title, body = get(tcol))]
  txt[[k]] <- f[match(D[[k]]$meta$doc_id, f$doc_id)]
  cat(k, "텍스트 매칭:", sum(!is.na(txt[[k]]$doc_id)), "/", nrow(D[[k]]$meta), "\n")
}
dicflag <- function(k) {
  t <- txt[[k]]; body <- tolower(paste(t$title, t$body))
  if (dom[dk == k]$lang == "영문") { a <- grepl(rx(dicA_en), body, perl = TRUE); m <- grepl(rx(dicM_en), body, perl = TRUE) }
  else { a <- grepl(paste(dicA_kr, collapse = "|"), body); m <- grepl(paste(dicM_kr, collapse = "|"), body) }
  data.table(A = a, M = m, both = a & m)
}
DF <- lapply(setNames(dom$dk, dom$dk), dicflag)
docidx <- rbindlist(lapply(c("S0","S1","S3"), function(s) rbindlist(lapply(seq_len(nrow(dom)), function(i) {
  k <- dom$dk[i]; cd <- SC[[s]][[k]]; a <- catsum(D[[k]]$theta, cd, "A"); m <- catsum(D[[k]]$theta, cd, "M")
  ix <- a * m; ci <- boot_mean(ix, B); dc <- DF[[k]]$both; cid <- boot_mean(as.numeric(dc), B)
  data.table(scenario = s, domain = dom$label[i], lang = dom$lang[i], arena = dom$arena[i], n = length(ix),
             idx_mean = mean(ix), idx_low = ci[1], idx_high = ci[2], min_mean = mean(pmin(a, m)),
             dict_A = 100 * mean(DF[[k]]$A), dict_M = 100 * mean(DF[[k]]$M),
             dict_both = 100 * mean(dc), dict_low = 100 * cid[1], dict_high = 100 * cid[2])
}))))
fwrite(docidx, file.path(OUT, "03_문서수준_통합지표.csv")); cat("[3] 문서 수준 지표 완료\n"); print(docidx[scenario == "S0"])

# ================= 4. H3: 대응 쌍 비교(부트스트랩 CI + 순열검정), EPA vs 국제기구 =================
pairs <- list(학술 = c("academic","en_academic"), 언론 = c("news","en_news"), 정책 = c("kr_policy","en_policy"))
h3 <- rbindlist(lapply(names(pairs), function(p) {
  kr <- pairs[[p]][1]; en <- pairs[[p]][2]
  rbindlist(lapply(c("토픽I비중","통합지수","사전동시언급"), function(ind) {
    get_v <- function(k) switch(ind,
      토픽I비중 = catsum(D[[k]]$theta, D[[k]]$code, "I"),
      통합지수 = catsum(D[[k]]$theta, D[[k]]$code, "A") * catsum(D[[k]]$theta, D[[k]]$code, "M"),
      사전동시언급 = as.numeric(DF[[k]]$both))
    x <- get_v(en); y <- get_v(kr); ci <- boot_diff(x, y, B)
    np <- if (length(x) + length(y) > 20000) 1000 else NPERM
    data.table(pair = p, indicator = ind, EN_mean = mean(x), KR_mean = mean(y), diff_EN_minus_KR = mean(x) - mean(y),
               CI_low = ci[1], CI_high = ci[2], p_perm = perm_p(x, y, np), n_perm = np)
  }))
}))
# EPA vs 국제기구 (영문 정책)
ep <- D$en_policy; nat <- ep$meta$source == "EPA"; intl <- ep$meta$source != "EPA"
inst <- rbindlist(lapply(c("토픽I비중","통합지수","사전동시언급"), function(ind) {
  v <- switch(ind, 토픽I비중 = catsum(ep$theta, ep$code, "I"),
              통합지수 = catsum(ep$theta, ep$code, "A") * catsum(ep$theta, ep$code, "M"),
              사전동시언급 = as.numeric(DF$en_policy$both))
  x <- v[intl]; y <- v[nat]; ci <- boot_diff(x, y, B)
  data.table(pair = "국제기구-EPA", indicator = ind, EN_mean = mean(x), KR_mean = mean(y), diff_EN_minus_KR = mean(x) - mean(y),
             CI_low = ci[1], CI_high = ci[2], p_perm = perm_p(x, y, NPERM), n_perm = NPERM)
}))
fwrite(rbind(h3, inst), file.path(OUT, "04_H3_대응쌍_순열검정.csv")); cat("[4] H3 완료\n"); print(rbind(h3, inst))

# ================= 5. H2: 통합 토픽 6개 + 문서 수준 지표의 MK(원래·Hamed–Rao), BH 보정 =================
h2 <- list()
for (k in names(D)) {
  yr <- D[[k]]$meta$year; cd <- D[[k]]$code
  for (t in names(cd)[cd == "I"]) h2[[length(h2) + 1]] <- cbind(type = "통합토픽", domain = dom[dk == k]$label, mk_all(yr, 100 * D[[k]]$theta[, t], t))
  a <- catsum(D[[k]]$theta, cd, "A"); m <- catsum(D[[k]]$theta, cd, "M")
  h2[[length(h2) + 1]] <- cbind(type = "통합지수(θA×θM)", domain = dom[dk == k]$label, mk_all(yr, a * m, "idx"))
  h2[[length(h2) + 1]] <- cbind(type = "사전동시언급(%)", domain = dom[dk == k]$label, mk_all(yr, 100 * DF[[k]]$both, "dict"))
}
h2 <- rbindlist(h2, fill = TRUE)
h2[!is.na(p_MK), p_BH := p.adjust(p_MK, "BH")]
h2[!is.na(p_HamedRao), p_HR_BH := p.adjust(p_HamedRao, "BH")]
fwrite(h2, file.path(OUT, "05_H2_MK_HamedRao_BH.csv"))
# 국문 정책 연도별 문서 수 + 3년·5년 구간 재검정
kp <- D$kr_policy; yr <- kp$meta$year; v <- 100 * kp$theta[, "T1"]
fwrite(data.table(year = yr)[, .N, by = year][order(year)], file.path(OUT, "05_국문정책_연도별문서수.csv"))
binned <- rbindlist(lapply(c(3, 5), function(w) {
  bin <- floor((yr - 2000) / w); s <- data.table(bin, v)[, .(v = mean(v), n = .N), by = bin][order(bin)]
  mk <- mkttest(s$v); data.table(width = w, n_bins = nrow(s), tau = mk["Tau"], p = mk["P-value"], sen = mk["Sen's slope"])
}))
fwrite(binned, file.path(OUT, "05_국문정책T1_구간묶음MK.csv"))
cat("[5] H2 완료\n"); print(h2[, .(type, domain, series, n_years, tau, p_MK, p_HamedRao, p_BH, sen_slope, cum_change)]); print(binned)

# ================= 6. 핵심 BGI 용어 하위코퍼스 =================
core_en <- c("green infrastructure","blue-green infrastructure","blue green infrastructure","low impact development","\\blid\\b",
             "nature-based solution","nature based solution","\\bnbs\\b","sponge cit","\\bsuds\\b","sustainable urban drainage",
             "\\bwsud\\b","water sensitive urban design","stormwater management","rainwater management","rain garden","bioretention","green roof","permeable pavement")
core_kr <- c("그린인프라","녹색인프라","블루그린","블루-그린","저영향개발","lid","자연기반해법","스펀지도시","suds","wsud",
             "빗물관리","빗물 관리","물순환","빗물정원","옥상녹화","생태인프라","투수포장","식생수로")
sub <- rbindlist(lapply(seq_len(nrow(dom)), function(i) {
  k <- dom$dk[i]; t <- txt[[k]]
  scope <- if (k %in% c("kr_policy","en_policy")) paste(t$title, substr(t$body, 1, 3000)) else paste(t$title, t$body)
  pat <- if (dom$lang[i] == "영문") paste(core_en, collapse = "|") else paste(core_kr, collapse = "|")
  hit <- grepl(pat, tolower(scope), perl = TRUE)
  sh_all <- shares(D[[k]]$theta, D[[k]]$code); sh_sub <- shares(D[[k]]$theta[hit, , drop = FALSE], D[[k]]$code)
  data.table(domain = dom$label[i], n_all = length(hit), n_core = sum(hit), pct_core = 100 * mean(hit),
             A_all = sh_all["A"], M_all = sh_all["M"], I_all = sh_all["I"], A_core = sh_sub["A"], M_core = sh_sub["M"], I_core = sh_sub["I"])
}))
fwrite(sub, file.path(OUT, "06_핵심어_하위코퍼스.csv")); cat("[6] 하위코퍼스 완료\n"); print(sub)

# ================= 7. 영문 언론 매체 구성 + 전국지 하위집단 =================
pq <- fread("PROJECT_ROOT/코퍼스_수집/언론_국외/proquest_master_v2.csv", encoding = "UTF-8", select = c("StoreId","pubtitle","placeOfPublication"), colClasses = list(character = "StoreId"))
pq[, doc_id := paste0("ProQuest_", StoreId)]
en <- merge(data.table(doc_id = D$en_news$meta$doc_id, ord = seq_len(nrow(D$en_news$meta))), unique(pq, by = "doc_id"), by = "doc_id", all.x = TRUE)[order(ord)]
top <- en[, .N, by = pubtitle][order(-N)]; top[, pct := 100 * N / sum(N)]
fwrite(top, file.path(OUT, "07_영문언론_매체구성.csv"))
fwrite(en[, .N, by = placeOfPublication][order(-N)], file.path(OUT, "07_영문언론_발행지.csv"))
national <- c("New York Times","The New York Times","Washington Post","The Washington Post","The Guardian","Guardian","Wall Street Journal","The Wall Street Journal","USA Today","Los Angeles Times","The Times","Financial Times","The Independent","The Telegraph")
isnat <- grepl(paste(national, collapse = "|"), en$pubtitle, ignore.case = TRUE)
natsh <- rbind(data.table(group = "전체", n = nrow(en), t(shares(D$en_news$theta, D$en_news$code))),
               data.table(group = "주요 전국지", n = sum(isnat), t(shares(D$en_news$theta[isnat, , drop = FALSE], D$en_news$code))))
fwrite(natsh, file.path(OUT, "07_영문언론_전국지_AMIO.csv")); cat("[7] 언론 매체 완료\n"); print(head(top, 20)); print(natsh)

# ================= 8. 문서 단위 길이 =================
len <- rbindlist(lapply(seq_len(nrow(dom)), function(i) {
  o <- readRDS(file.path(BASE, dom$outf[i])); ntok <- sapply(o$documents, function(m) sum(m[2, ]))
  data.table(domain = dom$label[i], n_docs = length(ntok), mean_tokens = mean(ntok), median_tokens = median(ntok), max_tokens = max(ntok))
}))
fwrite(len, file.path(OUT, "08_문서단위_토큰수.csv")); cat("[8] 문서 길이 완료\n"); print(len)
# ================= 9. 시기별 A–M 토픽 상관 (topicCorr 대용) =================
tc <- rbindlist(lapply(seq_len(nrow(dom)), function(i) {
  k <- dom$dk[i]; cd <- D[[k]]$code; A <- names(cd)[cd == "A"]; M <- names(cd)[cd == "M"]
  if (!length(M)) return(data.table(domain = dom$label[i], period = c("2000-2012","2013-2025"), n = NA, mean_cor_AM = NA, cor_sumA_sumM = NA))
  rbindlist(lapply(list(c(2000, 2012), c(2013, 2025)), function(p) {
    ix <- which(D[[k]]$meta$year >= p[1] & D[[k]]$meta$year <= p[2]); th <- D[[k]]$theta[ix, , drop = FALSE]
    cm <- suppressWarnings(cor(th[, A, drop = FALSE], th[, M, drop = FALSE]))
    data.table(domain = dom$label[i], period = paste(p, collapse = "-"), n = length(ix), mean_cor_AM = mean(cm, na.rm = TRUE),
               cor_sumA_sumM = suppressWarnings(cor(rowSums(th[, A, drop = FALSE]), rowSums(th[, M, drop = FALSE]))))
  }))
}))
fwrite(tc, file.path(OUT, "09_시기별_AM토픽상관.csv")); print(tc)
cat("전체 완료\n")
