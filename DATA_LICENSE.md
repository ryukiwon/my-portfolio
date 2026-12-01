# 데이터 출처와 이용 조건

## 수집처

- 출처 이름: GeekNews
- 수집 주소: https://news.hada.io/rss/news (Atom 피드)
- 수집 항목: 최신 글 5건의 제목, 링크, 게시 시각(KST)
- 수집하지 않는 것: 글 본문, 요약

## 이용 조건 확인 (2026-12-01)

- `https://news.hada.io/robots.txt` 확인 결과, 일반 User-agent(`*`)에 대해 `Allow: /`이며 `/rss/news`는 차단 목록에 없습니다.
  (차단 경로: `/api/`, `/auth/`, `/login`, `/rss/favorites/` 등)
- robots.txt 상단의 `Content-Signal: ai-train=no` — AI 학습용 사용 금지 신호입니다. 이 프로그램은 학습용으로 쓰지 않습니다.
- 별도의 공개 API 이용 약관이나 RSS 이용 조건 문서는 확인하지 못했습니다.

## 요청 규칙

- User-Agent: `cnc-collector/1.0 (https://github.com/ryukiwon/my-portfolio)`
- 요청은 한 번에 하나, 결과는 `.cache/`에 10분간 캐시
- 429 → Retry-After만큼 기다린 뒤 1회만 재시도, 403 → 즉시 중단

## 라이선스

- 데이터 라이선스: 없음(`null`). 글의 저작권은 각 원작자와 GeekNews에 있습니다.
- 결과에는 제목과 원문 링크만 담고, 원문은 링크로 안내합니다.
