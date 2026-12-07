# School ERP Database Design

## Overview

This document defines the complete DocType architecture for the School ERP application. Each DocType specification includes purpose, fields, relationships, constraints, permissions, and integration points with ERPNext standard DocTypes.

## Naming Conventions

- **DocType Names**: PascalCase, singular (e.g., `Student`, `Fee Structure`)
- **Field Names**: snake_case (e.g., `admission_no`, `fee_head`)
- **Child Tables**: `{Parent} {Child}` (e.g., `Fee Structure Item`)
- **Link Fields**: `{doctype_lowercase}` (e.g., `student`, `academic_year`)
- **Naming Series**: `{MODULE}-{YYYY}-{####}` (e.g., `STU-2026-0001`, `FEE-2026-0001`)

## Module: Academic Core

### 1. Academic Year

**Purpose**: Define academic years with terms for fee structures, enrolments, and reporting.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `name` | Data | - | Yes | Yes | Format: "2026-27" |
| `year_start_date` | Date | - | Yes | - | Academic year start |
| `year_end_date` | Date | - | Yes | - | Academic year end |
| `is_current` | Check | - | - | - | Only one current per system |
| `closed_on` | Datetime | - | - | - | When year was closed |
| `preorder_open` | Check | - | - | - | Uniform pre-orders open |
| `preorder_opens_on` | Datetime | - | - | - | Pre-order open date |

**Child Table: Academic Year Term**

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `term_name` | Data | - | Yes | e.g., "Term 1", "Term 2" |
| `sequence` | Int | - | Yes | Order (1, 2, 3) |
| `start_date` | Date | - | Yes | Term start |
| `end_date` | Date | - | Yes | Term end |
| `fee_due_date` | Date | - | - | Default fee due date for term |
| `dues_generated_on` | Datetime | - | - | When fee dues were generated |

**Constraints**: 
- Unique: `name`
- Only one `is_current = 1` (validate on save)
- Terms: unique (academic_year, sequence), dates within year range

**Permissions**: 
- School Admin: Read, Write, Create, Delete
- Principal: Read, Write
- Accountant: Read
- Others: Read (if linked)

---

### 2. School Class

**Purpose**: Define classes/grades (e.g., "Class 1", "LKG", "UKG").

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `class_name` | Data | - | Yes | Yes | Display name |
| `grade_level` | Int | - | Yes | - | Numeric grade (1, 2, ... -1 for LKG, -2 for UKG) |
| `description` | Text | - | - | - | Optional description |
| `is_active` | Check | - | - | - | Default 1 |

**Child Table: Section**

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `section_name` | Data | - | Yes | e.g., "A", "B", "C" |
| `class_teacher` | Link | Employee/User | - | Teacher responsible |
| `max_students` | Int | - | - | Capacity limit |
| `is_active` | Check | - | - | Default 1 |

**Constraints**: Unique (class, section_name)

**Permissions**: 
- School Admin: Full
- Principal: Read, Write
- Teacher: Read (own class/section)
- Accountant: Read

---

### 3. Guardian

**Purpose**: Parent/guardian information linked to User for portal access.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `first_name` | Data | - | Yes | - | |
| `last_name` | Data | - | - | - | |
| `phone` | Phone | - | Yes | Yes | Primary contact |
| `alt_phone` | Phone | - | - | - | |
| `email` | Data | - | - | Yes (if set) | For notifications |
| `occupation` | Data | - | - | - | |
| `address` | Text | - | - | - | |
| `user` | Link | User | - | Yes (if set) | Portal access |
| `id_proof_type` | Select | Aadhar, PAN, Passport, Driving License, Other | - | - | |
| `id_proof_number` | Data | - | - | - | |
| `photo` | Attach Image | - | - | - | |

**Computed**: `full_name` = first_name + " " + last_name

**Permissions**:
- School Admin: Full
- Guardian (User Permission): Read own record only
- Teacher: Read (linked students)

---

### 4. Student

**Purpose**: Central student master record. All modules reference this.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `admission_no` | Data | - | Yes | Yes | Naming series: `STU-.YYYY.-` |
| `first_name` | Data | - | Yes | - | |
| `last_name` | Data | - | - | - | |
| `gender` | Select | Male, Female, Other | Yes | - | |
| `date_of_birth` | Date | - | - | - | |
| `blood_group` | Select | A+, A-, B+, B-, AB+, AB-, O+, O- | - | - | |
| `photo` | Attach Image | - | - | - | |
| `admission_date` | Date | - | Yes | - | Default today |
| `academic_year` | Link | Academic Year | Yes | - | Current academic year |
| `school_class` | Link | School Class | Yes | - | Current class |
| `section` | Link | Section | - | - | Current section |
| `roll_no` | Data | - | - | Unique (class+section+roll) | Class roll number |
| `status` | Select | Active, Left, Graduated, Transferred | Yes | - | Default: Active |
| `left_on` | Date | - | - | - | If status = Left |
| `left_reason` | Text | - | - | - | |
| `address` | Text | - | - | - | |
| `emergency_phone` | Phone | - | - | - | |
| `medical_notes` | Text | - | - | - | Confidential |
| `is_staff_child` | Check | - | - | - | Fee concession eligibility |
| `staff_parent` | Link | Employee | - | - | If is_staff_child |
| `previous_school` | Data | - | - | - | |
| `transfer_certificate_no` | Data | - | - | - | |
| `transfer_certificate_date` | Date | - | - | - | |

**Child Table: Student Guardian**

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `guardian` | Link | Guardian | Yes | |
| `relation` | Select | Father, Mother, Guardian, Other | Yes | |
| `is_primary` | Check | - | - | Only one primary per student |
| `is_emergency_contact` | Check | - | - | |
| `receives_notifications` | Check | - | - | Default 1 |

**Constraints**:
- Unique: `admission_no`
- Unique: (school_class, section, roll_no) where roll_no is set
- One primary guardian per student
- Guardians linked via child table (many-to-many)

**Permissions**:
- School Admin: Full
- Principal: Read, Write
- Teacher: Read (own class/section via User Permission)
- Accountant: Read (fee-related)
- Librarian: Read (library-related)
- Transport Manager: Read (transport-related)
- Hostel Warden: Read (hostel-related)
- Parent (User Permission): Read own children only
- **Sensitive fields** (medical_notes, emergency_phone): Restricted to Admin, Principal, Nurse role

---

### 5. Enrolment

