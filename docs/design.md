# Design and API plan

Use a single same-origin SPA and DRF application. Keep tenants in a shared PostgreSQL schema. Resolve identity from the company code and local username. Derive every query scope and foreign-key choice from the current account. Serialize mutations within a company and reject stale revisions. Keep immutable financial and status records. Use data-driven forms for master records and dedicated services for business actions.

```mermaid
erDiagram
 Company ||--o{ Role : defines
 Role ||--o{ Account : authorizes
 Company ||--o{ Contact : owns
 Contact ||--o{ Order : books
 Inquiry |o--o| Order : converts
 Order ||--o{ Meal : serves
 Meal ||--o{ Selection : contains
 Selection }o--|| Dish : selects
 Dish ||--o{ Recipe : versions
 Recipe ||--o{ Ingredient : uses
 Material ||--o{ Ingredient : measures
 Unit ||--o{ Material : prices
 Contact ||--o{ SupplierRate : supplies
 Material ||--o{ SupplierRate : costs
 Selection ||--o{ Requirement : generates
 Meal ||--o{ Staffing : assigns
 Order ||--o{ Document : bills
 Document ||--o{ Payment : settles
 Purchase ||--o{ PurchaseLine : requests
 PurchaseLine ||--o| Movement : receives
 Company ||--o{ Audit : records
```

API groups under /api/ cover session, catalog metadata, scoped paginated CRUD, order actions, report downloads, public link intake and admin rights. Validate requests in serializers, rules and transactions. Test isolation with two companies and the same local username. Run service tests before browser tests. Keep the development database and keys outside version control.

## Implementation details

The erp application owns the model graph to keep migrations and transaction boundaries together. Catalog schemas and validation live in catalog.py. Pure decimal math lives in engine.py, multi-record services in operations.py, projections and output in reports.py, request handling in views.py, and identity in authentication.py and security.py.

The company foreign key follows every business record. Accounts have a tenant-local handle, internal UUID username, role and revocation epoch. Roles store resource and report rights as JSON. Shared base fields include revision, active, archived, timestamp and actor columns. Money and quantity fields use database decimals. Images are verified and re-encoded into tenant records. There are no public upload paths.

```mermaid
erDiagram
 Company ||--o{ Link : grants
 Company ||--o{ Template : writes
 Company ||--o{ Layout : configures
 Order |o--o{ Link : shares
 Order |o--o{ Template : overrides
 Order ||--o{ CostSnapshot : freezes
 Document ||--o{ InvoiceItem : itemizes
 Meal ||--o{ MenuVersion : records
 Meal }o--o| Package : selects
 Package ||--o{ PackageItem : limits
 PackageItem }o--o{ Dish : permits
 Dish ||--o{ Price : prices
 Dish ||--o{ AgencyRule : sources
 Dish }o--o{ Dish : accompanies
 Material ||--o{ Crockery : allocates
 Purchase }o--|| Contact : supplier
 Requirement }o--o| Contact : supplier_or_agency
 Requirement }o--o| Material : consumes
 Staffing }o--o{ Contact : assigns
 Inquiry ||--o{ FollowUp : tracks
```

Menu selections carry kitchen and agency allocation fields. Ingredient and outsourced requirements share the requirement table. Contact categories classify suppliers. Links use a channel to distinguish public inquiry intake from a customer-facing order menu. Historical snapshots carry decimal strings in JSON in addition to normalized invoice lines. These choices avoid duplicate account, document and inventory workflows.
