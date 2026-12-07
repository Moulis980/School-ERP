# Fit-Gap Analysis: School ERP vs ERPNext Standard Features

## Executive Summary

This analysis maps the School ERP requirements (from reference project) to ERPNext v16.62.0 standard functionality. The goal is to maximize reuse of standard ERPNext DocTypes and workflows, minimizing custom development.

**Overall Fit**: ~65% of requirements can be met with standard ERPNext + Frappe Framework. ~35% requires custom DocTypes or significant customization.

## Module-by-Module Analysis

### 1. Central Dashboard

| Requirement | ERPNext Standard | Gap | Solution |
|-------------|-----------------|-----|----------|
| KPI Cards (students, staff, fees, attendance, stock) | Custom Query Reports | Full | Custom API + Dashboard charts |
| "Needs Attention Today" priority alerts | Notification System | Partial | Custom dashboard widget combining multiple data sources |
| Real-time data from all modules | Dashboard/Report Builder | Full | Custom whitelisted API aggregating data |

**Verdict**: Custom frontend dashboard consuming custom backend APIs. No standard DocType gap.

---

### 2. Student Management

| Requirement | ERPNext Standard (Education) | ERPNext Standard (Core) | Gap | Solution |
|-------------|------------------------------|------------------------|-----|----------|
| Student master record | Student (Education) | Customer/Contact | **Education not installed** | Custom DocType `Student` |
| Admission number (unique) | Student.admission_number | Customer.name | Full if Education | Custom field + unique index |
| Guardian information | Guardian (Education) | Contact | **Education not installed** | Custom DocType `Guardian` + `Student Guardian` link table |
| Multiple guardians | Student Guardian (Education) | - | **Education not installed** | Custom child table |
| Academic Year | Academic Year (Education) | Fiscal Year | Partial | Custom DocType `Academic Year` with terms |
| Class/Section | Program/Course (Education) | - | **Education not installed** | Custom DocTypes `School Class`, `Section` |
| Student Enrolment | Program Enrollment (Education) | - | **Education not installed** | Custom DocType `Enrolment` |
| Student Promotion | Student Promotion (Education) | - | **Education not installed** | Custom logic + Enrolment records |
| Transfer/Leaving | Student Leaving (Education) | - | **Education not installed** | Status field + workflow |
| ID Card Generation | - | Print Format | Full | Custom print format + QR code |

**Verdict**: **Frappe Education is NOT installed**. All academic core requires custom DocTypes. This is the largest gap.

**Recommendation**: Install `frappe/education` app if compatible with v16, otherwise build custom academic module in `school` app.

---

### 3. Student Attendance

| Requirement | ERPNext Standard (Education) | ERPNext Standard (HRMS) | Gap | Solution |
|-------------|------------------------------|------------------------|-----|----------|
| Daily class-wise attendance | Student Attendance (Education) | Attendance (HRMS) | **Neither installed** | Custom DocType `Student Attendance` |
| Teacher-based marking | - | - | Full | Custom API + UI |
| Present/Absent/Leave status | Student Attendance (Education) | Attendance.status | Partial | Custom DocType with status enum |
| Monthly register | - | Attendance Report | Partial | Custom Query Report |
| Attendance % | - | - | Full | Custom calculation |
| Attendance correction | - | Attendance Correction (HRMS) | **HRMS not installed** | Custom workflow |
| Low-attendance reports | - | - | Full | Custom Query Report |
| Parent notifications | Notification | Notification | Partial | Custom notification triggers |
| Unmarked reminders | - | - | Full | Scheduled job |
| Duplicate prevention | Unique (student, date) | Unique (employee, date) | Partial | Unique index on (student, date) |

**Verdict**: **Neither Education nor HRMS installed**. Requires custom DocType `Student Attendance` with unique constraint on (student, date).

---

### 4. Stationery Management

