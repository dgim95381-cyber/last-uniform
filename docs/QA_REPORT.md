# QA 기록 — 교복 마지막 날 (실제 GenRank.com API v2 빌드)

일시: 2026-12-21 KST · 빌드: `snapshot=data/snapshot.json (real, demo=False)` · 측정 주 2026-12-20(제2026-52주) · 방법론 v7.2

- 수집: `scripts/fetch_snapshot.py` — 볼트의 `GENRANK_API_KEY`를 빌드 명령 환경변수로만 주입(값은 출력·파일·로그에 남기지 않음). `--max-calls 80~100`으로 6번 나눠 549개 질문(+메타 6건)을 2.15초 간격으로 받아 `data/raw/`에 캐시, `--build-only`로 `data/snapshot.json`(9.1MB) 조립.
- 스냅샷: 지역 75곳 · 업종 8개 · 질문 549개 · 후보 엔티티 4,392개(질문마다 8곳) · `mentions_window: 4w` · 404 없음.

## 0. 실제 API 응답에 맞춰 고친 것 (파서 불일치)

1. **점수·순위 없음**: 실제 `/questions/{slug}/results`의 최상위 `entities[]`는 `{id, slug, name}`만 있고(문서에도 없음) 배열 순서도 UUID 순이라 순위가 아님. 기존 파서는 여기서 `score`와 순서를 읽게 되어 있었음 → 응답에서 직접 셀 수 있는 값으로 정렬(이번 주 이름을 낸 AI 수 ↓ → 4주 언급 ↓ → 4주 평균 위치 ↑ → 이름), `score`는 `null`(만들지 않음). 화면 문구도 “GenRank 지역 순위 순서” → 사실대로 수정, 공식 점수·순위는 GenRank.com 업종×지역 페이지 링크로 안내. 업종×지역 표의 ‘GenRank 점수’ 열은 ‘4주 평균 위치’(cells_4w.mean_rank 가중 평균)로 교체.
2. **임시 측정 업종**: 식당 계열(`places-dining` “식당” 75곳, `places-dining-korean` “한식당” 59곳)이 `/regions`에서 `published:false`(측정 3주째)지만 결과는 API로 읽히고 GenRank.com 공개 페이지에도 “임시 순위”로 노출됨. `published`만 쓰면 준비표의 ‘가족 식사 예약’ 단계가 전국에서 빔 → `weeks_measured >= 1`인 업종도 포함하고 질문에 `provisional:true`, 화면에 “임시 측정” 안내 표시.
3. **업종 이름**: 실제 categories 이름에 맞춰 사진 스튜디오=`services-events-photography`, 식당=`places-dining`(질문 “○○ 맛집 추천해 줘”), 네일샵=`services-beauty-nails`, 에스테틱 및 피부관리샵=`services-beauty-skincare`를 고르도록 이름 일치 규칙 수정(첫머리 일치만 허용).
4. **기타**: `week_number`를 GenRank.com 표기와 같이 측정 주 일요일 다음 날(월요일) 기준 ISO 주로 계산(2026-12-20 → 2026-52). 같은 가게가 한 동네의 두 업종(한식당·식당)에 함께 나오면 가게 페이지 주소가 같으므로 처음 한 번만 생성(중복 70건 방지). `build_site.py --og-limit N`은 이어 그리기(이미 그린 og 건너뜀)로 변경.

## 1. 단위 테스트 — `python3 -m unittest discover -s tests` : 9개 OK

- `parse_question`: `responses[].entities`·`citations`·`cells_4w`에서 `named_count`·`mentions_4w`·`trials_4w`·`mean_rank_4w`·인용·GenRank 링크 계산, `score`는 `None`. `cells_4w` 없을 때 이번 주 대체 계산.
- 데모 빌드 회귀 테스트(랜딩·동네·부분/빈 동네·가게·질문·업종·목록·소개·404, `grk_`·noindex 없음, 키 없이 거부) 모두 통과.
- `python3 scripts/selftest_pipeline.py`(목 API로 수집→스냅샷→빌드→검사): 실제와 같은 업종 key·이름으로 고쳐 실행 — regions 4 · questions 19 · entities 57 → built 111 pages → verify errors=0, `provisional`·`score:null` 확인, **SELFTEST OK**.

## 2. 자체 검사 — `python3 scripts/verify_site.py` (실제 빌드)

