import { BadgeCheck, BedDouble, CalendarCheck, CircleX, ClipboardList, Clock3, DoorOpen, TimerReset } from 'lucide-vue-next'

export const STAY = 'Hostel Allocation', PASS = 'Hostel Outpass', ROLL = 'Hostel Roll Call'
export const REQUEST = 'Uniform Request', SIZE = 'Student Uniform Size'
export const registers = {
  [STAY]: { label: 'Allocations', filters: { active: 'Active', draft: 'Draft', upcoming: 'Upcoming', ending: 'Ending today' }, columns: ['Room', 'Stay dates'] },
  [PASS]: { label: 'Outpasses', filters: { open: 'Open', overdue: 'Overdue', pending: 'Pending' }, columns: ['Departure', 'Expected back'] },
  [ROLL]: { label: 'Roll call', filters: { today: 'Today', morning: 'This morning', evening: 'This evening' }, columns: ['Period', 'Date'] },
  [REQUEST]: { label: 'Requests', filters: { pending: 'Pending', accepted: 'Accepted', declined: 'Declined' }, columns: ['Item', 'Requested'] },
  [SIZE]: { label: 'Measurements', filters: { today: 'Today' }, columns: ['Shirt / Trouser / Shoe', 'Measured'] },
}
export type Register = keyof typeof registers
export type Row = { name: string; student: string; docstatus?: number; [field: string]: any }
export interface Data {
  page: number
  size: number
  today: string
  counts: Record<string, number>
  rows: Row[]
  total: number
  readable: string[]
  creatable: string[]
  report?: string
  student_names: boolean
  can_review: boolean
}
export const metrics = {
  hostel: [
    [STAY, 'active', 'Residents today', BedDouble, 'mint'],
    [ROLL, 'today', 'Roll call entries today', CalendarCheck, 'blue'],
    [PASS, 'open', 'Open outpasses', DoorOpen, 'amber'],
    [PASS, 'overdue', 'Overdue returns', TimerReset, 'red'],
  ],
  uniforms: [
    [REQUEST, 'all', 'Total requests', ClipboardList, 'blue'],
    [REQUEST, 'pending', 'Pending review', Clock3, 'amber'],
    [REQUEST, 'accepted', 'Accepted', BadgeCheck, 'mint'],
    [REQUEST, 'declined', 'Declined', CircleX, 'red'],
  ],
} as const

export function desk(dt: string, id = '') {
  const slug = dt.toLowerCase().replaceAll(' ', '-')
  return '/desk/' + slug + (id ? '/' + (id === 'new' ? 'new-' + slug : encodeURIComponent(id)) : '')
}
export function date(value: string, year = false) {
  if (!value) return '—'
  const day = value.split(' ')[0]
  const result = new Date(day + 'T12:00:00').toLocaleDateString('en-GB',
    {day: 'numeric', month: 'short', year: year ? 'numeric' : undefined})
  return result + (value.includes(' ') ? ' · ' + value.slice(11,16) : '')
}
export function state(r: Row, today: string) {
  if (r.docstatus === 2) return 'Cancelled'
  if (r.status || r.decision) return r.status || r.decision
  if (r.docstatus === 0) return 'Draft'
  if (r.start_date > today) return 'Upcoming'
  return r.end_date < today ? 'Ended' : 'Active'
}
export function cells(kind: Register, r: Row) {
  switch (kind) {
    case STAY: return [r.room_number || r.room, date(r.start_date, true) + ' – ' + date(r.end_date, true)]
    case PASS: return [date(r.departure), date(r.expected_return)]
    case ROLL: return [r.period, date(r.roll_date, true)]
    case REQUEST: return [r.item_code + ' × ' + r.quantity, date(r.requested_on, true)]
    case SIZE: return [[r.shirt_size, r.trouser_size, r.shoe_size].map(v => v || '—').join(' / '), date(r.measured_on, true)]
  }
}
