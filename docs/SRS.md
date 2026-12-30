# MASTER DEVELOPMENT PROMPT — Catering Management ERP

## 1. Role and Objective

Act as a senior full-stack software architect, Django backend engineer, React developer, database architect, UI/UX designer, security engineer, and QA engineer.

Build a complete, production-ready, multi-tenant Catering Management ERP covering the functional requirements below.

The application must have an independently developed backend, database, business logic, original branding, and visually distinct modern UI.

This is a real working business management system, not a UI prototype.

## 2. Mandatory Development Rules

- Implement all requirements end-to-end.
- No dummy buttons, mock APIs, fake calculations, or incomplete pages.
- Connect every functional form, table, filter, report, and action to the actual backend wherever applicable.
- Maintain a single source of truth for business logic.
- Do not duplicate calculation logic across frontend components.
- Reuse components, utilities, services, and database abstractions.
- Do not copy third-party proprietary source code, branding, private customer data, or exact interface designs.
- Use synthetic data for development and testing.
- Inspect existing project files before making changes.
- Preserve existing working functionality if the repository already exists.
- Do not delete existing files or databases without approval.
- Create a backup or local development branch before major changes.
- Do not push to Git remote repositories.
- Do not deploy to production.
- Request approval before destructive operations or security-sensitive changes.
- Continue through all development phases without unnecessary approval requests for ordinary implementation decisions.
- Optimize token usage by avoiding repeated explanations, unnecessary file dumps, and redundant code generation. Do not compromise quality to save tokens.

## 3. Technology Stack

Use compatible stable versions of:

### Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- shadcn/ui
- Framer Motion
- React Router
- TanStack Query
- TanStack Table
- React Hook Form
- Zod
- FullCalendar
- Recharts
- Lucide React

### Backend

- Python
- Django
- Django REST Framework
- PostgreSQL
- Simple JWT authentication
- Django Filter
- OpenAPI / Swagger documentation
- WeasyPrint or a compatible PDF generation solution
- OpenPyXL for Excel import/export

### Testing

- Pytest
- Django API tests
- Vitest
- React Testing Library
- Playwright

Use Windows-compatible development and deployment configurations. Document platform-specific dependencies.

## 4. Project Architecture

Maintain a scalable modular architecture.

Suggested structure:

- frontend/
  - src/components/
  - src/features/
  - src/pages/
  - src/services/
  - src/hooks/
  - src/types/
  - src/utils/
  - src/layouts/
- backend/
  - config/
  - accounts/
  - companies/
  - contacts/
  - inventory/
  - menus/
  - recipes/
  - inquiries/
  - orders/
  - allocations/
  - procurement/
  - labour/
  - costing/
  - billing/
  - reports/
  - configuration/
  - audit/
- docs/
- scripts/
- tests/
- README.md
- .env.example
- .gitignore

Adapt this structure when justified by the actual repository.

## 5. Multi-Tenant Architecture

Support multiple independent catering companies.

Each company must have its own:

- Unique company code
- Company profile and branding
- Users
- Customer and supplier records
- Raw materials
- Recipes
- Menu categories
- Orders
- Packages
- Rates and configurations
- Invoices
- Reports

Implement strict company-wise isolation at the database query, object permission, API, file, and report levels.

Validate tenant access on every protected endpoint.

Never trust a company ID supplied by the frontend without validating it against the authenticated user.

Add cross-tenant isolation regression tests.

## 6. Authentication and Authorization

Implement:

- Company unique code + username + password login
- JWT access and refresh token handling
- Secure logout and token revocation
- Forgot password
- Password reset
- Password change
- User profile
- Account activation/deactivation
- Login rate limiting
- Session expiration
- Audit history

Support configurable roles such as:

- Platform Super Admin
- Company Admin
- Manager
- Order Executive
- Chef
- Store Manager
- Accountant
- Read-Only User

Implement granular permissions:

- Page access
- View
- Create
- Edit
- Delete
- Approve
- Export
- Print
- Report access