| Requirement | ERPNext Standard (Stock/Buying) | Gap | Solution |
|-------------|---------------------------------|-----|----------|
| Item master | Item | **Full** | Reuse `Item` (is_stock_item=1) |
| Item Group | Item Group | **Full** | Reuse |
| Warehouse | Warehouse | **Full** | Reuse (Main Store, Class Stores) |
| Supplier | Supplier | **Full** | Reuse |
| Teacher Request | Material Request (Material Issue) | **Full** | Reuse + Custom Workflow |
| Approval Workflow | Workflow Engine | **Full** | Custom Workflow on Material Request |
| Purchase Order | Purchase Order | **Full** | Reuse |
| Purchase Receipt | Purchase Receipt | **Full** | Reuse |
| Stock Entry | Stock Entry | **Full** | Reuse (Material Issue/Receipt) |
| Stock Reconciliation | Stock Reconciliation | **Full** | Reuse |
| Reorder Levels | Item.reorder_level | **Full** | Reuse |
| Stock Movements | Stock Ledger Entry | **Full** | Reuse (read-only view) |
| Class Kits | Product Bundle | **Partial** | Custom DocType `Stationery Kit` linking to Items |
| Department Budgets | Budget | **Partial** | Custom DocType `Stationery Budget` (yearly per class/dept) |
| Stock Audits | Stock Reconciliation | **Partial** | Custom DocType `Stock Audit` with lines |
| QR/Barcode Scanning | Item.barcode | **Full** | Reuse + Frontend scanner |

**Verdict**: **Excellent fit** (~90%). Only class kits, department budgets, and audit tracking need custom DocTypes. Core inventory uses standard ERPNext Stock/Buying.

---

### 5. Uniform Management

| Requirement | ERPNext Standard (Stock/Selling) | Gap | Solution |
|-------------|----------------------------------|-----|----------|
| Uniform Items | Item | **Full** | Reuse Item |
| Size-wise Variants | Item Variants (Attribute: Size) | **Full** | Reuse Item Variant |
| Student Size Profiles | - | **Full** | Custom DocType `Student Uniform Size` |
| Uniform Sets | Product Bundle | **Partial** | Custom DocType `Uniform Set` (class/gender + items) |
| Parent Pre-orders | Sales Order | **Partial** | Reuse Sales Order + Custom status flow |
| Order Tracking | Sales Order + Dashboard | **Full** | Reuse + Custom UI |
| Purchase & Delivery | Purchase Order/Receipt | **Full** | Reuse Buying flow |
| Exchanges/Returns | Sales Return + Stock Entry | **Partial** | Custom `Uniform Exchange` DocType |
| Stock Availability | Bin (Real-time) | **Full** | Reuse |
| Seasonal Planning | - | **Full** | Custom logic + Reports |

**Verdict**: **Good fit** (~75%). Core inventory uses Item Variants. Custom DocTypes needed for sets, size profiles, exchanges.

---

### 6. Fee Management

| Requirement | ERPNext Standard (Accounts/Selling) | Gap | Solution |
|-------------|-------------------------------------|-----|----------|
| Fee Categories | Item Group / Account | **Partial** | Custom DocType `Fee Head` (maps to Income Account) |
| Fee Structures | Pricing Rule | **Partial** | Custom DocType `Fee Structure` (class/term/head) |
| Class-wise Fees | Pricing Rule (Customer Group) | **Partial** | Custom DocType |
| Term-wise Fees | - | **Full** | Custom DocType (linked to Academic Year Terms) |
| Student Fee Accounts | Sales Invoice | **Partial** | Custom DocType `Student Fee` (links to Sales Invoice) |
| Instalments | Payment Terms Template | **Partial** | Custom logic splitting Student Fee |
| Concessions | Discount / Pricing Rule | **Partial** | Custom DocType `Concession` (approval workflow) |
| Scholarships | - | **Full** | Custom DocType (type: Scholarship) |
| Late Fees | - | **Full** | Scheduled job + Fee Adjustment |
| Fee Collection | Payment Entry | **Full** | Reuse Payment Entry (links to Sales Invoice) |
| Payment History | Payment Entry + GL Entry | **Full** | Reuse |
| Receipts | POS Invoice / Custom Print | **Full** | Custom Print Format for Fee Receipt |
| Refund Requests | Journal Entry / Credit Note | **Partial** | Custom DocType `Refund` + Workflow |
| Outstanding Reports | Receivables Report | **Partial** | Custom Query Report on Student Fee |
| Defaulter Lists | - | **Full** | Custom Query Report |
| Daily Collection | POS Closing / Custom | **Partial** | Custom DocType `Day Closing` |

