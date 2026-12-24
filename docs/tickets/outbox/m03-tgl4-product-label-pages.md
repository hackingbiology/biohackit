# [M03] TG-l part 4: product label pages on /products
Labels: autodev, feature
Milestone: unknown
Parent: unknown

Goal: a static /products page where a signed-in user lists their own products, adds a product (name, label source, label fetch date), and declares, edits or removes its ingredients on the existing /api/substances/products/ endpoints. Also fixes the two residual review findings on the therapy session controls (review ticket 1798079373).

Spec refs: m03-interventions-protocols TG-l; requirement "Product label pages for the owner"; scenarios interventions-and-catalog::a-product-is-added-with-its-label-source-and-fetch-date, ::an-ingredient-is-declared-edited-or-removed-with-a-unit-or-no-amount, ::the-product-pages-refuse-and-fail-in-plain-language.

Acceptance: frontend tests, lint, typecheck, build and the mobile gate pass; no backend change; no default date, no preselected substance, no computed amount.
