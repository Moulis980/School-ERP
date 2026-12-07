# School ERP Security Architecture

## Security Principles

1. **Defense in Depth**: Multiple layers of security controls
2. **Least Privilege**: Minimum permissions necessary for each role
3. **Data Isolation**: Strict separation by branch, role, and ownership
4. **Audit Everything**: All CRUD operations logged
5. **Secure by Default**: Deny access unless explicitly granted
6. **Input Validation**: Server-side validation for all inputs
7. **Session Security**: Secure cookies, CSRF protection, timeout

## Authentication

### Session-Based Authentication (Primary)

```
┌─────────────┐     1. GET /login          ┌─────────────┐
│   Browser   │ ─────────────────────────> │  Frappe     │
│   (Vue.js)  │                            │  Site       │
└─────────────┘                            └──────┬──────┘
                                                   │
                            2. Login Page          │
                            (CSRF token in meta)   │
                                                   │
┌─────────────┐     3. POST /api/method/login    ┌──────▼──────┐
│   Browser   │ ────────────────────────────────> │  Frappe     │
│   (Vue.js)  │  {usr, pwd, device}              │  Auth       │
└─────────────┘                            ┌─────┴─────┐     │
                                           │  Validate │     │
                                           │  Credentials     │
                                           └─────┬─────┘     │
                                                 │           │
                            4. Set-Cookie: sid=abc; HttpOnly; Secure; SameSite=Lax  │
                            Set-Cookie: system_user=user@example.com                 │
                            {user_info, csrf_token} <────────────────────────────────┘
┌─────────────┐                                                                     │
│   Browser   │ <───────────────────────────────────────────────────────────────────┘
│   (Vue.js)  │
└─────────────┘
```

**Key Points**:
- `sid` cookie: HttpOnly, Secure, SameSite=Lax (CSRF resistant)
- `system_user` cookie: For identification
- CSRF token in `<meta name="csrf-token">` for AJAX requests
- Session timeout: Configurable (default 6 hours idle)
- Automatic logout on idle (configurable per role)

### API Key Authentication (External Integrations Only)

For SMS/WhatsApp/webhook callbacks:
```
Authorization: token api_key:api_secret
```
- Stored in `School Notification Settings` (encrypted via `get_password`)
- Rate limited per key
- IP whitelist configurable

### Parent/Driver Portal Authentication

Same session auth but with restricted roles:
- **Parent Role**: `Parent` - User Permission on Student (via Guardian link)
- **Driver Role**: `Driver` - User Permission on Vehicle/Route

## Authorization

### Role Hierarchy

```
System Manager (Frappe)
    │
    ├── School Administrator (Full school access)
    │       │
    │       ├── Principal (Academic oversight)
    │       ├── Accountant (Fees, Accounting)
    │       ├── Store Manager (Stationery, Uniforms stock)
    │       ├── Transport Manager (Buses, Routes, Staff)
    │       ├── Librarian (Library)
    │       ├── Hostel Warden (Hostel)
    │       ├── HR Manager (Staff, Leave, Attendance)
    │       └── Teacher (Attendance, Stationery requests, Own class)
    │
    ├── Parent (Portal only - own children)
    │
    └── Driver (Portal only - assigned bus/route)
```

### Role Definitions (Custom Roles in `school` app)