**Verdict**: **Moderate fit** (~50%). ERPNext Accounts provides the accounting backbone (Sales Invoice, Payment Entry, GL), but fee structure, student fee tracking, concessions, and refunds need custom DocTypes that integrate with standard accounting.

**Critical**: Must maintain accounting integrity. Every fee payment → Payment Entry → GL Entry.

---

### 7. Transport Management

| Requirement | ERPNext Standard | Gap | Solution |
|-------------|------------------|-----|----------|
| School Buses | Vehicle (Setup) | **Full** | Reuse `Vehicle` DocType + custom fields |
| Drivers/Attendants | Driver (Setup) | **Full** | Reuse `Driver` DocType + custom fields (type: driver/attendant) |
| Routes | - | **Full** | Custom DocType `Route` |
| Route Stops | - | **Full** | Custom DocType `Stop` (with GPS lat/lng) |
| Student Allocation | - | **Full** | Custom DocType `Transport Allocation` |
| Bus Capacity | Vehicle.seating_capacity | **Full** | Reuse + validation |
| Transport Fees | Fee Head + Student Fee | **Full** | Integrate with Fee Management |
| Document Expiry | Vehicle.insurance_expiry etc. | **Partial** | Custom DocType `Transport Document` (multiple doc types) |
| Fuel Records | - | **Full** | Custom DocType `Fuel Log` |
| Maintenance Records | Vehicle Maintenance (if exists) | **Partial** | Custom DocType `Maintenance Record` |
| Trip Management | - | **Full** | Custom DocType `Bus Trip` |
| Boarding Attendance | - | **Full** | Custom DocType `Boarding Record` |
| GPS Tracking | - | **Full** | Custom DocType `Bus Location` + Leaflet frontend |
| Route Maps | - | **Full** | Leaflet integration |
| Parent Bus Tracking | - | **Full** | Parent portal + Realtime updates |

**Verdict**: **Poor fit** (~20%). Only Vehicle and Driver DocTypes exist in standard ERPNext. All transport operations require custom DocTypes.

---

### 8. Library Management

| Requirement | ERPNext Standard | Gap | Solution |
|-------------|------------------|-----|----------|
| Book Catalogue | - | **Full** | Custom DocType `Library Book` |
| Book Copies (Accession) | - | **Full** | Custom DocType `Library Copy` (unique accession_no) |
| Library Membership | - | **Full** | Custom DocType `Library Membership` (or reuse Student) |
| Book Issue | - | **Full** | Custom DocType `Library Loan` |
| Book Return | - | **Full** | Update Library Loan |
| Renewal | - | **Full** | Library Loan.renewals counter |
| Due Dates | - | **Full** | Library Loan.due_date |
| Overdue Fines | - | **Full** | Library Loan.fine_amount → Fee Management |
| Lost Books | - | **Full** | Library Loan.lost flag + fee |
| QR Labels | - | **Full** | Print format with QR code |
| Availability Status | - | **Full** | Library Copy.status enum |

**Verdict**: **No fit** (0%). Entirely custom module. No standard ERPNext library functionality.

---

### 9. Hostel Management

| Requirement | ERPNext Standard | Gap | Solution |
|-------------|------------------|-----|----------|
| Hostel Master | - | **Full** | Custom DocType `Hostel` |
| Room Master | - | **Full** | Custom DocType `Hostel Room` |
| Bed Capacity | - | **Full** | Hostel Room.capacity |
| Student Allocation | - | **Full** | Custom DocType `Hostel Allocation` |
| Room Transfers | - | **Full** | New Allocation + End old |
| Hostel Fees | Fee Head + Student Fee | **Full** | Integrate with Fee Management |
| Student Outpasses | - | **Full** | Custom DocType `Hostel Outpass` + Workflow |
| Roll-call Attendance | - | **Full** | Custom DocType `Hostel Roll Call` |
| Late-return Alerts | - | **Full** | Scheduled job + Notification |
| Mess Menu | - | **Full** | Custom DocType `Mess Menu` |

**Verdict**: **No fit** (0%). Entirely custom module.

