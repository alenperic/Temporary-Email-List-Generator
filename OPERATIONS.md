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

## Record a reviewed change

For a new protection, update the allowlist and add a regression case first. Use a branch so the diff is easy to review.

```sh
git switch main
git pull --ff-only origin main
git switch -c fix/protect-mail-provider
# Update allowlist.txt and tests/test_build.py.
python3 -m unittest discover -s tests -v
git add -- allowlist.txt tests/test_build.py
git diff --cached --check
git commit -m "Protect verified mail provider and its subdomains"
git push -u origin fix/protect-mail-provider
```

After the change is merged, use the manual release option for urgent corrections. Check that the domain is absent from both the new asset and the repository copy.
