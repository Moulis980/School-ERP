import { describe, it, expect, vi, beforeEach } from 'vitest'
import { useAttendanceApi } from '@/services/attendance'

// Mock useApi composable
vi.mock('@/composables/useApi', () => ({
  useApi: () => ({
    call: vi.fn(),
    resource: {
      list: vi.fn(),
      get: vi.fn(),
      create: vi.fn(),
      update: vi.fn(),
      delete: vi.fn()
    }
  })
}))

import { useApi } from '@/composables/useApi'

describe('useAttendanceApi', () => {
  const mockApi = vi.mocked(useApi())
  
  beforeEach(() => {
    vi.clearAllMocks()
  })
  
  describe('getAttendanceSheet', () => {
    it('fetches attendance sheet for class/section/date', async () => {
      const { getAttendanceSheet } = useAttendanceApi()
      const mockSheet = [
        { name: 'STU-001', admission_no: 'STU-001', student_name: 'John Doe', roll_no: '1', attendance_status: 'Present' }
      ]
      
      mockApi.call.mockResolvedValue(mockSheet)
      
      const result = await getAttendanceSheet({ 
        school_class: 'Class 5', 
        section: 'A', 
        date: '2026-01-15' 
      })
      
      expect(mockApi.call).toHaveBeenCalledWith('school.api.attendance.get_attendance_sheet', {
        school_class: 'Class 5',
        section: 'A',
        date: '2026-01-15'
      })
      expect(result).toEqual(mockSheet)
    })
  })
  
  describe('bulkMarkAttendance', () => {
    it('marks attendance for multiple students', async () => {
      const { bulkMarkAttendance } = useAttendanceApi()
      const records = [
        { student: 'STU-001', section: 'A', date: '2026-01-15', status: 'Present' },
        { student: 'STU-002', section: 'A', date: '2026-01-15', status: 'Absent' }
      ]
      const mockResult = { marked_count: 2, absent_count: 1 }
      
      mockApi.call.mockResolvedValue(mockResult)
      
      const result = await bulkMarkAttendance(records)
      
      expect(mockApi.call).toHaveBeenCalledWith('school.api.attendance.bulk_mark_attendance', { records })
      expect(result).toEqual(mockResult)
    })
  })
  
  describe('getMonthlyRegister', () => {
    it('fetches monthly attendance register', async () => {
      const { getMonthlyRegister } = useAttendanceApi()
      const mockRegister = {
        students: [{ name: 'STU-001', admission_no: 'STU-001', student_name: 'John Doe', roll_no: '1' }],
        attendance: { 'STU-001-2026-01-15': 'Present' },
        start_date: '2026-01-01',
        end_date: '2026-01-31'
      }
      
      mockApi.call.mockResolvedValue(mockRegister)
      
      const result = await getMonthlyRegister('Class 5', 'A', 1, 2026)
      
      expect(mockApi.call).toHaveBeenCalledWith('school.api.attendance.get_monthly_register', {
        school_class: 'Class 5',
        section: 'A',
        month: 1,
        year: 2026
      })
      expect(result).toEqual(mockRegister)
    })
  })
  
  describe('correctAttendance', () => {
    it('corrects attendance record', async () => {
      const { correctAttendance } = useAttendanceApi()
      const mockResult = { success: true, new_attendance: 'ATT-002' }
      
      mockApi.call.mockResolvedValue(mockResult)
      
      const result = await correctAttendance('ATT-001', 'Absent', 'Parent informed late')
      
      expect(mockApi.call).toHaveBeenCalledWith('school.api.attendance.correct_attendance', {
        attendance_name: 'ATT-001',
        new_status: 'Absent',
        correction_reason: 'Parent informed late'
      })
      expect(result).toEqual(mockResult)
    })
  })
  
  describe('getAttendanceStats', () => {
    it('fetches attendance statistics', async () => {
      const { getAttendanceStats } = useAttendanceApi()
      const mockStats = { Present: 20, Absent: 5, Leave: 2, Total: 27, attendance_percentage: 85.5 }
      
      mockApi.call.mockResolvedValue(mockStats)
      
      const result = await getAttendanceStats({ student: 'STU-001', from_date: '2026-01-01', to_date: '2026-01-31' })
      
      expect(mockApi.call).toHaveBeenCalledWith('school.api.attendance.get_attendance_stats', {
        student: 'STU-001',
        from_date: '2026-01-01',
        to_date: '2026-01-31'
      })
      expect(result).toEqual(mockStats)
    })
  })
  
  describe('getClassSummaries', () => {
    it('fetches class-wise attendance summaries', async () => {
      const { getClassSummaries } = useAttendanceApi()
      const mockSummaries = [
        { school_class: 'Class 5', section: 'A', total_students: 30, present: 28, absent: 2, attendance_percentage: 93.3, marked: true }
      ]
      
      mockApi.call.mockResolvedValue(mockSummaries)
      
      const result = await getClassSummaries('2026-01-15')
      
      expect(mockApi.call).toHaveBeenCalledWith('school.api.attendance.get_class_summaries', { date: '2026-01-15' })
      expect(result).toEqual(mockSummaries)
    })
  })
  
  describe('getStudentAttendanceReport', () => {
    it('fetches detailed student attendance report', async () => {
      const { getStudentAttendanceReport } = useAttendanceApi()
      const mockReport = {
        student: { name: 'STU-001', student_name: 'John Doe' },
        records: [{ date: '2026-01-15', status: 'Present' }],
        stats: { Present: 20, Absent: 5, Total: 25, attendance_percentage: 80 }
      }
      
      mockApi.call.mockResolvedValue(mockReport)
      
      const result = await getStudentAttendanceReport('STU-001', '2026-01-01', '2026-01-31')
      
      expect(mockApi.call).toHaveBeenCalledWith('school.api.attendance.get_student_attendance_report', {
        student: 'STU-001',
        from_date: '2026-01-01',
        to_date: '2026-01-31'
      })
      expect(result).toEqual(mockReport)
    })
  })
  
  describe('getLowAttendanceStudents', () => {
    it('fetches students with low attendance', async () => {
      const { getLowAttendanceStudents } = useAttendanceApi()
      const mockStudents = [
        { student: 'STU-001', student_name: 'John Doe', percentage: 70 }
      ]
      
      mockApi.call.mockResolvedValue(mockStudents)
      
      const result = await getLowAttendanceStudents(75, '2026-01-01', '2026-01-31')
      
      expect(mockApi.call).toHaveBeenCalledWith('school.api.attendance.get_low_attendance_students', {
        threshold: 75,
        from_date: '2026-01-01',
        to_date: '2026-01-31'
      })
      expect(result).toEqual(mockStudents)
    })
  })
})