---

### 10. Asset Management

| Requirement | ERPNext Standard (Assets) | Gap | Solution |
|-------------|---------------------------|-----|----------|
| Asset Register | Asset | **Full** | **Reuse fully** |
| Asset Locations | Location | **Full** | **Reuse fully** |
| Asset Assignment | Asset Movement | **Full** | **Reuse fully** |
| Depreciation | Depreciation Schedule | **Full** | **Reuse fully** (automatic) |
| Maintenance | Asset Maintenance | **Full** | **Reuse fully** |
| Repairs | Asset Repair | **Full** | **Reuse fully** |
| Physical Verification | - | **Partial** | Custom verification workflow on Asset |
| Asset Disposal | Asset Disposal | **Full** | **Reuse fully** |
| Warranty Expiry Alerts | Asset.warranty_expiry | **Partial** | Scheduled job + Notification |

**Verdict**: **Excellent fit** (~95%). ERPNext Assets module is comprehensive. Only custom frontend and verification workflow needed.

---

### 11. Human Resource Management

| Requirement | ERPNext Standard (HR - basic) | HRMS (Full) | Gap | Solution |
|-------------|-------------------------------|-------------|-----|----------|
| Employee Master | Employee | Employee | **HRMS not installed** | Use basic `Employee` or custom `Staff Profile` |
| Staff Attendance | Attendance | Attendance | **HRMS not installed** | Custom `Staff Attendance` or reuse basic `Attendance` |
| Leave Applications | Leave Application | Leave Application | **HRMS not installed** | Custom `Leave Request` |
| Leave Approvals | Leave Application Workflow | Leave Application Workflow | **HRMS not installed** | Custom Workflow |
| Leave Balances | Leave Allocation | Leave Allocation | **HRMS not installed** | Custom `Leave Allocation` |
| Staff Documents | Employee Document | Employee Document | **Partial** | Custom `Staff Document` |
| Department Management | Department | Department | **Full** | Reuse `Department` |

**Verdict**: **Basic HR in ERPNext is minimal**. HRMS provides full functionality but is **NOT installed**.

**Recommendation**: 
- Option A: Install `frappe/hrms` (check v16 compatibility)
- Option B: Build minimal HR in `school` app (Staff Profile, Attendance, Leave)
- Option C: Use basic ERPNext Employee + custom extensions

**Decision**: Build minimal HR in `school` app to avoid additional dependency.

---

### 12. Communication & Notifications

| Requirement | ERPNext Standard | Gap | Solution |
|-------------|------------------|-----|----------|
| Circulars/Announcements | - | **Full** | Custom DocType `Circular` |
| Events | - | **Full** | Custom DocType `School Event` |
| Parent/Staff Notifications | Notification Log | **Partial** | Custom Notification templates + Realtime |
| Fee Reminders | - | **Full** | Scheduled job + Email/SMS |
| Attendance Alerts | - | **Full** | Scheduled job + Notification |
| Library Reminders | - | **Full** | Scheduled job + Notification |
| Transport Alerts | - | **Full** | Scheduled job + Notification |
| Hostel Alerts | - | **Full** | Scheduled job + Notification |
| Notification History | Notification Log | **Full** | Reuse |
| SMS/WhatsApp Integration | - | **Full** | Configurable external service (webhook) |

**Verdict**: **Partial fit** (~40%). Frappe Notification/Email Queue provides infrastructure. Custom DocTypes for content, scheduled jobs for triggers.

---

### 13. Reports & Analytics

| Requirement | ERPNext Standard | Gap | Solution |
|-------------|------------------|-----|----------|
| Query Reports | Report Builder | **Full** | Reuse for standard reports |
| Script Reports | Server Scripts | **Full** | Custom Python reports |
| Filters/Charts | Report Builder | **Full** | Reuse |
| Excel Export | Standard | **Full** | Reuse |
| PDF Printing | Print Format | **Full** | Reuse |
| Custom Analytics | - | **Full** | Custom APIs + Frontend charts |

**Verdict**: **Good fit** (~80%). Reporting infrastructure exists. Custom reports needed for school-specific metrics.

---

### 14. Parent & Driver Portals