Enforce all permissions on the backend, not only in the UI.

## 7. Complete Application Modules

Implement the following 59 primary pages. Additional forms, dialogs, detail pages, and subpages may be added where necessary.

### MODULE 1 — Dashboard (1 Page)

1. Dashboard

Features:

- Event calendar with month, week, day, and list views
- Upcoming events
- Today's events
- Total inquiries
- Confirmed bookings
- Pending menu preparations
- Completed and cancelled orders
- Revenue and cost summaries for authorized users
- Quick order actions
- Date and status filters
- Event details
- Booking shortcuts
- Printable calendar
- Useful empty states

### MODULE 2 — Contact Master (2 Pages)

2. Contact Category  
3. Contacts

Contact category fields:

- Multilingual name
- Category type
- Priority
- Status

Support category types such as customer, manager, chef, employee, outside food agency, transportation provider, supplier, and other vendor.

Contact fields:

- Name
- Company name
- Contact category
- Mobile number
- Alternate number
- Email
- Address
- GSTIN where applicable
- Notes
- Status

Provide search, filtering, pagination, CRUD, duplicate handling, and contact printing/export.

### MODULE 3 — Raw Material Master (2 Pages)

4. Raw Material Category  
5. Raw Material

Support food, grocery, vegetables, fruits, dairy, disposable items, crockery, and utensils.

Raw material fields:

- English, Hindi, Gujarati names
- Category
- Measurement unit
- Supplier rate
- Priority
- General Fix Material flag
- Default supplier
- Multiple suppliers
- Status

Implement supplier relationships, unit conversion, bulk import/export, duplicate validation, historical rate records and supplier-rate management.

### MODULE 4 — Menu Item Master (4 Pages)

6. Menu Item Category  
7. Menu Item Subcategory  
8. Kitchen Area  
9. Menu Item

Menu category fields:

- Name in supported languages
- Image
- Priority
- Main Course flag
- Status

Menu item fields:

- Multilingual name
- Description or slogan
- Category
- Subcategory
- Food type
- Tags
- Image
- Selling price
- Priority
- Kitchen area
- Default godown
- Default chef
- Outside agency eligibility
- Status

Recipe management:

- Base guest count
- Raw material
- Guest range
- Quantity
- Unit
- Rate
- Yield and wastage configuration
- Ingredient cost
- Recipe total cost
- Copy recipe
- Served-with menu item relationships
- Recipe version history

Support expandable recipe details and linked menus. Prevent circular served-with relationships.

### MODULE 5 — Order Master (6 Pages)

10. Meal Type  
11. Diet Type  
12. Event Type  
13. Labour Shift  
14. Godown  
15. Custom Package

Support:

- Meal names and default timings
- Dietary requirements
- Event classifications
- Labour shift start/end times
- Warehouse details
- Custom catering packages

Custom package features:

- Multilingual name
- Package price
- Veg or mixed-food restriction
- Category-wise number of permitted items
- Selected and optional dishes
- Multilingual notes
- Total items
- Status

### MODULE 6 — Inquiry Master (2 Pages)

16. Inquiry Analytics  
17. Inquiries

Implement:

- Public customer inquiry form
- Secure shareable inquiry links
- Link validity and revocation
- Customer details
- Event type
- Event date
- Venue
- Estimated guest count
- Meal requirements
- Budget and notes
- Inquiry reference number
- Submission date
- Inquiry status
- Inquiry follow-up history
- Conversion to confirmed booking
- Search and filtering
- Inquiry analytics
- Conversion rate

Public inquiry submission must be rate-limited and must not expose private company data.

### MODULE 7 — Order Execution (8 Pages)

18. Book Order  
19. Menu Preparation  
20. Menu Allocation  
21. Raw Material Allocation  
22. Labour/Other Management  
23. Dish Costing  
24. Order Booking Reports  
25. Non-Order PO

#### 18. Book Order

Create a multi-step booking wizard.

Required functionality:

