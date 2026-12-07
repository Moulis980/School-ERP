# School ERP System Architecture

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      Frappe Site: schoolerp.local               │
├─────────────────────────────────────────────────────────────────┤
│  ┌──────────────────┐  ┌────────────────────────────────────┐  │
│  │  ERPNext Desk    │  │  Custom Frontend (/school)         │  │
│  │  (Admin/Accounting)│  │  Vue.js 3 SPA                    │  │
│  └────────┬─────────┘  └──────────────────┬─────────────────┘  │
│           │                               │                    │
│           ▼                               ▼                    │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              Frappe Framework Core                       │  │
│  │  • Auth & Session Management                            │  │
│  │  • Permission System (RBAC + User Permissions)          │  │
│  │  • Document Model (DocType) & ORM                       │  │
│  │  • REST API & RPC (whitelisted methods)                 │  │
│  │  • Background Jobs & Scheduler                          │  │
│  │  • Realtime (WebSocket)                                 │  │
│  │  • Email Queue & Notifications                          │  │
│  │  • File Management (Public/Private)                     │  │
│  └──────────────────────────┬──────────────────────────────┘  │
│                             │                                  │
│           ┌─────────────────┼─────────────────┐               │
│           ▼                 ▼                 ▼               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐        │
│  │ ERPNext Std  │  │  School App  │  │  Custom      │        │
│  │ Modules      │  │  (Custom     │  │  Frontend    │        │
│  │              │  │   DocTypes,  │  │  Assets      │        │
│  │ • Accounts   │  │   API,       │  │              │        │
│  │ • Stock      │  │   Workflows) │  │ • Vue 3      │        │
│  │ • Buying     │  │              │  │ • Tailwind   │        │
│  │ • Selling    │  │              │  │ • Frappe UI  │        │
│  │ • Assets     │  │              │  │ • Vitets     │        │
│  │ • Projects   │  │              │  │ • Leaf       │        │
│  │ • CRM        │  │              │  │ • Charlet    │        │
│  │ • HR (basic) │  │              │  │              │        │
│  └──────────────┘  └──────────────┘  └──────────────┘        │
│                             │                                  │
│                             ▼                                  │
│                    ┌──────────────┐                            │
│                    │   MariaDB    │                            │
│                    │   (Primary)  │                            │
│                    └──────────────┘                            │
│                             │                                  │
│                             ▼                                  │
│                    ┌──────────────┐                            │
│                    │    Redis     │                            │
│                    │  (Cache/Queue)│                           │
│                    └──────────────┘                            │
└─────────────────────────────────────────────────────────────────┘
```

## Application Layer: School App Structure

```
apps/school/
├── school/                      # Python package
│   ├── __init__.py              # Version, exports
│   ├── hooks.py                 # Frappe hooks
│   ├── modules.txt              # Module definitions
│   ├── patches.txt              # Migration patches
│   ├── config/                  # App configuration
│   ├── api/                     # Whitelisted API methods
│   │   ├── __init__.py
│   │   ├── dashboard.py
│   │   ├── students.py
│   │   ├── attendance.py
│   │   ├── stationery.py
│   │   ├── uniforms.py
│   │   ├── fees.py
│   │   ├── transport.py
│   │   ├── library.py
│   │   ├── hostel.py
│   │   ├── assets.py
│   │   ├── hr.py
│   │   └── notifications.py
│   ├── doctype/                 # Custom DocType controllers
│   │   ├── student/
│   │   ├── guardian/
│   │   ├── academic_year/
│   │   ├── school_class/
│   │   ├── section/
│   │   ├── enrolment/
│   │   ├── student_attendance/
│   │   ├── stationery_request/
│   │   ├── uniform_item/
│   │   ├── uniform_variant/
│   │   ├── uniform_order/
│   │   ├── fee_head/
│   │   ├── fee_structure/
│   │   ├── student_fee/
│   │   ├── concession/
│   │   ├── refund/
│   │   ├── bus/
│   │   ├── route/
│   │   ├── stop/
│   │   ├── transport_allocation/
│   │   ├── transport_document/
│   │   ├── maintenance_record/
│   │   ├── fuel_log/
│   │   ├── bus_trip/
│   │   ├── boarding_record/
│   │   ├── library_book/
│   │   ├── library_copy/
│   │   ├── library_loan/
│   │   ├── hostel/
│   │   ├── hostel_room/
│   │   ├── hostel_allocation/
│   │   ├── hostel_outpass/
│   │   ├── hostel_roll_call/
│   │   ├── staff_profile/
│   │   ├── leave_type/
│   │   ├── leave_allocation/
│   │   ├── leave_request/
│   │   └── staff_attendance/
│   ├── utils/                   # Utility functions
│   │   ├── __init__.py
│   │   ├── student.py
│   │   ├── fee.py
│   │   ├── stock.py
│   │   ├── transport.py
│   │   └── notification.py
│   ├── tasks/                   # Scheduled jobs
│   │   ├── __init__.py
│   │   ├── daily.py
│   │   ├── hourly.py
│   │   └── weekly.py
│   ├── workflows/               # Workflow definitions
│   │   ├── stationery_request.json
│   │   ├── purchase_approval.json
│   │   ├── concession.json
│   │   ├── refund.json
│   │   ├── outpass.json
│   │   └── leave_request.json
│   ├── reports/                 # Query/Script reports
│   │   ├── __init__.py
│   │   ├── student_enrolment.py
│   │   ├── attendance_report.py
│   │   ├── fee_collection.py
│   │   └── ...
│   ├── notifications/           # Notification configs
│   │   ├── __init__.py
│   │   └── school_notifications.py
│   └── fixtures/                # Data fixtures
│       ├── custom_field.json
│       ├── property_setter.json
│       ├── role.json
│       ├── workflow.json
│       └── ...
│
├── frontend/                    # Vue.js 3 Frontend
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── index.html
│   ├── src/
│   │   ├── main.js              # Entry point
│   │   ├── App.vue              # Root component
│   │   ├── router/              # Vue Router config
│   │   │   ├── index.js
│   │   │   ├── guards.js        # Auth/permission guards
│   │   │   └── routes/          # Route definitions per module
│   │   ├── layouts/             # Page layouts
│   │   │   ├── MainLayout.vue
│   │   │   ├── PortalLayout.vue
│   │   │   └── AuthLayout.vue
│   │   ├── components/          # Reusable components
│   │   │   ├── ui/              # Base UI components
│   │   │   ├── layout/          # Sidebar, Navbar, etc.
│   │   │   ├── charts/          # Chart components
│   │   │   ├── tables/          # Data table components
│   │   │   ├── forms/           # Form components
│   │   │   └── feedback/        # Toast, Modal, etc.
│   │   ├── composables/         # Vue composables
│   │   │   ├── useAuth.js
│   │   │   ├── useApi.js
│   │   │   ├── usePermissions.js
│   │   │   └── useTheme.js
│   │   ├── services/            # API services
│   │   │   ├── api.js           # Base API client
│   │   │   ├── dashboard.js
│   │   │   ├── students.js
│   │   │   ├── attendance.js
│   │   │   ├── stationery.js
│   │   │   ├── uniforms.js
│   │   │   ├── fees.js
│   │   │   ├── transport.js
│   │   │   ├── library.js
│   │   │   ├── hostel.js
│   │   │   ├── assets.js
│   │   │   ├── hr.js
│   │   │   └── notifications.js
│   │   ├── stores/              # Pinia stores (if used)
│   │   │   ├── auth.js
│   │   │   ├── ui.js
│   │   │   └── ...
│   │   ├── views/               # Page components
│   │   │   ├── dashboard/
│   │   │   ├── students/
│   │   │   ├── attendance/
│   │   │   ├── stationery/
│   │   │   ├── uniforms/
│   │   │   ├── fees/
│   │   │   ├── transport/
│   │   │   ├── library/
│   │   │   ├── hostel/
│   │   │   ├── assets/
│   │   │   ├── hr/
│   │   │   ├── reports/
│   │   │   ├── portals/
│   │   │   │   ├── parent/
│   │   │   │   └── driver/
│   │   │   └── settings/
│   │   ├── styles/              # Global styles
│   │   │   ├── main.css
│   │   │   └── variables.css
│   │   └── utils/               # Frontend utilities
│   │       ├── format.js
│   │       ├── date.js
│   │       └── validation.js
│   └── public/                  # Static assets
│
├── public/                      # Frappe public assets (built frontend)
│   ├── js/
│   ├── css/
│   └── index.html
│
├── templates/                   # Jinja templates (if needed)
│   └── pages/
│
├── locale/                      # Translations
│   └── ...
│
├── tests/                       # Backend tests
│   ├── __init__.py
│   ├── test_student.py
│   ├── test_attendance.py
│   ├── test_fees.py
│   └── ...
│
├── frontend_tests/              # Frontend tests
│   ├── ...
│
├── docs/                        # Documentation
│   ├── PROJECT_REQUIREMENTS.md
│   ├── ARCHITECTURE.md
│   ├── FIT_GAP_ANALYSIS.md
│   ├── DATABASE_DESIGN.md
│   ├── API_DESIGN.md
│   ├── SECURITY.md
│   ├── IMPLEMENTATION_PLAN.md
│   ├── DEPLOYMENT.md
│   └── PROGRESS.md
│
├── license.txt
├── pyproject.toml
├── README.md
└── .gitignore
```

## Frontend-Backend Integration

### API Communication Pattern

```
Frontend (Vue.js)                          Backend (Frappe)
─────────────────────────────────────────────────────────────────
1. Session Auth (Cookie-based)             1. Frappe Session
   └─ Login via /api/method/login              └─ CSRF Token
   └─ Cookies: sid, system_user                └─ Role/Permission Check