| Role | Description | Key Permissions |
|------|-------------|-----------------|
| **School Administrator** | Full system configuration | All DocTypes: Read, Write, Create, Delete, Submit, Cancel, Import, Export. User management. Settings. |
| **Principal** | Academic head | Student, Attendance, Enrolment, Promotion: Read, Write. Fees: Read. Reports: All. Approvals: All. |
| **Accountant** | Fee collection & accounting | Student Fee, Payment Entry, Sales Invoice, Journal Entry, Day Closing: Read, Write, Create, Submit. Fee Structure: Read. Concession/Refund: Approve. Reports: Fees. |
| **Teacher** | Class teacher | Student (own class): Read. Attendance (own class): Read, Write, Create. Stationery Request: Create, Read (own). Leave Request: Create, Read (own). |
| **Store Manager** | Inventory control | Item, Warehouse, Supplier, Material Request, Purchase Order, Purchase Receipt, Stock Entry, Stationery Request, Stationery Kit, Stock Audit: Read, Write, Create, Submit. Approve stationery requests. |
| **Transport Manager** | Transport operations | Vehicle, Driver, Route, Transport Allocation, Transport Document, Maintenance Record, Fuel Log, Bus Trip, Boarding Record: Read, Write, Create, Submit. |
| **Librarian** | Library operations | Library Book, Library Copy, Library Loan, Library Settings: Read, Write, Create, Submit. Issue/Return books. |
| **Hostel Warden** | Hostel operations | Hostel, Hostel Room, Hostel Allocation, Hostel Outpass, Hostel Roll Call, Mess Menu: Read, Write, Create, Submit. Approve outpasses. |
| **HR Manager** | Staff management | Staff Profile, Leave Type, Leave Allocation, Leave Request, Staff Attendance, Staff Document: Read, Write, Create, Submit. Approve leave. |
| **Parent** | Parent portal | Student (own children): Read. Student Fee (own): Read. Payment (own): Read. Attendance (own): Read. Uniform Order (own): Read, Create. Circular/Event: Read. Notification: Read. |
| **Driver** | Driver portal | Vehicle (assigned): Read. Route (assigned): Read. Bus Trip (assigned): Read, Write. Boarding Record (own trips): Create, Read. Transport Document (own): Read. Notification (own): Read. |

### DocType Permission Matrix

| DocType | School Admin | Principal | Accountant | Teacher | Store Mgr | Transport Mgr | Librarian | Hostel Warden | HR Manager | Parent | Driver |
|---------|-------------|-----------|------------|---------|-----------|---------------|-----------|---------------|------------|--------|--------|
| Academic Year | RWCD | RW | R | R | R | R | R | R | R | - | - |
| School Class | RWCD | RW | R | R* | R | R | R | R | R | - | - |
| Section | RWCD | RW | R | RW* | R | R | R | R | R | - | - |
| Student | RWCD | RW | R | R* | R | R* | R* | R* | R | R** | - |
| Guardian | RWCD | RW | R | R* | - | - | - | - | R | R** | - |
| Enrolment | RWCD | RW | R | R* | - | - | - | - | - | R** | - |
| Student Attendance | RWCD | RW | R | RW* | - | - | - | - | - | R** | - |
| Stationery Request | RWCD | R | - | C* | RWCD | - | - | - | - | - | - |
| Stationery Kit | RWCD | R | - | - | RWCD | - | - | - | - | - | - |
| Stock Audit | RWCD | R | - | - | RWCD | - | - | - | - | - | - |
| Uniform Item | RWCD | R | R | - | RWCD | - | - | - | - | R* | - |
| Uniform Set | RWCD | R | - | - | RWCD | - | - | - | - | - | - |
| Uniform Order | RWCD | R | RW | - | RWCD | - | - | - | - | RC* | - |
| Fee Head | RWCD | RW | RW | - | - | - | - | - | - | - | - |
| Fee Structure | RWCD | RW | RW | - | - | - | - | - | - | - | - |
| Student Fee | RWCD | RW | RWCD | R* | - | R* | R* | R* | - | R** | - |
| Concession | RWCD | RW | RWCD | - | - | - | - | - | - | - | - |
| Refund | RWCD | RW | RWCD | - | - | - | - | - | - | - | - |
| Day Closing | RWCD | R | RWCD | - | - | - | - | - | - | - | - |
| Vehicle (Bus) | RWCD | R | - | - | - | RWCD | - | - | - | - | R* |
| Driver | RWCD | R | - | - | - | RWCD | - | - | - | - | R* |
| Route | RWCD | R | - | - | - | RWCD | - | - | - | - | R* |
| Transport Allocation | RWCD | RW | R | - | - | RWCD | - | - | - | R** | - |
| Transport Document | RWCD | R | - | - | - | RWCD | - | - | - | - | R* |
| Maintenance Record | RWCD | R | - | - | - | RWCD | - | - | - | - | R* |
| Fuel Log | RWCD | R | - | - | - | RWCD | - | - | - | - | R* |
| Bus Trip | RWCD | R | - | - | - | RWCD | - | - | - | - | RW* |
| Boarding Record | RWCD | R | - | - | - | RWCD | - | - | - | - | RC* |
| Library Book | RWCD | R | - | - | - | - | RWCD | - | - | R* | - |
| Library Copy | RWCD | R | - | - | - | - | RWCD | - | - | - | - |
| Library Loan | RWCD | R | - | - | - | - | RWCD | - | - | R** | - |
| Hostel | RWCD | R | - | - | - | - | - | RWCD | - | - | - |
| Hostel Room | RWCD | R | - | - | - | - | - | RWCD | - | - | - |
| Hostel Allocation | RWCD | RW | R | - | - | - | - | RWCD | - | R** | - |
| Hostel Outpass | RWCD | R | - | - | - | - | - | RWCD | - | RC* | - |
| Hostel Roll Call | RWCD | R | - | - | - | - | - | RWCD | - | - | - |
| Staff Profile | RWCD | RW | - | - | - | - | - | - | RWCD | - | - |
| Leave Type | RWCD | R | - | - | - | - | - | - | RWCD | - | - |
| Leave Allocation | RWCD | R | - | - | - | - | - | - | RWCD | - | - |
| Leave Request | RWCD | R | - | RC* | - | - | - | - | RWCD | - | - |
| Staff Attendance | RWCD | R | - | R* | - | - | - | - | RWCD | - | - |
| Staff Document | RWCD | R | - | - | - | - | - | - | RWCD | - | - |
| Circular | RWCD | RW | - | - | - | - | - | - | - | R | - |
| School Event | RWCD | RW | - | - | - | - | - | - | - | R | - |