- Customer selection
- Manager selection
- Chef selection
- Event type
- Meeting date
- Event start/end dates
- Venue and location
- Party plot details
- Multilingual addresses
- Reference
- Discount
- Notes
- Order status
- Bride and groom details where applicable
- Multiple meal entries
- Guest count per meal
- Meal date/time
- Price per person
- Counter and serving details
- Diet-specific requirements
- Save draft
- Save and proceed to menu preparation
- Copy existing order
- Order history
- Quotation, proforma invoice, and invoice references

Implement valid lifecycle transitions.

Suggested lifecycle:

Draft → Inquiry → Confirmed Without Menu → Confirmed → Preparation → Ready → In Progress → Completed

Allow cancellation under defined business rules. Maintain immutable status history and cancellation reasons.

#### 19. Menu Preparation

Support:

- Independent menus for each meal
- Category and subcategory filters
- Dish search
- Food type filtering
- Custom menu selection
- Package-based selection
- Dish quantity and rate
- Item notes
- Served-with dishes
- Live selected-menu summary
- Total item count
- Meal price
- Menu versioning
- Customer menu preview

#### 20. Menu Allocation

For each selected menu item, support:

- In-house cooking or outsourced preparation
- Chef assignment
- Outside agency assignment
- Kitchen and godown assignment
- Preparation date/time
- Applicable person count
- Place
- Notes
- Percentage-based guest adjustment
- Recipe version reference

Implement explicit synchronization actions for raw material and agency requirements.

Synchronization must be transactional and idempotent. Repeated synchronization must not generate duplicate allocations.

Preserve approved manual adjustments and provide a preview when recalculation will overwrite a value.

#### 21. Raw Material Allocation

Implement:

- Raw Material Wise view
- Menu Item Wise view
- Meal-wise allocation
- Category-wise grouping
- Supplier-wise allocation
- Godown-wise allocation
- Agency allocation
- Date/time allocation
- Automatically calculated ingredient requirements
- Manual adjustments with reasons
- General fixed materials
- Crockery and utensils
- Available stock where inventory is enabled
- Purchase requirements
- Allocation history

Prevent negative or invalid quantities.

#### 22. Labour and Other Management

Support:

- Chef and kitchen staff
- Serving staff
- Managers
- Outside agencies
- Labour categories
- Shifts
- Meal-wise assignments
- Required staff counts
- Actual assigned staff
- Hourly, shift-based, fixed, or approved per-person rates
- Agency quantities and rates
- Conflict detection
- Person-range-based staffing rules
- Labour and agency cost summaries

#### 23. Dish Costing

Calculate:

- Ingredient cost
- Outside agency cost
- Chef labour cost
- Serving labour cost
- General fixed costs
- Crockery costs
- Additional raw material costs
- Transportation
- Other approved charges
- Meal-wise total cost
- Cost per guest
- Total event cost
- Estimated selling amount
- Gross profit
- Margin percentage

Use decimal arithmetic, not floating-point arithmetic for currency.

Maintain historical rate snapshots and clearly distinguish estimates from finalized costs.

#### 24. Order Booking Reports

Implement printable reports, PDF exports, and relevant Excel exports using original templates.

Report types include:

- Customer menu
- Simple menu
- Premium menu
- Compact menu
- Image-based menu
- Bilingual menu
- Kitchen menu
- Manager menu
- Ground menu
- Menu with quantity
- Menu without quantity
- Raw material wise menu
- Menu item wise raw material
- Detailed raw material
- Total raw material with category
- Total raw material with price
- Total raw material without price
- Supplier-wise raw material
- Chef-wise raw material
- Time-wise raw material
- Labour report
- Labour assignment slip
- Chef assignment report
- Outside agency report
- Agency assignment slip
- General fixed material checklist
- Crockery with quantity
- Crockery without quantity
- Kitchen crockery list
- Wastage report
- Dish counting report
- Supplier details report
- Customer extra cost report
- Counter nameplate
- Table menu
- Standee menu
- Booking report
- Quotation
- Proforma invoice
- Invoice
- SOP document
- Agreement document
- Guest signature report
- Customer complaint / feedback report

