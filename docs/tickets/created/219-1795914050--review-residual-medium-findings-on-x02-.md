# [review] Residual medium findings on x02-b03-entries-phr-aggregator

Labels: autodev

[
 {
  "file": "data/landscape/entries/phr-aggregator/open-mhealth.json",
  "line": 86,
  "severity": "medium",
  "claim": "The `maintainers` value asserts \"a non-profit\", which its own quotation and URL do not contain.",
  "fix": "Cut the value to what the quotation states (\"Open mHealth; GitHub organisation with 30 public repositories\"), or cite the About page with its sentence for the non-profit part.",
  "confirmed": true,
  "reason": "Read open-mhealth.json:85-90: the value is \"Open mHealth, a non-profit; GitHub organisation with 30 public repositories\", the url is https://api.github.com/orgs/openmhealth and the quote is only \"name\":\"Open mHealth\" [\u2026] \"public_repos\":30. Nothing in that quotation says non-profit; that wording is quoted in this file only at line 64, from the About page. data/landscape/README.md:109 requires the quote to be copied word for word from the page at `url`, so part of the value is unsupported by its own evidence. I could not re-fetch the GitHub API response (the curl call was not approved), but the defect follows from the file alone."
 }
]
