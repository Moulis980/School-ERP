# School ERP - Agent Development Conventions

This document defines the development conventions, standards, and workflows that all coding agents must follow when working on the School ERP project. This ensures consistency, maintainability, and adherence to Frappe best practices.

## 1. General Principles

### 1.1 Frappe-First Development
- **Always prefer standard ERPNext DocTypes and workflows** over custom implementations
- **Never modify Frappe or ERPNext core source files** - all customizations in `school` app only
- **Use Frappe ORM** (`frappe.get_doc`, `frappe.get_all`, `frappe.db.get_value`) - avoid raw SQL
- **Leverage Frappe built-ins**: Workflow Engine, Permission System, Notification, Email Queue, Scheduler, Realtime, File Management, Print Formats, Report Builder

### 1.2 Code Quality Standards
- **Type hints mandatory** for all Python functions (Python 3.14+)
- **Ruff linting** (configured in `pyproject.toml`) - run before commit
- **Docstrings** for all public methods (Google style)
- **No hardcoded values**: Site names, company names, user IDs, record IDs, URLs
- **Configuration over code**: Use DocTypes/Settings for business rules

### 1.3 Security by Default
- Every `@frappe.whitelist()` method MUST have:
  1. Authentication check (implicit via session)
  2. Authorization check (`frappe.has_permission`)
  3. Document-level permission check (`doc.has_permission`)
  4. Input validation (type, required, format, business rules)
  5. Rate limiting for sensitive operations
- Never use `ignore_permissions=True` as workaround
- Never use `allow_guest=True` for protected business APIs
- Always enforce data isolation (branch, ownership) in queries

## 2. Backend Development (Python)

### 2.1 File Organization
```
school/
├── api/                    # Whitelisted methods (one file per module)
│   ├── __init__.py
│   ├── dashboard.py
│   ├── students.py
│   ├── attendance.py
│   └── ...
├── doctype/                # Custom DocType controllers
│   ├── student/
│   │   ├── student.py      # Controller class
│   │   └── student.json    # DocType definition
│   └── ...
├── utils/                  # Shared utility functions
│   ├── __init__.py
│   ├── student.py
│   ├── fee.py
│   └── ...
├── tasks/                  # Scheduled jobs
│   ├── __init__.py
│   ├── daily.py
│   ├── hourly.py
│   └── weekly.py
├── workflows/              # Workflow JSON definitions
├── reports/                # Script reports
└── fixtures/               # Role, Workflow, Custom Field, Property Setter
```

### 2.2 DocType Controller Pattern

```python
# school/doctype/student/student.py
import frappe
from frappe.model.document import Document
from frappe import _

class Student(Document):
    # begin: auto-generated types
    # This section is auto-generated from the DocType JSON
    # Do not manually edit this section
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    # end: auto-generated types

    def validate(self):
        """Validate on every save"""
        self.validate_admission_no()
        self.validate_guardians()
        self.validate_class_section()
        self.set_full_name()

    def on_submit(self):
        """Called when document is submitted"""
        self.create_customer()
        self.create_enrolment()

    def on_cancel(self):
        """Called when document is cancelled"""
        self.cancel_enrolment()

    def validate_admission_no(self):
        if not self.admission_no:
            self.admission_no = frappe.model.naming.make_autoname("STU-.YYYY.-")

    def validate_guardians(self):
        primary_count = sum(1 for g in self.guardians if g.is_primary)
        if primary_count > 1:
            frappe.throw(_("Only one primary guardian allowed"))

    def validate_class_section(self):
        if self.section and self.school_class:
            section = frappe.get_doc("Section", self.section)
            if section.school_class != self.school_class:
                frappe.throw(_("Section does not belong to selected class"))

    def set_full_name(self):
        self.student_name = f"{self.first_name} {self.last_name or ''}".strip()

    def create_customer(self):
        """Create ERPNext Customer for fee billing"""
        if not frappe.db.exists("Customer", {"student": self.name}):
            customer = frappe.get_doc({
                "doctype": "Customer",
                "customer_name": self.student_name,
                "customer_type": "Individual",
                "customer_group": "Student",
                "territory": "All Territories",
                "student": self.name
            }).insert(ignore_permissions=True)
            frappe.db.set_value("Student", self.name, "customer", customer.name)

    def create_enrolment(self):
        """Create enrolment record for current academic year"""
        if not frappe.db.exists("Enrolment", {"student": self.name, "academic_year": self.academic_year}):
            frappe.get_doc({
                "doctype": "Enrolment",
                "student": self.name,
                "academic_year": self.academic_year,
                "school_class": self.school_class,
                "section": self.section
            }).insert(ignore_permissions=True)
```

