# [review] Residual medium findings on m04-tgj2-exercise-profile-sessions-page

Labels: autodev

[
 {
  "file": "frontend/src/components/BottomNav.tsx",
  "line": 52,
  "severity": "medium",
  "claim": "The fifth nav link makes the fixed bottom nav wrap to two rows on phone widths, but the layout only reserves room for one row, so the nav can cover focused controls (WCAG 2.4.11).",
  "fix": "Keep the nav on one row (flex-nowrap with tighter links, or a 'More' entry). Or size the scroll-padding and bottom padding to the real two-row height (about scroll-pb-28/pb-28).",
  "confirmed": true,
  "reason": "BottomNav.tsx:16-24 shows a `fixed inset-x-0 bottom-0` nav with `<ul className=\"flex flex-wrap justify-center\">`. It has five links, each `min-h-12 min-w-16 px-2 text-sm font-semibold`. layout.tsx:32-33 reserves only `scroll-pb-16` and `pb-16` (64px), which is one 48px row plus a little. I did not measure the rendered width. Estimating the label text widths gives well over 375px for five links, so the list wraps to about 96px. About 32px of that overlaps the area the page reserves, so a focused control near the bottom can sit under the nav. The finding is real as stated, though the exact amount of overlap is an estimate."
 }
]
