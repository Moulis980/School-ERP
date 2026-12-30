export type Permission = string

export interface NavItem { 
  href: string; 
  label: string; 
  perm?: Permission | Permission[] 
}

export type NavGroup = 
  | 'Overview' 
  | 'Operations' 
  | 'People' 
  | 'Campus' 
  | 'Insights' 
  | 'Communication' 
  | 'Administration'

export interface NavSection {
  key: string
  href: string
  icon: string
  perm: Permission | Permission[]
  group: NavGroup
  children?: NavItem[]
}

export const NAV: NavSection[] = [
  { key: 'Dashboard', group: 'Overview', href: '/dashboard', icon: 'LayoutDashboard', perm: 'dashboard.view' },
  { key: 'My Requests', group: 'Overview', href: '/stationery/requests', icon: 'ClipboardList', perm: 'stationery.request' },
  { key: 'My Class', group: 'Overview', href: '/teacher/class', icon: 'Users', perm: 'class.view' },
  { key: 'Class Attendance', group: 'Overview', href: '/attendance/mark', icon: 'ClipboardCheck', perm: 'attendance.mark' },
  { key: 'My Leave', group: 'Overview', href: '/my-hr', icon: 'CalendarCheck', perm: 'hr.self' },
  { key: 'Approvals', group: 'Overview', href: '/approvals', icon: 'CheckSquare', perm: 'approvals.view' },
  {
    key: 'Students',
    group: 'Operations',
    href: '/students',
    icon: 'GraduationCap',
    perm: 'students.view',
    children: [
      { href: '/students', label: 'All Students' },
      { href: '/students/new', label: 'Add Student', perm: 'students.manage' },
      { href: '/students/import', label: 'Bulk Import', perm: 'students.import' },
      { href: '/students/promotion', label: 'Promotion & Year Close', perm: 'students.promote' },
    ],
  },
  {
    key: 'Academic Configuration',
    group: 'Operations',
    href: '/academic',
    icon: 'GraduationCap',
    perm: 'academic.manage',
    children: [
      { href: '/academic', label: 'Academic Years & Classes', perm: 'academic.manage' },
    ],
  },
  {
    key: 'Student Attendance',
    group: 'Operations',
    href: '/attendance',
    icon: 'ClipboardCheck',
    perm: ['attendance.view', 'attendance.manage'],
    children: [
      { href: '/attendance', label: 'Today' },
      { href: '/attendance/mark', label: 'Mark a Class', perm: 'attendance.manage' },
      { href: '/attendance/monthly', label: 'Monthly View' },
      { href: '/attendance/report', label: 'Attendance reports', perm: 'attendance.manage' },
    ],
  },
  {
    key: 'Stationery',
    group: 'Operations',
    href: '/stationery',
    icon: 'PencilRuler',
    perm: 'stationery.view',
    children: [
      { href: '/stationery', label: 'Overview' },
      { href: '/stationery/items', label: 'Items & Stock' },
      { href: '/stationery/requests', label: 'Requests' },
      { href: '/stationery/issue', label: 'Issue / Return', perm: 'stationery.manage' },
      { href: '/stationery/purchases', label: 'Purchase Orders', perm: 'stationery.staff' },
      { href: '/stationery/suppliers', label: 'Suppliers', perm: 'stationery.staff' },
      { href: '/stationery/kits', label: 'Class Kits' },
      { href: '/stationery/budgets', label: 'Budgets', perm: 'stationery.staff' },
      { href: '/stationery/audits', label: 'Stock Audits', perm: 'stationery.staff' },
      { href: '/stationery/movements', label: 'Stock Movements', perm: 'stationery.staff' },
      { href: '/stationery/scan', label: 'Scan In / Out', perm: 'stationery.manage' },
      { href: '/stationery/import', label: 'Import Stock', perm: 'stationery.manage' },
    ],
  },
  { key: 'Uniforms', href: '/uniforms', perm: 'uniforms.view', group: 'Operations', icon: 'Shirt' },
  { key: 'Fees', href: '/fees', perm: 'fees.view', group: 'Operations', icon: 'IndianRupee' },
  { key: 'Front office', href: '/office', perm: 'office.view', group: 'Operations', icon: 'IdCard' },
  { key: 'Teaching & exams', href: '/teaching', perm: 'teaching.view', group: 'Operations', icon: 'GraduationCap' },
  { key: 'Transport', href: '/transport', perm: 'transport.view', group: 'Campus', icon: 'Bus' },
  { key: 'Library', href: '/library', perm: 'library.view', group: 'Campus', icon: 'LibraryBig' },
  { key: 'Hostel', href: '/hostel', perm: 'hostel.view', group: 'Campus', icon: 'BedDouble' },
  { key: 'Assets', href: '/assets', perm: 'assets.view', group: 'Campus', icon: 'Boxes' },
  { key: 'Human resources', href: '/hr', perm: 'hr.view', group: 'People', icon: 'Users' },
  { key: 'Reports', href: '/reports', perm: 'reports.view', group: 'Insights', icon: 'FileBarChart' },
  { key: 'Circulars', href: '/circulars', perm: 'circulars.view', group: 'Communication', icon: 'Megaphone' },
  { key: 'Settings', href: '/settings', perm: 'settings.view', group: 'Administration', icon: 'Settings' },
]

export type ClientNavSection = {
  key: string
  href: string
  icon: string
  group: NavGroup
  children?: { href: string; label: string }[]
}

export function activeSection(nav: ClientNavSection[], pathname: string): ClientNavSection | undefined {
  const within = (href: string) => pathname === href || (href !== '/' && pathname.startsWith(href + '/'))
  return nav
    .filter(s => within(s.href) || s.children?.some(c => within(c.href)))
    .sort((a, b) => b.href.length - a.href.length)[0]
}