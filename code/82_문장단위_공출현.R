# 82. 문장 단위 공출현(연관어) — 6개 도메인 상위 200쌍 (2026-12-15, 최종심사 심사위원 의견)
# 3장 제2절 1의 연관어 네트워크 방법: 공출현 범위 = 문장, 공출현 빈도 상위 200개 용어 쌍, 유사도 지표로 연관성 평가.
# 노드 후보: 도메인별 TF 상위 300개 어휘(80번과 같은 STM 입력 기준; 영문 정책은 기관명·서식어 제외).
# 공출현 빈도: 두 어휘가 함께 나온 문장 수(문장 안 반복은 1회). 유사도: Jaccard = c_ij / (n_i + n_j - c_ij), n = 어휘가 나온 문장 수.
# 영문 문장: 원문(영문 정책은 STM 입력과 같은 200,000자 상한)을 줄바꿈 정리 후 quanteda 문장 분리 → 46번과 같은 토큰 처리 →
#            STM 입력 어휘로 필터. 국문 문장: 81번 sent_<d>.tsv.gz.
# 출력: 결과_TF_연관어/cooc_top200_<d>.csv (term1, term2, cooc, n1, n2, jaccard), sent_stats.csv
suppressPackageStartupMessages({ library(quanteda); library(data.table); library(Matrix) })
BASE <- "PROJECT_ROOT/STM_분석"; OUT <- file.path(BASE, "결과_TF_연관어")
src <- c(kr_academic = "결과/academic_out.rds", kr_news = "결과/news_out.rds", kr_policy = "결과_국문정책_최종/kr_policy_out.rds",
         en_academic = "결과_2026제외/en_academic_out.rds", en_policy = "결과_2026제외/en_policy_out.rds", en_news = "결과/en_news_out.rds")
csvs <- c(en_academic = "카테고리분리_영문학술_STM입력.csv", en_policy = "카테고리분리_영문정책_STM입력.csv", en_news = "카테고리분리_영문언론_STM입력.csv")
EXCL_EN_POLICY <- c("accessed","annex","appendix","authorized","cent","disclosure","epa","epa’s","fao","ipcc","iucn","ministry","oecd",
                    "programmes","tribal","u.s","unep","page","pages","per_cent","case_study","environment_programme","federal_agencies",
                    "nations_environment","protection_agency","u.s_environmental")   # 4장 제1절 3의 기관명·서식어(그림 4-5와 같은 목록)
EN_COMPOUNDS <- c("nature based solution","nature based solutions","green infrastructure","blue infrastructure","blue green infrastructure",
  "low impact development","sponge city","sponge cities","permeable pavement","impervious surface","impervious surfaces","ecosystem service",
  "ecosystem services","sustainable urban drainage","best management practice","best management practices","water sensitive urban design",
  "integrated urban water management","ecological infrastructure","urban heat island","blue carbon","urban forest","climate change",
  "climate crisis","greenhouse gas","nonpoint source pollution","stormwater runoff","rainfall runoff","retention basin","watershed management",
  "water quality","water management","water resource")   # 46번과 같은 복합어
doms <- commandArgs(TRUE); if (!length(doms)) doms <- names(src)
stats <- list()
for (d in doms) {
  t0 <- Sys.time(); out <- readRDS(file.path(BASE, src[[d]])); V <- out$vocab
  tf <- numeric(length(V)); for (doc in out$documents) tf[doc[1, ]] <- tf[doc[1, ]] + doc[2, ]
  ord <- order(-tf); cand <- V[ord]; if (d == "en_policy") cand <- setdiff(cand, EXCL_EN_POLICY); cand <- cand[1:300]
  if (startsWith(d, "kr")) {
    s <- fread(cmd = sprintf("gzip -dc \"%s\"", file.path(OUT, sprintf("sent_%s.tsv.gz", d))), sep = "\t", quote = "", colClasses = "character")
    toks <- tokens(strsplit(s$tokens, " ", fixed = TRUE)); n_doc <- uniqueN(s$doc_id)
  } else {
    df <- fread(file.path(BASE, "데이터", csvs[[d]]), encoding = "UTF-8"); setnames(df, 1, "doc_id")
    df <- df[is.na(year) | as.numeric(year) < 2026][doc_id %in% rownames(out$meta) | TRUE]
    df[, text := gsub("[ \t]*\n[ \t]*(?!\n)", " ", gsub("\r", "", text), perl = TRUE)]
    corp <- corpus(df, docid_field = "doc_id", text_field = "text"); n_doc <- ndoc(corp)
    corp <- corpus_reshape(corp, to = "sentences")
    toks <- tokens(corp, remove_punct = TRUE, remove_numbers = TRUE, remove_symbols = TRUE)
    toks <- tokens_tolower(toks)
    toks <- tokens_compound(toks, pattern = phrase(EN_COMPOUNDS), concatenator = "_")
    toks <- tokens_remove(toks, stopwords("en"), padding = FALSE)
    toks <- tokens_select(toks, min_nchar = 3)
  }
  n_sent <- ndoc(toks)
  X <- dfm(tokens_keep(toks, cand, valuetype = "fixed")); X <- dfm_weight(X, scheme = "boolean")
  M <- as(X, "CsparseMatrix"); C <- as.matrix(crossprod(M)); n <- diag(C); terms <- colnames(C)
  ij <- which(upper.tri(C) & C > 0, arr.ind = TRUE)
  e <- data.table(term1 = terms[ij[, 1]], term2 = terms[ij[, 2]], cooc = C[ij], n1 = n[ij[, 1]], n2 = n[ij[, 2]])
  e[, jaccard := round(cooc / (n1 + n2 - cooc), 4)]
  e <- e[order(-cooc, -jaccard)][1:200]
  fwrite(e, file.path(OUT, sprintf("cooc_top200_%s.csv", d)))
  stats[[d]] <- data.table(domain = d, n_doc = n_doc, n_sent = n_sent, n_cand = length(cand), n_nodes = uniqueN(c(e$term1, e$term2)),
                           min_cooc = min(e$cooc), minutes = round(as.numeric(difftime(Sys.time(), t0, units = "mins")), 1))
  print(stats[[d]]); print(head(e, 8))
}
f <- file.path(OUT, "sent_stats.csv"); old <- if (file.exists(f)) fread(f)[!domain %in% names(stats)] else NULL
fwrite(rbind(old, rbindlist(stats)), f)
