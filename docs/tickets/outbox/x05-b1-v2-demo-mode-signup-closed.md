# [X05] b1 (second attempt): demo mode with sign-up closed
Labels: autodev, feature
Milestone: X05 Product walkthrough
Parent:

Goal: BIOHACKIT_DEMO_MODE (off by default), User.is_demo, startup guard, sign-up closed on every path, /demo page and banner.
Spec: openspec/changes/x05-product-walkthrough (Demo data are marked and isolated; Demo entry page; Demo mode is always visible).
Acceptance: pytest backend/tests/test_demo_mode.py, jest demo tests, gates.sh green.