### 2.3 Whitelisted Method Pattern

```python
# school/api/students.py
import frappe
from frappe import _
from frappe.utils import cint, flt, getdate, nowdate

@frappe.whitelist()
def create_student(data: dict) -> dict:
    """
    Create student with guardians and enrolment.
    
    Args:
        data: {
            "first_name": str,
            "last_name": str,
            "gender": "Male" | "Female" | "Other",
            "date_of_birth": str (YYYY-MM-DD),
            "admission_date": str (YYYY-MM-DD),
            "school_class": str (School Class name),
            "section": str (Section name),
            "guardians": list[dict],
            "address": str,
            "medical_notes": str
        }
    
    Returns:
        {"student": str, "admission_no": str}
    """
    # 1. Authentication (implicit)
    if frappe.session.user == "Guest":
        frappe.throw(_("Authentication required"), frappe.AuthenticationError)

    # 2. Authorization
    if not frappe.has_permission("Student", "create"):
        frappe.throw(_("Not permitted to create students"), frappe.PermissionError)

    # 3. Input validation
    required_fields = ["first_name", "gender", "admission_date", "school_class"]
    for field in required_fields:
        if not data.get(field):
            frappe.throw(_(f"{field} is required"), frappe.ValidationError)

    # Validate class exists
    class_doc = frappe.get_doc("School Class", data["school_class"])
    if data.get("section"):
        section = frappe.get_doc("Section", data["section"])
        if section.school_class != class_doc.name:
            frappe.throw(_("Section does not belong to selected class"))

    # 4. Business logic in transaction
    try:
        student = frappe.get_doc({
            "doctype": "Student",
            "first_name": data["first_name"],
            "last_name": data.get("last_name", ""),
            "gender": data["gender"],
            "date_of_birth": data.get("date_of_birth"),
            "admission_date": data["admission_date"],
            "school_class": class_doc.name,
            "section": data.get("section"),
            "address": data.get("address"),
            "medical_notes": data.get("medical_notes"),
            "academic_year": frappe.get_single("School Settings").current_academic_year,
            "status": "Active"
        })
        
        # Add guardians
        for g in data.get("guardians", []):
            guardian = get_or_create_guardian(g)
            student.append("guardians", {
                "guardian": guardian.name,
                "relation": g.get("relation", "Guardian"),
                "is_primary": g.get("is_primary", 0),
                "receives_notifications": g.get("receives_notifications", 1)
            })
        
        student.insert(ignore_permissions=False)  # Permissions checked
        
        # Audit log
        log_audit("CREATE", "Student", student.name, after=student.as_dict())
        
        return {"student": student.name, "admission_no": student.admission_no}
        
    except frappe.ValidationError:
        raise
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Student Creation Failed")
        frappe.throw(_("Failed to create student: {0}").format(str(e)))

def get_or_create_guardian(g_data: dict) -> "frappe.Document":
    """Helper to find or create guardian"""
    if g_data.get("user"):
        guardian = frappe.db.get_value("Guardian", {"user": g_data["user"]}, "name")
        if guardian:
            return frappe.get_doc("Guardian", guardian)
    
    if g_data.get("phone"):
        guardian = frappe.db.get_value("Guardian", {"phone": g_data["phone"]}, "name")
        if guardian:
            return frappe.get_doc("Guardian", guardian)
    
    # Create new
    guardian = frappe.get_doc({
        "doctype": "Guardian",
        "first_name": g_data["first_name"],
        "last_name": g_data.get("last_name", ""),
        "phone": g_data["phone"],
        "email": g_data.get("email"),
        "relation": g_data.get("relation"),
        "user": g_data.get("user")
    }).insert(ignore_permissions=True)
    return guardian
```

### 2.4 Scheduled Job Pattern

