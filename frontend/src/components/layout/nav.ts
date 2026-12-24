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
      { href: '/attendance/report', label: 'Send Report', perm: 'attendance.manage' },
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
  {
    key: 'Uniforms',
    group: 'Operations',
    href: '/uniforms',
    icon: 'Shirt',
    perm: 'uniforms.view',
    children: [
      { href: '/uniforms', label: 'Overview' },
      { href: '/uniforms/stock', label: 'Size-wise Stock' },
      { href: '/uniforms/items', label: 'Items & Sizes' },
      { href: '/uniforms/orders', label: 'Orders' },
      { href: '/uniforms/orders/new', label: 'New Order', perm: 'uniforms.orders' },
      { href: '/uniforms/sets', label: 'Uniform Sets' },
      { href: '/uniforms/purchases', label: 'Purchases' },
      { href: '/uniforms/preorders', label: 'Pre-order Demand' },
      { href: '/uniforms/planning', label: 'Seasonal Planning' },
    ],
  },
  {
    key: 'Fees',
    group: 'Operations',
    href: '/fees',
    icon: 'IndianRupee',
    perm: ['fees.view', 'transport.fees.view'],
    children: [
      { href: '/fees', label: 'Overview', perm: 'fees.view' },
      { href: '/fees/collect', label: 'Collect Fee', perm: 'fees.collect' },
      { href: '/fees/accounts', label: 'Student Accounts', perm: ['fees.view', 'transport.fees.view'] },
      { href: '/fees/payments', label: 'Payments & Receipts', perm: 'fees.view' },
      { href: '/fees/defaulters', label: 'Defaulters', perm: 'fees.view' },
      { href: '/fees/concessions', label: 'Concessions', perm: ['fees.concession.request', 'fees.concession.approve'] },
      { href: '/fees/refunds', label: 'Refunds & Adjustments', perm: ['fees.refund.request', 'fees.refund.approve'] },
      { href: '/fees/cashbook', label: 'Cash Book & Closing', perm: 'fees.cashbook' },
      { href: '/fees/structure', label: 'Fee Structure', perm: 'fees.setup' },
    ],
  },
  {
    key: 'Transport',
    group: 'Operations',
    href: '/transport',
    icon: 'Bus',
    perm: 'transport.view',
    children: [
      { href: '/transport', label: 'Overview' },
      { href: '/transport/buses', label: 'Buses' },
      { href: '/transport/routes', label: 'Routes & Stops' },
      { href: '/transport/allocations', label: 'Student Allocation' },
      { href: '/transport/staff', label: 'Drivers & Attendants' },
      { href: '/transport/documents', label: 'Documents' },
      { href: '/transport/maintenance', label: 'Maintenance & Fuel' },
      { href: '/transport/map', label: 'Route Map' },
      { href: '/transport/live', label: 'Live Tracking' },
      { href: '/transport/attendance', label: 'Boarding Attendance' },
    ],
  },
  {
    key: 'HR',
    group: 'People',
    href: '/hr',
    icon: 'IdCard',
    perm: 'hr.view',
    children: [
      { href: '/hr', label: 'Overview' },
      { href: '/hr/staff', label: 'Staff' },
      { href: '/hr/attendance', label: 'Attendance' },
      { href: '/hr/attendance/monthly', label: 'Monthly Register' },
      { href: '/hr/leave', label: 'Leave' },
      { href: '/hr/rules', label: 'Leave Types & Rules', perm: 'hr.manage' },
    ],
  },
  {
    key: 'Library',
    group: 'Campus',
    href: '/library',
    icon: 'LibraryBig',
    perm: 'library.view',
    children: [
      { href: '/library', label: 'Overview' },
      { href: '/library/issue', label: 'Issue a Book', perm: 'library.circulate' },
      { href: '/library/return', label: 'Return a Book', perm: 'library.circulate' },
      { href: '/library/catalogue', label: 'Catalogue' },
      { href: '/library/loans', label: 'Loans' },
      { href: '/library/rules', label: 'Rules', perm: 'library.manage' },
    ],
  },
  {
    key: 'Assets',
    group: 'Campus',
    href: '/assets',
    icon: 'Boxes',
    perm: 'assets.view',
    children: [
      { href: '/assets', label: 'Register' },
      { href: '/assets/verify', label: 'Verify', perm: 'assets.manage' },
    ],
  },
  {
    key: 'Hostel',
    group: 'Campus',
    href: '/hostel',
    icon: 'BedDouble',
    perm: 'hostel.view',
    children: [
      { href: '/hostel', label: 'Overview' },
      { href: '/hostel/residents', label: 'Residents' },
      { href: '/hostel/roll-call', label: 'Roll Call', perm: 'hostel.warden' },
      { href: '/hostel/outpasses', label: 'Outpasses' },
    ],
  },
  { key: 'Reports', group: 'Insights', href: '/reports', icon: 'FileBarChart', perm: 'reports.view' },
  { key: 'Analytics', group: 'Insights', href: '/analytics', icon: 'LineChart', perm: 'reports.view' },
  { key: 'Circulars', group: 'Communication', href: '/circulars', icon: 'Megaphone', perm: 'circulars.manage' },
  { key: 'Outbox', group: 'Communication', href: '/outbox', icon: 'Send', perm: 'outbox.view' },
  { key: 'Audit Log', group: 'Administration', href: '/audit', icon: 'History', perm: 'audit.view' },
  {
    key: 'Settings',
    group: 'Administration',
    href: '/settings',
    icon: 'Settings',
    perm: ['settings.manage', 'users.manage', 'roles.manage'],
    children: [
      { href: '/settings', label: 'School Profile', perm: 'settings.manage' },
      { href: '/settings/academic', label: 'Academic Years & Classes', perm: 'settings.manage' },
      { href: '/settings/users', label: 'Users', perm: 'users.manage' },
      { href: '/settings/roles', label: 'Roles & Permissions', perm: 'roles.manage' },
    ],
  },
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