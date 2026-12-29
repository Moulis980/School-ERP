import { describe, expect, it } from 'vitest'
import { cells, desk, state, STAY, REQUEST } from '@/views/staff/registers'

describe('Staff registers', () => {
  const row = { name: 'BED-1', student: 'S1', start_date: '2026-12-01', end_date: '2026-12-31', docstatus: 1 }
  it('includes both stay endpoints and distinguishes inactive allocations', () => {
    expect(state(row, row.start_date)).toBe('Active')
    expect(state(row, row.end_date)).toBe('Active')
    expect(state(row, '2026-11-30')).toBe('Upcoming')
    expect(state(row, '2027-01-01')).toBe('Ended')
    expect(state({ ...row, docstatus: 0 }, row.start_date)).toBe('Draft')
    expect(state({ ...row, docstatus: 2, status: 'Approved' }, row.start_date)).toBe('Cancelled')
  })
  it('links to Frappe records and shows the quantity independently of the request count', () => {
    expect(desk(STAY, 'new')).toBe('/desk/hostel-allocation/new-hostel-allocation')
    expect(desk(REQUEST, 'UR #1')).toBe('/desk/uniform-request/UR%20%231')
    const request = { ...row, decision: 'Accepted', item_code: 'SHIRT-32', quantity: 3 }
    expect(cells(REQUEST, request)[0]).toBe('SHIRT-32 × 3')
    expect(state(request, '2026-12-29')).toBe('Accepted')
  })
})
