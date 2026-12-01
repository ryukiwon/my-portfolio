# 검증 결과 (TEST_REPORT)

실제로 확인한 결과만 적었습니다. 확인하지 못한 내용은 **확인 불가**로 표시했습니다.
확인 환경: Windows 11, Python 3.13.2 (`py` 런처), 2026-12-01

## 1단계: 정보 수집 (collector.py)

| 항목 | 결과 | 방법 |
| --- | --- | --- |
| robots.txt 확인 | 통과 | `User-agent: *`에 `Allow: /`, `/rss/news`는 차단 목록에 없음 |
| GeekNews 공개 API·RSS 이용 약관 | 확인 불가 | 별도 문서를 찾지 못함 |
| 피드 수집 | 통과 | 실제 요청 1회, 원본 entry 20건 수신 |
| 5건, 필수 항목, 중복 없음, 날짜 형식·최신순 | 통과 | collected.json 검사 스크립트 |
| 원본과 비교 | 통과 | 원본 앞 5건의 제목·링크 일치, 원본 시각(+09:00)과 date_kst 일치 |
| 본문·요약 미저장 | 통과 | collected.json에 summary/content 없음 |
| 캐시로 재요청 방지 | 통과 | 두 번째 실행 시 "캐시 사용" 출력, 네트워크 요청 없음 |
| 429 / 403 처리 | 확인 불가 | 실제로 해당 응답을 받지 않음 (코드만 작성) |

오류: Windows에서 `python` 명령이 실행되지 않음(종료 코드 9009) → `py` 런처로 실행.

## 2단계: Discord 알림 (discord_bot.py)

| 항목 | 결과 | 구분 |
| --- | --- | --- |
| 미리보기: Embed 1개, 필드 5개, inline false, 원문 링크, 출처 표시 | 통과 | 실제 |
| `.env`가 `.gitignore`에 포함 | 통과 | 실제 (`git check-ignore`) |
| `.env`의 주소 존재·형식 확인 (값 미출력) | 통과 | 실제 |
| 실제 전송 1회 | HTTP 204 | 실제 (사용자 승인 후) |
| Discord 채널에 5건 모두 표시 | 통과 | 실제 (사용자가 채널에서 직접 확인) |
| 주소 없음 → 안전 종료·안내 | 통과 | 모의 |
| 미리보기는 요청 0회, `--send`는 1회만 | 통과 | 모의 |
| 401·404·429·500·네트워크 오류 처리, 재전송 없음 | 통과 | 모의 (가짜 주소) |
| 오류 메시지·출력에 주소 미노출 | 통과 | 모의 |
| license가 있을 때 가공·라이선스 이름·링크 표시 | 통과 | 모의 데이터 |
| 실제 401·404·429 응답 | 확인 불가 | 실제로 받은 적 없음 |

## 3단계: GitHub Actions (.github/workflows/notify.yml)

| 항목 | 결과 | 구분 |
| --- | --- | --- |
| workflow_dispatch만 사용, 예약·push 실행 없음 | 통과 | 정적 검사 |
| 권한 `contents: read`만 부여 | 통과 | 정적 검사 |
| Python 3.12, requirements.txt 설치, `--send` 실행 | 통과 | 정적 검사 |
| 사용자 입력 대기 없음 (`input()` 없음, 입력은 /dev/null) | 통과 | 정적 검사 + 모의 실행 |
| Actions 환경 모의: .env·Secret 없음 → Secret 등록 안내 후 즉시 종료 | 통과 | 모의 (로컬, 0.3초) |
| `pip install -r requirements.txt` 통과 | 통과 | 실제 (로컬 Windows, `--dry-run`) |
| 코드·YAML·문서에 Webhook 주소 없음 | 통과 | 정적 검사 |
| 로컬 미리보기 기능 유지 | 통과 | 실제 |
| YAML 문법 (파서 검사) | 확인 불가 | PyYAML 미설치, 탭·들여쓰기·키 구조만 확인 |
| GitHub에서 실제 워크플로 실행 | 확인 불가 | Push·Secret 등록·실행은 사용자가 진행 |
| Actions 실행 후 Discord 채널 표시 | 확인 불가 | 위와 같음 |

오류: requirements.txt의 한글 주석 때문에 Windows에서 `pip install -r`이 `UnicodeDecodeError`(cp949)로 실패 → 주석을 영문(ASCII)으로 바꿔 해결.