**Legend**: R=Read, W=Write, C=Create, D=Delete, *=Own/Class only, **=Own children only (User Permission)

### User Permissions (Data-Level Isolation)

**Applied via `User Permission` DocType**:

| User Type | DocType | Condition | Example |
|-----------|---------|-----------|---------|
| Parent | Student | `guardian.user = current_user` | Parent sees only their children |
| Parent | Student Fee | `student IN (user's children)` | Fee info only for own children |
| Parent | Uniform Order | `student IN (user's children)` | Orders only for own children |
| Parent | Student Attendance | `student IN (user's children)` | Attendance only for own children |
| Driver | Vehicle | `driver = current_user` | Only assigned bus |
| Driver | Route | `bus.driver = current_user` | Only assigned route |
| Driver | Bus Trip | `driver = current_user` | Only own trips |
| Driver | Boarding Record | `trip.driver = current_user` | Only own trip boardings |
| Teacher | Student | `class_teacher = current_user` | Only own class students |
| Teacher | Student Attendance | `section.class_teacher = current_user` | Only own section |
| Teacher | Stationery Request | `requested_by = current_user` | Only own requests |

### Permission Query Conditions (Custom)

For complex filtering (e.g., Branch isolation):

```python
# school/permissions.py
def get_permission_query_conditions(user):
    if not user:
        return ""
    
    user_doc = frappe.get_doc("User", user)
    branch = user_doc.get("branch")  # Custom field on User
    
    if "School Administrator" in frappe.get_roles(user):
        return ""  # No restriction
    
    if branch:
        return f"`tabStudent`.`branch` = '{branch}'"
    
    return "1=0"  # Deny all if no branch
```

## Data Protection

### Sensitive Fields (Encrypted/Restricted)

| DocType | Field | Protection |
|---------|-------|------------|
| Student | `medical_notes` | Field-level permission: Only Admin, Principal, Nurse role |
| Student | `emergency_phone` | Restricted to Admin, Principal, Transport Manager |
| Guardian | `id_proof_number` | Encrypted at rest (AES-256 via Frappe `encrypt`) |
| Guardian | `phone`, `email` | Not in list views, only in detail view |
| Staff Profile | `emergency_contact_phone` | Restricted to HR Manager, Admin |
| Payment Entry | `reference` (UTR/Cheque) | Not exposed in Parent portal |
| Library Loan | `fine_amount` | Visible to Librarian, Accountant, Parent (own) |
| Hostel Outpass | `escort_phone` | Restricted to Warden, Admin |

### File Upload Security

