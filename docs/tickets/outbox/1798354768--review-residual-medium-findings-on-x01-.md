# [review] Residual medium findings on x01-getbased-import-review-page

Labels: autodev

[
 {
  "file": "frontend/src/__tests__/lab-getbased-import.test.tsx",
  "line": 131,
  "severity": "medium",
  "claim": "The exactly-one-profile-is-imported test never confirms after a profile is chosen, so nothing checks that the chosen profile_id reaches POST /confirm/.",
  "fix": "In the same test, add a 201 reply and click 'Save report'. Then assert that calls()[2][0] ends with '/getbased/confirm/' and that (fetchMock.mock.calls[2][1]?.body as FormData).get('profile_id') === 'b'.",
  "confirmed": true,
  "reason": "Lines 129-148 only inspect the second preview call and assert that every call is a /preview/ call. They never click 'Save report'. page.tsx:172 calls confirmGetbased(file, profileId || undefined), so a bug that dropped profile_id on confirm would not fail this test. The scenario's second half (only the chosen profile is imported) therefore has no test."
 }
]
