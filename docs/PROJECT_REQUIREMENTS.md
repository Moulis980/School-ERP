# School ERP Project Requirements

## Project Overview

Develop a complete, modular, scalable and secure School ERP application inside the existing Frappe Bench environment (`schoolerp.local`). The application combines the backend capabilities of Frappe and ERPNext with a modern, responsive, professional custom Vue.js frontend served under `/school` route.

## Environment Details

- **Frappe Version**: 16.56.0 (version-16)
- **ERPNext Version**: 16.62.0 (version-16)
- **Python Version**: 3.14
- **Node.js Version**: Available via bench
- **Database**: MariaDB
- **Site**: `schoolerp.local`
- **Custom App**: `school` (version 0.0.1)
- **Developer Mode**: Not explicitly enabled (to be enabled)

## Installed Applications

1. **frappe** - Core framework
2. **erpnext** - ERP modules (Accounts, Stock, Buying, Selling, Assets, CRM, Projects, HR basics)
3. **school** - Custom school ERP application (empty, needs development)
4. **ac_business** - Additional app (purpose unclear, may be removed)

## Missing Applications (Not Installed)

- **Frappe Education** - Education-specific DocTypes (Student, Course, Program, etc.)
- **Frappe HRMS** - Full HR and Payroll functionality

## Architecture Principles

1. **Frappe-First Approach**: Use standard ERPNext DocTypes and workflows wherever possible
2. **No Core Modifications**: Never modify Frappe or ERPNext core source files
3. **Custom App Isolation**: All custom functionality within `school` app
4. **MariaDB Persistence**: Use Frappe ORM for all data storage
5. **Server-Side Validation**: Critical business operations validated on backend
6. **Permission Enforcement**: Document and API level permissions
6. **Modular Code**: Reusable, readable, maintainable
7. **No Hardcoding**: Site URLs, credentials, record IDs, company names
8. **Production Data**: No mock data as production source
9. **Incremental Development**: Implement and test phase by phase
10. **Security First**: Role-based access, data isolation, audit trails

## System Architecture

```
Custom Vue.js Frontend (served via Frappe site at /school)
    ↓
Frappe REST APIs + Whitelisted Methods (school.api.*)
    ↓
School Application Business Logic (Python)
    ↓
Frappe Framework + ERPNext Standard Modules
    ↓
MariaDB + Redis
```

## Frontend Technology Stack

- **Vue.js 3** - Composition API, Vue Router
- **Frappe UI** - Component library (if compatible with Vue)
- **Tailwind CSS** - Styling
- **Vite** - Build tool
- **Lucide Icons** - Icon library
- **Frappe Charts** / Chart.js - Charting
- **Leaflet** - Transport maps
- **Pinia** - State management (if needed)

## School ERP Modules (14 Modules)

### 1. Central Dashboard
- KPIs: Active students, staff, fee collection, pending dues, overdue fees
- Attendance statistics (student & staff)
- Stock value, low-stock alerts
- Pending approvals (stationery, fees, leave, outpasses)
- Uniform orders, bus occupancy
- Document expiry alerts (transport, assets)
- Library overdue, hostel outpass alerts
- Assets needing maintenance
- "Needs Attention Today" priority-based alert panel

### 2. Student Management
- Student master records with admission numbers
- Admission management workflow
- Guardian information (multiple guardians per student)
- Academic year, class, section management
- Student enrolment and promotion
- Transfer and leaving operations
- Excel/CSV import/export
- Student ID card generation

### 3. Student Attendance
- Daily class-wise attendance marking by teachers
- Present, Absent, Leave status
- Monthly attendance register
- Attendance percentage calculation
- Attendance correction workflow
- Low-attendance reports
- Parent absence notifications
- Unmarked attendance reminders
- Duplicate prevention

### 4. Stationery Management
- Reuse ERPNext Stock/Buying: Item, Item Group, Warehouse, Supplier
- Material Request, Purchase Order, Purchase Receipt, Stock Entry
- Teacher stationery requests with approval workflow
- Stock issue/return to classes/departments
- Reorder levels and supplier management
- Class kits and department budgets
- Stock audits and QR/barcode scanning

### 5. Uniform Management
- Uniform items with size-wise variants (ERPNext Item Variants)
- Student size profiles
- Uniform sets per class/gender
- Parent pre-orders and order tracking
- Purchase, delivery, exchanges, returns
- Seasonal purchase planning