```python
# In hooks.py or controller
def validate_file_upload(doc, method):
    # Allowed types
    allowed_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.doc', '.docx']
    # Max size: 10MB
    max_size = 10 * 1024 * 1024
    
    for file in doc.get_attached_files():
        if file.file_size > max_size:
            frappe.throw(f"File {file.file_name} exceeds 10MB limit")
        ext = os.path.splitext(file.file_name)[1].lower()
        if ext not in allowed_extensions:
            frappe.throw(f"File type {ext} not allowed")
```

**Private Files**: All uploads to `private/files/` (not publicly accessible)
- Access controlled by DocType permissions
- Parent portal: only files attached to their children's records

### PII Handling

| Data | Retention | Disposal |
|------|-----------|----------|
| Student medical notes | Until student leaves + 3 years | Secure delete |
| Guardian ID proofs | Until student leaves + 1 year | Secure delete |
| Staff documents | Until staff leaves + 5 years | Secure delete |
| Payment references | 7 years (legal) | Archive |
| GPS location data | 30 days (live), 1 year (trip history) | Auto-purge |

## Transport Security (GPS Data)

### Access Control for Location Data

| User | Access Level |
|------|-------------|
| Transport Manager | All buses, real-time + history |
| Driver | Own bus only, real-time during trip |
| Parent | Own child's bus only, real-time during active trip (Pickup/Drop) |
| School Admin | All |

### Implementation

```python
# school/api/transport.py
@frappe.whitelist()
def get_live_locations(bus_list=None):
    user = frappe.session.user
    roles = frappe.get_roles(user)
    
    if "Transport Manager" in roles or "School Administrator" in roles:
        # Can see all buses
        filters = {"recorded_on": [">", frappe.utils.add_to_date(None, hours=-1)]}
    elif "Driver" in roles:
        # Only assigned bus
        driver = frappe.db.get_value("Driver", {"user": user}, "name")
        bus = frappe.db.get_value("Vehicle", {"driver": driver}, "name")
        filters = {"bus": bus, "recorded_on": [">", frappe.utils.add_to_date(None, hours=-1)]}
    elif "Parent" in roles:
        # Only child's bus during active trip
        student = frappe.db.get_value("Student", {"guardian_user": user}, "name")
        allocation = frappe.db.get_value("Transport Allocation", 
            {"student": student, "status": "Active"}, "bus")
        # Check if trip is active now
        trip = frappe.db.get_value("Bus Trip", 
            {"bus": allocation, "status": "In Progress", "trip_type": ["in", ["Pickup", "Drop"]]}, "name")
        if not trip:
            return []  # No active trip
        filters = {"bus": allocation, "trip": trip}
    else:
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    
    return frappe.get_all("Bus Location", filters=filters, 
        fields=["bus", "latitude", "longitude", "speed_kmh", "recorded_on"],
        order_by="recorded_on desc", limit=100)
```

## Session & CSRF Security

### CSRF Protection

- All state-changing requests (POST, PUT, DELETE) require `X-Frappe-CSRF-Token` header
- Token available in `frappe.csrf_token` (Python) and `<meta name="csrf-token">` (JS)
- SameSite=Lax cookies provide additional protection

### Session Configuration

```python
# site_config.json or common_site_config.json
{
    "session_expiry": "21600",  # 6 hours
    "session_expiry_mobile": "86400",  # 24 hours
    "force_https": true,
    "cookie_samesite": "Lax",
    "cookie_secure": true,
    "disable_website_cache": true
}
```

### Idle Timeout

```javascript
// Frontend: composables/useIdleTimeout.js
export function useIdleTimeout(minutes = 30) {
    let timeoutId;
    
    const reset = () => {
        clearTimeout(timeoutId);
        timeoutId = setTimeout(() => {
            // Call logout API
            fetch('/api/method/logout', {method: 'POST', credentials: 'include'})
                .then(() => window.location.href = '/login?timeout=1');
        }, minutes * 60 * 1000);
    };
    
    ['mousedown', 'keydown', 'touchstart', 'scroll'].forEach(evt => 
        document.addEventListener(evt, reset, {passive: true})
    );
    
    reset();
    return { reset };
}
```

## API Security

### Input Validation (All Whitelisted Methods)