- **pages=5508, og_checked=5508, sitemap_urls=5507, errors=0, warnings=0, demo=False** (`data/verify.json`)
- 페이지 구성: 홈 1 · 동네 목록 1 · 동네 75 · 업종×동네 549 · 질문 549 · 가게 4,322 · 업종 8 · 질문 목록 1 · 소개 1 · 404 1. og:image 5,507장(1200×630 PNG, `site/og/`).
- `grk_` 키 패턴 없음, 전 페이지 “출처: GenRank.com”·canonical·og·title·description 있음, 깨진 내부 링크 0.

## 3. Playwright 화면·상호작용 — 실제 데이터 (`scripts/qa_screens.py` + 추가 촬영)

390px 모바일 + 1280px 데스크톱. 스크린샷: `../qa-screens-real/` (데모 빌드용 `../qa-screens/`와 별도 보관).

| 점검 | 결과 |
|---|---|
| 랜딩 H1·폼(동네 75곳 선택) → `/r/seoul-mapo/?date=2027-02-05&role=student` 이동, 데모 배너 없음 | OK |
| 마포구 준비표: 6단계 · 후보 21곳(7업종×3, 네일샵은 마포구 미측정) · 실제 가게 이름(준오헤어 마포공덕점·무제헤어 홍대본점·모티프헤어 공덕점·로이에스테틱·마포옥·진미식당 …) | OK |
| AI별 내역·인용 출처 펼침: GPT-6 Luna / Naver AI Briefing / Claude Haiku 5.5 / Gemini 3.5 Flash-Lite / Google AI Overviews / Naver AI Tab, “이번 주 이름 나옴 · 4주 N회 · 4주 답변 N번”, 인용 도메인(naver·blog.naver·genrank.com 등) | OK |
| 도장 2개 클릭 → `정한 곳 2곳`, D-day 목록 반영 | OK |
| 날짜 2027-01-29 변경 → D-day 재계산(D-18, 머리말 D-39) | OK |
| 대상 “부모님” → 첫 단계 제목 “아이 헤어 예약” | OK |
| `.ics` 다운로드(3,432바이트) · 준비표 PNG(185KB) 다운로드 | OK |
| 부분 동네(도봉구: 미용실·식당·카페 3업종) → 6단계 중 빈 칸 2곳 안내 | OK |
| 가게 페이지 `/p/seoul-mapo/준오헤어-마포공덕점-seoul-mapo/` — AI별 표·인용·GenRank 링크·“헤어 · 단장 예약” 단계 | OK |
| 질문 페이지 “마포 미용실 추천해 줘” — 마포구 미용실 8곳 | OK |
| 임시 측정 업종: `/r/seoul-mapo/places-dining/` — “임시 측정” 안내 1개, 표 8줄 / `/r/seoul-mapo/services-beauty-hair/` — 안내 0개 | OK |
| 식사 슬롯: 한식당(마포옥·역전회관 마포본점·조선초가한끼 마포점)·식당(진미식당·굴다리식당·모연 마포본점) 두 묶음 | OK |
| 동네 목록 · 소개 · 업종(미용실) 페이지 | OK |
| `data/meta.json` 차단(오프라인/느림) → “최신 측정 주를 확인하지 못했어요” 안내 표시, 화면 사용 가능 | OK |
| 콘솔 오류 | 차단 테스트의 `ERR_FAILED` 1건 외 없음 |

## 4. 아직 남은 단계 (배포·제출)

1. GitHub 공개 저장소 생성·푸시(`git init` → 커밋 → `gh repo create last-uniform --public`), Actions에 `GENRANK_API_KEY` 시크릿 등록.
2. GitHub Pages 빌드: `BASE_PATH=/last-uniform SITE_ORIGIN=https://<계정>.github.io/last-uniform python3 scripts/build_site.py --base /last-uniform --origin https://<계정>.github.io/last-uniform` → `verify_site.py --base /last-uniform` → 5507페이지·og 5507장이라 og는 나눠 그리기(`--og-limit`) 필요.
3. 시연 영상 녹화·YouTube 업로드(`docs/DEMO_VIDEO_SCRIPT.md`, 실제 수치로 수정함).
4. 공모전 제출 화면 입력·사용자 최종 승인 후 제출(`docs/SUBMISSION.md`), 마감 2027-01-11 23:59.