| Requirement | ERPNext Standard | Gap | Solution |
|-------------|------------------|-----|----------|
| Role-based Portal | Portal User / Website | **Partial** | Custom Vue.js frontend with role guards |
| Parent: Child Data Isolation | User Permission | **Full** | User Permission on Student (parent = guardian user) |
| Driver: Transport Isolation | User Permission | **Full** | User Permission on Bus/Route |
| Parent: Attendance/Fees/Uniforms | - | **Full** | Custom portal views |
| Driver: Boarding/GPS | - | **Full** | Custom portal views |

**Verdict**: **Infrastructure exists** (User Permissions, Portal). **Custom frontend required** for modern UI.

---

## Summary: Reuse vs Custom

| Category | Standard ERPNext | Custom in School App |
|----------|------------------|---------------------|
| **Academic Core** | 0% (Education not installed) | 100% (Student, Guardian, Class, Section, Enrolment, Attendance) |
| **Inventory (Stationery)** | 90% (Item, Warehouse, Supplier, MR, PO, PR, Stock Entry) | 10% (Kits, Budgets, Audits) |
| **Inventory (Uniforms)** | 75% (Item Variants, Stock, Buying, Selling) | 25% (Sets, Size Profiles, Exchanges) |
| **Fees/Accounting** | 50% (Sales Invoice, Payment Entry, GL, Accounts) | 50% (Fee Head, Structure, Student Fee, Concession, Refund) |
| **Transport** | 20% (Vehicle, Driver) | 80% (Routes, Stops, Allocations, Trips, GPS, Documents) |
| **Library** | 0% | 100% |
| **Hostel** | 0% | 100% |
| **Assets** | 95% | 5% (Verification, Frontend) |
| **HR** | 10% (Basic Employee, Department) | 90% (Attendance, Leave, Documents) |
| **Notifications** | 40% (Email Queue, Notification Log) | 60% (Templates, Triggers, SMS/WhatsApp) |
| **Reports** | 80% (Report Builder, Print) | 20% (Custom Script Reports) |
| **Portals** | 30% (User Permissions) | 70% (Custom Frontend) |

## Dependency Decisions

### 1. Frappe Education
- **Status**: NOT installed
- **Impact**: High - Academic core (Student, Class, Attendance) missing
- **Options**:
  - Install `frappe/education` v16 branch
  - Build custom in `school` app
- **Decision**: **Build custom in `school` app**. Education app may have different data model than reference project. Custom gives full control.

### 2. Frappe HRMS
- **Status**: NOT installed
- **Impact**: Medium - HR functionality missing
- **Options**:
  - Install `frappe/hrms` v16 branch
  - Build minimal HR in `school` app
- **Decision**: **Build minimal HR in `school` app**. School HR needs are specific (teachers, leave, attendance). HRMS is heavy.

### 3. ERPNext Assets
- **Status**: INSTALLED (module available)
- **Impact**: High - Full asset management available
- **Decision**: **Reuse fully**. Only custom frontend and verification workflow.

### 4. ERPNext Stock/Buying/Accounts
- **Status**: INSTALLED
- **Impact**: High - Core inventory and accounting
- **Decision**: **Reuse maximally**. Custom DocTypes only for school-specific workflows that integrate with standard transactions.

## Recommended Custom DocTypes (Priority Order)

### Phase 2 - Academic Core (Highest Priority)
1. `Academic Year` - with Terms child table
2. `School Class` - grade, sections
3. `Section` - class teacher, students
4. `Student` - admission_no, guardians, class, section, status
5. `Guardian` - contact info, linked to User (for parent portal)
6. `Student Guardian` - link table (relation, is_primary)
7. `Enrolment` - student, academic_year, class, section, outcome
8. `Student Attendance` - student, section, date, status (unique: student+date)

### Phase 3 - Inventory Extensions
9. `Stationery Kit` - class, items (child table)
10. `Stationery Budget` - academic_year, class/dept, amount
11. `Stock Audit` - lines with system/counted qty
12. `Uniform Item` - extends Item (category, gender)
13. `Uniform Variant` - extends Item Variant (size, stock)
14. `Uniform Set` - class/gender, items
15. `Student Uniform Size` - student, item, size
16. `Uniform Order` - student, lines, status
17. `Uniform Exchange` - order, from/to variant, reason

