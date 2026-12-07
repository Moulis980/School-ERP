# School ERP Implementation Plan

## Phase Overview

| Phase | Focus | Duration | Key Deliverables |
|-------|-------|----------|------------------|
| **Phase 0** | Environment & Analysis | 1 week | Documentation, fit-gap, architecture |
| **Phase 1** | Application Foundation | 2 weeks | Vue.js frontend, auth, layout, dashboard skeleton |
| **Phase 2** | Academic Core | 3 weeks | Student, Guardian, Class, Attendance, Promotion |
| **Phase 3** | Inventory Operations | 3 weeks | Stationery, Uniforms, Purchase integration |
| **Phase 4** | Financial Operations | 3 weeks | Fees, Payments, Concessions, Accounting |
| **Phase 5** | Campus Operations | 4 weeks | Transport, Library, Hostel, Assets, HR |
| **Phase 6** | Portals & Automation | 3 weeks | Parent/Driver portals, Notifications, Scheduled jobs, Reports |
| **Phase 7** | Production Readiness | 2 weeks | Security, Performance, Testing, Deployment docs |

**Total Estimated**: 21 weeks (~5 months)

---

## Phase 0: Environment & Requirement Analysis ✓ COMPLETE

### Completed Tasks
- [x] Inspect bench environment (Frappe 16.56.0, ERPNext 16.62.0, Python 3.14)
- [x] Verify `school` app installed on `schoolerp.local`
- [x] Analyze reference repository (Prisma schema, Next.js frontend, modules)
- [x] Create project documentation:
  - [x] `docs/PROJECT_REQUIREMENTS.md`
  - [x] `docs/ARCHITECTURE.md`
  - [x] `docs/FIT_GAP_ANALYSIS.md`
  - [x] `docs/DATABASE_DESIGN.md`
  - [x] `docs/API_DESIGN.md`
  - [x] `docs/SECURITY.md`
- [x] Identify reusable ERPNext features vs custom development
- [x] Design DocType architecture (50+ DocTypes)
- [x] Plan frontend/backend folder structure

### Decisions Made
1. **Frappe Education NOT installed** → Build custom academic module
2. **Frappe HRMS NOT installed** → Build minimal HR in `school` app
3. **ERPNext Assets INSTALLED** → Reuse fully, only custom frontend
4. **ERPNext Stock/Buying/Accounts INSTALLED** → Maximize reuse
5. **Same-origin architecture** → Frontend served at `/school` via Frappe
6. **Vue.js 3 + Vite + Tailwind** → Modern frontend stack

---

## Phase 1: Application Foundation (Week 1-2)

### Backend Setup

#### 1.1 Enable Developer Mode & Configure App
```bash
bench --site schoolerp.local set-config developer_mode 1
bench --site schoolerp.local reinstall --app school  # Ensure clean state
```

#### 1.2 Update `hooks.py` with Core Configuration
- Add `app_include_js`, `app_include_css` for frontend assets
- Configure `website_route_rules` for `/school` SPA routing
- Define custom roles, permissions
- Add scheduler events stubs
- Add notification config
- Add `extend_website_page_controller` for SPA fallback

#### 1.3 Create Module Structure
```bash
# Create Python module directories
mkdir -p school/{api,doctype,utils,tasks,workflows,reports,notifications,fixtures}
mkdir -p school/doctype/{student,guardian,academic_year,school_class,section,enrolment,student_attendance}
mkdir -p school/doctype/{stationery_request,stationery_kit,stationery_budget,stock_audit}
mkdir -p school/doctype/{uniform_item,uniform_set,student_uniform_size,uniform_order,uniform_exchange}
mkdir -p school/doctype/{fee_head,fee_structure,student_fee,concession,refund,fee_adjustment,day_closing}
mkdir -p school/doctype/{route,transport_allocation,transport_document,maintenance_record,fuel_log,bus_trip,boarding_record,bus_location}
mkdir -p school/doctype/{library_book,library_category,library_copy,library_loan,library_settings}
mkdir -p school/doctype/{hostel,hostel_room,hostel_allocation,hostel_outpass,hostel_roll_call,mess_menu}
mkdir -p school/doctype/{staff_profile,leave_type,leave_allocation,leave_request,staff_attendance,staff_document}
mkdir -p school/doctype,{circular,school_event,school_audit_log,asset_verification}
```

