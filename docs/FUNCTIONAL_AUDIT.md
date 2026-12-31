# Functional Audit — Platter Catering ERP

**Audit date:** 2026-12-31  
**Branch:** `audit/functional-audit` (local checkpoint; `main` untouched at `2517c32`; no remote push)  
**Scope:** Full source inspection of all 59 primary pages (plus 17 supporting routes), Django REST API, calculation engine, reporting layer, database schema, security controls, and frontend workflows.

## Architecture Summary

| Layer | Implementation |
|---|---|
| Backend | Django 5.2 + DRF + SimpleJWT (HttpOnly cookies + `epoch` revocation + CSRF) |
| Database | PostgreSQL (`neondb` on Neon Singapore for runtime; isolated `test_neondb` for pytest) |
| Frontend | React 19 + TypeScript + Vite 8 + Tailwind v4 + TanStack Query/Table + FullCalendar + Recharts |
| Single-origin | Django serves `/api/*` and SPA `frontend/dist` via WhiteNoise + Waitress (`scripts/serve.py` in Docker) |
| Record API | 50 company-scoped resources via `/api/records/<key>/` with dynamic `/api/meta/` field schema |
| Action API | 14 transactional endpoints under `/api/actions/<op>/` |
| Reporting | 50 named report selectors under `/api/report/` (preview JSON, Excel via OpenPyXL, PDF via WeasyPrint) |

## Audit Status Breakdown

| Area | Status | Notes |
|---|---|---|
| Multi-tenancy & auth | PASS | Company lock (`select_for_update`), scoped querysets/relations, revocable JWT cookies, CSRF, throttle, `epoch` invalidation |
| Master modules (CRUD, validation, search, sort, pagination, import/export) | PASS | Verified via API tests & source inspection; added `cost` masking on record exports and archive `revision`/`updated_by` tracking |
| Recipe, unit conversion & costing engine | PASS | Decimal half-up arithmetic; fixed `select()` default price fallback, Crockery `SupplierRate` lookup, and `Ingredient`/`Recipe` `fixed` flag |
| Order booking & lifecycle | PASS | Draft → Inquiry → Confirmed without menu → Confirmed → Preparation → Ready → In progress → Completed / Cancelled; fixed `preview` zero-extras line |
| Menu preparation & allocation | PASS | Meal-wise selections, version snapshots, served-with dishes, staff conflict detection including overnight shifts; added error handling on quick-add price lookup |
| Raw material allocation & overrides | PASS | Idempotent sync, stale-preview rejection, approved override retention; fixed `adjust` `release` without `quantity` and clearing `supplier`/`godown` to `null` |
| Bulk configuration (Pages 47–55) | PASS | Fixed `bulk` empty-values guard, per-resource field allowlist, auto-clear incompatible `subcategory` on dish category change, added Page 51 `agencyrule` bulk reassignment |
| Procurement & inventory | PASS | Approval/receipt lifecycle, duplicate receipt blocked (concurrency-tested); Purchase order report total row formatted cleanly |
| Billing & payments | PASS | Quotations, proforma, single invoice lock, advance/payment/refund/credit ledger, frozen snapshots |
| Reports & multilingual output | PARTIAL / BLOCKED (Windows PDF) | All 50 report selectors preview & Excel work; PDF works on Linux Docker (`Render`) with Noto Gujarati/Devanagari fonts, returns clean HTTP `503` on Windows without MSYS2/Pango |
| Dashboard | PASS | Added `pending_menus` count to backend & header; calendar (month/week/day/list), KPI cards, revenue/status charts |
| Security | PASS | Tenant isolation, IDOR guards, XSS sanitization (`nh3`), formula-injection escaping in Excel, safe image re-encoding, non-`cost` export masking |

## Remaining Honest Limitations

1. **Windows PDF generation:** Blocked locally due to missing MSYS2/Pango native libraries (now returns HTTP `503` instead of `500`). Production Linux Docker image includes Pango, HarfBuzz, Fontconfig, and `fonts-noto-core`.
2. **No cross-event stock reservation / issue ledger:** Stock planning compares received movements against the selected order without reserving across concurrent events (documented policy in `docs/calculations.md`).
3. **Partial UI localization:** Page titles and core labels support `en`/`hi`/`gu`; secondary form prompts and some table headings fall back to English.
4. **No dedicated template rollback UI:** Historical edits are captured in `Audit`, not a diff/rollback dialog.
5. **No cross-company super-admin web console:** New companies are provisioned via `manage.py provision`.

