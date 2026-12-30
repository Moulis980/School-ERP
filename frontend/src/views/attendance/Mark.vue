<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useApi } from '@/composables/useApi'
import { useUIStore } from '@/stores/ui'
import { ChevronLeft, Calendar, Save, Check, X, Minus, AlertTriangle, UserCheck, UserX, UserMinus } from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const uiStore = useUIStore()
const api = useApi()

interface Student {
  name: string
  admission_no: string
  student_name: string
  roll_no: string
  attendance_status?: string
  attendance_note?: string
  attendance_name?: string | null
  attendance_draft?: boolean
}

interface AttendanceRecord {
  status: string
  note: string
  attendance_name: string | null
}

const loading = ref(false)
const saving = ref(false)
const classes = ref<any[]>([])
const sections = ref<any[]>([])
const students = ref<Student[]>([])
const selectedClass = ref('')
const selectedSection = ref('')
const selectedDate = ref(new Date().toLocaleDateString('sv-SE'))
const attendanceData = ref<Record<string, AttendanceRecord>>({})

const statuses = [
  { value: 'Present', label: 'Present', icon: Check, color: 'green' },
  { value: 'Absent', label: 'Absent', icon: X, color: 'red' },
  { value: 'Leave', label: 'Leave', icon: AlertTriangle, color: 'blue' },
  { value: 'Late', label: 'Late', icon: UserMinus, color: 'orange' },
  { value: 'Half Day', label: 'Half Day', icon: Minus, color: 'yellow' }
]

async function fetchClasses() {
  try {
    const data = await api.resource.list<any>('School Class', { fields: ['name', 'class_name'], filters: [['is_active', '=', 1]] })
    classes.value = data
  } catch (err) {
    console.error('Failed to fetch classes:', err)
  }
}

async function fetchSections() {
  if (!selectedClass.value) {
    sections.value = []
    students.value = []
    return
  }
  try {
    const data = await api.resource.list<any>('Section', {
      filters: [['school_class', '=', selectedClass.value], ['is_active', '=', 1]],
      fields: ['name', 'section_name']
    })
    sections.value = data
  } catch (err) {
    console.error('Failed to fetch sections:', err)
  }
}

async function fetchAttendance() {
  if (!selectedClass.value || !selectedSection.value || !selectedDate.value) {
    students.value = []
    attendanceData.value = {}
    return
  }

  loading.value = true
  try {
    const data = await api.call<Student[]>('school.api.attendance.get_attendance_sheet', {
      school_class: selectedClass.value,
      section: selectedSection.value,
      date: selectedDate.value
    })
    students.value = data
    // Initialize attendance data
    attendanceData.value = {}
    data.forEach((student: Student) => {
      attendanceData.value[student.name] = {
        status: student.attendance_status || 'Present',
        note: student.attendance_note || '',
        attendance_name: student.attendance_name || null
      }
    })
  } catch (err) {
    students.value = []
    console.error('Failed to fetch attendance:', err)
    uiStore.showError('Failed to load attendance sheet')
  } finally {
    loading.value = false
  }
}

function setStatus(studentName: string, status: string) {
  attendanceData.value[studentName] = {
    ...attendanceData.value[studentName],
    status
  }
}

function updateNote(studentName: string, note: string) {
  attendanceData.value[studentName] = {
    ...attendanceData.value[studentName],
    note
  }
}

function handleNoteInput(studentName: string, event: Event) {
  const target = event.target as HTMLInputElement
  updateNote(studentName, target.value)
}

interface AttendanceRecord {
  status: string
  note: string
  attendance_name: string | null
}

interface BulkMarkResult {
  marked_count: number
  absent_count: number
}

async function saveAttendance() {
  if (!selectedClass.value || !selectedSection.value || !selectedDate.value) {
    uiStore.showError('Please select class, section, and date')
    return
  }

  const records = students.value.filter(student => !student.attendance_name).map((student: Student) => {
    const att = attendanceData.value[student.name]
    return {
      student: student.name,
      section: selectedSection.value,
      date: selectedDate.value,
      status: att.status,
      note: att.note || ''
    }
  }).filter((r) => r.status)

  if (records.length === 0) {
    uiStore.showError('No attendance records to save')
    return
  }

  saving.value = true
  try {
    const result = await api.call<BulkMarkResult>('school.api.attendance.bulk_mark_attendance', { records })
    uiStore.showSuccess(`Attendance saved: ${result.marked_count} marked, ${result.absent_count} absent`)
    await fetchAttendance() // Refresh to get attendance names
  } catch (err) {
    console.error('Failed to save attendance:', err)
    uiStore.showError('Failed to save attendance')
  } finally {
    saving.value = false
  }
}

function getStatusColor(status: string) {
  const colors: Record<string, string> = {
    'Present': 'green',
    'Absent': 'red',
    'Leave': 'blue',
    'Late': 'orange',
    'Half Day': 'yellow'
  }
  return colors[status] || 'gray'
}

function goBack() {
  router.push('/attendance')
}

onMounted(async () => {
  if (typeof route.query.date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(route.query.date)) selectedDate.value = route.query.date
  await fetchClasses()
  const matches = classes.value.filter(c => c.class_name === route.query.class)
  if (matches.length === 1) selectedClass.value = matches[0].name
})

let initialSection = route.query.class ? route.query.section : null
watch(() => selectedClass.value, async () => {
  selectedSection.value = ''
  students.value = []
  attendanceData.value = {}
  await fetchSections()
  const matches = sections.value.filter(s => s.section_name === initialSection)
  if (initialSection && matches.length === 1) selectedSection.value = matches[0].name
  initialSection = null
})

