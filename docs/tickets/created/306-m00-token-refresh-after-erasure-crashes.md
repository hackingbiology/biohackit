# [M00] Token refresh crashes (500) when the account of the refresh token was erased
Labels: autodev, feature
Milestone: X05
Parent:

## Goal
`POST /api/auth/token/refresh/` answers `500` when the refresh token belongs to an account that was erased (`POST /api/auth/me/erase/` with `delete_everything`). The route uses the stock `TokenRefreshView` of `rest_framework_simplejwt` 5.5.1 (`backend/accounts/urls.py:10`). Its serializer looks the user up with `objects.get(...)` (`rest_framework_simplejwt/serializers.py:116`) and the view catches only `TokenError` (`rest_framework_simplejwt/views.py:47`), so `User.DoesNotExist` is not handled. Erasure deletes the user and leaves its refresh tokens valid for up to 7 days (`backend/accounts/views.py:203`, `REFRESH_TOKEN_LIFETIME` in `backend/biohackit/settings.py`). No access token is issued and no data is returned by such a request.

Proposed answer (default of Q1603 in `docs/QUESTIONS.md`): `401` with the same `detail` and `code` body as an invalid refresh token.

## Spec
`openspec/changes/x05-product-walkthrough/specs/product-walkthrough/spec.md`, requirement "Each module has a contract mapped to scientific standards", scenario `product-walkthrough::api-drifts-from-its-contract`. The M00 contract `openspec/contracts/m00/api.json` lists no `500` for this endpoint. A requirement or scenario for the `401` is needed in `openspec/specs/accounts-and-profiles/spec.md` before the code changes.

## Acceptance
- A refresh token of an erased account gets `401`, and the response matches the `401` of the contract.
- `test_known_defect_refresh_after_erasure_is_a_500_the_contract_does_not_list` in `backend/tests/test_contract_m00.py` is replaced by a contract test for this case.
- Q1603 is closed in `docs/QUESTIONS.md`.

## Not in this ticket
The `500` on a JSON body that is not an object (Q1601, ticket `m00-non-object-json-body-crashes`).