**Purpose**: Historical record of student's class/section per academic year. Created on admission, promotion, transfer.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `student` | Link | Student | Yes | Yes (student+academic_year) | |
| `academic_year` | Link | Academic Year | Yes | - | |
| `school_class` | Link | School Class | Yes | - | |
| `section` | Link | Section | - | - | |
| `enrolment_date` | Date | - | Yes | - | |
| `outcome` | Select | Promoted, Graduated, Left, Detained, Transferred | - | - | Set at year-end |
| `promoted_to_class` | Link | School Class | - | - | If promoted |
| `promoted_to_section` | Link | Section | - | - | If promoted |
| `remarks` | Text | - | - | - | |

**Constraints**: Unique (student, academic_year)

**Permissions**: 
- School Admin: Full
- Principal: Read, Write
- Teacher: Read (own class)

---

### 6. Student Attendance

**Purpose**: Daily attendance per student per section. Marked by class teacher.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `student` | Link | Student | Yes | Yes (student+date) | |
| `section` | Link | Section | Yes | - | Denormalized for queries |
| `date` | Date | - | Yes | - | |
| `status` | Select | Present, Absent, Leave, Late, Half Day | Yes | - | |
| `marked_by` | Link | User | Yes | - | Teacher who marked |
| `marked_on` | Datetime | - | Yes | - | Auto: now() |
| `note` | Text | - | - | - | Reason for absence/leave |
| `leave_application` | Link | Leave Application | - | - | If status = Leave |
| `parent_notified_on` | Datetime | - | - | - | When parent was notified |
| `corrected_on` | Datetime | - | - | - | If corrected |
| `corrected_by` | Link | User | - | - | |
| `correction_reason` | Text | - | - | - | |

**Constraints**: 
- Unique: (student, date) — prevents duplicate marking
- Student must be Active and in the section on that date

**Workflow**: 
- Draft → Submitted (marked)
- Correction: Cancel → New record (audit trail)

**Permissions**:
- School Admin: Full
- Teacher (class_teacher of section): Create, Read, Write (same day), Cancel (with reason)
- Principal: Read, Write
- Parent: Read (own child via User Permission)

---

## Module: Stationery Management

### 7. Stationery Request

**Purpose**: Teacher/department requests for stationery. Extends ERPNext Material Request workflow.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `request_no` | Data | Naming Series: `SRQ-.YYYY.-` | Yes | Auto |
| `requested_by` | Link | User | Yes | Teacher/Staff |
| `request_type` | Select | Class, Department, Personal, Event | Yes | |
| `school_class` | Link | School Class | If Class | |
| `section` | Link | Section | If Class | |
| `department` | Link | Department | If Department | |
| `purpose` | Text | - | - | |
| `status` | Select | Draft, Pending, Approved, Partially Approved, Rejected, Issued, Cancelled | Yes | Default: Draft |
| `approved_by` | Link | User | - | Store Manager |
| `approved_on` | Datetime | - | - | |
| `rejection_reason` | Text | - | - | |
| `issued_by` | Link | User | - | Store Keeper |
| `issued_on` | Datetime | - | - | |
| `expected_date` | Date | - | - | |

**Child Table: Stationery Request Item**

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `item` | Link | Item | Yes | Stationery item (is_stock_item=1) |
| `qty_requested` | Float | - | Yes | |
| `qty_approved` | Float | - | - | Set by approver |
| `qty_issued` | Float | - | - | Default 0, updated on issue |
| `uom` | Link | UOM | Yes | From item |
| `rate` | Currency | - | - | For budget tracking |
| `remarks` | Text | - | - | |

**Integration**: On Approve + Issue → Create **Stock Entry** (Material Issue) from Main Store to Class/Department Warehouse.

**Workflow**: Draft → Pending → Approved/Rejected → Issued

**Permissions**:
- Teacher: Create own, Read own
- Store Manager: Read all, Approve/Reject
- Store Keeper: Read approved, Issue
- Principal: Read all

---

### 8. Stationery Kit

**Purpose**: Pre-defined kit of stationery items for a class (e.g., "Class 5 Standard Kit").

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `kit_name` | Data | - | Yes | |
| `school_class` | Link | School Class | Yes | |
| `academic_year` | Link | Academic Year | Yes | |
| `is_active` | Check | - | - | Default 1 |
| `description` | Text | - | - | |

**Child Table: Stationery Kit Item**

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `item` | Link | Item | Yes | |
| `qty` | Float | - | Yes | Per student |
| `uom` | Link | UOM | Yes | |

**Child Table: Kit Issue**

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `section` | Link | Section | - | If issued to whole section |
| `student_count` | Int | - | Yes | Number of kits issued |
| `issued_by` | Link | User | Yes | |
| `issued_on` | Datetime | - | Yes | |

**Integration**: On Issue → Create **Stock Entry** (Material Issue) for each item × student_count.

---

### 9. Stationery Budget

**Purpose**: Annual budget limit per class or department.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `academic_year` | Link | Academic Year | Yes | Yes (year+class+dept) | |
| `school_class` | Link | School Class | - | - | Either class or dept |
| `department` | Link | Department | - | - | |
| `budget_amount` | Currency | - | Yes | - | Annual limit |
| `spent_amount` | Currency | - | - | - | Computed |
| `balance` | Currency | - | - | - | Computed |

**Validation**: On Stationery Request approve, check budget not exceeded.

---

### 10. Stock Audit

**Purpose**: Periodic physical stock verification.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `audit_no` | Data | Naming Series: `SAU-.YYYY.-` | Yes | |
| `audit_date` | Date | - | Yes | |
| `warehouse` | Link | Warehouse | Yes | |
| `conducted_by` | Link | User | Yes | |
| `status` | Select | In Progress, Completed, Cancelled | Yes | |
| `notes` | Text | - | - | |

**Child Table: Stock Audit Item**

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `item` | Link | Item | Yes | |
| `system_qty` | Float | - | Yes | From Bin |
| `counted_qty` | Float | - | - | Physical count |
| `difference` | Float | - | - | Computed |
| `valuation_rate` | Currency | - | - | For value diff |
| `remarks` | Text | - | - | |

**On Complete**: Create **Stock Entry** (Material Receipt/Issue) for differences.

---

## Module: Uniform Management

### 11. Uniform Item

**Purpose**: Master uniform item (Shirt, Pant, Skirt, Shoes, etc.). Extends ERPNext Item.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `item` | Link | Item | Yes | Links to ERPNext Item (is_stock_item=1, has_variants=1) |
| `category` | Select | Shirt, Pant, Skirt, Shorts, Shoes, Socks, Belt, Tie, ID Card, Sweater, Badge, Other | Yes | |
| `gender` | Select | Boys, Girls, Unisex | Yes | Default: Unisex |
| `description` | Text | - | - | |
| `is_active` | Check | - | - | Default 1 |

