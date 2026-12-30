import { describe, expect, it } from 'vitest'
import { dailyStats } from '../../src/views/attendance/dailyStats'
import { NAV, activeSection } from '../../src/components/layout/nav'

const section = {
  school_class: '6', section: 'A', total_students: 20, present: 12, half_day: 2,
  absent: 3, late: 2, leave: 1, marked: true, attendance_percentage: 75,
}
describe('Principal workspace', () => {
  it('weights half days and includes late arrivals', () => {
    expect(dailyStats([section])).toMatchObject({ Present:12, Late:2, Total:20, attendance_percentage:75 })
  })
  it('weights the overall percentage by class size', () => {
    const other = { ...section, section:'B', total_students:5, present:5, half_day:0, late:0, absent:0, leave:0 }
    expect(dailyStats([section,other]).attendance_percentage).toBe(80)
  })
  it('handles an empty day', () => {
    expect(dailyStats([]).attendance_percentage).toBe(0)
  })
  it('selects the shortcut or parent for nested routes', () => {
    expect(activeSection(NAV,'/stationery/requests')?.key).toBe('My Requests')
    expect(activeSection(NAV,'/stationery/audits')?.key).toBe('Stationery')
    expect(activeSection(NAV,'/students/123/edit')?.key).toBe('Students')
  })
})
