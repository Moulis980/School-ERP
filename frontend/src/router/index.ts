import { createRouter, createWebHistory, RouteRecordRaw } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

// Layouts
const MainLayout = () => import('@/layouts/MainLayout.vue')
const AuthLayout = () => import('@/layouts/AuthLayout.vue')
const PortalLayout = () => import('@/layouts/PortalLayout.vue')

// Auth pages
const Login = () => import('@/views/auth/Login.vue')

// Dashboard
const Dashboard = () => import('@/views/dashboard/Dashboard.vue')

// Student views
const StudentList = () => import('@/views/students/List.vue')
const StudentProfile = () => import('@/views/students/Profile.vue')
const StudentCreate = () => import('@/views/students/Create.vue')
const StudentEdit = () => import('@/views/students/Edit.vue')
const StudentImport = () => import('@/views/students/Import.vue')
const StudentPromotion = () => import('@/views/students/Promotion.vue')

// Attendance views
const AttendanceMark = () => import('@/views/attendance/Mark.vue')
const AttendanceOverview = () => import('@/views/attendance/Overview.vue')
const AttendanceMonthly = () => import('@/views/attendance/Monthly.vue')
const AttendanceReport = () => import('@/views/attendance/Report.vue')

// Academic views
const AcademicConfiguration = () => import('@/views/academic/Configuration.vue')

// Placeholder views for routes that don't exist yet
const Placeholder = () => import('@/views/Placeholder.vue')