2. REST API Calls                          2. Frappe REST API
   GET /api/resource/Student                   GET /api/resource/Student
   POST /api/resource/Student                  POST /api/resource/Student
   PUT /api/resource/Student/xxx               PUT /api/resource/Student/xxx
   DELETE /api/resource/Student/xxx            DELETE /api/resource/Student/xxx

3. Custom Whitelisted Methods              3. @frappe.whitelist()
   POST /api/method/school.api.students.get_dashboard
      ↓                                        def get_dashboard():
   { "message": { ... } }                       frappe.has_permission(...)
                                                return data

4. Realtime Updates                        4. Frappe Realtime
   frappe.realtime.on("event")                 frappe.publish_realtime()
```

### Same-Origin Architecture Benefits

- **Authentication**: Shared session cookies (no token management)
- **CSRF Protection**: Built-in Frappe CSRF token in meta tag
- **Permissions**: Server-side enforcement, no client-side bypass
- **CORS**: Not needed (same origin)
- **SSL**: Single certificate for entire site

### Route Structure

```
/school                          # Frontend SPA entry
/school/login                    # Login page
/school/dashboard                # Central dashboard
/school/students                 # Student management
/school/students/:id             # Student profile
/school/attendance               # Attendance marking
/school/attendance/monthly       # Monthly register
/school/stationery               # Stationery overview
/school/stationery/items         # Items & stock
/school/stationery/requests      # Requests
/school/uniforms                 # Uniform overview
/school/uniforms/stock           # Size-wise stock
/school/uniforms/orders          # Orders
/school/fees                     # Fee overview
/school/fees/collect             # Collect fee
/school/fees/accounts            # Student accounts
/school/transport                # Transport overview
/school/transport/buses          # Buses
/school/transport/routes         # Routes & stops
/school/transport/live           # Live tracking
/school/library                  # Library overview
/school/library/issue            # Issue book
/school/library/loans            # Loans
/school/hostel                   # Hostel overview
/school/hostel/residents         # Residents
/school/hostel/outpasses         # Outpasses
/school/assets                   # Asset register
/school/hr                       # HR overview
/school/hr/staff                 # Staff
/school/hr/leave                 # Leave
/school/reports                  # Reports
/school/analytics                # Analytics
/school/circulars                # Circulars
/school/settings                 # Settings
/school/parent                   # Parent portal (role-gated)
/school/parent/child/:id         # Child profile
/school/driver                   # Driver portal (role-gated)
/school/driver/trip              # Trip management
```

## Data Flow Examples

### Fee Collection Flow

```
1. Parent pays fee at counter/online
         ↓