```python
# school/tasks/daily.py
import frappe
from frappe.utils import nowdate, add_days, getdate
from school.api.fees import run_late_fee_job
from school.api.transport import check_document_expiry
from school.api.library import send_overdue_notices
from school.api.stationery import send_low_stock_alerts

def send_fee_reminders():
    """Send fee reminders 3 days before due, on due date, 7 days overdue"""
    # Idempotent: Check if reminder already sent today for this student/fee
    # Use frappe.db.exists with date filter
    pass

def process_late_fees():
    run_late_fee_job()

def check_transport_docs():
    check_document_expiry()

def library_overdue_notices():
    send_overdue_notices()

def low_stock_alerts():
    send_low_stock_alerts()

def asset_warranty_check():
    # Check assets with warranty expiring in 30 days
    pass
```

```python
# school/tasks/hourly.py
from school.api.hostel import check_overdue_outpasses
from school.api.attendance import send_unmarked_attendance_reminders

def hostel_outpass_monitor():
    check_overdue_outpasses()

def attendance_reminders():
    send_unmarked_attendance_reminders()
```

```python
# hooks.py
scheduler_events = {
    "daily": [
        "school.tasks.daily.send_fee_reminders",
        "school.tasks.daily.process_late_fees",
        "school.tasks.daily.check_transport_docs",
        "school.tasks.daily.library_overdue_notices",
        "school.tasks.daily.low_stock_alerts",
        "school.tasks.daily.asset_warranty_check"
    ],
    "hourly": [
        "school.tasks.hourly.hostel_outpass_monitor",
        "school.tasks.hourly.attendance_reminders"
    ],
    "weekly": [
        "school.tasks.weekly.generate_weekly_reports"
    ]
}
```

### 2.5 Database Query Best Practices

```python
# GOOD: Use get_all with fields parameter
students = frappe.get_all("Student",
    filters={"school_class": "Class 5", "section": "A", "status": "Active"},
    fields=["name", "admission_no", "first_name", "last_name", "roll_no"],
    order_by="roll_no asc",
    limit_page_length=50
)

# GOOD: Use get_value for single field
class_teacher = frappe.db.get_value("Section", section, "class_teacher")

# GOOD: Use exists for boolean checks
if frappe.db.exists("Student Attendance", {"student": student, "date": date}):
    frappe.throw(_("Attendance already marked"))

# GOOD: Use count for totals
total = frappe.db.count("Student", {"school_class": class_name, "status": "Active"})

# AVOID: frappe.get_all without fields (fetches all columns)
# AVOID: Raw SQL unless absolutely necessary
# AVOID: N+1 queries - batch fetch related data
```

### 2.6 Transaction Management

```python
# For multi-document operations, use explicit transaction
@frappe.whitelist()
def bulk_promote_students(promotions: list[dict]):
    """Promote multiple students atomically"""
    if not frappe.has_permission("Student", "write"):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    
    try:
        for promo in promotions:
            student = frappe.get_doc("Student", promo["student"])
            old_class = student.school_class
            old_section = student.section
            
            # Update student
            student.school_class = promo["to_class"]
            student.section = promo.get("to_section")
            student.save()
            
            # Create enrolment record
            frappe.get_doc({
                "doctype": "Enrolment",
                "student": student.name,
                "academic_year": promo["academic_year"],
                "school_class": promo["to_class"],
                "section": promo.get("to_section"),
                "outcome": promo.get("outcome", "Promoted")
            }).insert()
            
            log_audit("PROMOTE", "Student", student.name, 
                before={"class": old_class, "section": old_section},
                after={"class": promo["to_class"], "section": promo.get("to_section")}
            )
        
        frappe.db.commit()  # Explicit commit after all succeed
        return {"promoted": len(promotions)}
        
    except Exception as e:
        frappe.db.rollback()
        frappe.log_error(frappe.get_traceback(), "Bulk Promotion Failed")
        raise
```

### 2.7 Error Handling

```python
# Custom exceptions for business logic
class InsufficientStockError(frappe.ValidationError):
    pass

class CapacityExceededError(frappe.ValidationError):
    pass

# Usage
@frappe.whitelist()
def issue_stationery(request_no: str, items: list[dict]):
    try:
        # ... validation
        if available_qty < requested_qty:
            raise InsufficientStockError(_("Only {0} units available").format(available_qty))
        
        # ... create stock entry
        
    except InsufficientStockError:
        raise  # Re-raise validation errors to frontend
    except frappe.PermissionError:
        raise
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Stationery Issue Failed")
        frappe.throw(_("An unexpected error occurred. Please contact administrator."))
```

## 3. Frontend Development (Vue.js 3)

### 3.1 Component Structure

