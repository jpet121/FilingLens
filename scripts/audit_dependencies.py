"""Query release-specific public PyPI advisory metadata for the exact lock file."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import urllib.request


ROOT = Path(__file__).resolve().parent.parent


def inspect_release(pin):
    name, version = pin
    url = f"https://pypi.org/pypi/{name}/{version}/json"
    result = {"package": name, "version": version, "source": url}
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "FilingLens-dependency-check/0.2.0"})
        with urllib.request.urlopen(request, timeout=20) as response:
            data = json.load(response)
        if not isinstance(data.get("vulnerabilities"), list):
            return dict(result, state="unverified", reason="ADVISORY_FIELD_UNAVAILABLE")
        return dict(result, state="checked", yanked=bool(data["info"].get("yanked")),
            advisories=[{"id": item["id"], "aliases": item.get("aliases", []),
                         "link": item.get("link"), "fixed_in": item.get("fixed_in", [])}
                        for item in data["vulnerabilities"]])
    except Exception as error:
        return dict(result, state="unverified", reason=type(error).__name__)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    pins = []
    for line in (ROOT / "requirements-lock.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([A-Za-z0-9.+-]+)", line.strip())
        if not match:
            raise ValueError("Only exact public package pins are supported")
        pins.append(match.groups())
    with ThreadPoolExecutor(max_workers=8) as workers:
        rows = list(workers.map(inspect_release, pins))
    unverified = sum(row["state"] != "checked" for row in rows)
    advisories = sum(len(row.get("advisories", [])) for row in rows)
    yanked = sum(row.get("yanked", False) for row in rows)
    result = {"scope": "Release-specific public PyPI advisory metadata, not a security certification",
              "observed_at_utc": datetime.now(timezone.utc).isoformat(), "packages": len(rows),
              "reported_advisories": advisories, "unverified": unverified, "yanked": yanked,
              "verdict": "no_reported_advisories" if not (unverified or advisories or yanked) else "review_required",
              "rows": rows}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in result.items() if key != "rows"}))
    return bool(unverified or advisories or yanked)


if __name__ == "__main__":
    raise SystemExit(main())