#### 1.4 Create Base Fixtures
- Custom Roles (`role.json`)
- Custom DocTypes (via `bench export-fixtures` after creation)
- Property Setters for standard ERPNext DocTypes (Item, Vehicle, Driver)
- Workflows (Stationery Request, Concession, Refund, Leave Request, Outpass)
- Number Series

### Frontend Setup

#### 1.5 Initialize Vue.js 3 Project
```bash
cd apps/school
npm create vite@latest frontend -- --template vue-ts
cd frontend
npm install
npm install vue-router@4 pinia @vueuse/core
npm install -D tailwindcss postcss autoprefixer
npx tailwindcss init -p
npm install lucide-vue-next chart.js vue-chartjs leaflet @types/leaflet
npm install frappe-ui  # If compatible, else use custom components
```

#### 1.6 Configure Vite for Frappe Integration
```javascript
// vite.config.ts
export default defineConfig({
  plugins: [vue()],
  base: '/assets/school/',
  build: {
    outDir: '../public',
    manifest: true,
    rollupOptions: {
      input: 'src/main.ts',
      output: {
        entryFileNames: 'js/[name]-[hash].js',
        chunkFileNames: 'js/[name]-[hash].js',
        assetFileNames: 'css/[name]-[hash].[ext]'
      }
    }
  },
  server: {
    port: 3000,
    proxy: {
      '/api': 'http://localhost:8000',
      '/assets': 'http://localhost:8000'
    }
  }
})
```

#### 1.7 Create Frontend Structure
```
frontend/src/
├── main.ts                 # App entry, Pinia, Router
├── App.vue                 # Root component
├── router/
│   ├── index.ts           # Router config
│   ├── guards.ts          # Auth/permission guards
│   └── routes/            # Route modules
├── layouts/
│   ├── MainLayout.vue     # Staff layout (sidebar + navbar)
│   ├── PortalLayout.vue   # Parent/Driver layout
│   └── AuthLayout.vue     # Login page
├── components/
│   ├── ui/                # Button, Input, Card, Table, Modal, Toast, Badge, Avatar
│   ├── layout/            # Sidebar, Navbar, SectionNav, ThemeToggle
│   ├── charts/            # BarChart, LineChart, PieChart, StatCard, StatStrip
│   ├── tables/            # DataTable, Column, Pagination
│   ├── forms/             # FormField, Select, DatePicker, FileUpload
│   └── feedback/          # Toast, ConfirmDialog, LoadingSkeleton
├── composables/
│   ├── useAuth.ts         # Auth state, login, logout
│   ├── useApi.ts          # API client with CSRF
│   ├── usePermissions.ts  # Permission checks
│   └── useTheme.ts        # Dark/light theme
├── services/
│   ├── api.ts             # Base Frappe API client
│   ├── dashboard.ts
│   ├── students.ts
│   └── ... (per module)
├── stores/
│   ├── auth.ts            # User, roles, permissions
│   ├── ui.ts              # Sidebar open, toasts, loading
│   └── theme.ts
├── views/
│   ├── dashboard/
│   ├── students/
│   ├── login/
│   └── ...
├── styles/
│   ├── main.css           # Tailwind imports
│   └── variables.css      # CSS custom properties
└── utils/
    ├── format.ts          # money, number, date formatting
    └── validation.ts
```

#### 1.8 Implement Core Layout Components
- **Sidebar**: Collapsible, grouped nav (Overview, Operations, People, Campus, Insights, Communication, Administration)
- **Navbar**: Global search, theme toggle, notification bell, user menu, branch switcher
- **SectionNav**: Module-specific tabs (shown below navbar when module has children)
- **Theme System**: CSS variables + localStorage persistence + system preference detection
- **Responsive**: Mobile drawer, tablet/desktop sidebar

#### 1.9 Integrate Frontend with Frappe
```python
# hooks.py
website_route_rules = [
    {"from_route": "/school", "to_route": "school/index.html"},
    {"from_route": "/school/<path:path>", "to_route": "school/index.html"}
]

app_include_js = "/assets/school/js/app.js"
app_include_css = "/assets/school/css/app.css"
```