### 6. Fee Management
- Fee categories (Tuition, Transport, Other)
- Fee structures per class/term
- Student fee accounts with instalments
- Concessions (sibling, staff child, merit) and scholarships
- Late fees and fee collection
- Payment history, receipts, refunds
- Outstanding fee reports and defaulter lists
- Daily collection summary
- **Use ERPNext Accounts**: Sales Invoice, Payment Entry, GL Entries

### 7. Transport Management
- School buses (reuse ERPNext Vehicle DocType)
- Drivers and attendants (reuse ERPNext Driver DocType)
- Routes, stops with GPS coordinates
- Student allocation with capacity validation
- Transport fees integrated with fee management
- Document expiry tracking (insurance, fitness, permit, pollution)
- Fuel records and maintenance logs
- Trip management with boarding attendance
- GPS location tracking
- Interactive route maps (Leaflet)
- Parent bus-tracking view

### 8. Library Management
- Book catalogue (titles) and individual copies (accession numbers)
- Library membership
- Book issue, return, renewal
- Due dates and overdue fines
- Lost books handling
- QR labels for copies
- Availability status and reports

### 9. Hostel Management
- Hostel master (boys/girls/mixed)
- Room master with bed capacity
- Student room allocation with capacity validation
- Room transfers
- Hostel fees integrated with fee management
- Student outpasses with approval
- Roll-call attendance
- Late-return alerts
- Mess menu

### 10. Asset Management
- Reuse ERPNext Asset Management fully
- Custom frontend for: Asset register, locations, assignment
- Depreciation (use ERPNext standard)
- Maintenance, repairs, physical verification
- Asset disposal
- Warranty expiry alerts

### 11. Human Resource Management
- **If HRMS installed**: Reuse fully
- **If HRMS not installed**: Document dependency, implement minimal HR in school app
- Employee master, attendance, leave applications/approvals
- Leave balances, staff documents
- Department management

### 12. Communication & Notifications
- School circulars, announcements, events
- Parent/staff notifications
- Fee reminders, attendance alerts
- Library, transport, hostel reminders
- Notification history
- **Use Frappe**: Notification, Email Queue, Background Jobs, Realtime
- SMS/WhatsApp as configurable external services

### 13. Reports & Analytics
- Student enrolment, attendance reports
- Fee collection, outstanding fee reports
- Stationery consumption, stock reports
- Transport occupancy reports
- Library, hostel, asset reports
- Staff attendance reports
- **Use Frappe**: Query Reports, Script Reports
- Filters, charts, Excel export, PDF printing

### 14. Parent & Driver Portals
- **Parent Portal**: Child profile, attendance, fees/receipts, uniform orders, circulars, bus tracking, notifications
- **Driver Portal**: Assigned bus/route, student boarding register, trip start/end, GPS sharing, emergency contacts, notifications
- **Data Isolation**: Parents see only their children; Drivers see only assigned transport

## Role Definitions

| Role | Description |
|------|-------------|
| School Administrator | Full system access, configuration, user management |
| Principal | Academic oversight, approvals, reports |
| Accountant | Fee management, payments, accounting, reports |
| Teacher | Student attendance, stationery requests, class management |
| Store Manager | Stationery/uniform inventory, purchases, stock |
| Transport Manager | Buses, routes, staff, documents, maintenance |
| Librarian | Book catalogue, circulation, fines |
| Hostel Warden | Room allocation, outpasses, roll calls |
| HR Manager | Staff records, attendance, leave, documents |
| Parent | Portal access to own children's data only |
| Driver | Portal access to assigned bus/route only |

## Security Requirements

- Frappe native authentication (session-based for same-origin)
- Role-based access control (DocType permissions + User permissions)
- Document-level restrictions (branch/school isolation)
- CSRF protection (same-origin)
- Server-side input validation
- Rate limiting for sensitive APIs
- Audit logging for critical operations
- Secure file uploads (private files)
- HTTPS-compatible deployment
- Backup and recovery procedures
- GPS data restricted to authorized users/active trips

## Workflow & Automation

### Frappe Workflows
- Stationery requests (Pending → Approved → Issued)
- Purchase approvals
- Fee concessions (Request → Approve)
- Refund requests
- Hostel outpasses
- Leave applications