Provide filters by order, meal, date, category, supplier, agency, manager, kitchen, and godown as applicable.

#### 25. Non-Order Purchase Orders

Support:

- Supplier
- Purchase date and time
- Material selection
- Quantity
- Unit price
- Line total
- Discount
- Taxable amount
- Tax
- Total amount
- Notes
- Approval status
- Receipt status
- Printable PO
- Purchase history

Only approved receipts may affect inventory. Implement atomic stock updates and prevent duplicate receipts.

### MODULE 8 — Reports (2 Pages)

26. Date Wise Reports  
27. All Data Reports

Support:

- Start and end date filters
- Order status filters
- Customer filters
- Manager filters
- Supplier filters
- Meal filters
- Menu categories
- Raw material categories
- Venue filters
- Detailed booking reports
- Consolidated material reports
- Menu catalog
- Recipe reports
- Person-wise material reports
- Package reports
- Invoice and proforma invoice reporting
- Authorized price visibility
- PDF and Excel exports

### MODULE 9 — Notes and Conditions (7 Pages)

28. Terms and Conditions  
29. General Fix Raw Material Notes  
30. Crockery Notes  
31. Order Booking Report Template Notes  
32. SOP  
33. Agreement  
34. Quotation and Invoice Notes

Implement reusable rich-text templates in Gujarati, Hindi, and English.

Support:

- Safe rich-text editing
- Formatting and lists
- Tables
- Template versioning
- Active/default template
- Order-specific overrides
- Preview
- PDF generation

Sanitize all HTML on the backend to prevent XSS.

### MODULE 10 — User Master (2 Pages)

35. User  
36. User Rights

Implement user management and two separate permission areas:

- Page Rights
- Report Rights

Use a permission matrix and backend authorization checks.

Prevent removal of the last active company administrator.

### MODULE 11 — Other Masters (8 Pages)

37. Unit  
38. Tax Master  
39. Web Template Master  
40. Shared URL Management  
41. Charges Master  
42. Person Ratio Master  
43. Tag Master  
44. Holiday Master

Unit master:

- Name
- Symbol
- Parent unit
- Conversion equivalent

Tax master:

- Tax name
- CGST percentage
- SGST percentage
- IGST percentage
- Effective date
- Active status

Shared URL management:

- Secure random link identifier
- Order reference
- Channel
- Created time
- Expiry time
- Last opened time
- Revocation status

Person ratio master:

- Range name
- From-person count
- To-person count
- Applicable person count
- Default flag
- Status

Prevent overlapping active ranges where they would create ambiguous calculations.

Holiday master:

- Name
- Date
- Holiday type
- Optional image
- Status

### MODULE 12 — Configuration (13 Pages)

45. Crockery Configuration  
46. Menu Item Price Configuration  
47. Change Raw Material Category  
48. Change Menu Item Category  
49. Change Menu Item Subcategory  
50. Allocate Chef Labour  
51. Allocate Outside Agency  
52. Allocate Supplier  
53. Bulk Raw Material Price Update  
54. Manage Raw Material  
55. Manage Menu Item Wise Raw Material  
56. Labour Configuration  
57. Outside Agency Configuration

Support:

- Guest-range-based crockery requirements
- Guest-range-based price adjustments
- Bulk material/category updates
- Ingredient replacement
- Bulk supplier-rate updates
- Category-wise supplier assignments
- Menu item-wise chef assignments
- Outside agency unit, rate, and quantity
- Person-range-based outside agency rules
- Labour configuration templates
- Default configuration selection
- Preview before applying bulk changes
- Transactional updates
- Audit logs
- Historical order protection

Allow admins to correct master records without silently changing previous finalized order calculations.

### MODULE 13 — Report Configuration (2 Pages)

58. Report Configuration  
59. Report Label Configuration

Support:

