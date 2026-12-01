# 나의 포트폴리오 (C&C 오픈세션 실습)

GDGoC 대전대학교 Collect & Create(C&C) 2026 오픈세션 실습 저장소입니다.

- **1차 실습**: 템플릿 하나를 골라 `docs` 폴더에 포트폴리오 웹사이트를 만들고, GitHub Pages로 배포합니다.
- **2차 실습**: 웹에서 정보를 모아 Discord로 알림을 보내는 프로그램과 GitHub Actions 워크플로를 추가합니다.

실습 방법은 운영진이 공유한 실습 자료를 따라 주세요.

## 포트폴리오 템플릿

1차 실습 2단계에서 아래 네 가지 중 하나를 고릅니다. 내용 칸은 모두 같고, 배치와 분위기가 다릅니다.

| terminal | sticker |
| --- | --- |
| ![terminal](.agents/skills/portfolio/templates/terminal/preview.png) | ![sticker](.agents/skills/portfolio/templates/sticker/preview.png) |
| 터미널 세션처럼 명령과 출력이 이어지는 배치 | 크기가 다른 타일과 스티커 카드 |

| magazine | sidebar |
| --- | --- |
| ![magazine](.agents/skills/portfolio/templates/magazine/preview.png) | ![sidebar](.agents/skills/portfolio/templates/sidebar/preview.png) |
| 신문 1면처럼 제호와 여러 단 기사 | 왼쪽 프로필 고정, 오른쪽 내용 스크롤 |

## 폴더 구조

```text
.
├── docs/                      # GitHub Pages로 공개되는 사이트 (처음에는 .nojekyll만 있음)
├── .agents/skills/
│   ├── portfolio/             # 템플릿 4종과 채우는 방법 (AI 에이전트용)
│   └── deploy-pages/          # "페이지 배포해줘" 순서 (AI 에이전트용)
├── .github/workflows/
│   └── notify.yml             # Discord 알림을 버튼으로 보내는 GitHub Actions 워크플로
├── prompts/                   # 2차 실습 단계별 프롬프트 원문
├── collector.py               # GeekNews 최신 글 5건 수집
├── collected.json             # 수집 결과 (Discord로 보낼 내용)
├── discord_bot.py             # collected.json을 Discord Webhook으로 전송
├── requirements.txt           # 필요한 라이브러리 (표준 라이브러리만 사용)
├── DATA_LICENSE.md            # 수집처·이용 조건·라이선스
├── TEST_REPORT.md             # 1~3단계 검증 결과
├── AGENTS.md                  # AI 에이전트가 먼저 읽는 공통 규칙
└── .env.example               # 2차 실습에서 쓰는 설정 예시
```

## 2차 실습: GeekNews 개발 뉴스 Discord 알림

GeekNews의 최신 개발 뉴스 5건을 모아 Discord 채널로 알림을 보내는 프로그램입니다.

- **수집처**: GeekNews RSS (`https://news.hada.io/rss/news`, Atom 형식)
- **수집 항목**: 최신 글 5건의 제목, 링크, 게시 시각(KST). 본문·요약은 저장하지 않습니다.
- **라이선스**: 데이터 라이선스 없음(null). 자세한 이용 조건은 [DATA_LICENSE.md](DATA_LICENSE.md)를 보세요.
- **알림 모양**: Embed 1개 안에 글 5건을 필드로 나열하고, 필드마다 게시 시각과 원문 링크, 맨 아래에 출처를 표시합니다.

### 로컬 실행 방법 (Windows PowerShell)

Python 3.10 이상이 필요합니다. 외부 라이브러리는 없습니다.

```powershell
py collector.py              # 1) GeekNews 최신 5건 수집 → collected.json (10분 캐시)
py discord_bot.py            # 2) 메시지 미리보기 (보내지 않음)
py discord_bot.py --send     # 3) 직접 확인한 뒤 Discord로 1회 전송
```

- Webhook 주소는 `.env.example`을 참고해 저장소 루트의 `.env`에 `DISCORD_WEBHOOK_URL=주소` 형식으로 넣습니다.
- `.env`는 `.gitignore`에 들어 있어 GitHub에 올라가지 않습니다. 주소는 채팅·코드·캡처에 남기지 않습니다.
- `--send`를 붙이지 않으면 절대 전송하지 않습니다.

### GitHub Actions로 보내기

1. **Secret 등록**: 저장소 Settings → Secrets and variables → Actions → New repository secret
   - Name: `DISCORD_WEBHOOK_URL`
   - Secret: Discord 웹후크 주소
2. **수동 실행**: 저장소 Actions 탭 → "Discord 알림 보내기" → Run workflow → Run workflow
3. **결과 확인**: 실행 기록의 "Discord로 전송" 단계 로그에서 `[전송 완료]` 또는 `[중단]` 메시지를 확인하고, Discord 채널에서 5건이 모두 보이는지 확인합니다.

워크플로는 저장소에 커밋된 `collected.json`을 그대로 보내며 수집은 다시 하지 않습니다. 새 뉴스를 보내려면 로컬에서 `py collector.py`를 실행한 뒤 `collected.json`을 커밋·푸시하세요.

### 자주 나는 오류

| 메시지 | 원인 | 해결 |
| --- | --- | --- |
| `python`이 실행되지 않음 (종료 코드 9009) | Windows에서 `python` 명령이 연결되지 않음 | `py collector.py`처럼 `py`로 실행 |
| `DISCORD_WEBHOOK_URL 값이 없습니다` | 로컬: `.env`에 주소 없음 / Actions: Secret 미등록 | `.env`에 주소 입력, 또는 Repository Secret 등록 |
| `Discord Webhook 주소 형식이 아닙니다` | 주소에 따옴표·공백이 들어갔거나 잘못 복사됨 | 웹후크 주소를 다시 복사해 붙여 넣기 |
| `HTTP 401` / `HTTP 404` | 웹후크가 삭제됐거나 주소가 틀림 | Discord에서 새 웹후크를 만들어 `.env`·Secret 갱신 |
| `HTTP 429` | Discord 요청 제한 | 안내된 시간만큼 기다린 뒤 직접 다시 실행 (자동 재전송 없음) |
| `네트워크 오류 … 확인할 수 없습니다` | 전송 도중 연결 문제 | Discord 채널을 먼저 확인하고, 안 왔을 때만 다시 실행 |
| `collected.json이 없습니다` | 수집 전이거나 커밋하지 않음 | `py collector.py` 실행 후 커밋·푸시 |
| `[중단] 403 Forbidden` (수집기) | GeekNews가 요청을 거부 | 바로 멈추고 운영진에게 알리기 |

## 라이선스

[LICENSE](LICENSE)(MIT)는 템플릿 코드에 적용돼요. 내가 쓴 소개·프로젝트 내용의 권리는 나에게 있고, 원하면 LICENSE의 이름을 내 이름으로 바꿔도 돼요.

템플릿 색 일부는 Hallmark 테마를 참고했습니다. 자세한 내용은 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)를 보세요.

다음 과제: 예약 실행으로 매일 자동 알림 받기 (수집처 이용 조건 확인 후)