2. Frontend: POST /api/method/school.api.fees.collect_fee
   { student_id, fee_lines[], payment_mode, amount, reference }
         ↓
3. Backend (whitelisted method):
   - Validate student exists, fee lines valid
   - Check permissions (fees.collect)
   - Create Payment Entry (ERPNext standard)
   - Create Payment Allocation to Student Fee lines
   - Update StudentFee.paid_amount, balance, status
   - Generate Receipt (Sales Invoice or custom print)
   - frappe.publish_realtime("fee_payment", { student_id, amount })
   - Send notification to parent (if configured)
         ↓
4. Response: { success: true, receipt_number, payment_entry }
         ↓
5. Frontend: Show success toast, print receipt, update UI
```

### Student Attendance Marking Flow

```
1. Teacher opens /school/attendance/mark?class=5&section=A
         ↓
2. Frontend: GET /api/resource/StudentAttendance?filters=[[class,=,5],[section,=,A],[date,=,today]]
         ↓
3. Backend: Returns existing records (if any)
         ↓
4. Teacher marks Present/Absent/Leave for each student
         ↓
5. Frontend: POST /api/method/school.api.attendance.bulk_mark
   { class, section, date, records: [{student_id, status, note}] }
         ↓
6. Backend:
   - Validate teacher has permission for this class
   - Check no existing records for date (prevent duplicates)
   - Create StudentAttendance documents
   - For absent students: queue parent notification job
   - frappe.publish_realtime("attendance_marked", { class, section, date })
         ↓