**Note**: Actual size variants managed via ERPNext **Item Variant** (attribute: Size).

---

### 12. Uniform Set

**Purpose**: Complete uniform set for a class/gender combination.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `set_name` | Data | - | Yes | e.g., "Class 5 Boys Summer Set" |
| `school_class` | Link | School Class | - | Null = all classes |
| `gender` | Select | Boys, Girls, Unisex | Yes | |
| `academic_year` | Link | Academic Year | Yes | |
| `is_active` | Check | - | - | Default 1 |

**Child Table: Uniform Set Item**

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `uniform_item` | Link | Uniform Item | Yes | |
| `item_variant` | Link | Item Variant | Yes | Specific size variant (or leave for parent to choose) |
| `qty` | Int | - | Yes | Default 1 |
| `is_mandatory` | Check | - | - | Default 1 |

---

### 13. Student Uniform Size

**Purpose**: Track student's size for each uniform item for pre-orders.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `student` | Link | Student | Yes | Yes (student+uniform_item) | |
| `uniform_item` | Link | Uniform Item | Yes | - | |
| `size` | Data | - | Yes | e.g., "32", "M", "6" |
| `size_order` | Int | - | - | For sorting |
| `last_ordered_on` | Date | - | - | |
| `notes` | Text | - | - | |

---

### 14. Uniform Order

**Purpose**: Student/parent uniform order. Integrates with Sales Order.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `order_no` | Data | Naming Series: `UOR-.YYYY.-` | Yes | |
| `student` | Link | Student | Yes | |
| `academic_year` | Link | Academic Year | Yes | |
| `order_type` | Select | Regular, Pre-order | Yes | |
| `placed_by` | Link | User | Yes | Parent or Counter staff |
| `placed_on` | Datetime | - | Yes | |
| `status` | Select | Draft, Ordered, Paid, Ready, Delivered, Cancelled, Exchanged | Yes | |
| `total_amount` | Currency | - | - | Computed |
| `paid_amount` | Currency | - | - | Default 0 |
| `balance_amount` | Currency | - | - | Computed |
| `payment_status` | Select | Unpaid, Partial, Paid | - | |
| `delivered_on` | Date | - | - | |
| `delivery_notes` | Text | - | - | |
| `sales_order` | Link | Sales Order | - | ERPNext link |

**Child Table: Uniform Order Item**

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `uniform_item` | Link | Uniform Item | Yes | |
| `item_variant` | Link | Item Variant | Yes | Specific size |
| `qty` | Int | - | Yes | |
| `rate` | Currency | - | Yes | |
| `amount` | Currency | - | - | Computed |
| `qty_delivered` | Int | - | - | Default 0 |
| `qty_returned` | Int | - | - | Default 0 |
| `qty_exchanged` | Int | - | - | Default 0 |

**Child Table: Uniform Exchange**

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `exchange_type` | Select | Exchange, Return | Yes | |
| `from_variant` | Link | Item Variant | Yes | |
| `to_variant` | Link | Item Variant | If Exchange | |
| `qty` | Int | - | Yes | |
| `price_difference` | Currency | - | - | +/- |
| `reason` | Text | - | - | |
| `processed_by` | Link | User | Yes | |
| `processed_on` | Datetime | - | Yes | |

**Integration**: 
- On Order → Create **Sales Order** (ERPNext)
- On Payment → **Payment Entry** against Sales Order
- On Deliver → **Delivery Note** or **Stock Entry** (Material Issue)

---

## Module: Fee Management

### 15. Fee Head

**Purpose**: Category of fee (Tuition, Transport, Hostel, Library, etc.). Maps to Income Account.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `fee_head_name` | Data | - | Yes | Yes | |
| `fee_type` | Select | Tuition, Transport, Hostel, Library, Uniform, Stationery, Exam, Activity, Other | Yes | - | |
| `income_account` | Link | Account | Yes | - | ERPNext Income Account |
| `late_fee_applicable` | Check | - | - | - | Default 1 |
| `late_fee_type` | Select | Fixed, Percentage | - | - | |
| `late_fee_value` | Float | - | - | - | Amount or % |
| `late_fee_frequency` | Select | Daily, Weekly, Monthly, One-time | - | - | |
| `is_active` | Check | - | - | - | Default 1 |
| `description` | Text | - | - | - | |

---

### 16. Fee Structure

**Purpose**: Fee amount per class, term, and fee head.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `academic_year` | Link | Academic Year | Yes | Yes (year+class+term+head) | |
| `school_class` | Link | School Class | Yes | - | |
| `term` | Link | Academic Year Term | - | - | Null = Annual |
| `fee_head` | Link | Fee Head | Yes | - | |
| `amount` | Currency | - | Yes | - | |
| `due_date` | Date | - | Yes | - | |
| `instalments` | Int | - | - | - | Default 1 |
| `instalment_frequency` | Select | Monthly, Quarterly, Half-yearly | - | - | If instalments > 1 |
| `is_active` | Check | - | - | - | Default 1 |

**Child Table: Fee Structure Concession Rule** (Optional)

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `concession_type` | Select | Sibling, Staff Child, Merit, EWS, Other | Yes | |
| `concession_percent` | Float | - | - | % or fixed |
| `concession_amount` | Currency | - | - | If fixed |
| `max_amount` | Currency | - | - | Cap |

---

### 17. Student Fee

**Purpose**: Individual fee record for a student. Links to Sales Invoice for accounting.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `student` | Link | Student | Yes | - | |
| `academic_year` | Link | Academic Year | Yes | - | |
| `term` | Link | Academic Year Term | - | - | |
| `fee_head` | Link | Fee Head | Yes | - | |
| `fee_structure` | Link | Fee Structure | - | - | Source |
| `transport_allocation` | Link | Transport Allocation | - | - | If Transport fee |
| `hostel_allocation` | Link | Hostel Allocation | - | - | If Hostel fee |
| `description` | Data | - | Yes | - | e.g., "Term 1 Tuition" |
| `amount` | Currency | - | Yes | - | Original amount |
| `concession_amount` | Currency | - | - | - | Default 0 |
| `late_fee_amount` | Currency | - | - | - | Default 0 |
| `adjustment_amount` | Currency | - | - | - | +/- manual adj |
| `paid_amount` | Currency | - | - | - | Default 0 |
| `balance_amount` | Currency | - | - | - | Computed |
| `due_date` | Date | - | Yes | - | |
| `instalment_no` | Int | - | - | - | If split |
| `status` | Select | Pending, Partial, Paid, Waived, Cancelled, Overdue | Yes | - | Default: Pending |
| `source` | Select | Structure, Transport, Hostel, Library, Manual, Import, Carry Forward | Yes | - | |
| `carried_from` | Link | Student Fee | - | - | Previous year balance |
| `last_reminder_sent` | Date | - | - | - | |
| `sales_invoice` | Link | Sales Invoice | - | - | Accounting link |