```vue
<!-- components/ui/DataTable.vue -->
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import type { PropType } from 'vue'

interface Column {
  key: string
  label: string
  sortable?: boolean
  render?: (row: any) => VNode
}

interface Props {
  columns: Column[]
  data: any[]
  loading?: boolean
  pagination?: {
    page: number
    pageSize: number
    total: number
  }
}

const props = withDefaults(defineProps<Props>(), {
  loading: false,
  pagination: undefined
})

const emit = defineEmits<{
  'page-change': [page: number]
  'sort': [key: string, direction: 'asc' | 'desc']
  'row-click': [row: any]
}>()

// ... component logic
</script>

<template>
  <div class="overflow-x-auto">
    <table class="w-full">
      <thead>
        <tr>
          <th v-for="col in columns" :key="col.key" 
              :class="['px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider',
                col.sortable && 'cursor-pointer hover:bg-gray-100']"
              @click="col.sortable && handleSort(col.key)">
            {{ col.label }}
          </th>
        </tr>
      </thead>
      <tbody class="divide-y divide-gray-200">
        <tr v-for="row in data" :key="row.name" 
            class="hover:bg-gray-50 transition-colors"
            @click="$emit('row-click', row)">
          <td v-for="col in columns" :key="col.key" class="px-4 py-3">
            <component v-if="col.render" :is="col.render(row)" />
            <span v-else>{{ row[col.key] }}</span>
          </td>
        </tr>
      </tbody>
    </table>
    
    <!-- Pagination -->
    <div v-if="pagination" class="flex items-center justify-between px-4 py-3">
      <span class="text-sm text-gray-700">
        Showing {{ (pagination.page - 1) * pagination.pageSize + 1 }} to 
        {{ Math.min(pagination.page * pagination.pageSize, pagination.total) }} 
        of {{ pagination.total }}
      </span>
      <div class="flex gap-2">
        <button @click="emit('page-change', pagination.page - 1)" 
                :disabled="pagination.page === 1" class="btn-secondary">Previous</button>
        <button @click="emit('page-change', pagination.page + 1)" 
                :disabled="pagination.page * pagination.pageSize >= pagination.total" class="btn-secondary">Next</button>
      </div>
    </div>
  </div>
</template>
```

### 3.2 Composables Pattern

```typescript
// composables/useApi.ts
import { ref } from 'vue'
import { useAuthStore } from '@/stores/auth'

const apiBase = '/api'

export function useApi() {
  const authStore = useAuthStore()
  const loading = ref(false)
  const error = ref<string | null>(null)

  async function request<T>(
    method: 'GET' | 'POST' | 'PUT' | 'DELETE',
    endpoint: string,
    data?: any,
    params?: Record<string, string>
  ): Promise<T> {
    loading.value = true
    error.value = null
    
    const url = new URL(`${apiBase}${endpoint}`, window.location.origin)
    if (params) {
      Object.entries(params).forEach(([k, v]) => url.searchParams.append(k, v))
    }
    
    const options: RequestInit = {
      method,
      headers: {
        'Content-Type': 'application/json',
        'X-Frappe-CSRF-Token': authStore.csrfToken,
        'Accept': 'application/json'
      },
      credentials: 'include'
    }
    
    if (data) options.body = JSON.stringify(data)
    
    try {
      const response = await fetch(url, options)
      
      if (response.status === 403) {
        authStore.logout()
        window.location.href = '/login?redirect=' + encodeURIComponent(window.location.pathname)
        throw new Error('Session expired')
      }
      
      const result = await response.json()
      
      if (result.exc) {
        throw new ApiError(result.message, result.exc_type)
      }
      
      return result.message
    } catch (e) {
      error.value = e instanceof Error ? e.message : 'Unknown error'
      throw e
    } finally {
      loading.value = false
    }
  }
  
  return {
    loading,
    error,
    get: <T>(endpoint: string, params?: Record<string, string>) => request<T>('GET', endpoint, null, params),
    post: <T>(endpoint: string, data: any) => request<T>('POST', endpoint, data),
    put: <T>(endpoint: string, data: any) => request<T>('PUT', endpoint, data),
    delete: <T>(endpoint: string) => request<T>('DELETE', endpoint),
    call: <T>(method: string, args: any) => request<T>('POST', `/method/${method}`, args)
  }
}

class ApiError extends Error {
  constructor(public message: string, public type: string) {
    super(message)
    this.name = 'ApiError'
  }
}
```

