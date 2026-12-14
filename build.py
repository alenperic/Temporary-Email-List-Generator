#!/usr/bin/env python3
"""Build a conservative, exact-match disposable email domain list."""
import argparse
import csv
import hashlib
import json
import os
from collections import Counter
from datetime import datetime, timezone
from http.client import HTTPException
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import URLError

from safeguards import (LIMIT, ROOT, VERSION, check_change, domain, entries,
                        excluded, fetch, protections)


def collect(config):
    votes, sizes, seen, fingerprints = Counter(), [], set(), set()
    for row in entries(config.read_text(encoding="utf-8").splitlines()):
        fields = row.split()
        minimum = int(fields[0]) if len(fields) == 2 else 1
        url = fields[-1]
        if len(fields) > 2 or minimum < 1 or url in seen:
            raise ValueError("Invalid source configuration or repeated URL")
        seen.add(url)
        print(f"Reading feed {len(seen)}")
        names = {domain(s) for s in entries(fetch(url))}
        signature = hashlib.sha256("\n".join(sorted(names)).encode()).digest()
        if len(names) < minimum or signature in fingerprints:
            raise ValueError(f"Feed {len(seen)} is too small or duplicates another feed")
        fingerprints.add(signature)
        sizes.append(len(names))
        votes.update(names)
    if len(seen) < 2:
        raise ValueError("At least two independent sources are required")
    return {name for name, count in votes.items() if count >= 2}, sizes


def write_atomic(path, data):
    with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        tmp = Path(temp.name)
        try:
            temp.write(data)
            temp.close()
            tmp.chmod(0o644)
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def build(config, output, extra=None):
    report = output.with_suffix(".json") if output.name != "domains.txt" else output.with_name("report.json")
    inputs = {config.resolve(), (extra or config).resolve(), ROOT / "allowlist.txt",
              ROOT / "feeds.txt", ROOT / "THIRD_PARTY_NOTICES.txt", ROOT / "sources.txt",
              ROOT / "requirements.txt"}
    if output.suffix != ".txt" or {output.resolve(), report.resolve()} & inputs:
        raise ValueError("Select a separate .txt output file")
    if output.name == "report.txt":
        raise ValueError("report.json is reserved for domains.txt")
    candidates, sizes = collect(config)
    protected, rules = protections(extra)
    current = {n for n in candidates if not excluded(n, protected, rules)}
    previous = None
    if output.exists():
        previous = {domain(n) for n in output.read_text(encoding="ascii").splitlines()}
    check_change(current, previous)
    data = ("\n".join(sorted(current)) + "\n").encode("ascii")
    stats = {
        "version": VERSION,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sha256": hashlib.sha256(data).hexdigest(),
        "count": len(current),
        "feed_sizes": sizes,
        "consensus": len(candidates),
        "excluded": len(candidates - current),
        "protected_unique": len(protected),
        "protected_per_ranking": LIMIT,
        "added": len(current - (previous or set())),
        "removed": len((previous or set()) - current),
    }
    write_atomic(report, (json.dumps(stats, indent=2) + "\n").encode())
    write_atomic(output, data)
    print(f"{len(current):,} domains written to {output} | {len(candidates-current)} excluded")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, default=ROOT / "feeds.txt")
    parser.add_argument("--output", type=Path, default=Path("domains.txt"))
    parser.add_argument("--allowlist", type=Path, help="Additional domains to protect")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args()
    try:
        build(args.sources, args.output, args.allowlist)
    except (ValueError, OSError, URLError, csv.Error, HTTPException) as exc:
        parser.exit(1, f"Build stopped: {exc}\n")
