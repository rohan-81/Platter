# Test Results — Complete Verification Pass

**Date:** 2026-12-31  
**Branch:** `audit/functional-audit` (local only; `main` untouched at `2517c32`; no remote push or deploy)  
**Test Databases:** `test_neondb` (pytest) and temporary `platter_e2e` (Playwright, dropped after run). Live `neondb` untouched.

## 1. Django & Schema Checks

| Check | Result |
|---|---|
| `manage.py check` | PASS — `System check identified no issues (0 silenced).` |
| `manage.py makemigrations --check --dry-run` | PASS — `No changes detected` (migration `0003` generated cleanly) |

## 2. Complete Backend Pytest Suite

- Command: `python -m pytest -q --reuse-db`
- Result: **34 passed, 0 failed, 0 skipped** (356.01s)
  - `test_api.py` (including `test_report` with Gujarati/Hindi PDFs and `test_export_requires_matching_report_rights`): **PASS**
  - `test_engine.py`: **4/4 PASS**
  - `test_master.py`: **3/3 PASS**
  - `test_workflow.py`: **2/2 PASS**
  - `test_concurrency.py`: **1/1 PASS** (concurrent purchase receipts)
  - `test_audit_fixes.py`: **8/8 PASS** (mocked PDF `503` path, default price rule, crockery `SupplierRate`, adjust release/clear, bulk guards/subcategory clear/`agencyrule`, export masking, independent full cost/tax/margin math, `Account.__str__()`)
  - `test_features.py`: **5/5 PASS**:
    - `test_cross_event_stock_reservation_lifecycle`
    - `test_concurrent_cross_event_reservations`
    - `test_template_version_history_and_rollback` (including `403` & cross-tenant `404`)
    - `test_platform_super_admin_separation_and_company_deactivation`
    - `test_multilingual_pdf_and_xlsx_reports` (`en`, `hi`, `gu` PDFs)

## 3. Standalone Windows PDF Verification

- `backend/erp/pdf.py` (`render_pdf`): WeasyPrint first, automatic headless Chromium fallback using bundled `.woff2` Indic fonts from `frontend/dist/assets`.
- Output verified: `PDF_OK: True EOF: True BYTES: 94777` (English + Gujarati + Hindi + `₹`).

## 4. Frontend Checks

| Check | Command | Result |
|---|---|---|
| Lint | `npm run lint` | PASS (0 errors) |
| Unit tests | `npm test` (`vitest run src`) | PASS — **4/4 passed** (includes `hi` & `gu` dictionary completeness test for all 76 page titles + core workflow labels) |
| Typecheck + Build | `npm run build` (`tsc --noEmit && vite build`) | PASS (1.64s) |

## 5. Playwright End-to-End Tests

| Test | Environment | Result |
|---|---|---|
| `e2e/workflow.spec.ts` (`authenticated routes, responsive calendar and logout`) | Local server (`127.0.0.1:3000`): 59-page walk, 390/768/1440px overflow check, zero errors, logout | **PASS** (1.3m; prior run before this commit) |
| `e2e/full_audit.spec.ts` (`full isolated E2E: ...`) | Isolated `platter_e2e` DB on dynamic port `59821`: 390/768/1440px responsive, `en`/`hi`/`gu` switching, Master CRUD + reload, Customer/Supplier/Unit/Material/Dish/Recipe/Ingredient/Tax/PO receive (15 kg), Inquiry → 2-meal Order, Menu selection, Confirm, Sync (15 kg), Labour approve, UI **Reserve stock** (15 reserved / 0 available), Costing (`70000`/`2200`), Quotation, Invoice, Payment (`10000`), Complete (`reserved=0`, `consumed=15`), PDF (`en`/`hi`/`gu`, `%PDF-`) & XLSX downloads, Pages 24/26/27 UI, **Template version rollback** via UI + reload, **Platform Admin console**, logout + **cross-tenant isolation** (`E2E2` sees 0 orders, gets `403` on `/api/platform/`), zero page errors | **PASS** (1.9m) |

## 6. Failed or Skipped Tests

- **Pytest:** 0 failed, 0 skipped.
- **Vitest:** 0 failed, 0 skipped.
- **Playwright:** 0 failed (`full_audit.spec.ts` ran against isolated `platter_e2e`, since cleaned up).