### 3.3 Service Layer (Per Module)

```typescript
// services/students.ts
import { useApi } from '@/composables/useApi'

export function useStudentsApi() {
  const api = useApi()
  
  return {
    // List students with filters
    getStudents: (filters?: Record<string, any>, page = 1, pageSize = 20) => 
      api.get('/resource/Student', {
        filters: JSON.stringify(filters || []),
        fields: JSON.stringify(['name', 'admission_no', 'student_name', 'school_class', 'section', 'roll_no', 'status']),
        order_by: 'roll_no asc',
        limit_page_length: pageSize.toString(),
        limit_start: ((page - 1) * pageSize).toString()
      }),
    
    // Get single student
    getStudent: (name: string) => 
      api.get(`/resource/Student/${name}`),
    
    // Create student
    createStudent: (data: any) => 
      api.call('school.api.students.create_student', data),
    
    // Bulk promote
    promoteStudents: (academicYear: string, promotions: any[]) => 
      api.call('school.api.students.promote_students', { academic_year: academicYear, promotions }),
    
    // Import students
    importStudents: (file: File) => {
      const formData = new FormData()
      formData.append('file', file)
      return api.post('/method/school.api.students.import_students', formData)
    }
  }
}
```

### 3.4 Store Pattern (Pinia)

```typescript
// stores/auth.ts
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { useApi } from '@/composables/useApi'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const csrfToken = ref('')
  const permissions = ref<string[]>([])
  const roles = ref<string[]>([])
  
  const api = useApi()
  
  const isAuthenticated = computed(() => !!user.value)
  
  const hasPermission = (perm: string | string[]) => {
    const perms = Array.isArray(perm) ? perm : [perm]
    return perms.some(p => permissions.value.includes(p))
  }
  
  async function fetchSession() {
    try {
      const data = await api.get('/method/frappe.auth.get_logged_user')
      user.value = data.user
      permissions.value = data.permissions || []
      roles.value = data.roles || []
      csrfToken.value = data.csrf_token || ''
    } catch {
      user.value = null
    }
  }
  
  async function login(usr: string, pwd: string) {
    const data = await api.post('/api/method/login', { usr, pwd })
    user.value = data.user
    permissions.value = data.permissions || []
    roles.value = data.roles || []
    csrfToken.value = data.csrf_token || ''
  }
  
  async function logout() {
    await api.post('/api/method/logout', {})
    user.value = null
    permissions.value = []
    roles.value = []
    csrfToken.value = ''
  }
  
  return {
    user,
    csrfToken,
    permissions,
    roles,
    isAuthenticated,
    hasPermission,
    fetchSession,
    login,
    logout
  }
})
```

### 3.5 Route Guards

```typescript
// router/guards.ts
import { useAuthStore } from '@/stores/auth'

export async function requireAuth(to: RouteLocationNormalized) {
  const auth = useAuthStore()
  
  if (!auth.isAuthenticated) {
    await auth.fetchSession()
  }
  
  if (!auth.isAuthenticated) {
    return '/login?redirect=' + encodeURIComponent(to.fullPath)
  }
}

export function requirePermission(permission: string | string[]) {
  return async (to: RouteLocationNormalized) => {
    const auth = useAuthStore()
    const hasPerm = auth.hasPermission(permission)
    
    if (!hasPerm) {
      return '/unauthorized'
    }
  }
}

// Usage in routes
const routes = [
  {
    path: '/students',
    component: () => import('@/views/students/List.vue'),
    beforeEnter: [requireAuth, requirePermission('students.view')]
  },
  {
    path: '/students/new',
    component: () => import('@/views/students/Create.vue'),
    beforeEnter: [requireAuth, requirePermission('students.manage')]
  }
]
```

### 3.6 Styling Conventions

- **Tailwind CSS** for all styling
- **CSS Variables** for theming (defined in `styles/variables.css`)
- **Dark mode** via `class` strategy on `<html>` element
- **Component-scoped styles** only when absolutely necessary
- **Responsive breakpoints**: `sm:`, `md:`, `lg:`, `xl:`

