"""Protection inputs and publication checks. No external Python packages."""
import csv
import re
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

VERSION = "1.0.0"
ROOT = Path(__file__).resolve().parent
LIMIT = 10_000
RANKINGS = {
    "email": ("https://top1m.org/api/v1/lists/top_email_domains/export?format=csv",
              "rank", "key", {"gmail.com", "outlook.com"}),
    "web": ("https://downloads.majestic.com/majestic_million.csv",
            "GlobalRank", "Domain", {"google.com", "microsoft.com"}),
}
PSL = "https://publicsuffix.org/list/public_suffix_list.dat"
REQUIRED = {"gmail.com", "outlook.com", "yahoo.com", "icloud.com", "proton.me",
            "hotmail.com", "onmicrosoft.com", "googlemail.com", "mozmail.com", "duck.com"}
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
HOST = re.compile(rf"(?:{LABEL}\.)+(?:[a-z]{{2,63}}|xn--{LABEL})", re.ASCII)


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Feed redirected. Review and configure the final HTTPS URL.")


def fetch(url):
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username is not None or parts.fragment:
        raise ValueError("Use a public HTTPS feed URL without credentials or fragments")
    request = Request(url, headers={"User-Agent": f"Temporary-Email-List-Generator/{VERSION} "
                                   "(+https://github.com/alenperic/Temporary-Email-List-Generator)"})
    with build_opener(NoRedirects).open(request, timeout=45) as response:
        if response.status != 200 or not response.geturl().startswith("https://"):
            raise ValueError(f"Unexpected response from {parts.hostname}")
        total = 0
        while line := response.readline(8193):
            total += len(line)
            if len(line) > 8192 or total > 16 * 1024 * 1024:
                raise ValueError(f"Input limit exceeded at {parts.hostname}")
            yield line.decode("utf-8-sig")


def domain(value):
    name = value.strip().removesuffix(".")
    if not name.isascii() or len(name) > 253 or not HOST.fullmatch(name.lower()):
        raise ValueError(f"Invalid domain {value[:80]!r}")
    return name.lower()


def entries(lines):
    return (s.strip() for s in lines if s.strip() and not s.lstrip().startswith("#"))


def ranked(lines, rank, key, anchors, limit=LIMIT):
    """Stop reading at the cutoff. Never accept a short or reordered ranking."""
    result = set()
    for number, row in enumerate(csv.DictReader(lines, strict=True), 1):
        if row.get(rank) != str(number) or not row.get(key):
            raise ValueError(f"Invalid {rank}/{key} ranking at row {number}")
        result.add(domain(row[key]))
        if number == limit:
            break
    if len(result) != limit or not anchors <= result:
        raise ValueError(f"Expected {limit} distinct {key} entries and all reference domains")
    return result


def suffixes(lines):
    rules = {s.strip().lower().encode("idna").decode() for s in lines
             if s.strip() and not s.startswith("//")}
    if len(rules) < 9000 or not {"com", "co.uk", "github.io", "*.ck"} <= rules:
        raise ValueError("Incomplete Public Suffix List")
    return rules


def protections(extra=None):
    files = [ROOT / "allowlist.txt"]
    if extra:
        files.append(extra)
    protected = set()
    for file in files:
        with file.open(encoding="utf-8") as data:
            names = {domain(n) for n in entries(data)}
        if not names or (file == files[0] and not REQUIRED <= names):
            raise ValueError(f"Missing permanent protections or empty file in {file}")
        protected.update(names)
    for label, (url, *fields) in RANKINGS.items():
        print(f"Checking {label} ranking")
        protected.update(ranked(fetch(url), *fields))
    print("Checking public suffixes")
    return protected, suffixes(fetch(PSL))


def excluded(name, protected, rules):
    parts = name.split(".")
    parent = ".".join(parts[1:])
    if parts[-1] not in rules or name in rules or "*." + parent in rules:
        return True
    if parts[-1] in {"gov", "edu", "mil", "int"} or parts[-2] in {"gov", "gouv", "edu", "ac"}:
        return True
    return any(".".join(parts[i:]) in protected for i in range(len(parts) - 1))


def check_change(current, previous):
    if not current:
        raise ValueError("No eligible domains")
    if previous is None:
        return
    if not previous or max(len(current - previous), len(previous - current)) > len(previous) * 0.25:
        raise ValueError("Empty baseline or over 25% added or removed. Review a separate candidate file.")
