# 교복 마지막 날 — 졸업식 준비표

> 졸업식 날짜와 동네를 넣으면, **AI 6곳이 이번 주 답변에서 실제로 이름을 부른 동네 곳**으로 헤어·꽃다발·사진관·가족 식사까지 D-day 준비표를 짜 주는 정적 웹앱입니다.
> GenRank.com 공개 API v2 지역 지수 사용 · 출처: GenRank.com · 2027 GenRank.com 개발·영상 공모전(개발 트랙) 출품작

- 데이터: **GenRank.com API v2** (2026-12-21 실제 빌드: 측정 주 2026-12-20, 방법론 v7.2, `demo:false` · 최신은 `data/snapshot.json`의 `meta`)
- 배포: 정적 사이트(HTML/CSS/JS, 서버 없음). 빌드 때만 API를 부르고, 결과를 `site/`에 저장합니다. **API 키는 빌드 환경변수에만 있고 저장소·화면에 없습니다.**

---

## 1. 무엇을, 누가, 언제 쓰나

- **사용자와 순간**: 2027년 2월 고교 졸업식을 3주 앞둔 고3이 1월 마지막 주말 저녁, 헤어·꽃다발·사진관·가족 식사를 아직 못 정했을 때. 또는 같은 시기 졸업생 학부모가 아이의 졸업식 준비를 정리할 때.
- **지금은**: 인스타그램·블로그 후기와 단톡방 추천을 뒤지고, 졸업식 3일 전에야 예약이 마감된 걸 발견합니다.
- **이 서비스로**: 동네와 졸업식 날짜만 넣으면 ① **언제 예약해야 하는지**(D-21 헤어 → D-10 꽃다발·가족 식사 → D-7 사진 → D-5 친구 모임 → D-day) ② 그 날 갈 후보 ③ 고르면 찍히는 **"정함" 도장** ④ **.ics 캘린더 저장·준비표 PNG 이미지·공유 링크**까지 한 장에 모입니다.
- **다른 데이터/기능**: 졸업식 날짜에서 거꾸로 계산한 일정(D-day), 체크리스트·도장(localStorage), `.ics` 캘린더 파일, Canvas 공유 이미지, 주간 측정 주 확인 배너.
- **GenRank.com 신호 3가지**: **지역**(동네별 지역 질문) + **AI 서비스별 차이**(6곳 중 몇 곳이 이름을 냈는지, 서비스별 언급) + **인용 출처**(그 가게가 나온 답변이 함께 인용한 곳).
- **피한 것**: 이미 포화된 ① 가게·브랜드 AI 추천 점검 리포트 ② 순위 표·차트·지도 대시보드 ③ AI 서비스별 합의·불일치 비교 화면 ④ API 위 챗봇·검색창. 가게를 직접 고르고 일정에 도장을 찍는 **준비표** 형식입니다.

## 2. 화면

| 주소 | 내용 |
|---|---|
| `/` | 한 줄 소개 + 동네·날짜·대상(나/부모님) 고르기. 첫 HTML에 바로 보임 |
| `/r/` | 전국 동네 목록(75곳) |
| `/r/{동네}/` | **동네 졸업식 준비표** — 6단계, 후보, AI별 내역·인용 출처, 도장, .ics·PNG·링크 복사, 날짜·대상 바꾸기, 빈 업종 안내, 최신 측정 주 확인 실패/새 주 안내 |
| `/r/{동네}/{업종}/` | 업종×동네 후보 전체(최대 8곳), AI별 언급, 4주 평균 위치, GenRank.com 링크(임시 측정 업종은 안내 문구) |
| `/p/{동네}/{가게}/` | 가게 페이지: AI 서비스별 이번 주/4주 수치, 인용 출처, 쓰이는 준비 단계 |
| `/q/{질문-slug}/` | 지역 질문 “마포 미용실 추천해 줘”와 그 답변 후보들 |
| `/c/{업종}/` | 업종 안내와 측정된 동네 목록 |
| `/about/` | 만든 이유·데이터 읽는 법·한계·개인정보·AI 도구 사용 내역·출처 표기 |
| `/data/snapshot.json` | 실제 API 응답을 가공한 스냅샷(투명성) |

