# Platter

Platter is a locally runnable, multi-company catering ERP built with Django REST Framework, PostgreSQL and React. The [verification report](PROJECT_STATUS.md) records what was exercised and the open acceptance work. Use synthetic data during evaluation.

## This workspace

The preview serves a build of the React app and Django on port 3000. Local sign-in details are in `.local/access.txt`. That file is excluded from Git and the downloadable source. If the preview is already running, use it directly. To start a stopped instance from the repository root, run `.venv/bin/python scripts/local.py`. The Cloud preview registration runs this command on wake. If the private database has a stale lock, the launcher deliberately stops so an operator can inspect the PostgreSQL cluster.

## Fresh installation

Use Python 3.12, Node 24 with npm, and a PostgreSQL 16 instance. Create an empty UTF-8 database and a role that owns it. Use a separate development role with CREATEDB for pytest. Do not grant database creation to a production application role.

WeasyPrint requires native text layout and font libraries. On Debian install Pango, HarfBuzz, Fontconfig and Noto core fonts with the Gujarati and Devanagari faces. On Windows use the official PostgreSQL installer, Python, Node and MSYS2. Install the mingw-w64-x86_64-pango package in MSYS2, add its DLL folder to WEASYPRINT_DLL_DIRECTORIES and install Noto Sans, Noto Sans Devanagari and Noto Sans Gujarati for the server account. Check WeasyPrint's platform instructions if your native library paths differ.

From the extracted source folder on Linux or macOS run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python scripts/configure.py
python backend/manage.py migrate
python backend/manage.py seed
cd frontend
npm ci
npm run build
cd ..
python scripts/local.py
```

On Windows PowerShell run

```powershell
py -3.12 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.lock
python -m pip install tzdata
python scripts/configure.py
python backend/manage.py migrate
python backend/manage.py seed
Set-Location frontend
npm.cmd ci
npm.cmd run build
Set-Location ..
python scripts/local.py
```

The configuration helper prompts for a PostgreSQL URL, or reads DATABASE_URL from the environment. Supply a URL of the form `postgresql://USER:PERCENT_ENCODED_PASSWORD@localhost:5432/DATABASE`. It generates a random signing key and refuses to overwrite an existing .env. The included .env.example documents the application variables. Never commit credentials or local logs.

Open http://localhost:3000 and sign in with the values created in `.local/access.txt`. The seed command creates one synthetic company, a catalogue and calendar history. Run it only once on an empty development installation. For a new independent company use `python backend/manage.py provision CODE "Company name" handle admin@example.org` and supply a strong password when prompted. This command is for the trusted platform operator. Company administrators manage their own users in the app. Password reset messages in local mode go to .local/mail. Add an email in Profile before testing password recovery.

## Working in the application

- From Dashboard choose New booking, enter event details, select a customer and add meals. Save a draft or continue to the meal menu. Click the event or booking row to reopen it.
- In Menu preparation choose dishes per meal. In Menu allocation open a selected row to edit chef, agency, timing or recipe. Preview synchronization in Material allocation, then apply. Click any requirement to record an approved change and a reason.
- In Labour & agencies add assignments or apply labour rules. Approve each assignment for costing. Dish costing shows sales, costs, margin and meal details.
- Advance the booking to Confirmed. Issue a quote or invoice in Invoices & quotes. Click the document row to enter a payment. Invoicing freezes the operational order. Continue the lifecycle to Completed. Print or export from Booking reports.
- To assign the same rate to several materials, select them on Update material rates. Choose Save as dated supplier rates to keep the base prices and append supplier-specific versions. Preview before applying.
- Create a purchase, open its row and add lines. Approve and receive to produce stock movements. For public intake create an expiring link under Inquiries or Shared links. An owner-only Cloud preview requires preview access even for a public form.
- A table row opens its details and related records. Select a record under Users & access to edit a role or inspect audit events. The profile button is at the foot of the navigation. Press Ctrl+K or Command+K to search.

## Development and checks

For live editing run `python backend/manage.py runserver 127.0.0.1:9002` and in a second terminal run `npm run dev` inside frontend. Vite proxies /api. Stop an existing port 3000 server before using Vite on the same port. Rebuild and restart the single-origin server after source changes.

```sh
python backend/manage.py check
python backend/manage.py makemigrations --check --dry-run
python -m pytest -q --reuse-db
python scripts/report_check.py
cd frontend
npm run lint
npm test
npm run build
npx playwright install chromium
npm run e2e
```

Run the report check against a local seeded database only. It creates its own transactions and rolls them back after checking the populated reports. Sequence numbers can advance.

The Playwright suite expects the local seeded application at http://127.0.0.1:3000. It writes a new synthetic booking and quotation. Set CHROMIUM to an installed browser executable to use it instead. TEST_ORIGIN selects another local test server. Use an isolated test installation. Do not run the workflow against real operations.

## References

- [Original requirements](docs/SRS.md), [architecture and ER diagram](docs/design.md), [calculation policies](docs/calculations.md), [API guide](docs/API.md), [page inventory](docs/pages.md).
- [OpenAPI](http://localhost:3000/api/schema/) and [Swagger](http://localhost:3000/api/docs/) require a signed-in account.
- [Assets and dependencies](docs/assets.md). Product names and sample business transactions are synthetic. Review localization, tax treatment, contracts and operational controls with the intended company before any live use.
