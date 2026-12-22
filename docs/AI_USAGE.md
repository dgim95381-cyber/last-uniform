# AI 도구 사용 내역 (공모전 제출용)

공모전 규칙: “남의 코드, 음악, 그림과 AI 도구를 썼다면 출처와 쓴 범위를 적습니다.” “어떤 도구를 어디에 썼는지 적어 주세요.”

## 참가자

- 김동원 (개인, 2008-10-29생, 2027년 2월 고교 졸업 예정)
- 역할: 아이디어 방향 결정, 규정 확인, 결과 검토·승인, 최종 제출

## AI 도구

- **Pickle** (Anthropic Claude 기반 AI 비서 에이전트) — 아래 범위 전부
  - 기획·아이디어 3안 비교와 선택 보조
  - GenRank.com 공개 페이지·API 문서·심사 기준 확인과 정리
  - 데이터 수집 스크립트(`scripts/fetch_snapshot.py`), 정적 사이트 빌더(`build_site.py`), og 이미지 생성(`gen_og.py`), 검증 스크립트
  - HTML 템플릿(Jinja2), CSS, JavaScript(`app.js`: 날짜·역할·도장·.ics·Canvas 카드·최신 측정 주 확인)
  - 화면 문구·설명 글·README·문서 초안
  - 테스트·화면 검수(Playwright) 보조
  - 시연 영상 대본 초안

## 직접 쓴 것 / 확인한 것

- 김동원: 공모전 참가 등록·문자 인증·API 키 발급(사용자 계정), 최종 방향과 문구 승인, 제출.
- AI가 만든 코드·글은 모두 이 저장소에 공개하며, 참가자가 검토·이해·설명할 수 있는 상태로 둡니다.

## 외부 코드·자료·글꼴

- 사이트 런타임: 프레임워크·외부 JS 라이브러리 없음(순수 HTML/CSS/JS, Canvas). 서버 코드 없음.
- 빌드 도구: Python 3.12, `requests`, `Jinja2`, `Pillow` (각 라이선스: Apache-2.0 / BSD-3-Clause / HPND).
- 개발 도구: Playwright (화면 검수용, 사이트에 포함하지 않음).
- 글꼴: Google Fonts — Noto Serif KR, Noto Sans KR, IBM Plex Mono (SIL Open Font License 1.1). 사이트는 CDN으로 불러옵니다.
- 이미지·아이콘: 외부 자료 없음. og:image와 공유 카드는 Pillow·Canvas로 직접 그림.
- 데이터: GenRank.com 공개 API v2. 출처: GenRank.com.