**Constraints**: 
- balance = amount - concession - adjustment + late_fee - paid
- Status auto: Paid if balance ≤ 0, Partial if paid > 0, Overdue if due_date passed

**Child Table: Payment Allocation**

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `payment_entry` | Link | Payment Entry | Yes | |
| `allocated_amount` | Currency | - | Yes | |
| `allocated_on` | Datetime | - | Yes | |

**Integration**: 
- On creation (if amount > 0) → Create **Sales Invoice** (Draft) linked to student's Customer
- On Payment → **Payment Entry** allocates to Sales Invoice → Updates Student Fee

---

### 18. Concession

**Purpose**: Fee concession/scholarship request with approval workflow.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `student` | Link | Student | Yes | |
| `academic_year` | Link | Academic Year | Yes | |
| `concession_type` | Select | Sibling, Staff Child, Merit, EWS, Sports, Other | Yes | |
| `fee_head` | Link | Fee Head | - | Null = all Tuition-type heads |
| `concession_mode` | Select | Percentage, Fixed Amount | Yes | |
| `concession_value` | Float | - | Yes | % or amount |
| `max_amount` | Currency | - | - | Cap if percentage |
| `reason` | Text | - | Yes | |
| `supporting_document` | Attach | - | - | |
| `status` | Select | Draft, Pending, Approved, Rejected, Cancelled | Yes | Default: Draft |
| `requested_by` | Link | User | Yes | |
| `requested_on` | Datetime | - | Yes | |
| `approved_by` | Link | User | - | |
| `approved_on` | Datetime | - | - | |
| `rejection_reason` | Text | - | - | |
| `applied_to_fees` | Check | - | - | If applied to Student Fee records |

**Workflow**: Draft → Pending → Approved/Rejected

**On Approve**: Update linked Student Fee records (concession_amount), regenerate Sales Invoice if submitted.

---

### 19. Refund

**Purpose**: Fee refund request with approval.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `payment_entry` | Link | Payment Entry | Yes | Original payment |
| `student` | Link | Student | Yes | |
| `refund_amount` | Currency | - | Yes | |
| `refund_reason` | Select | Overpayment, Withdrawal, Duplicate, Concession Approved, Other | Yes | |
| `description` | Text | - | Yes | |
| `waive_outstanding_fees` | Check | - | - | Also cancel pending fees |
| `refund_mode` | Select | Cash, Cheque, Bank Transfer, UPI, Adjust Against Fees | Yes | |
| `status` | Select | Draft, Pending, Approved, Rejected, Processed, Cancelled | Yes | |
| `requested_by` | Link | User | Yes | |
| `approved_by` | Link | User | - | |
| `processed_by` | Link | User | - | |
| `processed_on` | Datetime | - | - | |
| `journal_entry` | Link | Journal Entry | - | Accounting entry |
| `payment_entry_refund` | Link | Payment Entry | - | Refund payment |

**Workflow**: Draft → Pending → Approved → Processed

---

### 20. Day Closing

**Purpose**: End-of-day cash reconciliation for fee collection.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `date` | Date | - | Yes | Yes | |
| `branch` | Link | Branch | - | - | If multi-branch |
| `system_totals` | JSON | - | - | - | {Cash: 1000, UPI: 500, ...} |
| `cash_counted` | Currency | - | Yes | - | Physical cash |
| `bank_credited` | Currency | - | - | - | Non-cash per bank |
| `cash_deposited` | Currency | - | - | - | Cash deposited to bank |
| `difference` | Currency | - | - | - | Computed |
| `notes` | Text | - | - | - | |
| `closed_by` | Link | User | Yes | - | |
| `closed_on` | Datetime | - | Yes | - | |

**Child Table: Day Closing Payment**

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `payment_entry` | Link | Payment Entry | Yes | |
| `mode` | Select | Cash, Cheque, UPI, Card, Net Banking, Bank Transfer | Yes | |
| `amount` | Currency | - | Yes | |

---

## Module: Transport Management

### 21. Route

**Purpose**: Bus route with stops.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `route_code` | Data | - | Yes | Yes | e.g., "R01" |
| `route_name` | Data | - | Yes | - | e.g., "North Route" |
| `bus` | Link | Vehicle | - | - | Assigned bus |
| `driver` | Link | Driver | - | - | Primary driver |
| `attendant` | Link | Driver | - | - | Attendant (type=Attendant) |
| `description` | Text | - | - | - | |
| `is_active` | Check | - | - | - | Default 1 |
| `effective_from` | Date | - | - | - | |
| `effective_to` | Date | - | - | - | |

**Child Table: Route Stop**

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `stop_name` | Data | - | Yes | |
| `sequence` | Int | - | Yes | Order on route |
| `latitude` | Float | - | - | GPS |
| `longitude` | Float | - | - | GPS |
| `pickup_time` | Time | - | - | Morning pickup |
| `drop_time` | Time | - | - | Evening drop |
| `distance_km` | Float | - | - | From previous stop |
| `fee_amount` | Currency | - | - | Override for this stop |
| `is_pickup` | Check | - | - | Default 1 |
| `is_drop` | Check | - | - | Default 1 |

**Constraints**: Unique (route, sequence), Unique (route, stop_name)

---

### 22. Transport Allocation

**Purpose**: Student assigned to bus route for an academic year.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `student` | Link | Student | Yes | Yes (student+academic_year) | One active per year |
| `academic_year` | Link | Academic Year | Yes | - | |
| `bus` | Link | Vehicle | Yes | - | |
| `route` | Link | Route | Yes | - | |
| `stop` | Link | Route Stop | Yes | - | Boarding stop |
| `start_date` | Date | - | Yes | - | |
| `end_date` | Date | - | - | - | |
| `status` | Select | Active, Ended, Suspended | Yes | - | |
| `capacity_override` | Check | - | - | - | Allow over-capacity |
| `fee_override` | Currency | - | - | - | Override route fee |
| `fee_head` | Link | Fee Head | - | - | Transport fee head |
| `notes` | Text | - | - | |