interface RouteMeta {
  public?: boolean
  requiresAuth?: boolean
  role?: string | string[]
  permission?: string | string[]
}

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    component: AuthLayout,
    meta: { public: true },
    children: [
      { path: '', component: Login, name: 'login' },
    ],
  },
  {
    path: '/',
    component: MainLayout,
    meta: { requiresAuth: true },
    children: [
      { path: '', redirect: '/dashboard' },
      { path: 'dashboard', component: Dashboard, name: 'dashboard', meta: { permission: 'dashboard.view' } },
      // Academic Configuration
      { path: 'academic', component: AcademicConfiguration, name: 'academic-config', meta: { permission: 'academic.manage' } },
      // Student routes
      { path: 'students', component: StudentList, name: 'students', meta: { permission: 'students.view' } },
      { path: 'students/new', component: StudentCreate, name: 'student-create', meta: { permission: 'students.manage' } },
      { path: 'students/import', component: StudentImport, name: 'student-import', meta: { permission: 'students.import' } },
      { path: 'students/promotion', component: StudentPromotion, name: 'student-promotion', meta: { permission: 'students.promote' } },
      { path: 'students/:id', component: StudentProfile, name: 'student-profile', meta: { permission: 'students.view' } },
      { path: 'students/:id/edit', component: StudentEdit, name: 'student-edit', meta: { permission: 'students.manage' } },
      // Attendance routes
      { path: 'attendance', component: AttendanceOverview, name: 'attendance', meta: { permission: ['attendance.view', 'attendance.manage'] } },
      { path: 'attendance/mark', component: AttendanceMark, name: 'attendance-mark', meta: { permission: 'attendance.manage' } },
      { path: 'attendance/monthly', component: AttendanceMonthly, name: 'attendance-monthly', meta: { permission: 'attendance.view' } },
      { path: 'attendance/report', component: AttendanceReport, name: 'attendance-report', meta: { permission: 'attendance.manage' } },
      // Other modules (placeholders)
      { path: 'stationery', component: Placeholder, name: 'stationery', meta: { permission: 'stationery.view' } },
      { path: 'stationery/items', component: Placeholder, name: 'stationery-items', meta: { permission: 'stationery.view' } },
      { path: 'stationery/requests', component: Placeholder, name: 'stationery-requests', meta: { permission: 'stationery.view' } },
      { path: 'stationery/issue', component: Placeholder, name: 'stationery-issue', meta: { permission: 'stationery.manage' } },
      { path: 'stationery/purchases', component: Placeholder, name: 'stationery-purchases', meta: { permission: 'stationery.view' } },
      { path: 'uniforms', component: Placeholder, name: 'uniforms', meta: { permission: 'uniforms.view' } },
      { path: 'uniforms/stock', component: Placeholder, name: 'uniforms-stock', meta: { permission: 'uniforms.view' } },
      { path: 'uniforms/items', component: Placeholder, name: 'uniforms-items', meta: { permission: 'uniforms.view' } },
      { path: 'uniforms/orders', component: Placeholder, name: 'uniforms-orders', meta: { permission: 'uniforms.view' } },
      { path: 'fees', component: Placeholder, name: 'fees', meta: { permission: ['fees.view', 'transport.fees.view'] } },
      { path: 'fees/collect', component: Placeholder, name: 'fees-collect', meta: { permission: 'fees.collect' } },
      { path: 'fees/accounts', component: Placeholder, name: 'fees-accounts', meta: { permission: ['fees.view', 'transport.fees.view'] } },
      { path: 'fees/payments', component: Placeholder, name: 'fees-payments', meta: { permission: 'fees.view' } },
      { path: 'fees/defaulters', component: Placeholder, name: 'fees-defaulters', meta: { permission: 'fees.view' } },
      { path: 'transport', component: Placeholder, name: 'transport', meta: { permission: 'transport.view' } },
      { path: 'library', component: Placeholder, name: 'library', meta: { permission: 'library.view' } },
      { path: 'hostel', component: Placeholder, name: 'hostel', meta: { permission: 'hostel.view' } },
      { path: 'assets', component: Placeholder, name: 'assets', meta: { permission: 'assets.view' } },
      { path: 'hr', component: Placeholder, name: 'hr', meta: { permission: 'hr.view' } },
      { path: 'reports', component: Placeholder, name: 'reports', meta: { permission: 'reports.view' } },
      { path: 'settings', component: Placeholder, name: 'settings', meta: { permission: 'settings.manage' } },
    ],
  },
  {
    path: '/parent',
    component: PortalLayout,
    meta: { requiresAuth: true, role: 'Parent' },
    children: [
      { path: '', component: Placeholder, name: 'parent-dashboard' },
    ],
  },
  {
    path: '/driver',
    component: PortalLayout,
    meta: { requiresAuth: true, role: 'Driver' },
    children: [
      { path: '', component: Placeholder, name: 'driver-dashboard' },
    ],
  },
  {
    path: '/unauthorized',
    component: () => import('@/views/Placeholder.vue'),
    name: 'unauthorized',
  },
  {
    path: '/:pathMatch(.*)*',
    component: () => import('@/views/Placeholder.vue'),
    name: 'not-found',
  },
]

const router = createRouter({
  history: createWebHistory('/school/'),
  routes,
})

router.beforeEach(async (to, from, next) => {
  const authStore = useAuthStore()
  
  if (!authStore.user && !authStore.isLoading) {
    await authStore.fetchSession().catch(() => {})
  }
  
  if (to.meta.public) {
    if (authStore.isAuthenticated && to.name === 'login') {
      return next('/dashboard')
    }
    return next()
  }
  
  if (to.meta.requiresAuth) {
    if (!authStore.isAuthenticated) {
      return next({ name: 'login', query: { redirect: to.fullPath } })
    }
    
    if (to.meta.role) {
      const role = to.meta.role as string | string[]
      const hasRole = authStore.hasRole(role)
      if (!hasRole) {
        return next({ name: 'unauthorized' })
      }
    }
    
    if (to.meta.permission) {
      const perms = Array.isArray(to.meta.permission) ? to.meta.permission : [to.meta.permission]
      const hasPerm = perms.some(p => authStore.hasPermission(p))
      if (!hasPerm) {
        return next({ name: 'unauthorized' })
      }
    }
  }
  
  next()
})

export default router