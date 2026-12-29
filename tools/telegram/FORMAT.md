# Telegram summary format (all three projects)

Fabio, 2026-12-02: use the same layout as the summaries of the Osservatorio Nazionale
Sovranità Digitale (HTML, emoji sections, links to GitHub issues and commits). Posts are
in English and sent with `post.py --html` (Telegram HTML: only <b>, <i>, <a href>, <code>;
escape &, < and > in text).

## Daily
```
📋 <b>biohack.it — activity of Wednesday 2 December</b>

🧱 <b>Self-contained runtime</b>
• <b>Plain-language title</b> — 1–2 sentences: what changed and why it matters to a user.
  <a href="https://github.com/hackingbiology/biohackit/issues/248">#248</a> · <a href="https://github.com/hackingbiology/biohackit/commit/c5e37b2">commit</a>
• <a href="…/commit/…">Minor item, one line</a>

🧪 <b>Lab tests &amp; terminology</b>
• …

📚 <a href="https://github.com/hackingbiology/biohackit/blob/main/docs/digest/2026-12-02.md">Full daily log</a>
```
- Take the weekday from `date +%A` (never from this example).
- One section per area that had activity, in this order and with these emoji:
  🧱 Self-contained runtime (x04) · 🧭 Product walkthrough (x05) · 📱 Mobile app (x03) ·
  🧪 Lab tests & terminology (M01/M02) · 💊 Interventions & protocols (M03/M04) ·
  📊 Studies, dashboards & later modules (M05+) · 🔬 Research & landscape (x02, R*) ·
  🛠️ Build system (autodev, CI).
- Relevant items get a bold title, a short summary and a link line (issue, commit, max 2–3
  links); minor items get one linked line. Review-ticket and ticket-sync commits are omitted.
- Optional last line before the footer: 💬 one open design question inviting feedback.
- Data: `tools/telegram/collect.py --hours 24` (task, issue, commit) plus the digest.

### How it is sent
`tools/telegram/daily.py` runs every day at 09:11 from the crontab of the project user, with no
AI call (#707). It covers every commit since the last successful post. Each commit that a reader
would notice carries one line in its message, in plain English:

    News: Short title — one sentence on what a person can do now and why it matters.

Without that line the subject of the commit is used. A text with an address, an e-mail, a token
or usage figures is left out. `daily.py --dry-run` shows the next message.

## Weekly (Mondays)
```
🗓️ <b>biohack.it week — 24–30 November 2026</b>
<i>One-line headline of the week</i>

2–4 sentences on what really advanced and why it matters.

🧱 <b>Self-contained runtime</b>
What advanced in this area, 1–2 sentences.
• <a href="…/issues/N">item</a> (max 3 links)

📚 <a href="https://github.com/hackingbiology/biohackit/tree/main/docs/digest">All daily logs</a> · N merged tasks
```

## Never include
Costs, budget or usage figures, server IPs, tokens, personal data or e-mails, names of
private people, anything about the get-based hosted service shutting down, unreleased
third-party data.

## Other projects
hackingbiology.com and biohack funding use the same layout with their own sections and
repositories.

## No activity: do not post
Fabio, 2026-12-07 ("se non ci sono cambiamenti non postare"): when a day (or a week) has no
real activity, nothing is posted, for all three projects. Ticket-sync, digest and
review-ticket commits are not activity. One exception: a broken live site is news.