**Validation**: 
- Bus capacity not exceeded (count Active allocations)
- Student not already allocated for same academic_year

**Integration**: On create (Active) → Create **Student Fee** for Transport fee head.

---

### 23. Transport Document

**Purpose**: Track bus/driver document expiry (Insurance, Fitness, Permit, Pollution, License).

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `document_type` | Select | Insurance, Fitness, Permit, Pollution, Driver License, Other | Yes | |
| `bus` | Link | Vehicle | - | Bus document |
| `driver` | Link | Driver | - | Driver document |
| `document_no` | Data | - | - | |
| `issue_date` | Date | - | - | |
| `expiry_date` | Date | - | Yes | |
| `file` | Attach | - | - | Scan copy |
| `last_alert_sent` | Datetime | - | - | |
| `is_current` | Check | - | - | Default 1 (false on renewal) |
| `renewal_of` | Link | Transport Document | - | Previous document |

**Scheduled Job**: Daily check for expiry within 30 days → Notification.

---

### 24. Maintenance Record

**Purpose**: Bus service and repair history.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `bus` | Link | Vehicle | Yes | |
| `service_date` | Date | - | Yes | |
| `service_type` | Select | Service, Repair, Tyres, Battery, AC, Other | Yes | |
| `description` | Text | - | Yes | |
| `odometer_km` | Int | - | - | |
| `cost` | Currency | - | - | Default 0 |
| `vendor` | Data | - | - | |
| `invoice_no` | Data | - | - | |
| `next_service_due_km` | Int | - | - | |
| `next_service_due_date` | Date | - | - | |
| `created_by` | Link | User | Yes | |

---

### 25. Fuel Log

**Purpose**: Bus fuel consumption tracking.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `bus` | Link | Vehicle | Yes | |
| `date` | Date | - | Yes | |
| `litres` | Float | - | Yes | |
| `cost` | Currency | - | Yes | |
| `odometer_km` | Int | - | - | |
| `fuel_type` | Select | Diesel, Petrol, CNG, Electric | - | |
| `created_by` | Link | User | Yes | |

---

### 26. Bus Trip

**Purpose**: Actual trip execution (Pickup/Drop).

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `bus` | Link | Vehicle | Yes | |
| `route` | Link | Route | Yes | |
| `trip_type` | Select | Pickup, Drop | Yes | |
| `driver` | Link | Driver | Yes | |
| `attendant` | Link | Driver | - | |
| `started_on` | Datetime | - | Yes | |
| `ended_on` | Datetime | - | - | |
| `started_by` | Link | User | Yes | Driver app |
| `status` | Select | In Progress, Completed, Cancelled | Yes | |
| `notes` | Text | - | - | |

**Child Table: Trip Stop Event**

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `stop` | Link | Route Stop | Yes | |
| `planned_time` | Time | - | - | From route |
| `actual_time` | Datetime | - | - | When bus arrived |
| `notified_on` | Datetime | - | - | Parent notification sent |

---

### 27. Boarding Record

**Purpose**: Student boarding/alighting on a trip.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `trip` | Link | Bus Trip | Yes | |
| `student` | Link | Student | Yes | |
| `stop` | Link | Route Stop | Yes | |
| `event_type` | Select | Boarded, Alighted | Yes | |
| `method` | Select | App, QR Scan, Manual, RFID | Yes | Default: Manual |
| `recorded_by` | Link | User | - | Driver/Attendant |
| `recorded_on` | Datetime | - | Yes | |
| `latitude` | Float | - | - | GPS at event |
| `longitude` | Float | - | - | |

**Constraints**: Unique (trip, student, event_type) — one board, one alight per trip.

---

### 28. Bus Location

**Purpose**: GPS tracking history for live map.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `bus` | Link | Vehicle | Yes | |
| `latitude` | Float | - | Yes | |
| `longitude` | Float | - | Yes | |
| `speed_kmh` | Float | - | - | |
| `heading` | Float | - | - | |
| `recorded_on` | Datetime | - | Yes | |
| `trip` | Link | Bus Trip | - | If during trip |

**Index**: (bus, recorded_on) for time-range queries.

---

## Module: Library Management

### 29. Library Book

**Purpose**: Bibliographic record (title-level).

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `title` | Data | - | Yes | |
| `author` | Data | - | - | |
| `isbn` | Data | - | - | |
| `publisher` | Data | - | - | |
| `edition` | Data | - | - | |
| `year` | Int | - | - | |
| `category` | Link | Library Category | - | |
| `subject` | Data | - | - | |
| `language` | Data | - | - | Default: English |
| `pages` | Int | - | - | |
| `description` | Text | - | - | |
| `cover_image` | Attach Image | - | - | |
| `total_copies` | Int | - | - | Computed |
| `available_copies` | Int | - | - | Computed |

---

### 30. Library Category

**Purpose**: Book categorization.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `category_name` | Data | - | Yes | e.g., Fiction, Science, Reference |
| `parent_category` | Link | Library Category | - | Hierarchy |
| `description` | Text | - | - | |

---

### 31. Library Copy

**Purpose**: Physical book copy with unique accession number.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `library_book` | Link | Library Book | Yes | - | |
| `accession_no` | Data | - | Yes | Yes | Unique barcode |
| `status` | Select | Available, Issued, Reserved, Lost, Damaged, Withdrawn, In Binding | Yes | - | Default: Available |
| `location` | Data | - | - | Shelf/Rack |
| `price` | Currency | - | - | |
| `acquired_on` | Date | - | - | |
| `acquisition_mode` | Select | Purchase, Donation, Grant | - | |
| `vendor` | Data | - | - | |
| `invoice_no` | Data | - | - | |
| `condition` | Select | New, Good, Fair, Poor | - | Default: Good |
| `notes` | Text | - | - | |

**Integration**: QR code label with accession_no.

---

### 32. Library Loan

**Purpose**: Book issue/return tracking.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `library_copy` | Link | Library Copy | Yes | |
| `student` | Link | Student | - | Either student or staff |
| `staff` | Link | Employee | - | |
| `issue_date` | Date | - | Yes | Default today |
| `due_date` | Date | - | Yes | |
| `return_date` | Date | - | - | Actual return |
| `renewal_count` | Int | - | - | Default 0 |
| `max_renewals` | Int | - | - | Default 2 |
| `fine_amount` | Currency | - | - | Default 0 |
| `fine_waived` | Check | - | - | |
| `fine_paid` | Check | - | - | |
| `status` | Select | Issued, Returned, Overdue, Lost, Damaged | Yes | |
| `issued_by` | Link | User | Yes | |
| `returned_by` | Link | User | - | |
| `notes` | Text | - | - | |

