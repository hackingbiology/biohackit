# Site: social preview tags and lang attribute on biohack.it

Labels: site

**What:** the public site biohack.it (GitHub Pages from docs/) gets Open Graph and Twitter card tags and an `html lang` attribute on its five pages (home, foundation, critique response, spec review, white paper).

**Why:** Fabio's rule of 15 Dec 2026 for all projects: a good-looking social preview in the sharer's language (one image per site language), 1200x630 under 300 KB, absolute https URL, og:image:width/height/alt, twitter:card=summary_large_image, og:title/description/locale, html lang. An audit by the opensource-1st session found none of these on biohack.it.

**Plan**
- [x] docs/og/og-en.png: the brand kit's 1200x630 preview (brand/social/telegram-preview.png, 25 KB); the site is English only, so one image
- [x] og:* and twitter:* tags, meta description and `<html lang="en">` on the five pages
- [ ] check the live preview after Pages deploys (opengraph.xyz or a Telegram share)
- [ ] when the app gets more languages (it/zh), add one image per language

**Done when** every page of biohack.it shows the branded card when shared.