```python
@frappe.whitelist()
def collect_fee(data: dict):
    # 1. Type validation
    if not isinstance(data, dict):
        frappe.throw(_("Invalid data format"), frappe.ValidationError)
    
    # 2. Required fields
    required = ["student", "fee_lines", "payment_mode", "amount"]
    for field in required:
        if not data.get(field):
            frappe.throw(_(f"{field} is required"), frappe.ValidationError)
    
    # 3. Value validation
    if not isinstance(data["fee_lines"], list) or not data["fee_lines"]:
        frappe.throw(_("At least one fee line required"), frappe.ValidationError)
    
    if data["amount"] <= 0:
        frappe.throw(_("Amount must be positive"), frappe.ValidationError)
    
    # 4. Sanitize strings
    data["notes"] = frappe.safe_decode(data.get("notes", "")).strip()[:500]
    
    # 5. Reference format validation
    if data["payment_mode"] == "Cheque":
        if not re.match(r"^[0-9]{6,12}$", data.get("reference", "")):
            frappe.throw(_("Invalid cheque number"), frappe.ValidationError)
    
    # 6. Business rule validation
    student = frappe.get_doc("Student", data["student"])
    if student.status != "Active":
        frappe.throw(_("Cannot collect fee for inactive student"), frappe.ValidationError)
    
    # 7. Permission check (document level)
    if not student.has_permission("read"):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    
    # ... proceed with business logic
```

### SQL Injection Prevention

- **Always use Frappe ORM**: `frappe.get_all`, `frappe.get_doc`, `frappe.db.get_value`
- **Never use string interpolation** in `frappe.db.sql`
- **If raw SQL needed**: Use parameterized queries

```python
# SAFE
frappe.db.sql("""SELECT name FROM `tabStudent` WHERE school_class = %s""", class_name)

# UNSAFE - NEVER DO THIS
frappe.db.sql(f"SELECT name FROM `tabStudent` WHERE school_class = '{class_name}'")
```

### Rate Limiting

```python
from frappe.rate_limiter import rate_limit

@frappe.whitelist()
@rate_limit(key="fee_collect", limit=50, window=3600)  # 50/hour per user
def collect_fee(data):
    ...

@frappe.whitelist()
@rate_limit(key="login_attempt", limit=5, window=300, method="ip")  # 5/5min per IP
def login(usr, pwd):
    ...
```

## Audit Logging

### Automatic Audit Trail (Frappe Versioning)

Enable for critical DocTypes:
```python
# In DocType definition (JSON)
{
    "track_changes": 1,
    "track_views": 1
}
```

### Custom Audit Log (School Audit Log)

```python
# school/api/audit.py
def log_action(action, doctype, docname, before=None, after=None, user=None):
    """Centralized audit logging"""
    frappe.get_doc({
        "doctype": "School Audit Log",
        "action": action,  # CREATE, UPDATE, DELETE, SUBMIT, CANCEL, LOGIN, EXPORT, PRINT
        "doctype": doctype,
        "docname": docname,
        "before_data": frappe.as_json(before) if before else None,
        "after_data": frappe.as_json(after) if after else None,
        "user": user or frappe.session.user,
        "ip_address": frappe.local.request_ip,
        "user_agent": frappe.get_request_header("User-Agent"),
        "timestamp": frappe.utils.now()
    }).insert(ignore_permissions=True)
```

### Events to Audit

| Event | DocTypes |
|-------|----------|
| Login/Logout | All |
| Student Create/Update/Delete | Student, Guardian |
| Fee Collection | Payment Entry, Student Fee, Day Closing |
| Concession/Refund Approve | Concession, Refund |
| Attendance Mark/Correct | Student Attendance |
| Stock Issue/Receive | Stock Entry, Stationery Request |
| Transport Allocation | Transport Allocation |
| Book Issue/Return | Library Loan |
| Hostel Outpass | Hostel Outpass |
| Leave Approve | Leave Request |
| Settings Change | All Settings DocTypes |
| Bulk Operations | Import, Promote, Fee Generation |
| Export/Print | Student Fee, Payment Receipt, Student List |

## Network & Deployment Security

### HTTPS Enforcement

