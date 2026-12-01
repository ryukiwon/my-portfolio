# -*- coding: utf-8 -*-
"""collected.json의 내용을 Discord Webhook으로 보내는 알림 프로그램.

- 기본 실행: 실제로 보내지 않고 메시지 구성만 미리보기
- --send 옵션: 실제로 1회 전송 (실패해도 자동 재전송하지 않음)
- Webhook 주소는 .env(없으면 환경 변수)의 DISCORD_WEBHOOK_URL에서 읽고, 절대 출력하지 않음
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

# ── 설정 ─────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "collected.json"
ENV_FILE = BASE_DIR / ".env"
ENV_KEY = "DISCORD_WEBHOOK_URL"
# Discord는 "DiscordBot (주소, 버전)" 형식의 User-Agent를 권장 (없으면 차단될 수 있음)
USER_AGENT = "DiscordBot (https://github.com/ryukiwon/my-portfolio, 1.0)"
WEBHOOK_PATTERN = re.compile(r"^https://(?:discord|discordapp)\.com/api/webhooks/\d+/[\w-]+$")
LICENSE_LINKS = {
    "CC BY-SA 4.0": "https://creativecommons.org/licenses/by-sa/4.0/",
    "CC BY-SA 3.0": "https://creativecommons.org/licenses/by-sa/3.0/",
}
EMBED_COLOR = 0x2F80ED

# Discord Embed 길이 제한
LIMIT_TITLE = 256
LIMIT_FIELD_NAME = 256
LIMIT_FIELD_VALUE = 1024
LIMIT_FOOTER = 2048
LIMIT_FIELDS = 25
LIMIT_TOTAL = 6000


class BotError(Exception):
    """사용자에게 안내하고 멈춰야 하는 오류 (메시지에 Webhook 주소를 넣지 않음)"""


# ── 데이터 읽기 ──────────────────────────────────────
def load_collected() -> dict:
    """collected.json을 읽고 필요한 값이 모두 있는지 확인합니다."""
    if not DATA_FILE.exists():
        raise BotError("collected.json이 없습니다. 먼저 1단계 수집기(py collector.py)를 실행하세요.")
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    for key in ("title", "source_name", "source_url", "items"):
        if not data.get(key):
            raise BotError(f"collected.json에 '{key}' 값이 없습니다.")
    for i, item in enumerate(data["items"], 1):
        for key in ("title", "detail", "url"):
            if not item.get(key):
                raise BotError(f"collected.json의 {i}번째 항목에 '{key}' 값이 없습니다.")
    return data


def read_webhook_url() -> str:
    """.env에서 Webhook 주소를 읽고, .env가 없으면 환경 변수에서 읽습니다. 값은 출력하지 않습니다."""
    value = ""
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line.startswith(f"{ENV_KEY}="):
                value = line.split("=", 1)[1].strip().strip('"').strip("'")
                break
    else:
        value = os.environ.get(ENV_KEY, "").strip()
    return value


# ── 메시지 만들기 ────────────────────────────────────
def cut(text: str, limit: int) -> str:
    """Discord 길이 제한을 넘으면 뒤를 잘라 '…'을 붙입니다."""
    return text if len(text) <= limit else text[: limit - 1] + "…"


def build_footer(data: dict) -> str:
    """출처(와 라이선스가 있으면 가공 사실·라이선스)를 메시지 맨 아래 footer 문구로 만듭니다."""
    footer = f"출처: {data['source_name']} ({data['source_url']})"
    license_name = data.get("license")
    if license_name:
        link = LICENSE_LINKS.get(license_name)
        license_text = f"{license_name} ({link})" if link else license_name
        footer += f"\n원본 데이터를 가공해 표시했습니다 · 라이선스: {license_text}"
    return footer


def build_payload(data: dict) -> dict:
    """Embed 1개 안에 항목별 필드(inline: false)를 넣은 Webhook 요청 본문을 만듭니다."""
    fields = []
    for item in data["items"]:
        fields.append({
            "name": cut(item["title"], LIMIT_FIELD_NAME),
            # 원문 링크를 각 필드 안에 표시 (Embed 여러 개에 같은 URL을 쓰지 않기 위함)
            "value": cut(f"{item['detail']}\n[원문 보기]({item['url']})", LIMIT_FIELD_VALUE),
            "inline": False,
        })
    embed = {
        "title": cut(data["title"], LIMIT_TITLE),
        "url": data["source_url"],  # 제목을 누르면 출처로 이동
        "color": EMBED_COLOR,
        "fields": fields,
        "footer": {"text": cut(build_footer(data), LIMIT_FOOTER)},
    }
    if data.get("collected_at"):
        embed["timestamp"] = data["collected_at"]
    return {
        "username": "C&C 알림 봇",
        "embeds": [embed],
        "allowed_mentions": {"parse": []},  # 제목 속 @everyone 등이 실제 멘션이 되지 않도록 차단
    }


def validate_payload(payload: dict, data: dict) -> list[str]:
    """전송 전에 Embed·필드 수, 항목 수, 링크, 출처·라이선스 표시를 검사합니다. 문제 목록을 돌려줍니다."""
    problems = []
    embeds = payload.get("embeds", [])
    if len(embeds) != 1:
        problems.append(f"Embed가 1개가 아닙니다 ({len(embeds)}개)")
        return problems
    embed = embeds[0]
    fields = embed.get("fields", [])
    expected = len(data["items"])
    if len(fields) != expected:
        problems.append(f"필드 수({len(fields)})와 collected.json 항목 수({expected})가 다릅니다")
    if expected != 5:
        problems.append(f"collected.json 항목이 5건이 아닙니다 ({expected}건)")
    if len(fields) > LIMIT_FIELDS:
        problems.append(f"필드가 Discord 제한({LIMIT_FIELDS}개)을 넘습니다")
    for i, (field, item) in enumerate(zip(fields, data["items"]), 1):
        if field.get("inline") is not False:
            problems.append(f"{i}번째 필드가 inline: false가 아닙니다")
        if item["url"] not in field.get("value", ""):
            problems.append(f"{i}번째 필드에 원문 링크가 없습니다")
    footer = embed.get("footer", {}).get("text", "")
    if data["source_name"] not in footer or data["source_url"] not in footer:
        problems.append("출처 이름 또는 출처 링크가 빠졌습니다")
    license_name = data.get("license")
    if license_name:
        if license_name not in footer or "가공" not in footer:
            problems.append("라이선스 이름 또는 데이터 가공 표시가 빠졌습니다")
        if license_name in LICENSE_LINKS and LICENSE_LINKS[license_name] not in footer:
            problems.append("라이선스 링크가 빠졌습니다")
    total = len(embed.get("title", "")) + len(footer) + sum(len(f["name"]) + len(f["value"]) for f in fields)
    if total > LIMIT_TOTAL:
        problems.append(f"Embed 전체 글자 수({total})가 Discord 제한({LIMIT_TOTAL})을 넘습니다")
    return problems


# ── 전송 ─────────────────────────────────────────────
def send(webhook_url: str, payload: dict) -> None:
    """Webhook으로 1회 전송합니다. 어떤 경우에도 자동으로 다시 보내지 않습니다."""
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        webhook_url,
        data=body,
        method="POST",
        headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": USER_AGENT},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            status = response.status
    except urllib.error.HTTPError as error:
        status = error.code
        if status in (401, 404):
            raise BotError(
                f"HTTP {status}: Webhook 주소가 틀렸거나 삭제되었습니다. 즉시 멈춥니다.\n"
                "Discord 채널 설정 → 연동 → 웹후크에서 새 웹후크를 만들고, .env의 DISCORD_WEBHOOK_URL에 넣어 주세요."
            ) from None
        if status == 429:
            wait = error.headers.get("Retry-After") or "알 수 없음"
            raise BotError(
                f"HTTP 429: 요청 제한에 걸렸습니다. 약 {wait}초 뒤에 직접 다시 실행해 주세요. (자동 재전송 안 함)"
            ) from None
        raise BotError(f"HTTP {status}: 전송 실패 ({error.reason}). 자동으로 다시 보내지 않습니다.") from None
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        # 오류 내용에 주소가 섞이지 않도록 오류 종류만 안내
        raise BotError(
            f"네트워크 오류({type(error).__name__})로 전송 성공 여부를 확인할 수 없습니다.\n"
            "중복 전송을 막기 위해 자동으로 다시 보내지 않습니다. Discord 채널을 먼저 확인해 주세요."
        ) from None

    if status not in (200, 204):
        raise BotError(f"예상하지 못한 응답 HTTP {status}: 성공 여부가 불확실해 다시 보내지 않습니다.")
    print(f"[전송 완료] HTTP {status} 응답을 받았습니다.")
    print("Discord 채널에서 5건이 모두 보이는지 직접 확인해 주세요. (응답 코드만으로는 화면 표시를 보장할 수 없습니다)")


# ── 실행 ─────────────────────────────────────────────
def print_preview(payload: dict) -> None:
    """메시지 구성을 사람이 읽기 쉽게 출력합니다."""
    embed = payload["embeds"][0]
    print(f"Embed 수: {len(payload['embeds'])} / 필드 수: {len(embed['fields'])}")
    print(f"제목: {embed['title']}  (링크: {embed['url']})")
    for i, field in enumerate(embed["fields"], 1):
        value = field["value"].replace("\n", " | ")
        print(f"  [{i}] {field['name']}\n      {value}  (inline: {field['inline']})")
    print("footer: " + embed["footer"]["text"].replace("\n", " / "))


def main() -> int:
    # Windows PowerShell에서 한글이 깨지지 않도록 출력 인코딩을 UTF-8로 설정
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="collected.json을 Discord로 보내는 알림 봇")
    parser.add_argument("--send", action="store_true", help="실제로 1회 전송 (없으면 미리보기만)")
    args = parser.parse_args()

    try:
        data = load_collected()
        payload = build_payload(data)
        print("=== 메시지 미리보기 ===")
        print_preview(payload)

        problems = validate_payload(payload, data)
        if problems:
            raise BotError("전송 전 검증 실패:\n - " + "\n - ".join(problems))
        print(f"[검증 통과] Embed 1개, 필드 {len(data['items'])}개, 항목 수 일치, 출처·라이선스 표시 확인")

        webhook_url = read_webhook_url()
        if not webhook_url:
            # GitHub Actions에서는 .env 대신 Repository Secret을 안내
            where = (
                f"GitHub 저장소 Settings → Secrets and variables → Actions에 {ENV_KEY} Secret을 등록해 주세요."
                if os.environ.get("GITHUB_ACTIONS") == "true"
                else f"저장소 루트의 .env 파일에 '{ENV_KEY}=웹후크주소' 형식으로 주소를 넣어 주세요."
            )
            raise BotError(f"{ENV_KEY} 값이 없습니다. {where} (전송하지 않고 종료)")
        if not WEBHOOK_PATTERN.match(webhook_url):
            raise BotError(f"{ENV_KEY} 값이 Discord Webhook 주소 형식이 아닙니다. .env를 확인해 주세요. (값은 표시하지 않음)")
        print(f"[확인] {ENV_KEY} 설정됨 (값은 표시하지 않음)")

        if not args.send:
            print("\n미리보기만 했습니다. 실제로 보내려면 --send 옵션을 붙여 실행하세요.")
            return 0

        print("\n=== 실제 전송 (1회) ===")
        send(webhook_url, payload)
        return 0
    except BotError as error:
        print(f"[중단] {error}")
        return 1
    except json.JSONDecodeError as error:
        print(f"[중단] collected.json 형식 오류: {error.msg} (줄 {error.lineno})")
        return 1


if __name__ == "__main__":
    sys.exit(main())