```bash
# Build and test
cd apps/school/frontend
npm run build
bench build --app school
bench --site schoolerp.local enable-scheduler
```

#### 1.10 Authentication & Permission System
- Login page at `/school/login` (redirects to `/school` after auth)
- `useAuth` composable: `login()`, `logout()`, `getUser()`, `hasPermission()`
- Route guards: `requiresAuth`, `requiresPermission("students.manage")`
- Role-based layout switching (MainLayout vs PortalLayout)
- User menu: Profile, Settings, Switch Branch (if multi-branch), Logout

### Phase 1 Deliverables
- [ ] Developer mode enabled
- [ ] `hooks.py` fully configured
- [ ] All module directories created
- [ ] Base fixtures committed
- [ ] Vue.js project initialized with TypeScript
- [ ] Vite configured for Frappe asset pipeline
- [ ] Core layout components (Sidebar, Navbar, SectionNav)
- [ ] Theme system (dark/light)
- [ ] Authentication flow (login, logout, session check)
- [ ] Permission guards on routes
- [ ] API client with CSRF handling
- [ ] Dashboard skeleton with placeholder KPIs
- [ ] Build pipeline working (`npm run build` → `bench build`)

---

## Phase 2: Academic Core (Week 3-5)

### 2.1 DocTypes: Academic Year & Terms
- `Academic Year` with child table `Academic Year Term`
- Validation: Only one current year, terms within year dates
- API: `get_current_year()`, `get_terms(year)`

### 2.2 DocTypes: School Class & Section
- `School Class` (grade level, name)
- `Section` (class link, name, class_teacher, max_students)
- User Permission: Teacher → own section

### 2.3 DocTypes: Guardian & Student
- `Guardian` (contact info, user link for portal)
- `Student` (admission_no, guardians via child table, class, section, status)
- `Student Guardian` child table (relation, is_primary)
- Naming Series: `STU-.YYYY.-`
- Unique constraints: admission_no, (class, section, roll_no)

### 2.4 DocTypes: Enrolment
- Historical record per academic year
- Auto-created on admission, promotion, transfer
- Fields: student, academic_year, class, section, outcome

### 2.5 DocTypes: Student Attendance
- Daily marking per student per section
- Status: Present, Absent, Leave, Late, Half Day
- Unique: (student, date) — prevents duplicates
- Marked by teacher (validated via class_teacher)

### 2.6 Backend APIs
```
school.api.students
  - create_student()
  - get_student_profile()
  - promote_students()
  - generate_id_cards()
  - import_students()  # CSV/Excel

school.api.attendance
  - get_attendance_sheet(class, section, date)
  - bulk_mark_attendance(records[])
  - get_monthly_register(class, section, month, year)
  - correct_attendance()
  - get_attendance_stats()
```

### 2.7 Frontend Pages
- **Student List** (`/students`): Searchable, filterable table with pagination
- **Student Profile** (`/students/:id`): Tabs - Info, Guardians, Attendance, Fees, Transport, Library, Hostel
- **Add Student Wizard** (`/students/new`): Multi-step form with guardian section
- **Attendance Marking** (`/attendance/mark`): Class/section selector, date, student grid with P/A/L buttons
- **Monthly Register** (`/attendance/month`): Calendar view with color-coded status
- **Promotion Tool** (`/students/promotion`): Bulk promote with preview
- **Import Students** (`/students/import`): Template download, CSV upload, validation preview

### 2.8 Dashboard Integration
- Real KPIs: Total active students, new admissions this month
- "Needs Attention": Unmarked attendance sections, low attendance students

### Phase 2 Deliverables
- [ ] Academic Year, Class, Section DocTypes with migrations
- [ ] Guardian, Student, Enrolment, Student Attendance DocTypes
- [ ] All backend APIs with validation & permissions
- [ ] Student list, profile, add wizard pages
- [ ] Attendance marking, monthly register, correction
- [ ] Promotion tool with bulk operations
- [ ] CSV/Excel import with validation
- [ ] ID card generation (print format)
- [ ] Unit tests for student creation, attendance duplicate prevention

---