### Scheduled Jobs (Background)
- Fee reminders (daily)
- Late fee processing (daily)
- Attendance reminders (daily)
- Low-stock alerts (daily)
- Transport document expiry (daily)
- Bus maintenance reminders (daily)
- Library overdue notifications (daily)
- Hostel outpass monitoring (hourly)
- Asset warranty expiry (weekly)

## Data Import

- Reuse Frappe Data Import Tool primarily
- Custom frontend import only when necessary
- Template download, CSV/Excel upload
- Pre-import validation, duplicate detection
- Background processing for large datasets
- Progress tracking, error reports

## Testing Requirements

### Backend Tests (Frappe Testing Utilities)
- Student creation, duplicate admission prevention
- Attendance duplication prevention
- Stock issue validation
- Purchase workflow
- Fee calculation, payment posting, refund processing
- Bus capacity validation
- Library availability checks
- Hostel capacity validation
- Permission enforcement
- Parent data isolation
- Branch-level access restrictions
- Scheduled job idempotency

### Frontend Tests
- Navigation, responsive layouts
- Theme switching
- Loading states, API error handling

## Implementation Phases

### Phase 0 — Environment & Requirement Analysis ✓ (Current)
- Inspect bench, apps, versions
- Analyze reference project
- Fit-gap analysis
- DocType architecture design
- Frontend/backend structure planning

### Phase 1 — Application Foundation
- Configure school app structure
- Initialize Vue.js + Frappe UI frontend
- Configure Vite + Vue Router
- Integrate with Frappe site at `/school`
- Authentication, roles, permissions
- Sidebar, navbar, theme system
- Reusable components
- Dashboard layout
- API communication verification

### Phase 2 — Academic Core
- Student Management
- Guardian Management
- Academic Year
- Classes & Sections
- Student Enrolment
- Student Attendance

### Phase 3 — Inventory Operations
- Stationery Management
- Teacher Requests
- Purchase Management
- Uniform Management
- Stock Integration

### Phase 4 — Financial Operations
- Fee Management
- Payment Collection
- Receipts
- Concessions & Refunds
- Accounting Integration

### Phase 5 — Campus Operations
- Transport Management
- Library Management
- Hostel Management
- Asset Management
- HR Management

### Phase 6 — Portals & Automation
- Parent Portal
- Driver Portal
- Notifications
- GPS Tracking
- Scheduled Jobs
- Reports & Analytics

### Phase 7 — Production Readiness
- Security testing
- Permission testing
- Performance optimization
- Bulk import testing
- Database integrity testing
- Responsive UI testing
- Backup/recovery verification
- Deployment documentation

## Documentation Requirements

- `docs/PROJECT_REQUIREMENTS.md` - This file
- `docs/ARCHITECTURE.md` - System architecture details
- `docs/FIT_GAP_ANALYSIS.md` - ERPNext reuse vs custom development
- `docs/DATABASE_DESIGN.md` - DocType schemas, relationships
- `docs/API_DESIGN.md` - API endpoints, methods, responses
- `docs/SECURITY.md` - Security architecture, roles, permissions
- `docs/IMPLEMENTATION_PLAN.md` - Phase-by-phase plan
- `docs/DEPLOYMENT.md` - Deployment procedures
- `docs/PROGRESS.md` - Implementation progress tracking
- `AGENTS.md` - Development conventions for coding agents

## Reference Project

- **Repository**: https://github.com/buildhub20-source/School-ERP
- **Demo**: https://schoolerpmanagement.netlify.app/
- **License**: To be verified before reusing any code/assets

## Constraints & Assumptions

1. Existing bench environment must not be disrupted
2. No additional Frappe apps without approval
3. No destructive database commands
4. Standard ERPNext accounting integrity must be maintained
5. Same-origin architecture for simplified auth
6. ERPNext Desk retained for admin/accounting operations
7. Frontend served under `/school` route (subject to availability)

## Success Criteria

- All 14 modules functional with real backend data
- Modern UI matching reference quality
- Role-based portals working with data isolation
- Automated workflows and scheduled jobs running
- Comprehensive test coverage for critical paths
- Production-ready deployment documentation
- Maintainable, modular codebase following Frappe conventions