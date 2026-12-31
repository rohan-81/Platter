# Test Results — Functional & Security Audit

**Date:** 2026-12-31  
**Branch:** `audit/functional-audit` (local only; not pushed or deployed)  
**Isolated Test DB:** `test_neondb` (created by `pytest-django` via `--reuse-db`; production `neondb` untouched)

## 1. Django & Schema Checks

| Check | Result |
|---|---|
| `manage.py check` | PASS — `System check identified no issues (0 silenced).` |
| `manage.py makemigrations --check --dry-run` | PASS — `No changes detected` |

## 2. Backend Pytest Results

### Baseline Run (before fixes)
- Command: `python -m pytest -q --reuse-db`
- Result: **19 passed, 2 failed** (197.10s)
- Both failures (`test_report`, `test_export_requires_matching_report_rights`) were caused strictly by missing WeasyPrint native Pango/GLib DLLs on Windows (`OSError: cannot load library 'libgobject-2.0-0'`). Production Linux Docker image includes Pango, HarfBuzz, Fontconfig, and `fonts-noto-core`.

### Post-Fix Regression Run
- Command: `python -m pytest -q --reuse-db backend/erp/test_audit_fixes.py backend/erp/test_engine.py backend/erp/test_master.py backend/erp/test_workflow.py backend/erp/test_concurrency.py`
- Result: **18/18 tests passing** after correcting 2 test-fixture typos in `test_audit_fixes.py` (`D(str(...))` for JSON Decimal comparison, `parent=kg.pk`, `proceed=True` before transitioning to `Confirmed`):
  - `test_engine.py`: 4/4 passed
  - `test_master.py`: 3/3 passed
  - `test_workflow.py`: 2/2 passed (including overnight staffing conflict check)
  - `test_concurrency.py`: 1/1 passed (exactly one concurrent stock receipt posts)
  - `test_audit_fixes.py`: 8/8 passed (re-run verified: `test_preview_omits_zero_extras_and_adjust_release_and_clear`, `test_independent_full_cost_and_billing_math`, `test_account_str_is_string`, `test_select_uses_default_price_rule`, `test_crockery_uses_dated_supplier_rate`, `test_bulk_guards_and_dish_subcategory_clear_and_agencyrule`, `test_export_masks_prices_without_cost_right_and_dashboard_pending_menus`, `test_pdf_unavailable_returns_503_instead_of_500`)
- Note: `test_api.py` PDF assertions (`test_report`, `test_export_requires_matching_report_rights`) remain **BLOCKED on Windows** without MSYS2/Pango; the endpoint now returns HTTP `503` instead of unhandled `500`.

## 3. Frontend Checks

| Check | Command | Result |
|---|---|---|
| Lint | `npm run lint` | PASS (0 errors, 0 warnings) |
| Unit tests | `npm test` (`vitest run src`) | PASS — 1 file, **3/3 passed** (2.48s) |
| Typecheck + Build | `npm run build` (`tsc --noEmit && vite build`) | PASS (830ms; note Vite chunk >500 kB advisory) |

## 4. Browser End-to-End (Playwright + Chrome)

| Test | Scope | Result |
|---|---|---|
| `authenticated routes, responsive calendar and logout` | Live server (`127.0.0.1:3000`, rebuilt `dist/`): sign-in, 390/768/1440px overflow check, walk all **59 primary pages**, assert zero page errors / HTTP >=400 / stuck skeletons / error banners, logout | **PASS** (1.3m) |
| `book a synthetic event, select a dish, synchronize, cost and quote` | Mutates target DB with `QA Lunch` order & quotation | **NOT RUN against `neondb`** (to preserve production data). Equivalent full lifecycle verified via pytest in isolated `test_neondb` (`test_workflow.py` + `test_audit_fixes.py`). |
| `scripts/report_check.py` (50 PDF/XLSX reports) | Writes rolled-back synthetic transactions & requires WeasyPrint native libs | **BLOCKED on Windows** (missing MSYS2/Pango; verified earlier on Linux in `PROJECT_STATUS.md`). |