- Report category selection
- Report layout options
- Company logo
- Headers and footers
- Page sizes: A4, A5, A6 where appropriate
- Portrait/landscape
- Price visibility
- Custom field visibility
- Configurable report labels
- Gujarati, Hindi, English output
- Report preview
- Default report settings

## 8. Calculation Engine

Create an independent, deterministic, fully tested backend calculation engine.

### Raw Material Calculation

Use configurable:

- Recipe base person count
- Applicable guest count
- Guest ratio rules
- Guest-count ranges
- Recipe yield
- Wastage percentage
- Unit conversions
- Fixed ingredients
- Approved manual overrides

Proposed baseline formula:

Required quantity = Base recipe quantity × Applicable guests ÷ Base recipe guests

Apply yield, wastage, and rounding according to documented configuration rules.

Do not pretend that an unverified third-party calculation formula is exact.

Define and document deterministic precedence among recipe ranges, person ratio rules, default quantities, fixed materials, and manual overrides.

### Cost Calculation

Material cost = Converted required quantity × Applicable unit rate

Total event cost = Material cost + Labour cost + Agency cost + Crockery cost + Other costs

Cost per guest = Applicable total cost ÷ Applicable guest count

Implement category-level and meal-level aggregation without double counting.

### Billing Calculation

Meal subtotal = Guest count × Price per guest

Order subtotal = Sum of meal subtotals and additional charges

Calculate discounts, taxable base, taxes, payments and remaining balance using documented rules.

Implement bill-level and item-level tax configuration where required.

Support:

- Advance payments
- Partial payments
- Payment history
- Outstanding balance
- Payment receipts
- Refunds and cancellation adjustments
- Unique invoice numbering
- Financial audit history

Use decimal precision and explicit rounding rules.

## 9. Database Requirements

Design normalized Django models and migrations.

Include entities for:

- Company
- Company settings
- User
- Role
- Permissions
- Contacts and contact categories
- Raw materials and categories
- Units and conversions
- Suppliers and supplier rates
- Menu categories and subcategories
- Menu items
- Recipe versions
- Recipe ingredients
- Served-with dish relationships
- Kitchen areas
- Event and meal types
- Godowns
- Custom packages and package items
- Inquiries
- Inquiry links
- Orders
- Order meals
- Order menu items
- Menu allocations
- Raw material allocations
- Labour allocations
- Agency allocations
- Purchase orders and items
- Stock movements
- Person range rules
- Price range rules
- Cost snapshots
- Invoices and invoice items
- Payments
- Report templates
- Shared links
- Audit history

Use:

- Foreign keys
- Unique constraints
- Check constraints
- Database indexes
- Atomic transactions
- Timezone-aware timestamps
- Created-by and updated-by metadata
- Soft deletion or archival when historical references exist
- Appropriate concurrency protection

Document the ER diagram and relationships.

## 10. API Requirements

Implement REST APIs for all modules.

Requirements:

- Consistent API responses
- Serializer validation
- Pagination
- Search
- Ordering
- Filtering
- Error handling
- Authentication
- Object-level authorization
- Tenant isolation
- Idempotent synchronization operations
- Secure file uploads
- Bulk operation validation
- API documentation
- Consistent frontend TypeScript types

Use dedicated service-layer functions for complex calculations, order transitions, synchronization, procurement and invoicing.

## 11. UI/UX Requirements

Create an original, premium catering SaaS interface.

Design direction:

- Professional emerald, navy, and neutral palette with accessible contrast
- Modern sidebar and collapsible navigation
- Global search
- Dashboard KPI cards
- Revenue and booking charts
- Event calendar
- Responsive data tables
- Step-by-step booking wizard
- Sticky action bar
- Live price and cost summary
- Searchable dropdowns
- Clear form validation
- Empty states
- Skeleton loading
- Error states
- Success notifications
- Confirmation dialogs
- Dark mode
- Subtle, meaningful animations

Do not create an exact or visually indistinguishable copy of the reference application.

Design responsive experiences for desktop, tablet and mobile.

Use consistent reusable UI components across all modules.

## 12. Multilingual Requirements

Support:

- Gujarati
- Hindi
- English

Include:

- Translation dictionaries for UI
- Multilingual master data
- Unicode-compatible database fields
- Fonts supporting all three languages
- Multilingual reports and PDF output
- Language switcher
- Fallback language behaviour

Test actual Gujarati and Hindi rendering in generated PDFs.

## 13. Security Requirements

Implement:

- Secure password hashing
- JWT expiration and refresh security
- Role-based authorization
- Tenant isolation
- Input validation
- XSS protection
- CSRF protection where applicable
- Appropriate CORS settings
- Secure file validation
- Rate limiting
- Audit trails
- Secret management using environment variables
- Production DEBUG=False
- Secure HTTP headers
- Restricted database access
- Sensitive log sanitization

Do not include passwords, credentials, API keys, or production secrets in Git.

## 14. Testing Requirements

Create unit, integration, and end-to-end tests.

Test at minimum:

- Login and logout
- Invalid credentials
- User permissions
- Cross-company data isolation
- Master CRUD
- Duplicate validation
- Unit conversions
- Guest range calculation
- Recipe calculations
- Costing calculations
- Decimal rounding
- Order state transitions
- Multiple meals per order
- Package selection
- Menu allocation synchronization
- Duplicate synchronization prevention
- Manual override preservation
- Procurement and stock movement
- Tax and invoice calculations
- Concurrent updates
- Historical snapshot integrity
- Report data accuracy
- Gujarati/Hindi PDF rendering
- Responsive UI
- Invalid API requests

Test a complete synthetic business workflow:

Inquiry → Booking → Menu → Allocation → Raw Materials → Labour → Costing → Quotation → Invoice → Completed Order → Reports.

## 15. Development Execution Plan

Execute the project in phases.

Phase 0:
- Inspect workspace
- Record baseline
- Create safe development branch
- Prepare SRS, ER diagram, API plan and implementation checklist

Phase 1:
- Project setup
- Database
- Authentication
- Multi-tenancy
- Permissions

Phase 2:
- All master modules
- Shared UI components
- Unit conversions

Phase 3:
- Recipes
- Guest ranges
- Packages
- Configuration engine

Phase 4:
- Inquiries
- Booking
- Calendar
- Order lifecycle

Phase 5:
- Menu preparation
- Menu allocation
- Raw material synchronization
- Labour and agency management

Phase 6:
- Costing
- Procurement
- Inventory
- Billing and payments

Phase 7:
- Reports
- Multilingual templates
- PDF and Excel

Phase 8:
- UI polish
- Responsive layouts
- Accessibility
- Performance

Phase 9:
- Complete integration testing
- Security review
- Bug fixes
- Documentation
- Local production build

After every phase:

- Update the implementation checklist.
- Run relevant tests.
- Fix introduced regressions.
- Record concise results.
- Create a local Git checkpoint when appropriate.
- Continue to the next phase.

Do not silently skip requirements.

If context limits interrupt development, maintain a persistent PROJECT_STATUS.md containing completed work, remaining tasks, known issues, test commands, and exact next steps.

## 16. Final Acceptance Criteria

The project is complete only when:

- All 59 primary pages exist.
- All implemented pages use actual backend APIs.
- Database migrations run successfully.
- Core business workflows function end-to-end.
- Calculations are deterministic and tested.
- Permission and tenant-isolation tests pass.
- Reports contain correct real application data.
- UI works on desktop, tablet and mobile.
- No critical security issues remain known.
- Frontend lint, typecheck, and production build pass.
- Backend checks and automated tests pass.
- Fresh installation is documented and verified.
- No placeholder functionality remains.

Provide a final verification report containing:

- Implemented page inventory
- Requirement coverage
- Database migration results
- API coverage
- Test results
- Security findings
- Known limitations
- Local startup commands
- Deployment readiness checklist

Do not push to GitHub or deploy to production until explicitly authorized.

Start now with Phase 0. Continue systematically through implementation and testing. Prefer correct, maintainable, fully working software over fast but incomplete results.