모든 페이지에 페이지별 `title`·`meta description`·`og:image`(1200×630 PNG)·canonical이 있고, 화면 내용은 첫 HTML에 들어 있습니다(정적 생성). `robots.txt`는 전체 허용, `sitemap.xml`에 전 페이지가 있습니다.

## 3. GenRank.com API v2 — 쓴 경로

모든 요청: `GET https://www.genrank.com/api/v2/...` · 헤더 `Authorization: Bearer $GENRANK_API_KEY` · `language=ko` · 서버(빌드 스크립트)에서만 호출(CORS 없음).

| 경로 | 무엇을 읽나 |
|---|---|
| `/runs?language=ko&scope=regional&weeks=6` | 완료(`status=completed`)된 최신 주(측정 주 `week_start`) |
| `/methodology?language=ko` | 방법론 버전(`current.version`) |
| `/models?language=ko` | AI 서비스 6곳의 `model_id`·이름 |
| `/regions?language=ko` | 84개 지역(그중 측정 업종이 있는 75곳을 스냅샷에 담음)과 지역별 측정 업종(`leaves[].key`, `published`, `weeks_measured`) |
| `/categories?language=ko&limit=1000` | 622개 카테고리에서 업종 key·이름(미용실·에스테틱 및 피부관리샵·네일샵·꽃집·사진 스튜디오=services-events-photography·한식당=places-dining-korean·식당=places-dining·카페 및 베이커리) |
| `/questions/{leaf}--{region}/results?language=ko` | 지역 질문 원문, AI 서비스별 답변의 언급 가게(`responses[].entities[]`), 인용(`responses[].citations[]`), 4주 서비스별 언급·평균 위치(`cells_4w`). 최상위 `entities[]`는 `{id, slug, name}`만 있고 **점수·순위는 주지 않음** |

- 후보 정렬: 응답에서 직접 셀 수 있는 값 — ① 이번 주 답변에서 이름을 낸 AI 서비스 수(`responses`에서 셈) ② 4주 언급 횟수(`cells_4w.mentions` 합) ③ 4주 답변 내 평균 위치(언급한 `cells_4w.mean_rank` 가중 평균, 낮을수록 앞). **GenRank.com 공식 점수는 API로 주지 않으므로 만들지 않습니다**(화면에도 점수 없음, 각 업종×지역 GenRank.com 페이지 링크로 안내). “AI 6곳 중 N곳”은 그 가게 이름을 낸 AI 서비스 수(이번 주 `responses`), “4주 N회 언급”은 `cells_4w` 합(없으면 이번 주 응답으로 계산하고 문구가 “이번 주”로 바뀜).
- 임시 측정 업종: GenRank.com이 아직 정식 순위로 공개(`published:false`)하지 않은 업종(한식당 `places-dining-korean`, 식당 `places-dining` — 2026-12-20 주에 측정 3주째)도 결과가 API로 읽히고 GenRank.com 공개 페이지에 “임시 순위”로 보입니다. 이 칸을 빼면 준비표의 ‘가족 식사 예약’ 단계가 전국에서 비므로, 측정 주가 있는(`weeks_measured >= 1`) 업종은 함께 담고 화면에 “임시 측정” 안내를 붙입니다.
- 한도: 대회 개발 트랙 키 30건/분·1,000건/일·10,000건/월(2027-01-19까지, 일요일 KST는 기본 한도). `scripts/fetch_snapshot.py`는 **2.15초 간격(28건/분 이하)**으로 요청하고, 429/503은 `Retry-After`/`retry_after_seconds`만큼 기다렸다 다시 시도합니다. **실제 2026-12-20 주 스냅샷: 질문 549건(8업종×75지역 중 해당 업종이 측정된 쌍) + 메타 6건 = 555요청**, 지역 75곳·업종 8개·후보 엔티티 4,392개.
- 응답은 `data/raw/`에 캐시해 끊겨도 이어서 받습니다(`--max-calls`로 청크). 다 받으면 `data/snapshot.json`을 만들고, 사이트는 이 파일만으로 빌드됩니다. `build_site.py --og-limit N`은 이번 실행에서 새로 그릴 og 그림 수를 제한하며(이미 그린 `site/og/*.png`는 건너뜀) 페이지가 5,500개 넘어 나눠 빌드할 수 있습니다. **매주 새 측정 주가 완료되면 다시 받아 갱신**(`scripts/weekly_refresh.sh`, `.github/workflows/weekly-snapshot.yml`).
- 출처 표기: 전 페이지 “출처: GenRank.com” + 데이터가 나온 **GenRank.com 페이지 링크**(`/ko-kr/e/{가게}`, `/ko-kr/c/{업종}/r/{지역}`, `/ko-kr/q/{질문}`, `/ko-kr/r/{지역}`) + 측정 주 표시. 지수 전체를 다시 배포하지 않고, 사이트 화면을 긁지 않으며 공개 API만 씁니다.
- 면책: AI 답변에 이름이 나온 횟수일 뿐 **품질·판매 순위가 아니며** GenRank.com의 추천·보증이 아닙니다. AI 추천 순위를 품질·판매 순위처럼 말하지 않습니다.

