import { createRouter, createWebHistory, RouteRecordRaw } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

// Layouts
const MainLayout = () => import('@/layouts/MainLayout.vue')
const AuthLayout = () => import('@/layouts/AuthLayout.vue')
import { NAV } from '@/components/layout/nav'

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

const Stationery = () => import('@/views/stationery/Stationery.vue')

const Campus = () => import('@/views/Campus.vue')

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
      ...['', 'items', 'requests', 'issue', 'purchases', 'suppliers', 'kits', 'budgets',
        'audits', 'movements', 'scan', 'import'].map(page => ({
        path: page ? 'stationery/' + page : 'stationery',
        component: Stationery,
        name: page ? 'stationery-' + page : 'stationery',
        meta: { permission: ['issue', 'scan', 'import'].includes(page) ? 'stationery.manage'
          : ['purchases', 'suppliers', 'budgets', 'audits', 'movements'].includes(page)
            ? 'stationery.staff' : 'stationery.view' },
      })),
      ...['fees','office','teaching','transport','assets','hr','reports','circulars','settings'].map(name => ({
        path: name + '/:subpath(.*)*', name, component: Campus, meta: { permission: name + '.view' },
      })),
      ...['parent','driver','teacher'].map(name => ({
        path: name, component: Campus, beforeEnter: () => { window.location.replace('/' + name); return false },
      })),
    ],
  },
  {
    path: '/library/:subpath(.*)*',
    name: 'library',
    component: () => import('@/views/library/Library.vue'),
    meta: { requiresAuth: true, permission: 'library.view' },
  },
  ...['hostel', 'uniforms'].map(name => ({
    path: '/' + name + '/:subpath(.*)*',
    name,
    component: () => import('@/views/staff/Workspace.vue'),
    meta: { requiresAuth: true, permission: name + '.view' },
  })),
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

// The server knows the initial account. Avoid asking a guest for a protected session.
let guest = document.getElementById('app')?.dataset.guest === '1'

const router = createRouter({
  history: createWebHistory('/school/'),
  routes,
})

router.beforeEach(async (to, from, next) => {
  const authStore = useAuthStore()
  
  if (authStore.user) guest = false
  if (!guest && !authStore.user && !authStore.isLoading && !(from.meta.requiresAuth && to.name === 'login')) {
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
    
    if (to.name === 'dashboard' && !authStore.hasPermission('dashboard.view')) {
      if (authStore.hasRole('Hostel Warden') && authStore.hasPermission('hostel.view')) return next('/hostel')
      if (authStore.hasRole('Store Manager') && authStore.hasPermission('uniforms.view')) return next('/uniforms')
      const first = NAV.find(item => authStore.hasPermission(item.perm))
      if (first) return next(first.href)
      if (authStore.hasRole(['Parent','Teacher','Driver'])) {
        window.location.replace(authStore.hasRole('Driver') ? '/driver' : '/school_portal')
        return next(false)
      }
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