watch(() => selectedSection.value, () => {
  students.value = []
  attendanceData.value = {}
  fetchAttendance()
})

watch(() => selectedDate.value, () => {
  attendanceData.value = {}
  fetchAttendance()
})
</script>

<template>
  <div class="space-y-6">
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <div>
        <button aria-label="Go back" @click="goBack" class="btn-icon mb-2 sm:mb-0 p-2 rounded-lg hover:bg-surface-2 transition-colors">
          <ChevronLeft class="w-5 h-5" />
        </button>
        <h1 class="text-2xl font-bold text-ink dark:text-white">Mark Attendance</h1>
        <p class="text-sm text-muted mt-1">Record daily attendance for students</p>
      </div>
    </div>

    <!-- Filters -->
    <div class="card p-4 space-y-4">
      <div class="flex flex-col sm:flex-row gap-4">
        <div class="w-full sm:w-48">
          <label class="block text-sm font-medium text-ink dark:text-white mb-1">Class</label>
          <select
            v-model="selectedClass"
            class="input-field"
            :disabled="loading"
          >
            <option value="">Select Class</option>
            <option v-for="cls in classes" :key="cls.name" :value="cls.name">{{ cls.class_name }}</option>
          </select>
        </div>
        <div class="w-full sm:w-48">
          <label class="block text-sm font-medium text-ink dark:text-white mb-1">Section</label>
          <select
            v-model="selectedSection"
            class="input-field"
            :disabled="loading || !selectedClass"
          >
            <option value="">Select Section</option>
            <option v-for="sec in sections" :key="sec.name" :value="sec.name">{{ sec.section_name }}</option>
          </select>
        </div>
        <div class="w-full sm:w-48">
          <label class="block text-sm font-medium text-ink dark:text-white mb-1">Date</label>
          <input
            v-model="selectedDate"
            type="date"
            class="input-field"
            :disabled="loading"
          />
        </div>
      </div>
    </div>

    <!-- Attendance Sheet -->
    <div class="card">
      <div v-if="loading" class="p-8 text-center">
        <div class="animate-spin rounded-full h-8 w-8 border-2 border-primary-500 border-t-transparent mx-auto"></div>
        <p class="mt-2 text-muted">Loading attendance sheet...</p>
      </div>

      <div v-else-if="students.length === 0" class="p-8 text-center text-muted">
        <Calendar class="w-12 h-12 mx-auto mb-4 opacity-50" />
        <p class="text-lg font-medium">No students found</p>
        <p class="mt-2">Select class, section, and date to load attendance sheet</p>
      </div>

      <div v-else class="overflow-x-auto">
        <table class="w-full">
          <thead>
            <tr class="border-b border-line">
              <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">#</th>
              <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Admission No</th>
              <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Student Name</th>
              <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Roll No</th>
              <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Status</th>
              <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Note</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-line">
            <tr v-for="(student, index) in students" :key="student.name" class="hover:bg-gray-50 transition-colors">
              <td class="px-4 py-3 text-sm text-muted">{{ index + 1 }}</td>
              <td class="px-4 py-3 text-sm font-medium text-ink dark:text-white">{{ student.admission_no }}</td>
              <td class="px-4 py-3 text-sm text-ink dark:text-white">{{ student.student_name }}</td>
              <td class="px-4 py-3 text-sm text-muted">{{ student.roll_no || '-' }}</td>
              <td class="px-4 py-3">
                <div v-if="student.attendance_name" class="pc-line">
                  <span class="pc-pill">{{ student.attendance_status }}</span>
                  <a v-if="student.attendance_draft" class="pc-link" :href="'/desk/student-attendance/'+encodeURIComponent(student.attendance_name)">Review draft</a>
                  <small v-else>Recorded</small>
                </div>
                <div v-else class="flex flex-wrap gap-1">
                  <button
                    v-for="status in statuses"
                    :key="status.value"
                    @click="setStatus(student.name, status.value)"
                    class="mark-choice"
                    :data-color="status.color"
                    :aria-pressed="attendanceData[student.name]?.status === status.value"
                    :disabled="saving"
                  >
                    <component :is="status.icon" class="w-3 h-3 mr-1" />
                    {{ status.label }}
                  </button>
                </div>
              </td>
              <td class="px-4 py-3">
                <input
                  v-model="attendanceData[student.name].note"
                  @input="handleNoteInput(student.name, $event)"
                  type="text"
                  placeholder="Add note..."
                  class="input-field text-sm"
                  :disabled="saving || !!student.attendance_name"
                />
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Save Button -->
      <div v-if="!loading && students.some(s => !s.attendance_name)" class="p-4 border-t border-line flex justify-end">
        <button
          @click="saveAttendance"
          :disabled="saving"
          class="btn-primary flex items-center gap-2"
        >
          <span v-if="saving" class="flex items-center gap-2">
            <div class="animate-spin h-4 w-4 border-2 border-white border-t-transparent rounded-full"></div>
            Saving...
          </span>
          <span v-else>
            <Save class="w-4 h-4 mr-1" />
            Save Attendance
          </span>
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.input-field {
  @apply w-full px-4 py-2 text-sm bg-surface-1 border border-line rounded-lg placeholder:text-muted focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent;
}
.btn-primary {
  @apply flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-primary-600 hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed rounded-lg transition-colors;
}
.btn-icon {
  @apply p-2 rounded-lg hover:bg-surface-2 transition-colors text-muted hover:text-ink;
}
</style>