# Alen’s Temporary Email Domains List

A free **disposable email domain blocklist** for signup checks, fraud review and security research. Download one lowercase domain per line, check an address locally or build a custom list with Python.

[Download the latest TXT](https://github.com/alenperic/Temporary-Email-List-Generator/releases/latest/download/domains.txt) · [Browse domains](domains.txt) · [Release history](https://github.com/alenperic/Temporary-Email-List-Generator/releases) · [Build report](report.json)

## Get weekly updates

Every Monday at 09:17 UTC, GitHub Actions checks the source feeds. A successful run publishes a dated release with the full list, a change summary, SHA-256 checksums and source notices. The first release runs when this workflow lands on the main branch.

- **GitHub notifications** — Select **Watch → Custom → Releases → Apply** on this repository. To receive links by email, enable email for watched repositories in your [notification settings](https://github.com/settings/notifications).
- **Feed reader** — Subscribe to the [Atom feed](https://github.com/alenperic/Temporary-Email-List-Generator/releases.atom).
- **Automated download** — Fetch the latest successful release from the same URL each week.

```sh
curl -fL https://github.com/alenperic/Temporary-Email-List-Generator/releases/latest/download/domains.txt -o domains.next.txt
```

Keep your previous copy until the new file passes your checks. For a reproducible version, download the assets of one dated release and run `sha256sum -c SHA256SUMS` in that directory. On macOS use `shasum -a 256 -c SHA256SUMS`. Until the first release, [domains.txt](domains.txt) contains the initial snapshot.

## Use the list

Compare only the full, normalized domain after the @ sign. For an address your application has already validated, the check can be as small as this.

```python
from pathlib import Path

domains = set(Path("domains.txt").read_text(encoding="ascii").splitlines())

def needs_review(address):
    host = address.rsplit("@", 1)[1].lower().removesuffix(".")
    return host in domains
```

A listed domain is a signal for review. Shared domains can change ownership, and temporary addresses have legitimate uses. Start in monitoring mode and let trusted customer and partner domains override a match. Avoid substring matches or applying the list to every subdomain. A missing entry does not verify an address.

## How the list is built

1. Fetch [Castle](https://github.com/castle/disposable-email-domains), [FakeFilter](https://github.com/7c/fakefilter) and the [community blocklist](https://github.com/disposable-email-domains/disposable-email-domains). Normalize case and remove duplicates within each feed.
2. Require an exact match in at least two feeds. Sources can overlap or repeat a mistake, so agreement alone is insufficient.
3. Exclude protected domains and all their subdomains. Skip public suffixes, unknown top-level domains and selected government and education namespaces.
4. Sort and validate the result. A missing input, invalid ranking, unexpectedly small feed, empty output or more than 25% additions **or** removals stops the release. The previous release remains available.

### What stays protected?

| Protection | Coverage |
| --- | --- |
| [Permanent allowlist](allowlist.txt) | Gmail, Outlook, iCloud, major mail providers, privacy relays and shared hosts |
| [top1m.org](https://top1m.org/lists/top_email_domains) | First 10,000 email domains observed on ranked websites |
| [Majestic Million](https://majestic.com/reports/majestic-million) | First 10,000 domains ranked by referring subnets |
| [Public Suffix List](https://publicsuffix.org/) | Registry and shared hosting suffixes such as `co.uk` and `github.io` |

The rankings overlap and measure public web activity. They cannot establish the 10,000 largest business email domains by mailbox count. Protections win even when a real disposable provider appears in a ranking. This trades coverage for fewer false positives.

## Build your own list

Use Python 3.10 or newer with an internet connection. No package installation or API key is needed for the TXT builder.

```sh
git clone https://github.com/alenperic/Temporary-Email-List-Generator.git
cd Temporary-Email-List-Generator
python3 build.py --output my-list.txt
```

To choose your own sources, copy [feeds.txt](feeds.txt). Keep at least two trusted HTTPS feeds with different collection methods. Each feed must serve plain UTF-8 text with one ASCII domain per line. Blank lines and lines starting with `#` are ignored. Use the final URL without redirects. An optional number before each URL sets its minimum count of distinct domains.

```sh
mkdir -p .local
cp feeds.txt .local/feeds.txt
printf '%s\n' example.org > .local/partners.txt
# Edit both private files, then build.
python3 build.py --sources .local/feeds.txt --allowlist .local/partners.txt --output .local/custom.txt
```

The extra allowlist extends all built-in protections. Keep one domain per line. Use direct sources you trust and have rights to reuse. Do not paste secrets or private email addresses into source files. Only domain feeds are downloaded. Local allowlist entries stay local.

The output includes a matching JSON report. Reusing the same output file enables the change check against its previous contents. For a large legitimate change, generate a separately named candidate, inspect the diff and investigate the source before replacing the baseline.

## Report an incorrect entry

[Open a domain review](https://github.com/alenperic/Temporary-Email-List-Generator/issues/new?title=Domain%20review%3A%20) with the domain, release date and public evidence. Please omit email addresses, private logs and customer data.

## Project files

- [Automated checks and rollback](OPERATIONS.md) · [Changelog](CHANGELOG.md) · [Weekly workflow](.github/workflows/weekly.yml)
- [Original CSV generator](LEGACY.md) — The older `generate_list.py` uses pandas, `sources.txt` and `allowlist.csv`. It runs separately and does not produce the weekly list.
- [MIT code license](LICENSE) · [Data credits and redistribution terms](THIRD_PARTY_NOTICES.txt). Keep the source notices with distributed copies.

Maintained by [Alen Peric](https://alenperic.com/).
