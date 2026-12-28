import { describe, expect, it } from 'vitest'
import { BOOK, COPY, LOAN, dateText, deskPath, statusOf } from '@/views/library/desk'

describe('Library desk', () => {
  const today = '2026-12-28'
  const loan = { name: 'LOAN-01', status: 'Issued', docstatus: 1, due_date: today }

  it('uses the school date for open loans, including the renewal deadline', () => {
    expect(statusOf(loan, today)).toBe('Due today')
    expect(statusOf(loan, '2026-12-29')).toBe('Overdue')
    expect(statusOf(loan, '2026-12-27')).toBe('On loan')
    expect(dateText(today)).toBe('28 Dec 2026')
    expect(dateText()).toBe('—')
  })

  it('keeps closed and unsubmitted loans out of overdue results', () => {
    expect(statusOf({ ...loan, docstatus: 0 }, today)).toBe('Draft')
    expect(statusOf({ ...loan, docstatus: 2 }, today)).toBe('Cancelled')
    expect(statusOf({ ...loan, status: 'Returned' }, '2026-12-29')).toBe('Returned')
    expect(statusOf({ ...loan, status: 'Lost' }, '2026-12-29')).toBe('Lost')
    expect(statusOf({ name: 'COPY-01', status: 'Issued' }, today)).toBe('On loan')
  })

  it('links to native lists, new forms and encoded document names', () => {
    expect(deskPath(BOOK)).toBe('/desk/library-book')
    expect(deskPath(LOAN, undefined, true)).toBe('/desk/library-loan/new-library-loan')
    expect(deskPath(COPY, { name: 'A #2/B' })).toBe('/desk/library-copy/A%20%232%2FB')
  })
})