- All production traffic over HTTPS
- HSTS header: `Strict-Transport-Security: max-age=31536000; includeSubDomains`
- SSL certificate: Valid CA, auto-renewal (Let's Encrypt or paid)

### Firewall Rules

| Port | Protocol | Source | Purpose |
|------|----------|--------|---------|
| 443 | TCP | Internet | HTTPS (Frappe site) |
| 80 | TCP | Internet | HTTP → HTTPS redirect |
| 3306 | TCP | App server only | MariaDB |
| 6379 | TCP | App server only | Redis |
| 22 | TCP | Admin IPs only | SSH |
| 9000 | TCP | Internal | Supervisor (if exposed) |

### Database Security

- MariaDB `bind-address = 127.0.0.1` (no remote access)
- Separate DB user per site (already configured)
- Strong passwords (generated by bench)
- Regular backups encrypted at rest
- Binary logging for point-in-time recovery

### Redis Security

- `bind 127.0.0.1`
- `requirepass` strong password
- `rename-command FLUSHDB ""` (disable dangerous commands)

## Backup & Recovery

### Backup Strategy

| Type | Frequency | Retention | Storage |
|------|-----------|-----------|---------|
| Full Site Backup | Daily 2 AM | 30 days | Offsite (S3/GCS) |
| Database Dump | Every 6 hours | 7 days | Offsite |
| Redis Dump | Daily | 3 days | Offsite |
| Config Backup | On change | 90 days | Git + Offsite |

### Recovery Procedures

1. **Point-in-Time Recovery**: MariaDB binlogs + last full backup
2. **Site Restore**: `bench restore --site schoolerp.local /path/to/backup.tar.gz`
3. **Partial Restore**: Individual DocType data via CSV import
4. **RTO Target**: 4 hours | **RPO Target**: 6 hours

## Incident Response

### Security Incident Classification

| Level | Examples | Response Time |
|-------|----------|---------------|
| **Critical** | Data breach, unauthorized admin access, ransomware | 1 hour |
| **High** | SQL injection attempt, privilege escalation, bulk data export | 4 hours |
| **Medium** | Failed login brute force, suspicious API calls | 24 hours |
| **Low** | Policy violation, weak password | 72 hours |

### Response Steps

1. **Detect**: Alert from audit log, WAF, or user report
2. **Contain**: Block IP, disable user, revoke sessions
3. **Investigate**: Audit log analysis, access log review
4. **Remediate**: Patch vulnerability, rotate credentials
5. **Notify**: Affected users, authorities (if PII breach)
6. **Document**: Incident report, lessons learned

## Compliance Considerations

### Data Privacy (GDPR/PDPA/India DPDP)

- **Consent**: Explicit consent for guardian contact info
- **Right to Access**: Parent portal provides data access
- **Right to Rectification**: Guardian can update via portal
- **Right to Erasure**: On student leaving, anonymize after retention period
- **Data Portability**: Export student record as JSON/PDF
- **Privacy by Design**: Minimal data collection, purpose limitation

### Child Data Protection

- Student data classified as **Child Personal Data**
- Guardian consent required for all processing
- No profiling or automated decision-making
- Age verification on portal registration
- Parental controls on data sharing

## Security Checklist (Pre-Production)

- [ ] Developer mode disabled
- [ ] HTTPS enforced with valid certificate
- [ ] `session_expiry` configured appropriately
- [ ] `force_https: true` in site_config
- [ ] Database user has minimal privileges
- [ ] Redis password set, bound to localhost
- [ ] Backup schedule verified, offsite storage tested
- [ ] All custom roles permissions reviewed
- [ ] User permissions applied for Parent/Driver portals
- [ ] Sensitive fields restricted via field-level permissions
- [ ] File upload validation implemented
- [ ] Rate limiting on sensitive APIs
- [ ] Audit logging enabled for critical DocTypes
- [ ] Scheduled jobs reviewed for idempotency
- [ ] Error messages don't leak stack traces (production)
- [ ] CORS disabled (same-origin only)
- [ ] Security headers: CSP, X-Frame-Options, X-Content-Type-Options
- [ ] Penetration test completed
- [ ] Incident response plan documented
- [ ] Staff security training completed