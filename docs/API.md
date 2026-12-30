# Platter API

All paths below are relative to `/api/`. Use the trailing slash. The SPA and API use the same origin. Read `schema/` for OpenAPI and `docs/` for Swagger UI after signing in. The OpenAPI operations accept generic objects because the field contract is resolved by resource and role at runtime. Use `meta/` and the field definitions in `erp/catalog.py` for those payloads.

## Identity

1. GET `session/` to obtain a CSRF cookie and the JSON field `csrf`. Send the value in `X-CSRFToken` on mutations and retain cookies.
2. POST `session/` with `action=login`, `code`, `handle`, and `password`. The response sets HttpOnly JWT cookies for `/api/`. The access lifetime is 15 minutes and the refresh lifetime is 10 hours. POST `action=refresh` when access expires. Refresh does not extend the original session.
3. POST `action=logout` to blacklist the refresh token and invalidate the account's outstanding sessions. Password changes invalidate prior tokens.
4. POST `action=forgot` with company code and username. The reset URL includes an account ID and expiring Django token. POST `action=reset` with `id`, `token` and the new `password`.
5. GET `meta/` for profile, company, permitted models, fields, report names, status sequence and rights. POST profile fields and current password to change the email or password. An administrator can POST the company profile by setting `company=true`.

## Data

- GET `records/{key}/` returns `count` and `results`. Use `limit` (1–500), `offset`, `search`, `sort` (prefix minus for descending) and exact field names. Relations use numeric IDs. The default page size is 25.
- POST a JSON object to create a writable record. Use a multipart `file` for material or contact Excel imports. Export an existing row as the header example. Use local numeric IDs for relationships and remove existing data rows before importing. Limit each workbook to 1,000 new rows, 2 MB compressed and 10 MB expanded.
- GET, PATCH or DELETE `records/{key}/{id}/`. Send the current integer `revision` for versioned updates. DELETE archives eligible records. Transactions use a company row lock, and historical records have additional write restrictions.
- Image fields accept base64 data URLs. The server verifies PNG, WebP or JPEG input, limits dimensions and re-encodes to JPEG.
- GET `dashboard/` for company events, inquiries, authorized prices and local date.
- GET `report/?name=Booking%20report` for a preview with columns, values and notes. Filters include order, customer, manager, status, start, end, venue, meal, meal_type, kitchen, godown, supplier, agency, category and materialcategory where applicable. Use language en, hi or gu. Add `file=pdf` or `file=xlsx` on report and record lists for printable or spreadsheet output.
- GET `public/{token}/` resolves a live link to either a customer-safe menu or inquiry form contract. POST inquiry fields with CSRF. The company is resolved from the link. Response includes a reference.
- Errors return HTTP 400 for validation failures, 401 for invalid authentication, 403 for permission or CSRF failure, 404 for missing or foreign objects and 429 for throttling. Bodies follow DRF validation conventions or a top-level error message.

## POST actions

| Path after actions/ | Inputs and behavior |
|---|---|
| book | Order fields, meals array, optional source inquiry ID or new_contact, proceed boolean. One transaction. |
| preview | Meal guests, price, optional taxes, extras, discount, start and interstate flag. Returns decimal amounts. |
| transition | Order id, next status and cancellation reason where applicable. |
| price | Order id, meal and dish IDs. Resolves the guest range. |
| sides | Selection id. Adds direct served-with choices that are still absent. |
| sync | Order id and apply boolean. Omit apply to preview. Return the response array in preview on apply to reject a stale change list. Omitting preview requests a fresh calculation under the write lock. Repeating with unchanged sources is safe. |
| stock | Order id and group from Material, Dish, Category, Meal, Supplier, Agency, Godown, Time. |
| adjust | Requirement id, quantity and reason. Include revision for stale-write detection. Optional supplier, godown, required_at or release flag. |
| rules / staff | Apply staff templates to order id, or approve staffing id, respectively. |
| cost | Order id. Returns estimated or final meal and event figures. |
| approve / receive | Purchase id. Only approved purchases can produce stock movements. |
| issue | Order id and kind from Quotation, Proforma invoice or Invoice. |
| pay | Document id, kind, positive amount and optional reference. Credits and refunds require approval rights. |
| bulk | Resource key, items with id and revision, values object, apply flag. Preview first. For supplierrate, use material IDs and revisions, plus supplier, effective and rate in values. Include the preview array on apply to append dated versions. |
| copy-recipe | Source recipe id and target dish ID. |