7. Response: { success: true, marked_count, absent_count }
         ↓
8. Frontend: Update UI, show summary
```

## Module Integration Points

### ERPNext Accounts Integration (Fees)

| School Concept | ERPNext Equivalent | Notes |
|----------------|-------------------|-------|
| Fee Head | Item (Service) or Account | Fee heads map to Income Accounts |
| Fee Structure | Pricing Rule / Item Price | Class/Term pricing |
| Student Fee | Sales Invoice (Draft) | One per term or instalment |
| Payment Collection | Payment Entry | Links to Sales Invoice |
| Receipt | POS Invoice / Custom Print | Print format for fee receipt |
| Concession | Discount on Sales Invoice | Or separate Journal Entry |
| Refund | Payment Entry (Receive) + Credit Note | Proper accounting trail |

### ERPNext Stock Integration (Stationery/Uniforms)

| School Concept | ERPNext Equivalent | Notes |
|----------------|-------------------|-------|
| Stationery Item | Item (Stock) | Standard item master |
| Warehouse | Warehouse | Main store, class stores |
| Supplier | Supplier | Standard supplier master |
| Teacher Request | Material Request | Type: Material Issue |
| Approval | Material Request Workflow | Pending → Approved |
| Stock Issue | Stock Entry (Material Issue) | From store to class/teacher |
| Stock Return | Stock Entry (Material Receipt) | Back to store |
| Purchase Order | Purchase Order | Standard buying flow |
| Purchase Receipt | Purchase Receipt | Standard receiving |
| Uniform Item | Item with Variants | Size as variant attribute |
| Uniform Stock | Bin (Warehouse + Item) | Real-time stock levels |

### ERPNext Asset Integration

| School Concept | ERPNext Equivalent | Notes |
|----------------|-------------------|-------|
| Asset Register | Asset | Full reuse |
| Asset Category | Asset Category | Standard |
| Location | Location | Standard |
| Assignment | Asset Movement | To employee/student/location |
| Depreciation | Depreciation Schedule | Automatic via scheduler |
| Maintenance | Asset Maintenance | Standard |
| Repair | Asset Repair | Standard |
| Verification | Asset Verification | Custom or standard |
| Disposal | Asset Disposal | Standard |

### ERPNext HR Integration (If HRMS Available)

| School Concept | HRMS Equivalent | Notes |
|----------------|-----------------|-------|
| Employee | Employee | Standard |
| Department | Department | Standard |
| Attendance | Attendance | Standard |
| Leave Application | Leave Application | Standard |
| Leave Type | Leave Type | Standard |
| Leave Allocation | Leave Allocation | Standard |
| Payroll | Payroll | If needed |

## Security Architecture

### Authentication Flow

```
1. User visits /school
2. Frontend checks for session (frappe.session.user)
3. If not logged in → Redirect to /login?redirect=/school
4. User submits credentials → /api/method/login
5. Frappe validates, sets sid cookie, returns user info
6. Frontend stores user info in Pinia store
7. All subsequent requests include sid cookie automatically
```

### Authorization Layers

```
Layer 1: Route Guards (Frontend)
  └─ Check user role/permission before rendering
  └─ Redirect to /unauthorized if not allowed

Layer 2: API Permission Check (Backend)
  └─ @frappe.whitelist()
  └─ frappe.has_permission(doctype, "read/write/create")
  └─ frappe.get_doc().has_permission("read")

