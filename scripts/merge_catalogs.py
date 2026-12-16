from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

from scrape import CATALOG, JST, STATE, load_json, save_json


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge parallel full-scan catalog fragments into data/catalog.json.")
    parser.add_argument("--fragments", type=Path, default=Path("work/catalog-fragments"))
    args = parser.parse_args()

    catalog = load_json(CATALOG, {"urls": {}})
    urls = catalog.setdefault("urls", {})
    crawl_state = load_json(STATE, {})

    merged_courses = 0
    new_courses = 0
    seed_reports = []
    failed_seeds = []
    max_pages = 0
    traffic_only = False

    for path in sorted(args.fragments.glob("catalog-*.json")):
        fragment = load_json(path, {})
        for key, record in fragment.get("urls", {}).items():
            merged_courses += 1
            existing = urls.get(key)
            if existing is None:
                new_courses += 1
                urls[key] = record
            else:
                merged_types = list(
                    dict.fromkeys([
                        *(existing.get("implementation_types") or []),
                        *(record.get("implementation_types") or []),
                    ])
                )
                updated = {**existing, **record}
                if merged_types:
                    updated["implementation_types"] = merged_types
                urls[key] = updated

    for path in sorted(args.fragments.glob("state-*.json")):
        state = load_json(path, {})
        bd = state.get("browser_discovery", {})
        if not bd:
            continue
        max_pages = bd.get("max_pages_per_seed", max_pages)
        traffic_only = bd.get("traffic_only", traffic_only)
        seed_reports.extend(bd.get("seeds", []))
        failed_seeds.extend(bd.get("failed_seeds", []))

    now = datetime.now(JST).isoformat(timespec="seconds")
    crawl_state["browser_discovery"] = {
        "last_run": now,
        "max_pages_per_seed": max_pages,
        "traffic_only": traffic_only,
        "discovered_courses": merged_courses,
        "new_courses": new_courses,
        "failed_seeds": failed_seeds,
        "seeds": seed_reports,
    }

    save_json(CATALOG, catalog)
    save_json(STATE, crawl_state)
    print(f"merged catalog fragments: total_urls={len(urls)} discovered={merged_courses} new={new_courses}")


if __name__ == "__main__":
    main()