### Phase 4 - Fee Extensions
18. `Fee Head` - name, type, account, late_fee_applies
19. `Fee Structure` - academic_year, class, term, fee_head, amount, due_date, instalments
20. `Student Fee` - student, academic_year, term, fee_head, amount, paid, balance, status
21. `Concession` - student, type, fee_head, value, status (workflow)
22. `Refund` - payment, student, amount, reason, status (workflow)
23. `Fee Adjustment` - student_fee, amount, reason, status (workflow)
24. `Day Closing` - date, totals, cash_counted, difference

### Phase 5 - Campus Operations
25. `Route` - code, name, bus, stops
26. `Stop` - route, sequence, name, lat, lng, pickup/drop time, fee
27. `Transport Allocation` - student, academic_year, bus, route, stop, dates
28. `Transport Document` - bus/staff, type, expiry, file
29. `Maintenance Record` - bus, date, type, cost, odometer
30. `Fuel Log` - bus, date, litres, cost, odometer
31. `Bus Trip` - bus, type (pickup/drop), start/end time
32. `Trip Stop Event` - trip, stop, notified_at
33. `Bus Location` - bus, lat, lng, speed, recorded_at
34. `Boarding Record` - trip, student, event (boarded/alighted), method
35. `Library Book` - title, author, isbn, category, copies
36. `Library Copy` - book, accession_no, status, price
37. `Library Loan` - copy, student/staff, dates, fine, status
38. `Hostel` - name, type, warden, fee_per_term
39. `Hostel Room` - hostel, room_no, capacity, fee_override
40. `Hostel Allocation` - student, room, bed, academic_year, dates
41. `Hostel Outpass` - student, out_at, expected_return, returned_at, status
42. `Hostel Roll Call` - hostel, date, session, student, status
43. `Mess Menu` - hostel, date, meals

### Phase 5 - HR (Minimal)
44. `Staff Profile` - employee_code, user, designation, department, joining_date
45. `Staff Document` - staff, title, expiry, file
46. `Leave Type` - name, days_per_year, carry_forward
47. `Leave Allocation` - staff, leave_type, academic_year, days
48. `Leave Request` - staff, leave_type, dates, days, reason, status (workflow)
49. `Staff Attendance` - staff, date, status, source (unique: staff+date)

### Phase 6 - Communication
50. `Circular` - title, body, audience, classes, sent_at
51. `School Event` - title, date, type, audience
52. `Notification Setting` - key, enabled, config (automation triggers)

## Integration Points with Standard ERPNext

| Custom DocType | Standard ERPNext Link | Transaction Created |
|----------------|----------------------|---------------------|
| Stationery Request | Material Request | Stock Entry (Material Issue) |
| Purchase Order (Stationery) | Purchase Order | Purchase Receipt → Stock Entry |
| Uniform Order | Sales Order | Sales Invoice → Payment Entry |
| Student Fee | Sales Invoice | Payment Entry → GL Entry |
| Payment Collection | Payment Entry | GL Entry |
| Concession | Sales Invoice (Discount) | Journal Entry (if separate) |
| Refund | Payment Entry (Receive) + Credit Note | GL Entry |
| Transport Fee | Student Fee (Fee Head: Transport) | Same as Fee |
| Hostel Fee | Student Fee (Fee Head: Hostel) | Same as Fee |
| Library Fine | Student Fee (Fee Head: Library) | Same as Fee |
| Asset Purchase | Purchase Receipt → Asset | Asset Capitalization |
| Staff Salary | Payroll (if HRMS) / Journal Entry | Salary Slip / GL Entry |

## Conclusion

The School ERP requires significant custom development for academic, transport, library, hostel, and HR modules. However, inventory (stationery/uniforms), accounting (fees), and assets can heavily leverage ERPNext standard functionality. The custom `school` app should focus on:

1. **Academic data model** (Student, Class, Attendance) - Foundation for all modules
2. **Workflow orchestration** connecting school processes to ERPNext transactions
3. **Custom frontend** providing modern UX over standard backend
4. **Integration layer** ensuring accounting integrity and stock accuracy