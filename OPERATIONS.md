# Maintaining the list

## Review a change

Run from the repository root. The first command uses offline fixtures. The second downloads the live feeds, creates a candidate in a separate directory and leaves the committed list intact.

```sh
python3 -m unittest discover -s tests -v
mkdir -p .local
python3 build.py --output .local/domains.txt
git diff --no-index -- domains.txt .local/domains.txt
```

A diff exits with status 1 when files differ. Check additions and removals against the providers and inspect the report. If a legitimate service appears, add it to `allowlist.txt` with a regression test. Use the hostname only. Review changes to feeds, minimum sizes and licensing together. Input checks catch missing or malformed data. A stale but structurally valid feed can still pass.

## Run and recover weekly releases

Use `main` as the default branch. Commit a reviewed, nonempty `domains.txt` and its `report.json` before the first run. Enable GitHub Actions. The workflow uses the built-in token with only `contents: write`. Repository rules must permit its two-file snapshot commit, tags and releases. No personal token is required.

Adding or changing the workflow on main triggers a release. To start a manual release, use **Actions → Weekly blocklist → Run workflow → main** or run `gh workflow run weekly.yml --ref main`. Confirm the run succeeded and check the files under **Releases → Latest**. Each successful run publishes a new version, even if the domains are unchanged. Manual runs also notify release subscribers. GitHub [schedules](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) can be delayed or skipped. Check **Actions** if a Monday passes without a release. A public repository's schedule can be disabled after 60 days of inactivity.

**If a run fails**, inspect the first failed step. Validation errors stop publication. A push and a [release upload](https://cli.github.com/manual/gh_release_create) are separate operations. If a push succeeds and publication fails, `main` may be newer than **Latest**. Check for an already published release before retrying. Leave incomplete drafts unpublished. Resolve the error and run again from current `main`. Each attempt gets a new `weekly-YYYY-MM-DD-RUN_ID-ATTEMPT` tag.

**To roll back**, pause the workflow and wait for any active run to finish. Pick a known-good tag with all five assets. From a clean clone, set `GOOD_TAG` to that tag and run the following.

```bash
gh workflow disable weekly.yml
git switch main
git pull --ff-only origin main
git fetch origin tag "$GOOD_TAG"
gh release edit "$GOOD_TAG" --latest
git restore --source="$GOOD_TAG" -- domains.txt report.json
git add -- domains.txt report.json
git commit -m "Restore blocklist snapshot from $GOOD_TAG" -- domains.txt report.json
git push origin main
```

Confirm the latest download matches the restored file. Correct the cause, add a regression test, run `python3 -m unittest discover -s tests -v`, then run `gh workflow enable weekly.yml` and trigger a new build. Existing downloads and pinned versions remain unchanged.

For a GitHub Pages site, fetch the current data at runtime or deploy explicitly. [Bot pushes do not trigger another workflow](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow#triggering-a-workflow-from-a-workflow).

## Website

Publish `main` → `/docs` through GitHub Pages after the first valid release. Configure the custom domain in [Pages settings](https://github.com/alenperic/Temporary-Email-List-Generator/settings/pages) before pointing the DNS CNAME for `blocklist` at `alenperic.github.io`. Leave the apex domain unchanged. Confirm the DNS check, enforce HTTPS and verify the download before linking the homepage. Remove the DNS record before disabling Pages to avoid a dangling CNAME.

The checker downloads `domains.txt` and `report.json` from the main branch and verifies the count and SHA-256 in the browser. A mixed cache or missing file disables checks. The download points to the latest release. If publishing fails after a push, resolve the mismatch before promoting the site.

For local review, serve the static directory with `python3 -m http.server 8000 --directory docs --bind 127.0.0.1`. The default checker requires the snapshot on the remote main branch. Do not enable Pages on a fork with the original custom domain.
