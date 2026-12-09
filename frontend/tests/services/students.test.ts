import { describe, it, expect, vi, beforeEach } from 'vitest'
import { useStudentsApi } from '@/services/students'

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

describe('useStudentsApi', () => {
  const mockApi = vi.mocked(useApi())
  
  beforeEach(() => {
    vi.clearAllMocks()
  })
  
  describe('getStudents', () => {
    it('fetches students with filters', async () => {
      const { getStudents } = useStudentsApi()
      const mockStudents = [
        { name: 'STU-001', admission_no: 'STU-001', student_name: 'John Doe', school_class: 'Class 5', section: 'A', roll_no: '1', gender: 'Male', status: 'Active' }
      ]
      
      mockApi.resource.list.mockResolvedValue(mockStudents)
      
      const result = await getStudents({ school_class: 'Class 5' }, 1, 20)
      
      expect(mockApi.resource.list).toHaveBeenCalledWith('Student', expect.objectContaining({
        filters: expect.arrayContaining([
          expect.arrayContaining(['school_class', '=', 'Class 5'])
        ]),
        fields: expect.arrayContaining(['name', 'admission_no', 'student_name']),
        limit_page_length: 20,
        limit_start: 0
      }))
      expect(result).toEqual(mockStudents)
    })
  })
  
  describe('createStudent', () => {
    it('calls create_student API', async () => {
      const { createStudent } = useStudentsApi()
      const studentData = { first_name: 'John', last_name: 'Doe', gender: 'Male' }
      const mockResult = { student: 'STU-001', admission_no: 'STU-001' }
      
      mockApi.call.mockResolvedValue(mockResult)
      
      const result = await createStudent(studentData)
      
      expect(mockApi.call).toHaveBeenCalledWith('school.api.students.create_student', studentData)
      expect(result).toEqual(mockResult)
    })
  })
  
  describe('promoteStudents', () => {
    it('calls promote_students API', async () => {
      const { promoteStudents } = useStudentsApi()
      const promotions = [{ student: 'STU-001', to_class: 'Class 6', academic_year: '2027-28' }]
      const mockResult = { promoted: 1 }
      
      mockApi.call.mockResolvedValue(mockResult)
      
      const result = await promoteStudents('2027-28', promotions)
      
      expect(mockApi.call).toHaveBeenCalledWith('school.api.students.promote_students', { 
        academic_year: '2027-28', 
        promotions 
      })
      expect(result).toEqual(mockResult)
    })
  })
  
  describe('importStudents', () => {
    it('uploads file for import', async () => {
      const { importStudents } = useStudentsApi()
      const file = new File(['test'], 'students.csv', { type: 'text/csv' })
      const mockResult = { success: true, imported: 10, errors: [] }
      
      mockApi.post.mockResolvedValue(mockResult)
      
      const result = await importStudents(file)
      
      expect(mockApi.post).toHaveBeenCalledWith('/method/school.api.students.import_students', expect.any(FormData))
      expect(result).toEqual(mockResult)
    })
  })
  
  describe('exportStudents', () => {
    it('exports students with filters', async () => {
      const { exportStudents } = useStudentsApi()
      const mockResult = { file_url: '/files/export.csv', count: 5 }
      
      mockApi.call.mockResolvedValue(mockResult)
      
      const result = await exportStudents({ school_class: 'Class 5' })
      
      expect(mockApi.call).toHaveBeenCalledWith('school.api.students.export_students', { 
        filters: { school_class: 'Class 5' } 
      })
      expect(result).toEqual(mockResult)
    })
  })
})