## Phase 3: Inventory Operations (Week 6-8)

### 3.1 Stationery Management
**Custom DocTypes**:
- `Stationery Request` (extends Material Request workflow)
- `Stationery Kit` (class kits with items)
- `Stationery Budget` (yearly per class/dept)
- `Stock Audit` (physical verification)

**ERPNext Standard Used**:
- `Item` (stationery items, is_stock_item=1)
- `Warehouse` (Main Store, Class Stores)
- `Supplier`
- `Material Request` (teacher requests)
- `Purchase Order/Receipt` (procurement)
- `Stock Entry` (issue, return, audit adjustment)

**Workflows**: Stationery Request (Draft→Pending→Approved→Issued)

**APIs**:
- `create_request()`, `approve_request()`, `issue_stock()`
- `get_low_stock()`, `create_purchase_order()`
- `issue_kit()`, `conduct_audit()`

**Frontend**:
- Stationery Dashboard (stock value, low stock, pending requests)
- Items & Stock (searchable table with real-time Bin qty)
- Requests (teacher view: create, track; store view: approve, issue)
- Purchase Orders (create from low stock, receive)
- Class Kits (define, issue to sections)
- Stock Audits (create, count, adjust)
- QR Scanner component for issue/return

### 3.2 Uniform Management
**Custom DocTypes**:
- `Uniform Item` (links to Item, category, gender)
- `Uniform Set` (class/gender + items)
- `Student Uniform Size` (student + item + size)
- `Uniform Order` (student, lines, status, Sales Order link)
- `Uniform Exchange` (exchange/return tracking)

**ERPNext Standard Used**:
- `Item` + `Item Variant` (size attribute)
- `Warehouse` (Uniform Store)
- `Sales Order` (parent orders)
- `Delivery Note` / `Stock Entry` (delivery)
- `Payment Entry` (collection)

**APIs**:
- `get_size_stock_matrix(class, gender)`
- `create_order()`, `process_exchange()`
- `generate_preorder_demand()`

**Frontend**:
- Size-wise Stock Matrix (grid: item × size × qty)
- Uniform Sets (define per class/gender)
- Orders (counter + parent pre-order)
- Exchanges/Returns workflow
- Seasonal Purchase Planning (demand vs stock)
- ID Cards (print format with QR)

### Phase 3 Deliverables
- [ ] Stationery Request, Kit, Budget, Audit DocTypes
- [ ] Uniform Item, Set, Size Profile, Order, Exchange DocTypes
- [ ] Workflows for Stationery Request, Uniform Order
- [ ] ERPNext Item/Warehouse/Supplier configured for stationery/uniforms
- [ ] Purchase integration (PO → PR → Stock Entry)
- [ ] Stock integration (Issue → Stock Entry → Bin update)
- [ ] Stationery dashboard & all UI pages
- [ ] Uniform dashboard & all UI pages
- [ ] QR/Barcode scanner for stock movements
- [ ] Unit tests for stock issue validation, purchase workflow

---

## Phase 4: Financial Operations (Week 9-11)

### 4.1 Fee Management DocTypes
- `Fee Head` (maps to Income Account)
- `Fee Structure` (class/term/head/amount/due_date/instalments)
- `Student Fee` (individual ledger, links to Sales Invoice)
- `Concession` (workflow: Request→Approve, applies to Student Fee)
- `Refund` (workflow: Request→Approve→Process)
- `Fee Adjustment` (manual +/- on Student Fee)
- `Day Closing` (daily cash reconciliation)

### 4.2 ERPNext Accounts Integration
- **Chart of Accounts**: Configure Fee Income accounts per Fee Head
- **Customer**: Auto-create per Student (or per Guardian)
- **Sales Invoice**: Auto-generate from Student Fee (Draft → Submit on payment)
- **Payment Entry**: Fee collection → allocates to Sales Invoice
- **Journal Entry**: Concessions, Refunds, Write-offs
- **Payment Terms Template**: For instalment-based fees
- **Mode of Payment**: Cash, UPI, Card, Cheque, Bank Transfer