```css
/* styles/variables.css */
:root {
  --color-primary: #2563eb;
  --color-primary-hover: #1d4ed8;
  --color-success: #16a34a;
  --color-warning: #f59e0b;
  --color-danger: #dc2626;
  --color-surface: #ffffff;
  --color-background: #f8fafc;
  --color-text: #1e293b;
  --color-text-muted: #64748b;
  --shadow-sm: 0 1px 2px 0 rgb(0 0 0 / 0.05);
  --shadow-md: 0 4px 6px -1px rgb(0 0 0 / 0.1);
  --shadow-lg: 0 10px 15px -3px rgb(0 0 0 / 0.1);
  --radius-sm: 0.375rem;
  --radius-md: 0.5rem;
  --radius-lg: 0.75rem;
}

.dark {
  --color-surface: #1e293b;
  --color-background: #0f172a;
  --color-text: #f1f5f9;
  --color-text-muted: #94a3b8;
}
```

## 4. Git Workflow

### 4.1 Branch Naming
```
feature/{module}-{short-description}    # New feature
fix/{module}-{short-description}        # Bug fix
refactor/{module}-{description}         # Refactoring
docs/{description}                      # Documentation
chore/{description}                     # Maintenance
```

### 4.2 Commit Messages (Conventional Commits)
```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types**: `feat`, `fix`, `refactor`, `docs`, `chore`, `test`, `perf`, `security`

**Examples**:
```
feat(students): add bulk promotion wizard
fix(fees): correct late fee calculation for partial payments
refactor(transport): extract GPS polling logic to composable
docs(api): update fee collection endpoint documentation
test(attendance): add duplicate prevention test case
```

### 4.3 Pull Request Requirements
- [ ] All tests pass (`backend: pytest`, `frontend: vitest`)
- [ ] Linting passes (`ruff check .`, `npm run lint`)
- [ ] Type checking passes (`mypy` for Python, `tsc --noEmit` for TypeScript)
- [ ] No console.log/debugger in production code
- [ ] CHANGELOG.md updated (if applicable)
- [ ] Migration files included (for DocType changes)
- [ ] Documentation updated (if user-facing change)

## 5. Testing Standards

### 5.1 Backend Tests (pytest)

```python
# tests/test_student.py
import frappe
import pytest
from frappe.tests.utils import FrappeTestCase