**Constraints**: 
- Copy status must be Available on issue
- Student loan limit (configurable, e.g., 3 books)

**On Overdue**: Daily job calculates fine → Creates **Student Fee** (Fee Head: Library Fine).

---

### 33. Library Settings

**Purpose**: Configuration singleton.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `max_books_per_student` | Int | - | - | Default 3 |
| `max_books_per_staff` | Int | - | - | Default 5 |
| `loan_period_days` | Int | - | - | Default 14 |
| `renewal_period_days` | Int | - | - | Default 7 |
| `fine_per_day` | Currency | - | - | Default 5 |
| `max_fine_per_book` | Currency | - | - | Default 500 |
| `allow_renewal_online` | Check | - | - | |
| `send_overdue_reminders` | Check | - | - | Default 1 |
| `reminder_days_before` | Int | - | - | Default 2 |

---

## Module: Hostel Management

### 34. Hostel

**Purpose**: Hostel building/master.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `hostel_name` | Data | - | Yes | Yes | |
| `hostel_type` | Select | Boys, Girls, Mixed | Yes | - | |
| `warden` | Link | Employee | - | - | |
| `warden_phone` | Phone | - | - | - | |
| `address` | Text | - | - | - | |
| `total_rooms` | Int | - | - | Computed | |
| `total_capacity` | Int | - | - | Computed | |
| `fee_per_term` | Currency | - | - | Default fee |
| `mess_fee_per_term` | Currency | - | - | Separate |
| `is_active` | Check | - | - | Default 1 |
| `description` | Text | - | - | |

---

### 35. Hostel Room

**Purpose**: Individual room with bed capacity.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `hostel` | Link | Hostel | Yes | - | |
| `room_no` | Data | - | Yes | Yes (hostel+room_no) | |
| `floor` | Data | - | - | - | |
| `room_type` | Select | Single, Double, Triple, Quad, Dormitory | - | - | |
| `capacity` | Int | - | Yes | - | Number of beds |
| `occupied_beds` | Int | - | - | Computed | |
| `fee_override` | Currency | - | - | Override hostel fee (e.g., AC room) |
| `attached_bathroom` | Check | - | - | - | |
| `is_active` | Check | - | - | Default 1 |
| `features` | Text | - | - | AC, Heater, etc. |

**Child Table: Room Bed** (Optional - for specific bed assignment)

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `bed_no` | Data | - | Yes | e.g., "A", "B", "1", "2" |
| `student` | Link | Student | - | Current occupant |
| `is_occupied` | Check | - | - | |

---

### 36. Hostel Allocation

**Purpose**: Student assigned to room/bed for academic year.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `student` | Link | Student | Yes | Yes (student+academic_year) | One active |
| `academic_year` | Link | Academic Year | Yes | - | |
| `hostel` | Link | Hostel | Yes | - | |
| `room` | Link | Hostel Room | Yes | - | |
| `bed_no` | Data | - | - | Specific bed |
| `start_date` | Date | - | Yes | |
| `end_date` | Date | - | - | |
| `status` | Select | Active, Ended, Transferred | Yes | - |
| `fee_per_term` | Currency | - | - | Room or hostel fee |
| `mess_opted` | Check | - | - | Default 1 |
| `notes` | Text | - | - | |

**Validation**: Room capacity not exceeded (count Active allocations).

**Integration**: On create (Active) → Create **Student Fee** for Hostel fee head (+ Mess if opted).

---

### 37. Hostel Outpass

**Purpose**: Student permission to leave hostel temporarily.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `student` | Link | Student | Yes | |
| `hostel_allocation` | Link | Hostel Allocation | Yes | |
| `outpass_type` | Select | Home Visit, Local Outing, Medical, Emergency, Other | Yes | |
| `purpose` | Text | - | Yes | |
| `out_date` | Date | - | Yes | |
| `out_time` | Time | - | Yes | |
| `expected_return_date` | Date | - | Yes | |
| `expected_return_time` | Time | - | Yes | |
| `actual_return_date` | Date | - | - | |
| `actual_return_time` | Time | - | - | |
| `escort_name` | Data | - | - | |
| `escort_phone` | Phone | - | - | |
| `escort_relation` | Data | - | - | |
| `status` | Select | Requested, Approved, Rejected, Out, Returned, Overdue, Cancelled | Yes | |
| `approved_by` | Link | User | - | Warden |
| `approved_on` | Datetime | - | - | |
| `rejection_reason` | Text | - | - | |
| `late_alert_sent` | Check | - | - | |

**Workflow**: Requested → Approved → Out → Returned

**Scheduled Job**: Hourly check for overdue (expected_return passed, not returned) → Alert warden/parents.

---

### 38. Hostel Roll Call

**Purpose**: Nightly attendance/headcount.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `hostel` | Link | Hostel | Yes | Yes (hostel+date+session+student) | |
| `date` | Date | - | Yes | - | |
| `session` | Select | Night, Morning | Yes | - | |
| `student` | Link | Student | Yes | - | |
| `status` | Select | Present, Absent, On Leave, Outpass | Yes | - | |
| `marked_by` | Link | User | Yes | Warden |
| `marked_on` | Datetime | - | Yes | |
| `notes` | Text | - | - | |

---

### 39. Mess Menu

**Purpose**: Weekly mess menu.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `hostel` | Link | Hostel | Yes | Yes (hostel+date+meal) | |
| `date` | Date | - | Yes | - | |
| `meal` | Select | Breakfast, Lunch, Snacks, Dinner | Yes | - | |
| `menu_items` | Text | - | Yes | Description |
| `special_notes` | Text | - | - | Veg/Non-veg, allergens |

---

## Module: HR (Minimal)

### 40. Staff Profile