### 4.3 APIs
```
school.api.fees
  - get_student_account(student)
  - get_fee_dashboard()
  - collect_fee(data)           # Creates Payment Entry + allocations
  - generate_fee_dues(year, term, classes)
  - apply_concession(concession_no)
  - process_refund(refund_no)
  - run_late_fee_job()          # Scheduled
  - get_defaulters()
  - get_collection_report(filters)
  - day_closing(data)
```

### 4.4 Frontend Pages
- **Fee Dashboard**: Collection trends, pending, overdue, defaulters
- **Collect Fee** (`/fees/collect`): Student search, fee lines, payment modes, print receipt
- **Student Accounts** (`/fees/accounts`): Per-student ledger with status badges
- **Payments & Receipts** (`/fees/payments`): Searchable payment history, reprint receipt
- **Defaulters** (`/fees/defaulters`): Filterable list with contact info
- **Concessions** (`/fees/concessions`): Request → Approve workflow
- **Refunds** (`/fees/refunds`): Request → Approve → Process
- **Cash Book** (`/fees/cashbook`): Day closing, mode-wise totals
- **Fee Structure** (`/fees/structure`): Class/term/head matrix editor
- **Export/Tally** (`/fees/export`): Tally-compatible export

### Phase 4 Deliverables
- [ ] All Fee DocTypes with proper accounting links
- [ ] Chart of Accounts configured for school fees
- [ ] Customer auto-creation for students/guardians
- [ ] Sales Invoice generation from Student Fee
- [ ] Payment Entry integration with allocation
- [ ] Concession/Refund workflows with accounting impact
- [ ] Late fee scheduled job (idempotent)
- [ ] Day closing reconciliation
- [ ] All frontend pages with real data
- [ ] Fee receipt print format (with QR verification)
- [ ] Unit tests: fee calculation, payment posting, refund, concession

---

## Phase 5: Campus Operations (Week 12-15)

### 5.1 Transport Management
**Custom DocTypes**:
- `Route` + `Route Stop` (with GPS lat/lng)
- `Transport Allocation` (student + bus + route + stop + year)
- `Transport Document` (Insurance, Fitness, Permit, Pollution, License)
- `Maintenance Record` (service, repair, tyres)
- `Fuel Log`
- `Bus Trip` (Pickup/Drop, driver, start/end time)
- `Trip Stop Event` (stop arrival notifications)
- `Bus Location` (GPS tracking history)
- `Boarding Record` (student board/alight per trip)

**ERPNext Standard Used**:
- `Vehicle` (bus master: reg_no, capacity, driver link)
- `Driver` (driver/attendant master: license, phone, user link)

**APIs**:
- `allocate_students()` with capacity validation
- `start_trip()`, `end_trip()`
- `record_boarding()` (driver app)
- `get_live_locations()` (parent view with trip filter)
- `get_route_map()` (Leaflet GeoJSON)
- `check_document_expiry()` (scheduled)

**Frontend**:
- Transport Dashboard (buses, routes, occupancy, alerts)
- Buses (CRUD, documents, maintenance, fuel)
- Routes & Stops (map editor with Leaflet)
- Student Allocation (drag-drop or bulk assign)
- Driver/Attendant management
- Live Tracking (parent + admin view)
- Boarding Attendance (driver app: big buttons, QR scan)
- Document Expiry Calendar

### 5.2 Library Management
**Custom DocTypes**:
- `Library Category` (hierarchy)
- `Library Book` (title, author, ISBN, category)
- `Library Copy` (accession_no unique, status, location, condition)
- `Library Loan` (copy + student/staff, dates, fine, renewals)
- `Library Settings` (singleton config)

**APIs**:
- `issue_book()`, `return_book()`, `renew_loan()`
- `search_catalogue()`, `get_overdue_loans()`
- `calculate_fine()` (scheduled job)

**Frontend**:
- Library Dashboard (available, issued, overdue)
- Catalogue (search, filter, availability)
- Issue Book (scan accession, select student, set due date)
- Return Book (scan, condition, auto-fine)
- Loans (filter: current, overdue, returned)
- Fine Management (waive, collect via Fee)

### 5.3 Hostel Management
**Custom DocTypes**:
- `Hostel` (name, type, warden, fee_per_term)
- `Hostel Room` (hostel, room_no, capacity, fee_override)
- `Hostel Allocation` (student, room, bed, year, mess_opted)
- `Hostel Outpass` (workflow: Requested→Approved→Out→Returned)
- `Hostel Roll Call` (nightly attendance)
- `Mess Menu` (date, meal, items)