class TestStudent(FrappeTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        self.class_5 = frappe.get_doc({
            "doctype": "School Class",
            "class_name": "Class 5",
            "grade_level": 5
        }).insert()
        self.section_a = frappe.get_doc({
            "doctype": "Section",
            "section_name": "A",
            "school_class": self.class_5.name
        }).insert()
    
    def test_student_creation(self):
        from school.api.students import create_student
        
        result = create_student({
            "first_name": "John",
            "last_name": "Doe",
            "gender": "Male",
            "admission_date": "2026-04-01",
            "school_class": self.class_5.name,
            "section": self.section_a.name,
            "guardians": [{
                "first_name": "Robert",
                "last_name": "Doe",
                "phone": "9876543210",
                "relation": "Father",
                "is_primary": 1
            }]
        })
        
        self.assertTrue(result.get("student"))
        self.assertTrue(result.get("admission_no").startswith("STU-"))
        
        student = frappe.get_doc("Student", result["student"])
        self.assertEqual(student.first_name, "John")
        self.assertEqual(len(student.guardians), 1)
        self.assertTrue(student.guardians[0].is_primary)
    
    def test_duplicate_admission_prevention(self):
        from school.api.students import create_student
        
        # Create first student
        create_student({
            "first_name": "John",
            "last_name": "Doe",
            "gender": "Male",
            "admission_date": "2026-04-01",
            "school_class": self.class_5.name
        })
        
        # Try to create another with same admission_no (should fail)
        # Note: admission_no is auto-generated, so this tests the naming series
        # For manual admission_no, test would be different
    
    def test_attendance_duplicate_prevention(self):
        from school.api.attendance import bulk_mark_attendance
        
        # Create student
        student = frappe.get_doc({
            "doctype": "Student",
            "first_name": "Jane",
            "last_name": "Smith",
            "gender": "Female",
            "admission_date": "2026-04-01",
            "school_class": self.class_5.name,
            "section": self.section_a.name,
            "status": "Active"
        }).insert()
        
        # Mark attendance first time
        bulk_mark_attendance([{
            "student": student.name,
            "section": self.section_a.name,
            "date": "2026-01-15",
            "status": "Present"
        }])
        
        # Try to mark again - should fail
        with self.assertRaises(frappe.ValidationError):
            bulk_mark_attendance([{
                "student": student.name,
                "section": self.section_a.name,
                "date": "2026-01-15",
                "status": "Absent"
            }])
```

### 5.2 Frontend Tests (Vitest + Vue Test Utils)

```typescript
// frontend/tests/components/DataTable.test.ts
import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import DataTable from '@/components/ui/DataTable.vue'

describe('DataTable', () => {
  const columns = [
    { key: 'name', label: 'Name' },
    { key: 'email', label: 'Email' }
  ]
  
  const data = [
    { name: 'John', email: 'john@example.com' },
    { name: 'Jane', email: 'jane@example.com' }
  ]
  
  it('renders columns and data', () => {
    const wrapper = mount(DataTable, {
      props: { columns, data }
    })
    
    expect(wrapper.find('th').text()).toContain('Name')
    expect(wrapper.find('th').text()).toContain('Email')
    expect(wrapper.findAll('tbody tr')).toHaveLength(2)
  })
  
  it('emits row-click on row click', async () => {
    const wrapper = mount(DataTable, {
      props: { columns, data }
    })
    
    await wrapper.find('tbody tr').trigger('click')
    expect(wrapper.emitted('row-click')).toBeTruthy()
  })
})
```

## 6. Documentation Standards

### 6.1 Code Documentation
- **Python**: Google-style docstrings for all public functions/classes
- **TypeScript**: JSDoc comments for exported functions/components
- **API**: Auto-generate from whitelisted method docstrings

### 6.2 Project Documentation
- Update `docs/PROGRESS.md` after each phase completion
- Update `docs/DEPLOYMENT.md` for infrastructure changes
- Keep `AGENTS.md` current with conventions

## 7. Performance Guidelines

### 7.1 Backend
- Use `fields` parameter in `frappe.get_all` to limit columns
- Add database indexes on all filter/sort fields (see `DATABASE_DESIGN.md`)
- Use `frappe.db.count()` instead of `len(frappe.get_all())`
- Cache expensive computations in Redis (`frappe.cache().hget/set`)
- Enqueue long-running operations (`frappe.enqueue`)

### 7.2 Frontend
- Lazy-load route components (`() => import('@/views/...')`)
- Virtualize large lists/tables (use `vue-virtual-scroller`)
- Debounce search inputs (300ms)
- Use `v-once` for static content
- Optimize bundle size (analyze with `vite-bundle-analyzer`)

## 8. Migration & Deployment

### 8.1 Database Migrations
- All DocType changes via `bench migrate`
- Custom patches in `school/patches.txt` for data migrations
- Patches must be idempotent (safe to re-run)
- Test migrations on staging before production

### 8.2 Asset Building
```bash
# Development
cd apps/school/frontend && npm run dev

# Production build
cd apps/school/frontend && npm run build
bench build --app school
```

### 8.3 Deployment Checklist
- [ ] `bench --site schoolerp.local migrate`
- [ ] `bench --site schoolerp.local build`
- [ ] `bench --site schoolerp.local clear-cache`
- [ ] `bench --site schoolerp.local clear-website-cache`
- [ ] Verify scheduled jobs running
- [ ] Test critical user flows

---

## Quick Reference: Common Patterns

| Task | Pattern |
|------|---------|
| Create DocType | `bench new-doctype School Class --module School` |
| Export Fixtures | `bench export-fixtures --app school` |
| Run Tests | `bench run-tests --app school` |
| Clear Cache | `bench --site schoolerp.local clear-cache` |
| Rebuild Assets | `bench build --app school` |
| Run Migration | `bench --site schoolerp.local migrate` |
| Execute Script | `bench --site schoolerp.local execute school.utils.script` |
| Enqueue Job | `frappe.enqueue('school.tasks.daily.job', queue='long')` |
| Log Error | `frappe.log_error(frappe.get_traceback(), "Job Failed")` |
| Get Settings | `frappe.get_single("School Settings")` |
| Check Permission | `frappe.has_permission("Student", "write")` |
| Doc Permission | `doc.has_permission("read")` |
| Format Currency | `frappe.format_value(amount, {"fieldtype": "Currency"})` |
| Format Date | `frappe.format_value(date, {"fieldtype": "Date"})` |
| Get Link Title | `frappe.db.get_value("Student", name, "student_name")` |

---

*This document is a living reference. Update it as conventions evolve.*