**Purpose**: School staff (teaching and non-teaching). Links to ERPNext Employee or standalone.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `employee_code` | Data | - | Yes | Yes | Naming: `EMP-.YYYY.-` |
| `user` | Link | User | - | Yes | For portal/login |
| `first_name` | Data | - | Yes | - | |
| `last_name` | Data | - | - | - | |
| `gender` | Select | Male, Female, Other | - | - | |
| `date_of_birth` | Date | - | - | - | |
| `phone` | Phone | - | - | - | |
| `email` | Data | - | - | - | |
| `designation` | Data | - | Yes | - | e.g., Teacher, Principal, Clerk |
| `department` | Link | Department | - | - | ERPNext Department |
| `category` | Select | Teaching, Non-Teaching, Support | Yes | - | |
| `employment_type` | Select | Permanent, Probation, Contract, Part-time | Yes | - | |
| `joining_date` | Date | - | Yes | - | |
| `probation_end_date` | Date | - | - | - | |
| `qualifications` | Text | - | - | - | |
| `subjects` | Text | - | - | For teachers |
| `experience_years` | Float | - | - | - | |
| `blood_group` | Select | A+, A-, B+, B-, AB+, AB-, O+, O- | - | - | |
| `address` | Text | - | - | - | |
| `emergency_contact_name` | Data | - | - | - | |
| `emergency_contact_phone` | Phone | - | - | - | |
| `status` | Select | Active, On Leave, Resigned, Terminated, Retired | Yes | - | |
| `left_on` | Date | - | - | - | |
| `left_reason` | Text | - | - | - | |
| `employee` | Link | Employee | - | - | ERPNext Employee link |

**Note**: If ERPNext Employee exists, sync key fields. Otherwise standalone.

---

### 41. Leave Type

**Purpose**: Leave categories with rules.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `leave_type_name` | Data | - | Yes | e.g., Casual, Sick, Earned |
| `code` | Data | - | Yes | Short code: CL, SL, EL |
| `days_per_year` | Int | - | - | Default 0 (unlimited if 0) |
| `is_paid` | Check | - | - | Default 1 |
| `allow_half_day` | Check | - | - | Default 1 |
| `carry_forward_max` | Int | - | - | Default 0 |
| `requires_approval` | Check | - | - | Default 1 |
| `is_active` | Check | - | - | Default 1 |
| `sort_order` | Int | - | - | |

---

### 42. Leave Allocation

**Purpose**: Staff leave balance per year.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `staff` | Link | Staff Profile | Yes | Yes (staff+leave_type+year) | |
| `leave_type` | Link | Leave Type | Yes | - | |
| `academic_year` | Link | Academic Year | Yes | - | |
| `allocated_days` | Float | - | Yes | - | |
| `carried_forward` | Float | - | - | Default 0 |
| `total_days` | Float | - | - | Computed |
| `availed_days` | Float | - | - | Computed |
| `balance_days` | Float | - | - | Computed |

---

### 43. Leave Request

**Purpose**: Staff leave application.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `staff` | Link | Staff Profile | Yes | |
| `leave_type` | Link | Leave Type | Yes | |
| `from_date` | Date | - | Yes | |
| `to_date` | Date | - | Yes | |
| `half_day` | Check | - | - | |
| `half_day_date` | Date | - | - | If half_day |
| `total_days` | Float | - | - | Computed |
| `reason` | Text | - | Yes | |
| `status` | Select | Draft, Pending, Approved, Rejected, Cancelled | Yes | Default: Draft |
| `applied_on` | Datetime | - | Yes | |
| `approved_by` | Link | User | - | |
| `approved_on` | Datetime | - | - | |
| `rejection_reason` | Text | - | - | |
| `substitute` | Link | Staff Profile | - | |
| `attachment` | Attach | - | - | Medical cert etc. |

**Workflow**: Draft → Pending → Approved/Rejected

**On Approve**: 
- Deduct from Leave Allocation
- Create **Staff Attendance** records (status=On Leave) for each day

---

### 44. Staff Attendance

**Purpose**: Daily staff attendance.

| Field | Type | Options | Required | Unique | Description |
|-------|------|---------|----------|--------|-------------|
| `staff` | Link | Staff Profile | Yes | Yes (staff+date) | |
| `date` | Date | - | Yes | - | |
| `status` | Select | Present, Late, Half Day, Absent, On Leave | Yes | - | |
| `check_in` | Datetime | - | - | - | |
| `check_out` | Datetime | - | - | - | |
| `source` | Select | Register, Self, Leave, Biometric | - | Default: Register | |
| `leave_request` | Link | Leave Request | - | If On Leave | |
| `marked_by` | Link | User | - | |
| `notes` | Text | - | - | |

---

### 45. Staff Document

**Purpose**: Staff document tracking with expiry alerts.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `staff` | Link | Staff Profile | Yes | |
| `document_type` | Select | Aadhar, PAN, Passport, Degree, Certificate, Medical, Police Clearance, Other | Yes | |
| `document_no` | Data | - | - | |
| `expiry_date` | Date | - | - | |
| `file` | Attach | - | - | Scan |
| `alert_sent` | Check | - | - | |
| `verified` | Check | - | - | |
| `verified_by` | Link | User | - | |
| `verified_on` | Datetime | - | - | |

---

## Module: Communication

### 46. Circular

**Purpose**: School-wide announcements.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `title` | Data | - | Yes | |
| `content` | Text Editor | - | Yes | Rich text |
| `audience` | Select | All Parents, All Staff, Everyone, Specific Classes, Specific Roles | Yes | |
| `class_list` | Link | School Class | - | If Specific Classes |
| `role_list` | Link | Role | - | If Specific Roles |
| `priority` | Select | Low, Normal, High, Urgent | - | Default: Normal |
| `send_sms` | Check | - | - | |
| `send_email` | Check | - | - | |
| `send_push` | Check | - | - | |
| `scheduled_on` | Datetime | - | - | Schedule for later |
| `sent_on` | Datetime | - | - | |
| `sent_by` | Link | User | - | |
| `status` | Select | Draft, Scheduled, Sent, Failed | Yes | Default: Draft |
| `attachment` | Attach | - | - | |

---

### 47. School Event

**Purpose**: Calendar events/holidays.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `event_name` | Data | - | Yes | |
| `description` | Text | - | - | |
| `event_type` | Select | Holiday, Event, Exam, PTM, Sports, Cultural, Other | Yes | |
| `start_date` | Date | - | Yes | |
| `end_date` | Date | - | - | |
| `start_time` | Time | - | - | |
| `end_time` | Time | - | - | |
| `venue` | Data | - | - | |
| `audience` | Select | Everyone, Students, Parents, Staff, Specific Classes | Yes | |
| `class_list` | Link | School Class | - | If Specific Classes |
| `notify_before_days` | Int | - | - | Default 1 |
| `notification_sent` | Check | - | - | |
| `is_holiday` | Check | - | - | Affects attendance |
| `color` | Color | - | - | Calendar color |

---

### 48. Notification Log (Extends Frappe Notification Log)