**APIs**:
- `allocate_room()` with capacity check
- `create_outpass()`, `approve_outpass()`, `mark_return()`
- `mark_roll_call()`, `check_overdue_outpasses()` (hourly job)

**Frontend**:
- Hostel Dashboard (occupancy, outpasses, roll call status)
- Residents (room-wise, with bed assignment)
- Outpasses (request, approve, track overdue)
- Roll Call (warden: quick mark all)
- Mess Menu (weekly planner)

### 5.4 Asset Management (Reuse ERPNext Assets)
**Custom Frontend Only**:
- Asset Register (searchable, filterable)
- Asset Assignment (to staff/student/location)
- Maintenance Tracking (schedule, history)
- Physical Verification (custom workflow)
- Warranty Expiry Alerts (scheduled job)

**ERPNext Standard**: Asset, Asset Category, Location, Asset Movement, Asset Maintenance, Asset Repair, Depreciation Schedule

### 5.5 HR Management (Minimal)
**Custom DocTypes**:
- `Staff Profile` (employee_code, user, designation, department, joining_date)
- `Leave Type` (days/year, carry forward, paid/unpaid)
- `Leave Allocation` (staff + type + year + days)
- `Leave Request` (workflow: Draft→Pending→Approve/Reject)
- `Staff Attendance` (daily, source: Register/Self/Leave)
- `Staff Document` (expiry tracking)

**APIs**:
- `mark_staff_attendance()`, `apply_leave()`, `approve_leave()`
- `check_probation_expiry()`, `check_document_expiry()` (scheduled)

**Frontend**:
- Staff Directory
- Attendance Register (monthly)
- Leave Management (apply, approve, balances)
- Document Expiry Dashboard

### Phase 5 Deliverables
- [ ] All Transport, Library, Hostel DocTypes
- [ ] Vehicle/Driver configured for transport
- [ ] GPS tracking (Bus Location, Live Map with Leaflet)
- [ ] Driver app: Trip start/end, boarding (QR/Manual)
- [ ] Parent bus tracking (real-time during trips)
- [ ] Library circulation (issue, return, renew, fines)
- [ ] Hostel allocation, outpass workflow, roll call
- [ ] Asset frontend over ERPNext Assets
- [ ] HR: Staff, Attendance, Leave, Documents
- [ ] Scheduled jobs: Transport docs, Hostel outpass, Library fines, Asset warranty
- [ ] Unit tests: Bus capacity, Library availability, Hostel capacity

---

## Phase 6: Portals & Automation (Week 16-18)

### 6.1 Parent Portal
**Route**: `/school/parent` (role-gated: `Parent`)

**Pages**:
- Dashboard (child summary cards)
- Child Profile (info, guardians, medical)
- Attendance (monthly view, percentage)
- Fees (account, payments, receipts, download)
- Uniform Orders (place, track, exchange)
- Circulars & Events (school communications)
- Bus Tracking (live during trips, trip history)
- Notifications (bell icon, history)

**Data Isolation**: User Permission on Student (via Guardian.user)

### 6.2 Driver Portal
**Route**: `/school/driver` (role-gated: `Driver`)

