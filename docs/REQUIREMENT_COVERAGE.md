# Requirement Coverage Matrix — 59 Primary Pages

Legend: `PASS` (implemented & verified) · `PARTIAL` (works with documented scope limit) · `BLOCKED` (host dependency) · `FIXED` (repaired during this audit)

| # | Primary Page | Route | Resource | Status | Audit Notes |
|---|---|---|---|---|---|
| 1 | Dashboard | `/dashboard` | `dashboard` | PASS (FIXED) | Added `pending_menus` KPI link; calendar, metrics, charts, filters, print |
| 2 | Contact categories | `/contact-categories` | `contactcategory` | PASS | Scoped CRUD, multilingual names, kind choices, search/sort/pagination |
| 3 | Contacts | `/contacts` | `contact` | PASS | Unique mobile constraint, Excel import/export, booking link |
| 4 | Material categories | `/material-categories` | `materialcategory` | PASS | Food/Grocery/Veg/Fruits/Dairy/Disposables/Crockery/Utensils/Other |
| 5 | Raw materials | `/raw-materials` | `material` | PASS (FIXED) | Batched stock query (no N+1); export masks `rate` without `cost` right |
| 6 | Menu categories | `/menu-categories` | `menucategory` | PASS | Image upload (validated/re-encoded), `main_course` flag, CRUD |
| 7 | Menu subcategories | `/menu-subcategories` | `subcategory` | PASS | Linked to parent `MenuCategory` |
| 8 | Kitchen areas | `/kitchen-areas` | `kitchen` | PASS | CRUD, notes, allocation lookup |
| 9 | Menu items | `/menu-items` | `dish` | PASS | Food type, tags, served-with cycle check, subcategory validation, outsource flag |
| 10 | Meal types | `/meal-types` | `mealtype` | PASS | Start/end times, multilingual names |
| 11 | Diet types | `/diet-types` | `diet` | PASS | CRUD, multilingual names, notes |
| 12 | Event types | `/event-types` | `eventtype` | PASS | CRUD, multilingual names |
| 13 | Labour shifts | `/labour-shifts` | `shift` | PASS | Overnight shift conflict validation |
| 14 | Godowns | `/godowns` | `godown` | PASS | CRUD, allocation lookup |
| 15 | Custom packages | `/custom-packages` | `package` | PASS | Item limits, vegetarian enforcement, package pricing |
| 16 | Inquiry analytics | `/inquiry-analytics` | `inquiry` | PASS | Status funnel counts & conversion % |
| 17 | Inquiries | `/inquiries` | `inquiry` | PASS | Follow-ups, public link shortcut, conversion to booking |
| 18 | Bookings | `/bookings` | `order` | PASS (FIXED) | Multi-meal wizard, fixed `preview` zero-extras line, copy/cancel/lifecycle |
| 19 | Menu preparation | `/menu-preparation` | `selection` | PASS (FIXED) | Meal tabs, filters, quick-add error handling, history snapshot |
| 20 | Menu allocation | `/menu-allocation` | `selection` | PASS | In-house vs outsourced, chef/agency/kitchen/godown/timing/recipe |
| 21 | Material allocation | `/material-allocation` | `requirement` | PASS (FIXED) | Idempotent sync, stale-preview check, Crockery `SupplierRate`, fixed `adjust` release & clear |
| 22 | Labour & agencies | `/labour-agencies` | `staffing` | PASS | Rule application, overnight conflict checks, approval gating |
| 23 | Dish costing | `/dish-costing` | `cost` | PASS | Verified decimal math (ingredient/wastage/yield/staffing/tax/discount/margin) |
| 24 | Booking reports | `/booking-reports` | `reports` | PASS (FIXED) | 50 selectors preview, Excel, and PDF (`en`/`hi`/`gu`) verified on Windows via Chromium fallback & Linux via WeasyPrint |
| 25 | Purchase orders | `/purchase-orders` | `purchase` | PASS (FIXED) | Approve/receive, duplicate receipt blocked; PO report Total row cleaned |
| 26 | Date-wise reports | `/date-wise-reports` | `reports` | PASS (FIXED) | Expanded date/entity filters; preview, Excel & PDF verified |
| 27 | All data reports | `/all-data-reports` | `reports` | PASS (FIXED) | Full selector access; preview, Excel & PDF verified |
| 28 | Terms & conditions | `/terms-conditions` | `template` | PASS | Sanitized rich text (`nh3`), en/hi/gu, default flag |
| 29 | Fixed material notes | `/fixed-material-notes` | `template` | PASS | Scoped template group `Fixed` |
| 30 | Crockery notes | `/crockery-notes` | `template` | PASS | Scoped template group `Crockery` |
| 31 | Booking report notes | `/booking-report-notes` | `template` | PASS | Scoped template group `Booking` |
| 32 | SOP | `/sop` | `template` | PASS | Scoped template group `SOP` |
| 33 | Agreement | `/agreement` | `template` | PASS | Scoped template group `Agreement` |
| 34 | Billing notes | `/billing-notes` | `template` | PASS | Scoped template group `Billing` |
| 35 | Users | `/users` | `account` | PASS (FIXED) | Admin-only, password validation, active-admin guard, fixed `Account.__str__()` |
| 36 | User rights | `/user-rights` | `role` | PASS | Granular page & report permission matrix, protected admin role |
| 37 | Units | `/units` | `unit` | PASS | Hierarchical conversion, cycle & used-unit mutation guards |
| 38 | Tax master | `/tax-master` | `tax` | PASS | CGST/SGST/IGST, effective-date check |
| 39 | Web templates | `/web-templates` | `template` | PASS | Scoped template group `Web` |
| 40 | Shared links | `/shared-links` | `link` | PASS | Expiring token, revoke, read-only menu vs inquiry intake |
| 41 | Charges | `/charges` | `charge` | PASS | Extra charge catalog |
| 42 | Person ratios | `/person-ratios` | `ratio` | PASS | Inclusive guest range, single default, overlap guard |
| 43 | Tags | `/tags` | `tag` | PASS | CRUD, M2M lookup |
| 44 | Holidays | `/holidays` | `holiday` | PASS | CRUD, date, image |
| 45 | Crockery configuration | `/crockery-configuration` | `crockery` | PASS (FIXED) | Range matching + dated `SupplierRate` lookup |
| 46 | Menu pricing | `/menu-pricing` | `price` | PASS (FIXED) | `select()` now honors `default=True` rule |
| 47 | Change material category | `/change-material-category` | `material` | PASS | Batch preview & stale-revision apply |
| 48 | Change menu category | `/change-menu-category` | `dish` | PASS (FIXED) | Auto-clears incompatible `subcategory` & shows in preview |
| 49 | Change subcategory | `/change-subcategory` | `dish` | PASS | Batch preview & apply |
| 50 | Assign chefs | `/assign-chefs` | `dish` | PASS | Batch preview & apply |
| 51 | Assign agencies | `/assign-agencies` | `agencyrule` | PASS (FIXED) | Added `bulk[51]="agency"` + backend `agencyrule` bulk action |
| 52 | Assign suppliers | `/assign-suppliers` | `material` | PASS | Batch preview & apply |
| 53 | Update material rates | `/update-material-rates` | `material` | PASS (FIXED) | Base update or dated `SupplierRate` mode; improved preview label |
| 54 | Manage raw materials | `/manage-raw-materials` | `material` | PASS | Batch unit update (protected if used) |
| 55 | Replace ingredients | `/replace-ingredients` | `ingredient` | PASS | Creates new `Recipe` version preserving history |
| 56 | Labour configuration | `/labour-configuration` | `labourrule` | PASS | Range + single default per `(kind, shift)` |
| 57 | Agency configuration | `/agency-configuration` | `agencyrule` | PASS | Range + single default per `(agency, dish)` |
| 58 | Report configuration | `/report-configuration` | `layout` | PASS | Page size, orientation, header/footer, price toggle, hidden fields |
| 59 | Report labels | `/report-labels` | `label` | PASS | Multilingual field label overrides |

Supporting routes (60–76): Recipes, Ingredients, Package items, Supplier rates, Follow-ups, Meals, Purchase lines, Stock receipts, Invoices & quotes, Payments, Audit history, Profile, Company, Event calendar, Menu history, Cost history, Document items — all implemented and audited.

