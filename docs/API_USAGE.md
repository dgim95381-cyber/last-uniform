# GenRank.com API v2 사용 내역 (교복 마지막 날)

기준 문서: https://www.genrank.com/api/v2/docs.md (2026-12-21, 2.11.2) · https://www.genrank.com/data/api
호출 위치: `scripts/fetch_snapshot.py` (빌드 전용, 서버 쪽). 브라우저는 API를 직접 부르지 않습니다(CORS 없음·키 노출 방지).

## 요청

- Base: `https://www.genrank.com/api/v2`
- 헤더: `Authorization: Bearer $GENRANK_API_KEY`, `Accept: application/json`
- 모든 데이터 요청에 `language=ko`
- 간격: 2.15초(≈28건/분, 대회 키 한도 30건/분 이하). 429/503/500은 `retry_after_seconds` 또는 `Retry-After`만큼 기다렸다 최대 5회 재시도.
- 응답 캐시: `data/raw/_meta/*.json`, `data/raw/q/{지역}/{업종}.json`. 이미 받은 것은 다시 부르지 않음(`--max-calls`로 나눠 받기, 끊겨도 이어 받기).
- 404는 그 (지역, 업종) 쌍을 건너뜀. 401/403은 즉시 중단(키 거부).

## 읽는 경로

1. `GET /runs?language=ko&scope=regional&weeks=6`
   - `runs[]`에서 `status == "completed"`이고 `week_start`가 가장 늦은 것 → 측정 주 `meta.week_start`(실제 2026-12-20, 완료 2026-12-19 20:40 UTC).
2. `GET /runs?language=ko&weeks=6` — 지역 실행이 없을 때의 대체.
3. `GET /methodology?language=ko` → `current.version` (실제 7.2).
4. `GET /models?language=ko` → `models[]`의 `model_id`, `name`, `provider` (AI 서비스 6곳: GPT-6 Luna·Naver AI Briefing·Claude Haiku 5.5·Gemini 3.5 Flash-Lite·Google AI Overviews·Naver AI Tab). `retired[]` 모델은 `cells_4w`에 남아 있어도 합산에서 뺌.
5. `GET /regions?language=ko` → `regions[]` 84개: `id`, `slug`, `name_ko`, `level`, `parent_id`, `leaves[]`(`key`, `published`, `weeks_measured`).
   - 지역 계층은 `parent_id`를 거슬러 시·도를 만듭니다.
   - 준비표 업종이 하나라도 측정된 75개 지역만 스냅샷에 담음(측정 업종이 없는 시·도 상위 9곳은 뺌).
   - `published`는 “GenRank.com 공개 사이트가 그 쌍을 보여 주는지” 여부. 2026-12-20 주에는 식당 계열(`places-dining`, `places-dining-korean` — 측정 3주째)이 `published:false`지만 결과는 API로 읽히고 GenRank.com 공개 페이지에도 “임시 순위”로 보임 → `published`가 아니어도 `weeks_measured >= 1`이면 사용하고 질문에 `provisional: true`를 붙임.
6. `GET /categories?language=ko&limit=1000` → `categories[]` 622개에서 아래 업종 key를 이름으로 찾음(지역 `leaves`에 실제로 있는 key만, 이름 정확 일치 → 이름 첫머리 일치 순):
   - 미용실 `services-beauty-hair` / 에스테틱 및 피부관리샵 `services-beauty-skincare` / 네일샵 `services-beauty-nails` / 꽃집 `services-events-florists` / 사진 스튜디오 `services-events-photography` / 한식당 `places-dining-korean` / 식당 `places-dining`(질문이 “○○ 맛집 추천해 줘”) / 카페 및 베이커리 `places-cafes`
7. 대상 (지역 × 업종) 쌍마다: `GET /questions/{leaf_key}--{region_slug}/results?language=ko` — 실제 549쌍.
   - 사용 필드:
     - `question.slug`, `question.text` (질문 원문, 예: “마포 미용실 추천해 줘”)
     - `week_start`, `methodology_version`
     - `models[].model_id` (각 서비스)
     - `responses[]`: `model_id`, `status`(“ok”만), `entities[]`(`id`, `slug`, `name`, `rank`), `citations[]`(`url`, `domain`, `title`)
     - `cells_4w.cells[]`: `entity_id`, `model_id`, `trials`, `mentions`, `mean_rank`, `cited` (4주 창)
     - `entities[]`: `{id, slug, name}`만. **문서에도 score·순위 필드가 없고, 배열 순서도 id(UUID) 오름차순이라 순위가 아님.**
   - 계산:
     - `named_count` = 이번 주 `responses`에서 그 가게를 언급한 AI 서비스 수
     - `by_model[]` = 서비스별 `named`(이번 주), `mentions`(이번 주 1/0), `mentions_4w`, `trials`(4주), `mean_rank`(4주)
     - `mentions_4w`, `trials_4w` = `cells_4w` 합(현재 6개 서비스만). `cells_4w`가 없으면 이번 주 응답으로 계산하고 `meta.mentions_window = "1w"`로 화면 문구를 “이번 주”로 바꿈
     - `mean_rank_4w` = 언급한 셀의 `mean_rank`를 `mentions`로 가중 평균(낮을수록 앞, 없으면 null)
     - `citations[]` = 그 가게가 나온 답변들의 인용 도메인 합(최대 6)
     - `score` = null (API가 주지 않으므로 만들지 않음 — 가공해 다른 점수·순위처럼 제시하지 않기 위함)
     - 정렬 = 이번 주 이름을 낸 AI 수 ↓ → 4주 언급 ↓ → 4주 평균 위치 ↑ → 4주 답변 수 ↓ → 이름 순. 답변에 한 번도 이름이 나오지 않은 곳은 빼고, 상위 8곳 저장
   - 화면의 GenRank.com 링크: 가게 `https://www.genrank.com/ko-kr/e/{slug}`, 질문 `https://www.genrank.com/ko-kr/q/{slug}`, 업종×지역 `https://www.genrank.com/ko-kr/c/{leaf}/r/{region}`, 지역 `https://www.genrank.com/ko-kr/r/{region}`. 공식 지역 점수·순위는 이 업종×지역 페이지에 있음.

