# Platter verification report

**Release decision — audited on local branch `audit/functional-audit`.** `main` remains untouched at `2517c32` (no remote push or production deployment performed during this audit).

See also: [Functional audit](docs/FUNCTIONAL_AUDIT.md) · [59-page coverage matrix](docs/REQUIREMENT_COVERAGE.md) · [Bug report](docs/BUG_REPORT.md) · [Test results](docs/TEST_RESULTS.md)

## 2026-12-31 Gap-Closure & Full Verification Update

- **59/59 primary pages PASS** (Pages 24, 26, 27 upgraded from PARTIAL to PASS after adding Windows-compatible PDF rendering).
- **Windows PDF generation:** Added [pdf.py](file:///e:/Platter/backend/erp/pdf.py) (WeasyPrint first on Linux Docker, automatic headless Chromium fallback with bundled Noto Gujarati/Devanagari/Inter `.woff2` fonts on Windows). Verified `en`/`hi`/`gu` PDF output (`%PDF-` / `%%EOF`, `94,777` bytes standalone).
- **Multilingual support:** Expanded `hi`/`gu` UI dictionary (`pages.ts`) and 59 translated report headers (`reports.py`). Verified by Vitest (4/4) and Playwright live switching + translated PDFs.
- **Cross-event stock reservation:** Added `StockReservation` model, `material_stock()`, `reserve_stock()` (atomic tenant lock + over-allocation guard + concurrency test), auto-release on `Cancelled`, auto-consume on `Completed`, `/api/actions/reserve/`, and Material allocation UI controls.
- **Template version rollback:** Added `TemplateVersion` model, automatic snapshots on create/edit, `POST /api/actions/rollback-template/` (`template:edit+approve`, sanitized restore, history preserved, audit logged), and UI `TemplateVersions` preview/restore panel.
- **Platform Super Admin console:** Added `Account.platform_admin`, `Company.active` (enforced on login/refresh/JWT auth), `PlatformSetting`, `PlatformAudit`, `/api/platform/` (strictly separated from tenant business data), and `/platform` UI.
- **Verification:** `manage.py check` (0 issues), `makemigrations --check --dry-run` (no changes), **full pytest suite 34/34 passed** (0 failed, 0 skipped), ESLint/Vitest (4/4)/TypeScript/Vite build passed, **full mutating Playwright E2E passed** (1.9m) on isolated `platter_e2e` (cleaned up afterward). Live `neondb` remains untouched; migration `0003` has not yet been applied to `neondb`.

## 2026-12-31 Complete Functional & Security Audit Update

- Fixed 16 verified defects across pricing (`select()` default rule fallback), material sync (Crockery `SupplierRate` lookup), billing preview (omit zero `Extras`), requirement adjustment (`release` without `quantity` and clearing `supplier`/`godown`), bulk configuration (`allowed_bulk` per resource, auto-clear incompatible `subcategory` on dish category change, Page 51 `Assign agencies` bulk action, improved supplier-rate preview), record export security (mask price columns without `cost` right), archive audit (`revision`/`updated_by`), N+1 material stock query, `Account.__str__()`, graceful `503` when WeasyPrint native libs are missing on Windows, clean Purchase Order report `Total` row, Dashboard `pending_menus` count, and frontend `Lookup`/quick-add/`Value`/PDF language fixes.
- Verification on isolated `test_neondb`: `manage.py check` (0 issues), `makemigrations --check --dry-run` (no changes), 18/18 non-WeasyPrint pytest tests passing (including 8 new audit regression tests), ESLint/Vitest (3/3)/TypeScript/Vite build passing, Playwright read-only 59-page route & 390/768/1440px responsive walk passing (1.3m).
- Windows PDF assertions (`test_report`, `test_export_requires_matching_report_rights`, `scripts/report_check.py`) remain blocked locally due to missing MSYS2/Pango native libraries (Linux Docker image includes them). The mutating Playwright booking workflow was intentionally skipped against Neon `neondb` to protect live data; the equivalent lifecycle is verified in `test_workflow.py` and `test_audit_fixes.py` against `test_neondb`.

---

[Page inventory and routes](docs/pages.md) · [Acceptance specification](docs/SRS.md) · [Architecture and ER diagram](docs/design.md) · [API](docs/API.md) · [OpenAPI](docs/openapi.json) · [Calculation policies](docs/calculations.md) · [Installation](README.md)

## Implementation checklist

| Phase | Work completed | Verification |
|---|---|---|
| 0 | Inspected the empty workspace. Preserved the supplied requirements, initialized local Git, planned the model and numbered the screens. | Local baseline checkpoint |
| 1 | Company scoping, profile, accounts, roles, revocable JWT cookies, password recovery, audit log and schema | PostgreSQL migration and identity tests |
| 2 | Contacts, materials, units, tax, menu and event masters, locations, shifts, supplier history and workbook import for contacts and materials | Master validation, CRUD, duplication and isolation tests |
| 3 | Versioned recipes, package categories, selected dishes, guest ranges, defaults, pricing, staffing and agency rules. Bulk changes support preview and dated supplier rates. | Decimal, conversion, range and stale-write tests |
| 4 | Inquiries, follow-ups, public intake, dashboard calendar, multi-meal booking, cancellation guards and lifecycle history | Inquiry conversion and booking tests |
| 5 | Per-meal menus, preparation assignments, version history, material and outsourced requirements, overrides, staff conflicts and approvals | Idempotence, stale previews, overnight shifts and manual override tests |
| 6 | Cost estimates, final snapshots, purchase approval and receipt, stock planning, quotations, invoices, tax, payments, credits and refunds | Two simultaneous receipt attempts, order-to-invoice scenario and frozen costs |
| 7 | DRF, role-specific field metadata, multilingual data and templates, printable documents, Excel and public links | 50 populated report checks and selected visual reviews |
| 8 | React application with 59 primary routes and 17 supporting routes, responsive dashboard, search, dark mode and booking wizard | Component tests, route walk and browser workflow |
| 9 | Linux installation rehearsal, release build, regression fixes, local preview and operating notes | Local checks below. Operator acceptance and production controls remain open. |

## Verification evidence

| Check | Outcome and scope |
|---|---|
| Fresh install | Separate Python environment, locked dependencies, npm ci, separate empty PostgreSQL database and synthetic seed. Django migrations including erp.0001_initial and erp.0002_costsnapshot_invoiceitem_menuversion applied successfully. Rechecked the updated code in the isolated installation. |
| Django | System check and deployment settings check reported no issues. Dry-run migration check reported no changes. These checks inspect configuration and models, not the deployment environment. |
| PostgreSQL and DRF | 21 pytest tests passed. The service scenario converts an inquiry, creates two meals and package selections, synchronizes, approves an override and staffing, estimates cost, quotes, collects an advance, invoices, receives and refunds money, completes the order, changes a master rate and checks the historical cost and reports. The separate concurrency test verifies exactly one receipt posts. |
| React | ESLint, TypeScript and Vite production compilation passed. Three Vitest tests cover route uniqueness, login requirements and preservation of false, zero and revision fields. |
| Chromium | Two Playwright tests passed. An administrator opened all 59 primary routes and logged out. The calendar was checked for horizontal overflow at 390, 768 and 1440 pixels. A separate booking test selected Dhokla, reloaded the menu, previewed the customer report, confirmed, synchronized three material rows, opened costing and issued a quotation. |
| Reports | All 50 named reports returned nonempty previews on populated fixtures. Workbook headers and row counts matched previews. The checks validated PDF signatures and trailers and selected invoice and PO amounts. Gujarati and Hindi labels were checked in preview and Excel, and sample PDF rendering was inspected visually. These checks do not certify every calculation or printed layout. |
| Preview | The application served the built React entry point from Waitress on port 3000. A browser signed in, displayed the dashboard, switched to mobile width and opened the booking wizard. |

[Desktop dashboard](docs/dashboard.png) · [Mobile dashboard](docs/mobile.png) · [Indic PDF sample](docs/multilingual-sample.pdf) · [Synthetic invoice](docs/invoice-sample.pdf)

## API and authorization

The server exposes 50 scoped record types, including read-only histories. The [API guide](docs/API.md) covers authentication, metadata, CRUD where allowed, pagination, filters, imports, report formats, public links and business actions. The OpenAPI schema describes shared endpoints. Query `/api/meta/` after login for the current role's field definitions. Forms and dashboards call these APIs. The Python services own quantity, price, tax and cost calculations.

- Account identity determines company scope. Related object choices are scoped on writes. Tenant ownership is independent of a submitted company ID. The application uses a shared schema and application checks. PostgreSQL row-level security is not configured.
- Security tests include invalid credentials, missing CSRF, malformed session payloads, logout revocation, cross-company record and relation attempts, administrator restrictions, link expiry and revocation, template sanitization and report permissions.
- Fixed a report format validation flaw that allowed an unknown file format to select PDF output. Only supported formats are accepted and named report view, print and export rights are checked separately. Added stale-preview checks, preservation of approved logistics choices and explicit guest-range default precedence.
- The local launcher once attempted a second PostgreSQL start because its process check could not see across process namespaces. This interrupted a test run. After backing up the cluster, the database was recovered, the existing synthetic orders were checked and a logical dump was made. Startup now checks the private socket under a file lock and stops on unresolved PostgreSQL locks. Repeated installation and test runs passed. The development database and backup are excluded from source.

## Known limitations and next work

1. **Access design.** Company administrators manage accounts and roles. A trusted platform operator provisions companies using a command. There is no cross-company super-admin web console. Permissions are keyed to resources and named reports. Screens sharing a resource share its access, and a master record can expose its own prices. Review role combinations, lookup access, audit visibility and field masking before assigning live users.
2. **Reporting and languages.** English is the fallback for untranslated controls, data and headings. Translation coverage is partial. Several reports share a table or print layout. Some filters are specific to a report family. The history of template edits is in the audit trail. A dedicated template rollback editor is absent. Validate all three languages, legal wording, paper sizes, tax treatment and print pagination on real target hardware.
3. **Operations.** Copying a booking starts from the event and meals. Verify manually selected dishes on the new order. The user approving a material adjustment enters the reason directly. A separate requester and approver workflow is not enforced. Stock is based on receipts and each event's plan. Multiple events can plan against the same stock. Cross-event reservations, issues and physical reconciliation require additional inventory workflows. Check guest scaling, supplier choice and fixed line policies with an operator.
4. **Verification boundaries.** Navigating routes does not exercise every record action or role on each page. Only the dashboard received the automated three-width overflow check. Windows setup is documented and remains untested. Vite warns about two large bundles. Dashboard history and large lookup lists need volume profiling. Independent security, accessibility, load and recovery reviews remain open.

## Run and repeat

For an existing installation with PostgreSQL running and a built frontend, run the following from the project root. Skip the start command if the private preview is already running.

```sh
.venv/bin/python scripts/local.py
```

For a clean installation follow [README.md](README.md), including native fonts, database setup, environment generation, migrations, synthetic seed and Windows commands. The preview's generated sign-in file is private to the workspace. Each fresh seed generates its own sign-in details.

Run the following from an activated virtual environment in a separate seeded test installation. The browser workflow writes synthetic records. Use a PostgreSQL role allowed to create test databases.

```sh
python backend/manage.py check
LOCAL_DEV=0 python backend/manage.py check --deploy
python backend/manage.py makemigrations --check --dry-run
python -m pytest -q --reuse-db
python scripts/report_check.py
cd frontend
npm run lint
npm test
npm run build
# With the rebuilt test server running and Chromium installed
npm run e2e
```

## Deployment readiness checklist

- [x] Verify a fresh Linux database, locked dependencies, seed, tests, production frontend build and local service.
- [x] Separate credentials, generated database files, mail and local test reports from Git.
- [ ] Complete the role, localization, report and inventory acceptance work above. Rehearse cancellations, credits, receipts and month-end totals with approved business fixtures.
- [ ] Exercise the Windows installation, production fonts, keyboard navigation, screen readers, browsers and representative data volumes.
- [ ] Have an independent reviewer test tenant boundaries and role combinations across actions, exports and public links. Review dependencies and uploaded file processing.
- [ ] Use a fresh database and least-privilege role, external secret management, HTTPS, verified host and CSRF settings, secure cookies and a trusted proxy configuration. Disable local mode. Verify SMTP reset delivery and use a shared throttle cache for multiple workers.
- [ ] Configure logs, retention, monitoring and alerts. Verify encrypted backups, restore and rollback procedures against a staging copy. Set a maintenance process for expired JWT records.
- [ ] Obtain explicit user authorization before pushing a remote branch or deploying to production.