**Purpose**: Track all notifications sent.

Standard Frappe fields + custom:
| Field | Type | Options | Description |
|-------|------|---------|-------------|
| `channel` | Select | In-App, Email, SMS, WhatsApp, Push | |
| `recipient_user` | Link | User | |
| `recipient_type` | Select | Parent, Staff, Student, Driver | |
| `template` | Data | - | Template key |
| `reference_doctype` | Data | - | Related DocType |
| `reference_name` | Data | - | Related doc |
| `status` | Select | Queued, Sent, Delivered, Failed, Read | |
| `provider_response` | Text | - | Gateway response |

---

## Module: Assets (Reuse ERPNext Asset)

### 49. Asset Verification (Custom Extension)

**Purpose**: Physical verification of assets.

| Field | Type | Options | Required | Description |
|-------|------|---------|----------|-------------|
| `asset` | Link | Asset | Yes | |
| `verification_date` | Date | - | Yes | |
| `verified_by` | Link | User | Yes | |
| `condition` | Select | New, Good, Fair, Poor, Scrap | Yes | |
| `location_verified` | Check | - | - | |
| `custodian_verified` | Check | - | - | |
| `discrepancies` | Text | - | - | |
| `action_required` | Text | - | - | |
| `next_verification_date` | Date | - | - | |
| `photos` | Attach | - | - | Multiple |

**On Submit**: Update Asset.condition, Asset.last_verified_at, create Asset Movement if location changed.

---

## Standard ERPNext DocTypes Used (No Customization Needed)

| Module | DocType | Purpose |
|--------|---------|---------|
| Stock | Item | Stationery/Uniform master |
| Stock | Item Variant | Uniform sizes |
| Stock | Item Attribute / Value | Size attribute |
| Stock | Warehouse | Main store, class stores, hostel store |
| Stock | UOM | Units of measure |
| Stock | Stock Entry | All stock movements |
| Stock | Stock Reconciliation | Audit adjustments |
| Stock | Bin | Real-time stock balance |
| Stock | Serial/Batch Bundle | If tracked |
| Buying | Supplier | Stationery/Uniform suppliers |
| Buying | Material Request | Teacher requests |
| Buying | Purchase Order | Procurement |
| Buying | Purchase Receipt | Receiving |
| Selling | Customer | Student/Parent as customer |
| Selling | Sales Order | Uniform orders |
| Selling | Delivery Note | Uniform delivery |
| Accounts | Account | Chart of Accounts |
| Accounts | Sales Invoice | Fee billing |
| Accounts | Payment Entry | Fee collection |
| Accounts | Journal Entry | Adjustments, Refunds |
| Accounts | Payment Terms Template | Fee instalments |
| Accounts | Pricing Rule | Fee concessions (partial) |
| Accounts | Mode of Payment | Cash, UPI, Card, etc. |
| Accounts | Fiscal Year | Accounting periods |
| Assets | Asset | Full asset register |
| Assets | Asset Category | Categories |
| Assets | Asset Movement | Assignment/Transfer |
| Assets | Asset Maintenance | Maintenance schedule |
| Assets | Asset Repair | Repairs |
| Assets | Asset Depreciation Schedule | Auto depreciation |
| Assets | Location | Asset locations |
| Setup | Vehicle | School buses |
| Setup | Driver | Drivers/Attendants |
| HR | Department | Departments |
| HR | Employee | If HRMS not used (basic) |
| HR | Leave Type | If HRMS not used (basic) |
| HR | Leave Application | If HRMS not used (basic) |
| CRM | Contact | Guardians (optional) |
| Portal | User | All users |

## Database Indexes (Critical for Performance)

```sql
-- Student
CREATE UNIQUE INDEX idx_student_admission_no ON `tabStudent`(admission_no);
CREATE INDEX idx_student_class_section ON `tabStudent`(school_class, section, status);
CREATE INDEX idx_student_status ON `tabStudent`(status);

-- Student Attendance
CREATE UNIQUE INDEX idx_student_attendance_student_date ON `tabStudent Attendance`(student, date);
CREATE INDEX idx_student_attendance_section_date ON `tabStudent Attendance`(section, date);
CREATE INDEX idx_student_attendance_date_status ON `tabStudent Attendance`(date, status);

-- Student Fee
CREATE INDEX idx_student_fee_student_year ON `tabStudent Fee`(student, academic_year);
CREATE INDEX idx_student_fee_due_status ON `tabStudent Fee`(due_date, status);
CREATE INDEX idx_student_fee_balance ON `tabStudent Fee`(balance_amount);

-- Transport Allocation
CREATE UNIQUE INDEX idx_transport_alloc_student_year ON `tabTransport Allocation`(student, academic_year);
CREATE INDEX idx_transport_alloc_bus_status ON `tabTransport Allocation`(bus, status);

-- Library Loan
CREATE INDEX idx_library_loan_student_status ON `tabLibrary Loan`(student, status);
CREATE INDEX idx_library_loan_due_date ON `tabLibrary Loan`(due_date, status);

-- Hostel Allocation
CREATE UNIQUE INDEX idx_hostel_alloc_student_year ON `tabHostel Allocation`(student, academic_year);
CREATE INDEX idx_hostel_alloc_room_status ON `tabHostel Allocation`(room, status);

-- Boarding Record
CREATE INDEX idx_boarding_trip_student ON `tabBoarding Record`(trip, student);
CREATE UNIQUE INDEX idx_boarding_trip_student_event ON `tabBoarding Record`(trip, student, event_type);

-- Bus Location
CREATE INDEX idx_bus_location_bus_time ON `tabBus Location`(bus, recorded_on);
```

## Migration Strategy

1. **Phase 2**: Academic Core (Academic Year, Class, Section, Student, Guardian, Enrolment, Attendance)
2. **Phase 3**: Stationery (Request, Kit, Budget, Audit) + Uniform (Item, Set, Size Profile, Order, Exchange)
3. **Phase 4**: Fee (Head, Structure, Student Fee, Concession, Refund, Day Closing)
4. **Phase 5**: Transport (Route, Allocation, Document, Maintenance, Fuel, Trip, Boarding, Location) + Library (Book, Copy, Loan) + Hostel (Hostel, Room, Allocation, Outpass, Roll Call) + HR (Staff Profile, Leave Type, Allocation, Request, Attendance, Document) + Asset Verification
5. **Phase 6**: Communication (Circular, Event, Notification Log)

Each phase creates DocTypes via `bench migrate` with proper fixtures for roles, workflows, custom fields, property setters.