Layer 3: Document-Level Permissions
  └─ User Permissions (branch, student, etc.)
  └─ Custom permission_query_conditions

Layer 4: Data Isolation (Backend)
  └─ Branch-based filtering in all queries
  └─ Parent portal: student_id IN (user's children)
  └─ Driver portal: bus_id = user's assigned bus
```

## Background Job Architecture

```
Scheduler Events (hooks.py)
├── daily
│   ├── school.tasks.daily.send_fee_reminders
│   ├── school.tasks.daily.process_late_fees
│   ├── school.tasks.daily.check_transport_docs
│   ├── school.tasks.daily.check_bus_maintenance
│   ├── school.tasks.daily.library_overdue_notices
│   ├── school.tasks.daily.low_stock_alerts
│   └── school.tasks.daily.asset_warranty_check
├── hourly
│   ├── school.tasks.hourly.hostel_outpass_monitor
│   └── school.tasks.hourly.attendance_reminders
└── weekly
    └── school.tasks.weekly.generate_weekly_reports
```

Each job:
- Idempotent (safe to re-run)
- Logs to AuditLog
- Uses frappe.enqueue for long-running tasks
- Sends notifications via Notification Log / Email Queue

## Frontend Build & Deployment

### Development
```bash
cd apps/school/frontend
npm run dev          # Vite dev server with HMR
```

### Production Build
```bash
cd apps/school/frontend
npm run build        # Outputs to ../public/
bench build --app school  # Frappe collects assets
```

### Asset Serving
- Built assets in `apps/school/public/` served by Frappe
- Accessible at `/assets/school/js/app.js`, `/assets/school/css/app.css`
- Frontend HTML served via custom route `/school` (configured in hooks.py)

## Scalability Considerations

1. **Database Indexes**: All foreign keys and filter fields indexed
2. **Query Optimization**: Use `frappe.get_all` with `fields` parameter
3. **Pagination**: All list APIs support `limit` and `page`/`start`
4. **Caching**: Redis for dashboard KPIs, configuration settings
5. **Background Jobs**: Heavy operations offloaded to workers
6. **File Storage**: Private files for sensitive documents
7. **Horizontal Scaling**: Multiple workers for queue processing

## Technology Versions (Locked)

| Component | Version | Source |
|-----------|---------|--------|
| Frappe Framework | 16.56.0 | Bench |
| ERPNext | 16.62.0 | Bench |
| Python | 3.14 | System |
| MariaDB | 10.6+ | System |
| Redis | 7+ | System |
| Vue.js | 3.4+ | npm |
| Vite | 5+ | npm |
| Tailwind CSS | 3.4+ | npm |
| Pinia | 2.1+ | npm |
| Vue Router | 4.3+ | npm |
| Lucide Vue Next | 0.4+ | npm |
| Chart.js / Frappe Charts | Latest | npm |
| Leaflet | 1.9+ | npm |

## Development Conventions

### Python (Backend)
- Type hints mandatory for all new code
- Ruff for linting (configured in pyproject.toml)
- Docstrings for all public methods
- Frappe ORM preferred over raw SQL
- Transactions for multi-document operations
- `frappe.throw` for user-facing errors
- `frappe.log_error` for system errors

### JavaScript/Vue (Frontend)
- Composition API with `<script setup>`
- TypeScript for type safety (if adopted)
- ESLint + Prettier for formatting
- Component naming: PascalCase
- Composables: `use` prefix (e.g., `useAuth`)
- API services: noun-based (e.g., `studentsApi`)
- CSS: Tailwind utility classes, minimal custom CSS

### Git Workflow
- Feature branches from `main`
- Conventional commits
- PR reviews required
- CI: lint, typecheck, tests
- No direct commits to `main`

## Monitoring & Observability

- **Frappe Logger**: Application logs in `logs/`
- **Scheduler Logs**: Job execution in `logs/scheduler.log`
- **Error Tracking**: `frappe.log_error` with context
- **Audit Trail**: AuditLog DocType for all CRUD operations
- **Performance**: Frappe `monitor` decorator for slow queries
- **Frontend Errors**: Console errors captured (Sentry optional)

## Disaster Recovery

- Daily automated backups (Frappe native)
- Point-in-time recovery via MariaDB binlogs
- Offsite backup storage
- Restore procedures documented in DEPLOYMENT.md
- RPO: 24 hours, RTO: 4 hours (configurable)