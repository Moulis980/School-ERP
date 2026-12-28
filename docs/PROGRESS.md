# School ERP Implementation Progress

## Library desk, 28 December 2026

The [Library desk](CAMPUS.md#library-desk) now provides mobile and desktop navigation, searchable loans, titles and physical copies, and confirmed return and renewal actions. New issues still use the native Library Loan form. The existing loan controller enforces membership, due dates and fines.

## Campus implementation, 27 December 2026

The current implementation includes the academic core, attendance, fees and stationery plus the School Campus workspace, admissions, teaching, uniforms, transport, library, residence, asset checks, staff attendance and leave with optional Frappe HR integration, reports and portal actions. See [Campus setup and acceptance](CAMPUS.md) for configuration, limits and remaining site checks. The initial planning record below predates implementation.

## Historical planning baseline

**Last Updated**: 2026-12-05  
**Current Phase**: Phase 0 - Environment & Requirement Analysis  
**Overall Progress**: 5% (Documentation complete, implementation not started)

---

## Phase Completion Tracker

| Phase | Name | Status | Start Date | End Date | Completion |
|-------|------|--------|------------|----------|------------|
| 0 | Environment & Requirement Analysis | ✅ Complete | 2026-12-05 | 2026-12-05 | 100% |
| 1 | Application Foundation | ⏳ Pending | - | - | 0% |
| 2 | Academic Core | ⏳ Pending | - | - | 0% |
| 3 | Inventory Operations | ⏳ Pending | - | - | 0% |
| 4 | Financial Operations | ⏳ Pending | - | - | 0% |
| 5 | Campus Operations | ⏳ Pending | - | - | 0% |
| 6 | Portals & Automation | ⏳ Pending | - | - | 0% |
| 7 | Production Readiness | ⏳ Pending | - | - | 0% |

---

## Phase 0: Environment & Requirement Analysis - COMPLETE

### Tasks Completed

#### Environment Inspection
- [x] Frappe version: 16.56.0 (version-16)
- [x] ERPNext version: 16.62.0 (version-16)
- [x] Python version: 3.14
- [x] Site: `schoolerp.local` exists and accessible
- [x] Custom app `school` installed on site
- [x] Developer mode: Not explicitly enabled (to be enabled in Phase 1)
- [x] Frappe Education: NOT installed
- [x] Frappe HRMS: NOT installed
- [x] ERPNext Assets: INSTALLED (module available)
- [x] ERPNext Stock/Buying/Accounts: INSTALLED

#### Reference Project Analysis
- [x] Cloned reference repository: https://github.com/buildhub20-source/School-ERP
- [x] Analyzed Prisma schema (1932 lines, 50+ models)
- [x] Reviewed frontend architecture (Next.js 14, Tailwind, Lucide, Leaflet)
- [x] Studied dashboard layout with "Needs Attention Today" pattern
- [x] Reviewed navigation structure (7 groups, 50+ menu items)
- [x] Examined UI components (StatCard, DataTable, Modal, Toast, Charts)
- [x] Analyzed module-specific pages (Students, Attendance, Stationery, Uniforms, Fees, Transport, Library, Hostel, Assets, HR, Reports, Portals)

#### Documentation Created
- [x] `docs/PROJECT_REQUIREMENTS.md` - Complete requirements specification
- [x] `docs/ARCHITECTURE.md` - System architecture, frontend/backend structure, data flows
- [x] `docs/FIT_GAP_ANALYSIS.md` - Module-by-module ERPNext reuse vs custom
- [x] `docs/DATABASE_DESIGN.md` - 50+ DocType specifications with fields, constraints, permissions
- [x] `docs/API_DESIGN.md` - REST API + Whitelisted methods, response standards, client patterns
- [x] `docs/SECURITY.md` - Roles, permissions, data protection, audit, deployment security
- [x] `docs/IMPLEMENTATION_PLAN.md` - 21-week phased plan with deliverables
- [x] `docs/DEPLOYMENT.md` - Production deployment guide
- [x] `AGENTS.md` - Development conventions for coding agents

#### Key Decisions Documented
1. **Frappe Education NOT installed** → Build custom academic module in `school` app
2. **Frappe HRMS NOT installed** → Build minimal HR in `school` app
3. **ERPNext Assets INSTALLED** → Reuse fully, only custom frontend
4. **ERPNext Stock/Buying/Accounts INSTALLED** → Maximize reuse
5. **Same-origin architecture** → Frontend served at `/school` via Frappe
6. **Vue.js 3 + Vite + Tailwind** → Modern frontend stack

---

## Phase 1: Application Foundation - PENDING

### Backend Setup
- [ ] Enable developer mode on site
- [ ] Update `hooks.py` with core configuration
- [ ] Define custom roles and permissions
- [ ] Configure `website_route_rules` for `/school` SPA
- [ ] Add scheduler events stubs
- [ ] Create module directory structure
- [ ] Create base fixtures (roles, workflows, number series)

### Frontend Setup
- [ ] Initialize Vue.js 3 + TypeScript project with Vite
- [ ] Configure Tailwind CSS
- [ ] Set up Vue Router with route guards
- [ ] Set up Pinia for state management
- [ ] Configure Vite for Frappe asset pipeline (`/assets/school/`)
- [ ] Create core layout components (Sidebar, Navbar, SectionNav)
- [ ] Implement theme system (dark/light with persistence)
- [ ] Build authentication flow (login, logout, session check)
- [ ] Implement API client with CSRF handling
- [ ] Create reusable UI components (Button, Card, Table, Modal, Toast, etc.)
- [ ] Build dashboard skeleton with placeholder KPIs
- [ ] Verify build pipeline (`npm run build` → `bench build`)

### Integration
- [ ] Test frontend-backend communication
- [ ] Verify role-based layout switching
- [ ] Test permission guards on routes
- [ ] Configure `app_include_js/css` in hooks

---

## Phase 2: Academic Core - PENDING

### DocTypes to Create
- [ ] Academic Year (with Terms child table)
- [ ] School Class
- [ ] Section
- [ ] Guardian
- [ ] Student (with Student Guardian child table)
- [ ] Enrolment
- [ ] Student Attendance

### Backend APIs
- [ ] `school.api.students`: create_student, get_student_profile, promote_students, generate_id_cards, import_students
- [ ] `school.api.attendance`: get_attendance_sheet, bulk_mark_attendance, get_monthly_register, correct_attendance, get_attendance_stats

### Frontend Pages
- [ ] Student List (`/students`) - searchable, filterable, paginated
- [ ] Student Profile (`/students/:id`) - tabs for all modules
- [ ] Add Student Wizard (`/students/new`) - multi-step with guardians
- [ ] Attendance Marking (`/attendance/mark`) - class/section/date, P/A/L buttons
- [ ] Monthly Register (`/attendance/month`) - calendar view
- [ ] Promotion Tool (`/students/promotion`) - bulk promote with preview
- [ ] Import Students (`/students/import`) - template, CSV upload, validation

### Dashboard Integration
- [ ] Real KPIs: active students, new admissions
- [ ] "Needs Attention": unmarked attendance, low attendance alerts

### Tests
- [ ] Student creation with guardians
- [ ] Duplicate admission number prevention
- [ ] Attendance duplicate prevention
- [ ] Attendance correction audit trail

---

## Phase 3: Inventory Operations - PENDING

### Stationery Management
- [ ] DocTypes: Stationery Request, Stationery Kit, Stationery Budget, Stock Audit
- [ ] Workflows: Stationery Request (Draft→Pending→Approved→Issued)
- [ ] ERPNext integration: Item, Warehouse, Supplier, Material Request, PO, PR, Stock Entry
- [ ] APIs: create_request, approve_request, issue_stock, get_low_stock, create_purchase_order, issue_kit, conduct_audit
- [ ] Frontend: Dashboard, Items & Stock, Requests, Purchase Orders, Class Kits, Stock Audits, QR Scanner

### Uniform Management
- [ ] DocTypes: Uniform Item, Uniform Set, Student Uniform Size, Uniform Order, Uniform Exchange
- [ ] ERPNext integration: Item Variant (size), Sales Order, Delivery Note, Payment Entry
- [ ] APIs: get_size_stock_matrix, create_order, process_exchange, generate_preorder_demand
- [ ] Frontend: Size-wise Stock Matrix, Uniform Sets, Orders, Exchanges, Seasonal Planning, ID Cards

### Tests
- [ ] Stock issue validation
- [ ] Purchase workflow
- [ ] Uniform exchange/return

---

## Phase 4: Financial Operations - PENDING

### DocTypes
- [ ] Fee Head
- [ ] Fee Structure
- [ ] Student Fee
- [ ] Concession
- [ ] Refund
- [ ] Fee Adjustment
- [ ] Day Closing

### ERPNext Accounts Integration
- [ ] Chart of Accounts for fee income
- [ ] Customer auto-creation for students
- [ ] Sales Invoice generation from Student Fee
- [ ] Payment Entry with allocation
- [ ] Journal Entries for concessions/refunds

### APIs
- [ ] get_student_account, get_fee_dashboard, collect_fee, generate_fee_dues, apply_concession, process_refund, run_late_fee_job, get_defaulters, day_closing

### Frontend Pages
- [ ] Fee Dashboard (trends, pending, overdue, defaulters)
- [ ] Collect Fee (`/fees/collect`)
- [ ] Student Accounts (`/fees/accounts`)
- [ ] Payments & Receipts (`/fees/payments`)
- [ ] Defaulters (`/fees/defaulters`)
- [ ] Concessions (`/fees/concessions`)
- [ ] Refunds (`/fees/refunds`)
- [ ] Cash Book (`/fees/cashbook`)
- [ ] Fee Structure (`/fees/structure`)
- [ ] Export/Tally (`/fees/export`)

### Tests
- [ ] Fee calculation
- [ ] Payment posting
- [ ] Refund processing
- [ ] Concession application
- [ ] Late fee job idempotency

---

## Phase 5: Campus Operations - PENDING

### Transport Management
- [ ] DocTypes: Route, Route Stop, Transport Allocation, Transport Document, Maintenance Record, Fuel Log, Bus Trip, Trip Stop Event, Bus Location, Boarding Record
- [ ] ERPNext Vehicle/Driver integration
- [ ] GPS tracking with Leaflet maps
- [ ] Driver app: trip start/end, boarding (QR/manual)
- [ ] Parent bus tracking (real-time during trips)

### Library Management
- [ ] DocTypes: Library Category, Library Book, Library Copy, Library Loan, Library Settings
- [ ] APIs: issue_book, return_book, renew_loan, search_catalogue, get_overdue_loans
- [ ] Frontend: Catalogue, Issue/Return, Loans, Fine Management

### Hostel Management
- [ ] DocTypes: Hostel, Hostel Room, Hostel Allocation, Hostel Outpass, Hostel Roll Call, Mess Menu
- [ ] APIs: allocate_room, create_outpass, approve_outpass, mark_return, mark_roll_call, check_overdue_outpasses
- [ ] Frontend: Residents, Outpasses, Roll Call, Mess Menu

### Asset Management (Frontend only)
- [ ] Asset Register, Assignment, Maintenance, Verification, Warranty Alerts

### HR Management (Minimal)
- [ ] DocTypes: Staff Profile, Leave Type, Leave Allocation, Leave Request, Staff Attendance, Staff Document
- [ ] APIs: mark_staff_attendance, apply_leave, approve_leave
- [ ] Frontend: Staff Directory, Attendance Register, Leave Management

### Scheduled Jobs
- [ ] Transport document expiry check
- [ ] Hostel outpass monitoring (hourly)
- [ ] Library overdue notices
- [ ] Asset warranty expiry
- [ ] Staff document/probation alerts

### Tests
- [ ] Bus capacity validation
- [ ] Library availability check
- [ ] Hostel capacity validation
- [ ] Asset assignment

---

## Phase 6: Portals & Automation - PENDING

### Parent Portal
- [ ] Route: `/school/parent` (role-gated: `Parent`)
- [ ] Pages: Dashboard, Child Profile, Attendance, Fees, Uniform Orders, Circulars, Bus Tracking, Notifications
- [ ] User Permission: Student via Guardian.user

### Driver Portal
- [ ] Route: `/school/driver` (role-gated: `Driver`)
- [ ] Pages: Dashboard, Trip Management, Boarding Register, GPS Sharing, Emergency Contacts, Notifications
- [ ] User Permission: Vehicle/Route via Driver.user

### Notifications & Communication
- [ ] Circular/Event management with multi-channel send
- [ ] SMS/WhatsApp webhook integration (configurable)
- [ ] Web Push notifications (VAPID)
- [ ] All 9 scheduled jobs implemented & idempotent
- [ ] Automation Settings DocType

### Reports & Analytics
- [ ] 10+ Query Reports (Enrolment, Attendance, Fee Collection, Outstanding, Stock, Transport, Library, Hostel, Asset, Staff)
- [ ] 4 Script Reports (Fee Ageing, Promotion Preview, Route Optimization, Budget vs Actual)
- [ ] Report viewer with filters, charts, Excel/PDF export

---

## Phase 7: Production Readiness - PENDING

### Security Testing
- [ ] Penetration testing (OWASP Top 10)
- [ ] Role permission matrix verification
- [ ] User permission isolation (Parent/Driver)
- [ ] CSRF protection verification
- [ ] SQL injection testing
- [ ] Rate limiting verification
- [ ] File upload security testing
- [ ] Session security
- [ ] Audit log completeness

### Permission Testing
- [ ] Automated tests for each role's DocType access
- [ ] Parent data isolation tests
- [ ] Driver data isolation tests
- [ ] Teacher class isolation tests
- [ ] Field-level permission tests (medical notes, ID proofs)

### Performance Optimization
- [ ] Database indexes on all filter fields
- [ ] Dashboard API < 500ms
- [ ] List view pagination & query optimization
- [ ] Redis caching for KPIs, settings, permissions
- [ ] Background jobs for long operations
- [ ] Frontend code splitting & lazy loading

### Testing
- [ ] Backend test coverage > 80% for critical paths
- [ ] Frontend tests: navigation, responsive, theme, forms, errors
- [ ] Database integrity tests
- [ ] Backup/restore verified

### Documentation
- [ ] Deployment documentation complete
- [ ] API documentation
- [ ] User manuals (Parent, Teacher, Admin, Driver)
- [ ] Progress log updated

---

## Known Issues & Blockers

| Issue | Impact | Status | Resolution |
|-------|--------|--------|------------|
| Frappe Education not installed | High - Academic core must be custom | Documented | Build custom in Phase 2 |
| HRMS not installed | Medium - HR must be custom | Documented | Build minimal HR in Phase 5 |
| Developer mode not enabled | Low - Enable in Phase 1 | Planned | `bench --site schoolerp.local set-config developer_mode 1` |
| Need to verify license of reference repo | Legal | Pending | Check before reusing any code/assets |

---

## Next Actions (Priority Order)

1. **Enable developer mode** on `schoolerp.local`
2. **Update `hooks.py`** with core configuration for Phase 1
3. **Create module directory structure** in `school` app
4. **Initialize Vue.js frontend** project
4. **Configure Vite** for Frappe asset pipeline
5. **Build core layout components** (Sidebar, Navbar, SectionNav)
6. **Implement authentication flow**
7. **Create dashboard skeleton**

---

## Metrics

| Metric | Target | Current |
|--------|--------|---------|
| DocTypes Designed | 50+ | 50 (in DATABASE_DESIGN.md) |
| API Endpoints Designed | 50+ | 50+ (in API_DESIGN.md) |
| Roles Defined | 11 | 11 (in SECURITY.md) |
| Scheduled Jobs Designed | 9 | 9 (in IMPLEMENTATION_PLAN.md) |
| Reports Designed | 14 | 14 (in IMPLEMENTATION_PLAN.md) |
| Documentation Files | 10 | 10 |
| Test Cases Planned | 50+ | 20+ (in IMPLEMENTATION_PLAN.md) |

---

*This progress log is updated at the end of each phase. See `AGENTS.md` for development conventions.*