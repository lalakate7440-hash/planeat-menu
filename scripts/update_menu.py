#!/usr/bin/env python3
"""PlanEAT 사내식당 식단 수집기.

PlanEAT Choice 공개 API 에서 수원 사업장 10개 식당의 중식 식단을
오늘부터 14일치 조회해 docs/data.json 을 다시 만듭니다.
사진은 https://m.planeatchoice.net/images/WELS/thumb/... 절대 URL 로 넣습니다.

사용법:
    python3 scripts/update_menu.py            # 오늘부터 14일
    python3 scripts/update_menu.py --days 21  # 기간 바꾸기
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

API_URL = "https://m.planeatchoice.net/v2/portal/dailyMenu"
IMAGE_BASE = "https://m.planeatchoice.net"

BUSI_CD = "RH3_K_001"
COMP_CD = "K_KR_017"
MEAL_CD = "2"  # 중식

# 표시 순서 (앱의 식당 선택 바 순서와 같습니다)
STORES = [
    ("CAF36", "R5 B1F"),
    ("CAF35", "R5 B2F"),
    ("CAF37", "R5 5F"),
    ("CAF30", "R3 하모니(B1F)"),
    ("CAF31", "R3 쿠디(3F)"),
    ("CAF04", "패밀리홀"),
    ("CAF05", "투게더홀"),
    ("CAF33", "R4 오아시스(B1F)"),
    ("CAF32", "R4 레인보우(B1F)"),
    ("CAF34", "R4 밀키웨이(6F)"),
]

TAKEOUT_PLACEHOLDERS = {"테이크아웃", "테이크 아웃", "Take out", "Take Out", "Take-Out"}
KST = timezone(timedelta(hours=9))
ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "docs" / "data.json"


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def fetch_menu(stor_cd: str, sale_dt: str, retries: int = 3) -> list[dict] | None:
    query = urllib.parse.urlencode(
        {
            "busiCd": BUSI_CD,
            "compCd": COMP_CD,
            "storCd": stor_cd,
            "mealCd": MEAL_CD,
            "saleDt": sale_dt,
        }
    )
    url = f"{API_URL}?{query}"
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            if "ds" not in payload:
                raise ValueError("응답에 ds 배열이 없습니다")
            return payload.get("ds") or []
        except Exception as exc:  # noqa: BLE001 - 네트워크 오류는 재시도
            last_err = exc
            time.sleep(1.5 * (attempt + 1))
    log(f"  ! {stor_cd} {sale_dt} 조회 실패: {last_err}")
    return None


def thumb_url(item: dict) -> str:
    uploads = item.get("fileUpload") or []
    if uploads:
        path = uploads[0].get("thumbPath") or ""
        if path:
            return IMAGE_BASE + path if path.startswith("/") else path
    return ""


def clean(text: str | None) -> str:
    return (text or "").strip()


def is_takeout(item: dict) -> bool:
    if str(item.get("packFg")) == "2":
        return True
    cnr = clean(item.get("cnrNm")).lower()
    return "take" in cnr or "테이크" in cnr


def sub_names(item: dict) -> list[str]:
    names = []
    for sub in item.get("dailySubMenuDtos") or []:
        nm = clean(sub.get("subItemNmDp"))
        if nm:
            names.append(nm)
    return names


def sub_calorie_sum(item: dict) -> int:
    total = 0
    for sub in item.get("dailySubMenuDtos") or []:
        try:
            total += int(sub.get("calorie") or 0)
        except (TypeError, ValueError):
            pass
    return total


def is_individual_option(name: str) -> bool:
    """테이크아웃 하위 메뉴 중 낱개로 따로 고를 수 있는 품목인지."""
    return "[" in name or "*품절" in name


def build_day(items: list[dict]) -> dict:
    dine_in: list[dict] = []
    takeout: list[dict] = []
    seen_dine: set[tuple[str, str]] = set()
    seen_to: set[str] = set()

    for item in items:
        main_nm = clean(item.get("itemNmDp"))
        cnr_nm = clean(item.get("cnrNm"))
        if not main_nm or not cnr_nm:
            continue

        img = thumb_url(item)
        try:
            calorie = int(item.get("calorie") or 0)
        except (TypeError, ValueError):
            calorie = 0
        subs = sub_names(item)

        if is_takeout(item):
            if main_nm not in TAKEOUT_PLACEHOLDERS and main_nm not in seen_to:
                seen_to.add(main_nm)
                has_options = any(is_individual_option(s) for s in subs)
                takeout.append(
                    {
                        "name": main_nm,
                        "calorie": calorie if calorie > 0 else sub_calorie_sum(item),
                        "img": img,
                        "sub_note": "" if has_options else ", ".join(subs),
                    }
                )
            for sub in subs:
                if not is_individual_option(sub) or sub in seen_to:
                    continue
                seen_to.add(sub)
                takeout.append({"name": sub, "calorie": 0, "img": img, "sub_note": ""})
        else:
            corner = clean(cnr_nm.replace("(R)", ""))
            key = (corner, main_nm)
            if key in seen_dine:
                continue
            seen_dine.add(key)
            dine_in.append(
                {
                    "corner": corner,
                    "main": main_nm,
                    "calorie": calorie,
                    "img": img,
                    "items": [main_nm] + subs,
                }
            )

    return {"dine_in": dine_in, "takeout": takeout}


def collect(days: int, previous: dict | None = None) -> dict:
    start = datetime.now(KST).date()
    dates = [(start + timedelta(days=i)).isoformat() for i in range(days)]
    data: dict[str, dict] = {}
    previous = previous or {}
    requests_total = 0
    requests_failed = 0

    for idx, (stor_cd, stor_nm) in enumerate(STORES, 1):
        dates_map: dict[str, dict] = {}
        prev_dates = (previous.get(stor_cd) or {}).get("dates") or {}
        for sale_dt in dates:
            requests_total += 1
            items = fetch_menu(stor_cd, sale_dt)
            prev_day = prev_dates.get(sale_dt)

            if items is None:
                # 조회 실패 - 기존 파일에 같은 날짜가 있으면 그대로 둡니다.
                requests_failed += 1
                if prev_day:
                    dates_map[sale_dt] = prev_day
                continue

            day = build_day(items)
            # 응답이 비어 오는 순간이 있어, 기존에 있던 날짜를 지우지는 않습니다.
            if prev_day and not (day["dine_in"] or day["takeout"]):
                dates_map[sale_dt] = prev_day
                continue
            if day["dine_in"] or day["takeout"]:
                dates_map[sale_dt] = day
            time.sleep(0.15)
        data[stor_cd] = {"name": stor_nm, "dates": dates_map}
        log(
            f"[{idx}/{len(STORES)}] {stor_nm} ({stor_cd}): "
            f"{len(dates_map)}일치 "
            f"(일반식 {sum(len(d['dine_in']) for d in dates_map.values())}개 코너, "
            f"테이크아웃 {sum(len(d['takeout']) for d in dates_map.values())}종)"
        )

    if requests_total and requests_failed / requests_total > 0.3:
        log(
            f"조회 실패가 너무 많습니다 ({requests_failed}/{requests_total}). "
            "data.json 을 덮어쓰지 않고 종료합니다."
        )
        raise SystemExit(2)

    return data


def main() -> int:
    parser = argparse.ArgumentParser(description="PlanEAT 식단을 docs/data.json 으로 갱신")
    parser.add_argument("--days", type=int, default=14, help="오늘부터 며칠치를 조회할지 (기본 14)")
    parser.add_argument("--out", type=Path, default=OUT_PATH, help="출력 파일 경로")
    args = parser.parse_args()

    previous = None
    if args.out.exists():
        try:
            previous = json.loads(args.out.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001 - 깨진 파일이면 새로 만듭니다
            previous = None

    data = collect(args.days, previous)

    if not any(store["dates"] for store in data.values()):
        log("식단을 하나도 받지 못했습니다. API 응답을 확인하세요.")
        return 1

    out = args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".json.tmp")
    with tmp.open("w", encoding="utf-8") as fp:
        json.dump(data, fp, ensure_ascii=False, separators=(",", ":"))
    tmp.replace(out)

    total = len(out.read_text(encoding="utf-8"))
    log(f"저장 완료: {out} ({total:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