## 4. 실행 방법

필요: Python 3.12 (표준 라이브러리 + `requirements.txt`).

```bash
cd app
python3 -m pip install -r requirements.txt

# (A) API 키 없이 화면 보기 — 데모 스냅샷(화면·링크 점검용, 페이지에 '데모' 표시)
python3 scripts/make_demo_snapshot.py
python3 scripts/build_site.py --origin http://localhost:8080
python3 -m http.server 8080 -d site        # http://localhost:8080

# (B) 실제 데이터로 빌드
export GENRANK_API_KEY='grk_...'            # 볼트의 GENRANK_API_KEY. 채팅·파일에 남기지 않는다
python3 scripts/fetch_snapshot.py --max-calls 100   # data/raw 캐시 + data/snapshot.json (실제 549질문, 28건/분 → 약 20분, 여러 번 나눠 이어 받기)
#   끊기면 같은 명령을 다시: 이미 받은 것은 건너뜁니다.
python3 scripts/build_site.py --base '' --origin http://localhost:8080   # --og-limit N 으로 og를 나눠 그려도 됨(이어 그리기)
python3 scripts/verify_site.py              # 페이지·og·링크·키 노출·sitemap 자체 검사
python3 -m unittest discover -s tests       # 단위 테스트 9개
```

배포(GitHub Pages, 프로젝트 페이지):

```bash
BASE_PATH=/last-uniform SITE_ORIGIN=https://<계정>.github.io/last-uniform \
  python3 scripts/build_site.py --base /last-uniform --origin https://<계정>.github.io/last-uniform
```

`--base`를 주면 내부 링크·자산·canonical·og 주소가 모두 그 하위 경로로 바뀝니다. `site/`는 `.gitignore`에 넣어 두었습니다(배포는 Actions가 다시 빌드).

## 5. 저장소 구조

```
app/
├─ README.md
├─ requirements.txt
├─ .github/workflows/weekly-snapshot.yml   # 매주 월 07:00 KST(일 22:00 UTC) 다시 받아 빌드·배포
├─ scripts/
│  ├─ fetch_snapshot.py   # GenRank.com API v2 → data/raw 캐시 → data/snapshot.json
│  ├─ make_demo_snapshot.py # 키 없이 화면 점검용 데모 스냅샷
│  ├─ build_site.py       # 스냅샷 → site/ 정적 HTML·sitemap·data·og 요청
│  ├─ gen_og.py           # 페이지별 1200×630 og:image (Pillow)
│  ├─ verify_site.py      # meta·og·링크·키 노출·sitemap 검사
│  ├─ weekly_refresh.sh   # 받기 → 빌드 → 검사
│  └─ qa_screens.py       # Playwright 화면·상호작용 점검
├─ templates/             # Jinja2 템플릿 (base, index, region, leaf, place, question, category, about, 404)
├─ assets/                # style.css, app.js
├─ data/                  # snapshot.json(실제) / demo_snapshot.json · raw는 gitignore
├─ tests/test_build.py    # 단위 테스트
├─ docs/                  # API_USAGE, DESIGN, AI_USAGE, SUBMISSION, DEMO_VIDEO_SCRIPT
└─ site/                  # 빌드 산출물 (gitignore)
```

## 6. 심사 기준 대응표 (개발 트랙 10항목)

