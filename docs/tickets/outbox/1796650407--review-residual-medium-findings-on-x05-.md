# [review] Residual medium findings on x05-a2-polite-crawler-snapshots

Labels: autodev

[
 {
  "file": "backend/tests/test_crawl.py",
  "line": 90,
  "severity": "medium",
  "claim": "No test checks that the crawler logs a robots.txt skip, although the scenario requires it.",
  "fix": "Use caplog at INFO for logger \"crawl\" in test_robots_disallowed_path_not_fetched. Assert a record contains \"robots.txt disallows\" and the /t/101.json URL.",
  "confirmed": true,
  "reason": "Grep of test_crawl.py finds no caplog. The skip log at crawl.py:151 (the finding says 157) could be deleted without failing any test."
 },
 {
  "file": "tools/crawl/crawl.py",
  "line": 269,
  "severity": "medium",
  "claim": "The default --out is relative to the current working directory. Run from outside the repo root, it writes raw posts to a path that .gitignore:38 (data/vendor/) does not ignore.",
  "fix": "Default to Path(__file__).resolve().parents[2] / \"data\" / \"vendor\" / \"crawl\". Optionally refuse an --out inside the repo that is not git-ignored, and add a test.",
  "confirmed": true,
  "reason": "Line 269 uses Path(\"data/vendor/crawl\") with no anchoring to the repo root. I did not run a crawl or `git check-ignore` to confirm that git ignores only the root-level path. That follows from gitignore rules, since a pattern with a slash in the middle is anchored to the repo root."
 },
 {
  "file": "tools/crawl/crawl.py",
  "line": 157,
  "severity": "medium",
  "claim": "Redirect targets are followed with any URL scheme. The default opener keeps the file:, ftp: and data: handlers, so a Location header can send the crawler to those schemes or crash it.",
  "fix": "In fetch, reject any redirect whose scheme is not http or https, and log it. Build _OPENER from an OpenerDirector with only HTTPHandler and HTTPSHandler. Add a test that redirects to a non-http scheme.",
  "confirmed": true,
  "reason": "Line 157 does urljoin on the Location header with no scheme check. Line 55 uses build_opener(_NoRedirect), which keeps the default handlers. For a file: URL, `resp.status` may be None, so the comparison on line 139 would raise TypeError. I did not execute this."
 }
]
