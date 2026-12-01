# -*- coding: utf-8 -*-
"""GeekNews RSS(Atom)에서 최신 글 5건의 제목·링크·게시 시각만 모아 collected.json에 저장합니다."""

import json
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

# ── 설정 ─────────────────────────────────────────────
FEED_URL = "https://news.hada.io/rss/news"  # 수집처 (이 주소 하나만 사용)
USER_AGENT = "cnc-collector/1.0 (https://github.com/ryukiwon/my-portfolio)"
BASE_DIR = Path(__file__).resolve().parent
CACHE_DIR = BASE_DIR / ".cache"
CACHE_FILE = CACHE_DIR / "geeknews_feed.xml"
CACHE_TTL_SECONDS = 10 * 60  # 10분 안에 다시 실행하면 캐시를 사용 (같은 요청 반복 방지)
OUTPUT_FILE = BASE_DIR / "collected.json"
ITEM_COUNT = 5
KST = timezone(timedelta(hours=9))
ATOM = "{http://www.w3.org/2005/Atom}"  # Atom 네임스페이스


class StopCollecting(Exception):
    """더 이상 진행하면 안 되는 상황(403, 0건 등)에서 멈추기 위한 예외"""


def fetch_feed() -> bytes:
    """피드를 한 번 요청합니다. 429는 Retry-After만큼 기다린 뒤 한 번만 재시도, 403은 즉시 중단."""
    request = urllib.request.Request(FEED_URL, headers={"User-Agent": USER_AGENT})
    for attempt in range(2):  # 최초 1회 + 재시도 1회
        try:
            # urllib은 redirect를 자동으로 따라감 (정상 동작)
            with urllib.request.urlopen(request, timeout=20) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code == 403:
                raise StopCollecting("403 Forbidden: 접근이 거부되어 바로 멈춥니다.")
            if error.code == 429 and attempt == 0:
                wait = error.headers.get("Retry-After", "")
                if not wait.isdigit():
                    raise StopCollecting(f"429 요청 제한: Retry-After 값({wait!r})을 해석할 수 없어 멈춥니다.")
                print(f"429 요청 제한 → {wait}초 기다린 뒤 한 번만 다시 시도합니다.")
                time.sleep(int(wait))
                continue
            raise StopCollecting(f"HTTP 오류 {error.code}: {error.reason}")
    raise StopCollecting("429 재시도 후에도 요청 제한이 풀리지 않아 멈춥니다.")


def load_feed() -> bytes:
    """캐시가 신선하면 캐시를, 아니면 새로 요청해서 캐시에 저장합니다."""
    if CACHE_FILE.exists() and time.time() - CACHE_FILE.stat().st_mtime < CACHE_TTL_SECONDS:
        print("캐시 사용: 최근 10분 안에 받은 피드를 다시 씁니다 (네트워크 요청 없음).")
        return CACHE_FILE.read_bytes()
    print(f"피드 요청: {FEED_URL}")
    data = fetch_feed()
    CACHE_DIR.mkdir(exist_ok=True)
    CACHE_FILE.write_bytes(data)
    return data


def parse_time(text: str) -> datetime:
    """ISO 8601 시각 문자열을 시간대 정보가 있는 datetime으로 바꿉니다."""
    value = datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    if value.tzinfo is None:
        raise ValueError(f"시간대가 없는 시각은 추측하지 않습니다: {text}")
    return value


def parse_entries(data: bytes) -> list[dict]:
    """Atom 피드(feed/entry)에서 제목·링크·시각만 뽑습니다. 본문·요약은 읽지 않습니다."""
    root = ET.fromstring(data)
    if root.tag != f"{ATOM}feed":
        raise StopCollecting(f"Atom 피드가 아닙니다 (루트 태그: {root.tag})")

    entries = []
    for entry in root.findall(f"{ATOM}entry"):
        title = (entry.findtext(f"{ATOM}title") or "").strip()
        # Element는 자식이 없으면 False로 취급되므로 `or` 대신 None 비교를 사용
        link_el = entry.find(f"{ATOM}link[@rel='alternate']")
        if link_el is None:
            link_el = entry.find(f"{ATOM}link")
        url = (link_el.get("href") if link_el is not None else "") or ""
        time_text = entry.findtext(f"{ATOM}published") or entry.findtext(f"{ATOM}updated")
        if not title or not url or not time_text:
            continue  # 필수 값이 없는 항목은 추측하지 않고 건너뜀
        entries.append({"title": title, "url": url.strip(), "time": parse_time(time_text)})
    return entries


def build_items(entries: list[dict]) -> list[dict]:
    """최신순 정렬 → 링크 기준 중복 제거 → 5건만 남깁니다."""
    entries.sort(key=lambda e: e["time"], reverse=True)
    items, seen = [], set()
    for e in entries:
        if e["url"] in seen:
            continue
        seen.add(e["url"])
        date_kst = e["time"].astimezone(KST).strftime("%Y-%m-%d %H:%M")
        items.append({
            "title": e["title"],
            "detail": f"게시 시각 {date_kst} (KST)",
            "url": e["url"],
            "date_kst": date_kst,
        })
        if len(items) == ITEM_COUNT:
            break
    return items


def main() -> int:
    # Windows PowerShell에서 한글이 깨지지 않도록 출력 인코딩을 UTF-8로 설정
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        items = build_items(parse_entries(load_feed()))
        if not items:
            raise StopCollecting("결과가 0건입니다. 피드 구조나 응답 내용을 확인해야 합니다.")
    except StopCollecting as reason:
        print(f"[중단] {reason}")
        return 1

    result = {
        "source_id": "geeknews",
        "title": "GeekNews 최신 개발 뉴스",
        "source_name": "GeekNews",
        "source_url": FEED_URL,
        "license": None,
        "collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "items": items,
    }
    OUTPUT_FILE.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 터미널에도 결과 출력
    print(f"\n{result['title']} ({len(items)}건) → {OUTPUT_FILE.name} 저장 완료")
    for i, item in enumerate(items, 1):
        print(f"{i}. [{item['date_kst']}] {item['title']}\n   {item['url']}")
    if len(items) < ITEM_COUNT:
        print(f"[주의] {ITEM_COUNT}건보다 적은 {len(items)}건만 모였습니다.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