| 항목 | 조건 | 어디에 있나 |
|---|---|---|
| 독창성 | 많이 나온 형식 회피 / 같은 사람에게 같은 결과 아님 / 만든 사람의 관점 | 졸업식 D-day 준비표(일정·도장·.ics·카드). 사용자는 2027년 2월 졸업 예정 고3·학부모. `/about/`의 “졸업식 준비표를 만든 이유” |
| 데이터의 새 쓰임 | 다른 데이터·기능과 엮음 / 두 신호 이상 / 핵심 결과가 API 응답 | 날짜 계산 일정·캘린더(.ics)·도장·이미지. 지역 + AI별 차이 + 인용 출처. 모든 값은 `data/snapshot.json`(API 응답 가공)에서 생성 |
| 사용자와 문제 | 사람·순간 / 지금 방식 / 첫 화면 한 줄 | `/` 히어로, `/about/` “누가, 언제 여는가”, `/r/{동네}/` 노트 |
| 핵심 기능 | 실제 데이터로 의미 있는 결과 / 입력에 따라 달라짐 | 동네 75·날짜(재계산)·대상(나/부모님)에 따라 준비표가 달라짐. 빈 동네는 안내 |
| 디자인과 만듦새 | 흔한 AI 디자인 금지 / 구체적 문구 / 휴대폰 | 종이·잉크·주홍 도장, Noto Serif KR 제목 + IBM Plex Mono 숫자. 그라데이션·이모지·유리·색 띠·카드 격자 없음. 실제 가게 이름·날짜가 들어간 문구. 360px 우선 |
| 검색 노출 | 정적 HTML / 페이지별 title·desc·og:image / 가게·업종·질문별 주소 | `build_site.py` 정적 생성, `gen_og.py`, `/p/`, `/c/`, `/q/`, `/r/`, `sitemap.xml` |
| GenRank.com 연결 | 데이터별 원문 페이지 링크 / 측정 주 / 저장·주간 갱신 | 후보마다 `/ko-kr/e/`, `/ko-kr/q/`, `/ko-kr/c/…/r/…`, `/ko-kr/r/` 링크. 전 페이지 측정 주. `data/snapshot.json` + 주간 워크플로 + 새 주 안내 배너 |
| 안정성 | 키 비노출 / 빈 결과·느림·오류 안내 / README | 빌드 환경변수만 사용·`verify_site.py`가 `grk_` 검사. 빈 업종 안내, `data/meta.json` 확인 실패(6초 타임아웃) 안내 + 빈 결과 안내. 이 README |
| 확산: 써 본 사람 | GitHub 스타·포크(01-15 집계) | 공개 저장소·README·시연 영상 |
| 확산: 알린 글과 영상 | 시연 영상·소개 글 조회·반응 | `docs/DEMO_VIDEO_SCRIPT.md`, `docs/SUBMISSION.md` 초안 |

## 7. 쓴 도구·라이선스

- 구현: AI 비서 **Pickle(Anthropic Claude 기반 에이전트)**이 기획·코드·문구·디자인·검수를 맡고, 참가자 김동원이 방향을 정하고 확인했습니다. 자세한 범위는 `docs/AI_USAGE.md`.
- 오픈소스 라이브러리: Python(requests, Jinja2, Pillow) — 개발·빌드 도구로만 쓰고, 사이트에는 프레임워크를 싣지 않습니다(순수 HTML/CSS/JS).
- 글꼴: Google Fonts의 Noto Serif KR, Noto Sans KR, IBM Plex Mono (SIL Open Font License 1.1).
- 이미지: 직접 그린 CSS·Canvas·Pillow 생성물. 외부 이미지·아이콘 없음.

## 8. 알려진 한계

- 동네마다 GenRank.com이 측정하는 업종 수가 다릅니다(예: 서울 은평 9개). 이 준비표가 쓰는 업종이 아직 없는 동네는 해당 칸을 빈 안내로 보여 줍니다.
- AI 답변은 예약 가능 여부·영업시간·가격·위치를 제공하지 않습니다. 방문 전 직접 확인이 필요합니다.
- 졸업식 날짜 기본값은 2027-02-05(금)이며 화면에서 바꿀 수 있습니다.
- 데모 스냅샷(`demo: true`)은 화면·링크 점검용이고, 실제 제출·배포에는 `fetch_snapshot.py`로 받은 `data/snapshot.json`(demo: false)을 씁니다.