## 호출 수·한도

- 2026-12-20 주 실제: **메타 6건 + 질문 549건 = 555건** (8업종 중 해당 업종이 측정된 (지역×업종) 쌍: 미용실 73·에스테틱 67·네일샵 64·꽃집 69·사진 스튜디오 67·한식당 59·식당 75·카페 75. 404 없음). 일 한도 1,000건(대회 개발 트랙 키), 월 10,000건 안.
- 28건/분 → 549건 약 20분. 2026-12-21에는 `--max-calls 80~100`으로 6번 나눠 받았고, 받은 응답은 `data/raw/`에 캐시됨.
- 한도(2.11.2 기준): 대회 개발 트랙 키 30건/분 · 1,000건/일 · 10,000건/월(2027-01-19까지). 일요일(KST)은 분당·하루 기본 한도(10/분, 100/일)라 일요일 실행을 피하고 월요일 07:00 KST에 워크플로를 돌립니다.

## 스냅샷 형태 (`data/snapshot.json`)

```json
{
  "meta": {"source":"GenRank.com","language":"ko","week_start":"2026-12-20","week_end":"2026-12-26","week_number":"2026-52",
           "methodology_version":"7.2","mentions_window":"4w","demo":false,"calls":63,
           "category_count":622,"region_total":84,"leaf_count":8,"region_count":75,"question_count":549,"entity_count":4392,
           "models":[...]},
  "leaves":[{"key":"services-beauty-hair","name_ko":"미용실","region_count":73,"genrank_url":"https://www.genrank.com/ko-kr/c/services-beauty-hair"}],
  "regions":[{"slug":"seoul-mapo","name_ko":"마포구","full_name":"서울특별시 마포구","sido":"서울특별시","genrank_url":"...",
              "questions":{"services-beauty-hair":{"slug":"services-beauty-hair--seoul-mapo","text":"마포 미용실 추천해 줘",
                 "provisional":false,"entity_count":8,
                 "entities":[{"id":"…","name":"준오헤어 마포공덕점","slug":"준오헤어-마포공덕점-seoul-mapo",
                              "score":null,"named_count":3,"models_total":6,"mentions_4w":9,"trials_4w":24,"mean_rank_4w":3.2,
                              "by_model":[...],"citations":[...],"genrank_url":"..."}]}}}]
}
```

- `week_number`는 GenRank.com 표기와 같이 측정 주 일요일의 다음 날(월요일) 기준 ISO 주 번호(2026-12-20 → 2026-52).
- `meta.calls`는 마지막 `fetch_snapshot.py` 실행에서 새로 보낸 호출 수(이어 받기로 마지막에 63건을 받았으면 63, `--build-only`로 캐시만 조립하면 0).
- `provisional: true` = `published:false`(GenRank.com 정식 순위 공개 전) 업종×지역 칸.
- `data/snapshot.json`은 2026-12-21 빌드본이며 `demo:false`.

## 지키는 약관 (이용약관 §3, Data licence)

- 출처 표기: 화면·이미지·README에 “출처: GenRank.com” (API 문서 표기 “Source: GenRank.com”).
- 데이터를 가공·재계산해 다른 순위처럼 제시하지 않음. 보여 주는 값은 `responses`/`cells_4w`를 그대로 세거나 합친 것과 인용·질문 원문뿐이며, 공식 점수(`score`)는 API로 주지 않아 싣지 않고, “품질·판매 순위 아님”을 명시.
- 지수 전체를 다른 순위 사이트·데이터 상품으로 재배포하지 않음. 이 사이트는 졸업식 준비표에 필요한 동네·업종의 상위 후보(최대 8곳)와 그 내역만 GenRank.com 개별 페이지 링크와 함께 보여 줌.
- 키는 계정당 1개, 공유하지 않음. 사이트 화면을 긁지 않고 공개 API만 사용. 키는 저장소·화면·로그에 남기지 않음(볼트의 `GENRANK_API_KEY`를 빌드 명령의 환경변수로만 사용).
- GenRank.com의 보증·제휴를 암시하지 않음.
