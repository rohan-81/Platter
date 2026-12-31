# Functional Audit — Platter Catering ERP

**Audit date:** 2026-12-31  
**Branch:** `audit/functional-audit` (local only; `main` untouched at `2517c32`; no remote push or deploy)  
**Scope:** All 59 primary pages (plus 17 supporting routes), Windows PDF generation, multilingual support, cross-event stock reservation, template version rollback, Platform Super Admin console, full pytest suite, and isolated Playwright E2E.

## Current Status Summary

| Area | Status | Evidence |
|---|---|---|
| Multi-tenancy & auth | PASS | Company lock, scoped querysets/relations, revocable JWT cookies + `epoch` + CSRF, deactivated-company lockout (`company.active`) |
| Master modules (CRUD, validation, search, sort, pagination, import/export) | PASS | Verified in pytest & isolated Playwright E2E (`full_audit.spec.ts`); non-`cost` export price masking |
| Windows & Linux PDF generation | PASS | `backend/erp/pdf.py` uses WeasyPrint first (Linux Docker), automatic headless Chromium fallback with bundled Noto Gujarati/Devanagari/Inter `.woff2` fonts on Windows. Verified `%PDF-` / `%%EOF` across `en`, `hi`, `gu`. |
| Multilingual support (`en`/`hi`/`gu`) | PASS | Vitest asserts all 76 page titles + core workflow/status labels exist in `hi` & `gu`; backend `reports.py` translates 59 column headers in `hi` & `gu`; verified live language switching & translated PDFs in Playwright. |
| Cross-event stock reservation | PASS | `StockReservation` model, `material_stock()`, `reserve_stock()` (over-allocation guard + atomic tenant lock + concurrency test), auto-release on `Cancelled`, auto-consume on `Completed`, UI controls on Material allocation tab. |
| Template version rollback | PASS | `TemplateVersion` model, automatic snapshot on create/edit, `POST /api/actions/rollback-template/` (sanitized restore, history preserved, `Audit(action="rollback")`, `403` without `template:edit+approve`, `404` cross-tenant), UI `TemplateVersions` panel with preview & restore. |
| Platform Super Admin console | PASS | `Account.platform_admin`, `Company.active`, `PlatformSetting`, `PlatformAudit`, `/api/platform/` (strict `403` for company admins; no private tenant business data exposed), `/platform` UI console. |
| Procurement, billing & costing | PASS | Verified end-to-end in both pytest (`34/34`) and Playwright E2E (`taxable=70000`, `cost=2200`, `reserved=0`, `consumed=15`). |
| Security | PASS | Tenant isolation verified in API tests & Playwright (`E2E2` sees `0` orders from `E2E1`, gets `403` on `/api/platform/`). |

## Remaining Non-Blocking Notes

1. **Secondary UI copy:** While all 76 page titles, core workflow actions, statuses, and 59 report headers are translated into `hi` and `gu`, some infrequent inline error messages and secondary prose remain English-first fallback.
2. **Migration `0003` on live DB:** Migration `0003_account_platform_admin_company_active_platformaudit_and_more.py` is tested and applied cleanly on isolated `test_neondb` and `platter_e2e`. It has intentionally NOT been applied to live `neondb` yet (will apply automatically on approved deploy).
3. **Production deployment controls:** `main` remains at `2517c32`; merge/push/deploy awaits explicit user approval.
4. **Bundle size advisory:** Vite notes two chunks >500 kB (`Dashboard`, `index`) without affecting runtime behavior.