**Pages**:
- Dashboard (assigned bus, route, today's trips)
- Trip Management (start/end pickup & drop)
- Boarding Register (big buttons: Board/Alight per stop)
- GPS Sharing (auto during trip)
- Emergency Contacts (school, transport manager, police)
- Notifications (alerts, document expiry)

**Data Isolation**: User Permission on Vehicle/Route (via Driver.user)

### 6.3 Notifications & Communication
**DocTypes**: `Circular`, `School Event` (already in Phase 5)

**Infrastructure**:
- Frappe Notification Log (in-app)
- Email Queue (via Frappe)
- SMS/WhatsApp: Configurable webhook in `School Notification Settings`
- Push Notifications: Web Push API (VAPID keys in settings)

**Scheduled Jobs**:
- Fee reminders (3 days before due, on due, 7 days overdue)
- Late fee processing (daily)
- Attendance reminders (9:30 AM if not marked)
- Low stock alerts (daily)
- Transport document expiry (30/15/7/1 days)
- Bus maintenance due (daily)
- Library overdue notices (daily)
- Hostel outpass monitoring (hourly)
- Asset warranty expiry (weekly)

**Automation Settings DocType**: Enable/disable each job, configure timing

### 6.4 Reports & Analytics
**Query Reports** (via Frappe Report Builder):
- Student Enrolment (class/section/gender)
- Attendance Summary (class/section/date range)
- Fee Collection (daily/monthly/yearly, mode-wise)
- Outstanding Fees (defaulter list with contact)
- Stationery Consumption (item/class/month)
- Stock Report (current, low, movement)
- Transport Occupancy (bus/route/stop)
- Library Loans (overdue, popular books)
- Hostel Occupancy (room/hostel)
- Asset Register (category/location/status)
- Staff Attendance (monthly register)

**Script Reports** (Python):
- Fee Ageing Analysis
- Student Promotion Preview
- Transport Route Optimization
- Stationery Budget vs Actual

**Frontend**: Report viewer with filters, charts, Excel/PDF export

### Phase 6 Deliverables
- [ ] Parent Portal with all child-specific pages
- [ ] Driver Portal with trip/boarding workflow
- [ ] User Permissions correctly applied for both portals
- [ ] Circular/Event management with multi-channel send
- [ ] All 9 scheduled jobs implemented & idempotent
- [ ] Automation Settings for job configuration
- [ ] 10+ Query Reports + 4 Script Reports
- [ ] Report viewer with charts & export
- [ ] Web Push notifications (optional)
- [ ] SMS/WhatsApp webhook integration (configurable)

---

## Phase 7: Production Readiness (Week 19-20)

### 7.1 Security Testing
- [ ] Penetration testing (OWASP Top 10)
- [ ] Role permission matrix verification
- [ ] User permission isolation (Parent/Driver)
- [ ] CSRF protection verification
- [ ] SQL injection testing
- [ ] Rate limiting verification
- [ ] File upload security testing
- [ ] Session security (timeout, rotation, HTTPS)
- [ ] Audit log completeness

### 7.2 Permission Testing
- [ ] Automated test: Each role can only access permitted DocTypes
- [ ] Automated test: Parent sees only own children
- [ ] Automated test: Driver sees only assigned bus
- [ ] Automated test: Teacher sees only own class
- [ ] Field-level permission: Medical notes, ID proofs

### 7.3 Performance Optimization
- [ ] Database indexes on all filter fields (see DATABASE_DESIGN.md)
- [ ] Dashboard API: Single aggregated call (< 500ms)
- [ ] List views: Pagination, field selection, query optimization
- [ ] Redis caching: Dashboard KPIs, settings, user permissions
- [ ] Background jobs: Enqueue long operations (> 3s)
- [ ] Frontend: Code splitting, lazy loading, bundle analysis

### 7.4 Testing
**Backend Tests** (`apps/school/tests/`):
```python
# test_student.py
def test_student_creation():
    # Create student with guardians
    # Verify admission_no unique
    # Verify enrolment created

def test_duplicate_admission_prevention():
    # Try create duplicate admission_no
    # Expect ValidationError

# test_attendance.py
def test_attendance_duplicate_prevention():
    # Mark attendance for student/date
    # Try mark again -> ValidationError

def test_attendance_correction_audit():
    # Mark Present
    # Correct to Absent
    # Verify audit trail

# test_fees.py
def test_fee_calculation():
    # Create fee structure
    # Generate student fee
    # Verify amount, due_date, instalments

def test_payment_posting():
    # Collect fee
    # Verify Payment Entry created
    # Verify Student Fee updated
    # Verify Sales Invoice allocated

# test_transport.py
def test_bus_capacity_validation():
    # Allocate up to capacity
    # Next allocation -> ValidationError

# test_library.py
def test_library_availability():
    # Issue copy -> status Issued
    # Try issue same copy -> ValidationError

# test_hostel.py
def test_hostel_capacity_validation():
    # Allocate up to room capacity
    # Next -> ValidationError

# test_permissions.py
def test_parent_data_isolation():
    # Login as parent
    # Query students -> only own children

def test_driver_data_isolation():
    # Login as driver
    # Query buses -> only assigned bus
```

**Frontend Tests** (Cypress/Vitest):
- Navigation, responsive breakpoints
- Theme switching persistence
- Loading states, error boundaries
- Form validation
- API error handling (toast notifications)

### 7.5 Database Integrity
- [ ] Foreign key constraints (via Frappe Link fields)
- [ ] Unique constraints enforced
- [ ] Transactional consistency (multi-doc operations in `frappe.db.commit()`)
- [ ] Migration scripts idempotent
- [ ] Backup/restore tested

### 7.6 Documentation
- [ ] `docs/DEPLOYMENT.md`: Server setup, bench commands, SSL, backups
- [ ] `docs/PROGRESS.md`: Phase completion log
- [ ] `AGENTS.md`: Development conventions
- [ ] API documentation (auto-generated from whitelisted methods)
- [ ] User manual (Parent, Teacher, Admin, Driver)

### 7.7 Deployment Preparation
- [ ] Production `site_config.json` template
- [ ] `Procfile` for supervisor (web, worker, scheduler)
- [ ] Nginx config with SSL, caching, rate limiting
- [ ] Systemd services for MariaDB, Redis, Frappe
- [ ] Monitoring: Prometheus + Grafana (optional)
- [ ] Log rotation: logrotate for Frappe logs

### Phase 7 Deliverables
- [ ] Security audit passed
- [ ] All permission tests passing
- [ ] Performance benchmarks met (< 2s page load, < 500ms API)
- [ ] Test coverage > 80% for critical paths
- [ ] Database integrity verified
- [ ] Deployment documentation complete
- [ ] Production deployment checklist
- [ ] Rollback procedure documented

---

## Resource Requirements

### Team Roles
| Role | Phase 1 | Phase 2 | Phase 3 | Phase 4 | Phase 5 | Phase 6 | Phase 7 |
|------|---------|---------|---------|---------|---------|---------|---------|
| Backend Dev (Frappe/Python) | 1 | 2 | 2 | 2 | 2 | 1 | 1 |
| Frontend Dev (Vue.js) | 2 | 1 | 1 | 1 | 1 | 2 | 1 |
| DevOps/Infra | 0.5 | 0 | 0 | 0 | 0 | 0 | 1 |
| QA/Tester | 0 | 0.5 | 0.5 | 0.5 | 0.5 | 1 | 2 |
| Business Analyst | 0.5 | 1 | 1 | 1 | 1 | 1 | 0 |

### Infrastructure (Production)
- **App Server**: 4 vCPU, 16 GB RAM, 100 GB SSD
- **Database**: MariaDB 10.6+, 4 vCPU, 16 GB RAM, 200 GB SSD
- **Redis**: 2 vCPU, 4 GB RAM
- **Load Balancer**: Nginx (SSL termination)
- **Storage**: S3/GCS for backups & private files
- **Monitoring**: Uptime, disk, memory, CPU alerts

---

## Risk Mitigation

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| Frappe Education API mismatch | High | Medium | Build custom academic module (decided) |
| ERPNext version upgrade breaks custom code | High | Low | Pin versions, test upgrades in staging |
| GPS tracking battery drain on driver phones | Medium | High | Optimize polling (30s during trip, off otherwise) |
| Parent portal adoption low | Medium | Medium | Progressive rollout, training sessions |
| Fee accounting integration errors | High | Low | Comprehensive tests, reconciliation reports |
| Performance at scale (5000+ students) | High | Medium | Load testing, query optimization, caching |
| Data migration from legacy system | High | Medium | Dedicated migration scripts, parallel run |

---

## Success Criteria

| Metric | Target |
|--------|--------|
| All 14 modules functional | 100% |
| Role-based portals working | 100% data isolation |
| Automated scheduled jobs | 9/9 running without duplicates |
| Test coverage (critical paths) | > 80% |
| API response time (p95) | < 500ms |
| Page load time (p95) | < 2s |
| Security audit | Zero critical/high findings |
| Backup recovery tested | RTO < 4h, RPO < 6h |
| Documentation completeness | 100% of planned docs |