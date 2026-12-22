# 공모전 제출 초안 (값 채우기용 — 실제 제출은 사용자 승인 후)

공모전: GenRank.com 개발·영상 공모전 2027 — **개발 트랙** · 마감 2027-01-11(월) 23:59 · https://www.genrank.com/ko-kr/contest
상태: 실제 GenRank.com API v2로 빌드 완료(2026-12-21, 측정 주 2026-12-20, `demo:false`, 5,507페이지·검증 오류 0). **배포·커밋·영상 주소를 여기에 채우고 사용자 최종 승인 후 제출합니다.**

## 제출 화면 입력값

- **작품 이름**: 교복 마지막 날 — 졸업식 준비표
- **한 줄 소개**: 졸업식 날짜와 동네를 넣으면, AI 6곳이 이번 주 답변에서 실제로 이름을 부른 동네의 미용실·꽃집·사진관·식당으로 헤어·꽃다발·사진·식사까지 D-day 준비표를 짜 주는 정적 웹앱입니다.
- **배포한 주소**: (배포 후) `https://<계정>.github.io/last-uniform/`
- **GitHub 공개 저장소의 커밋 주소**: (push 후) `https://github.com/<계정>/last-uniform/commit/<sha>`
- **시연 영상 주소(YouTube 등 공개)**: (업로드 후) `https://www.youtube.com/watch?v=…`
- **작품 설명** (아래 초안을 최신 수치로 고쳐 사용):

> 「교복 마지막 날」은 2027년 2월 고교 졸업을 앞둔 고3과 학부모가 졸업식 3주 전에 여는 **졸업식 D-day 준비표**입니다. 동네(전국 75곳)와 졸업식 날짜를 넣으면, 날짜에서 거꾸로 계산한 예약 순서(D-21 헤어·단장 → D-10 꽃다발·가족 식사 → D-7 사진 → D-5 친구 모임 → D-day)대로 **GenRank.com 지역 지수**에서 그 동네 질문(“마포 미용실 추천해 줘”) 답변에 이름이 나온 곳을 후보로 보여 줍니다. 후보마다 AI 6곳(GPT-6 Luna·Naver AI Briefing·Claude Haiku 5.5·Gemini 3.5 Flash-Lite·Google AI Overviews·Naver AI Tab) 중 몇 곳이 이번 주 답변에서 이름을 냈는지, 최근 4주 동안 몇 번 언급됐는지, 그 답변이 함께 인용한 출처까지 보여 주고, 고른 곳에는 “정함” 도장이 찍힙니다. **.ics 캘린더 저장·1080×1350 준비표 이미지·공유 링크**로 가족·친구와 나눕니다.
>
> - GenRank.com API v2 사용: `/runs`·`/methodology`·`/models`·`/regions`·`/categories`·`/questions/{leaf}--{region}/results`. 지역 + AI 서비스별 차이 + 인용 출처 세 신호를 함께 씁니다. 2026-12-20 주 측정으로 8업종×75지역=549개 질문을 받아 스냅샷으로 저장했고, 매주 새 측정 주가 완료되면 Actions가 다시 받아 갱신합니다.
> - 검색 노출: 동네·업종×동네·가게·질문마다 정적 페이지(총 5,507개)와 페이지별 title·description·og:image, sitemap. 화면 내용은 첫 HTML에 있습니다.
> - 출처: GenRank.com. 가게마다 GenRank.com 가게·질문·업종 페이지로 가는 링크와 측정 주를 표시합니다. AI 답변에 이름이 나온 횟수일 뿐 품질·판매 순위가 아니며 GenRank.com의 추천·보증이 아닙니다. 후보 순서는 이번 주 이름을 낸 AI 수 → 4주 언급 → 4주 평균 위치 순이며, 공식 점수는 API 응답에 없어 싣지 않고 GenRank.com 페이지로 안내합니다. 아직 정식 순위 공개 전인 업종(한식당·식당)은 “임시 측정” 안내와 함께 담았습니다.
> - 안정성: API 키는 빌드 환경변수에만 있고 저장소·화면에 없습니다. 빈 업종 안내, 최신 측정 주 확인 실패/지연 안내(6초 타임아웃), 빌드 스크립트 429/503 재시도.
> - 만든 방법: 기획·코드·문구·디자인·검수는 AI 비서 **Pickle(Anthropic Claude 기반 에이전트)**이 작성하고 참가자 김동원이 방향을 정하고 확인했습니다. 프레임워크 없이 순수 HTML/CSS/JS, 빌드는 Python(Jinja2·Pillow·requests). 글꼴은 Google Fonts(Noto Serif KR·Noto Sans KR·IBM Plex Mono, SIL OFL 1.1). 외부 이미지·아이콘 없음.

- **소개 글 주소(최대 3개, 인기상)**: (선택) 블로그·X 등 — 인스타그램 필수 아님

## 규정 체크

- [ ] 배포 주소가 로그인 없이 열림 (예선 기준)
- [ ] 커밋 주소가 공개 저장소에서 열림
- [ ] 시연 영상이 YouTube 등에 **공개**로 열림 (길이·형식 자유)
- [ ] 저장소·화면에 **API 키 없음** (`verify_site.py`의 `grk_` 검사 + git grep)
- [ ] 화면에 “출처: GenRank.com” (전 페이지 푸터·공유 카드)
- [ ] GenRank.com 개별 가게·질문·업종 페이지 링크
- [ ] 측정 주 표시, 자료 만든 때 표시
- [ ] 결과 발표일(2027-01-19)까지 저장소·배포·영상 공개 유지
- [ ] AI 도구 사용 범위 작성 (`docs/AI_USAGE.md`)
- [ ] 만 19세 미만 수상 대비: 법정대리인 동의서(보호자 서명), 세금 자료(신분증 사본·주민등록번호·본인 명의 계좌) 준비 — **수상 시**
- [ ] 마감 전 재제출 가능(마지막 제출작 심사) — 고칠 때마다 다시 제출

## 배포 순서(키 받은 뒤)

```bash
# 1) 실제 데이터
export GENRANK_API_KEY='grk_...'
python3 scripts/fetch_snapshot.py          # data/snapshot.json (demo:false)
# 2) 빌드·검증
BASE_PATH=/last-uniform SITE_ORIGIN=https://<계정>.github.io/last-uniform \
  python3 scripts/build_site.py --base /last-uniform --origin https://<계정>.github.io/last-uniform
python3 scripts/verify_site.py --base /last-uniform
python3 -m unittest discover -s tests
# 3) 공개 저장소 + 배포 (GitHub 계정 연결 후)
git init && git add . && git commit -m "교복 마지막 날 — 졸업식 준비표 (GenRank.com 개발 트랙)"
gh repo create last-uniform --public --source=. --push
# 저장소 Settings → Pages → Source: GitHub Actions, Secrets에 GENRANK_API_KEY 등록
# (또는 site/ 를 gh-pages 로 올리기 — .github/workflows/weekly-snapshot.yml 참고)
# 4) 시연 영상 녹화·업로드 → 5) 공모전 제출 화면 입력 → 최종 승인 후 제출
```
