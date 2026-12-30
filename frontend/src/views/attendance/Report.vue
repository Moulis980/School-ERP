<script setup lang="ts">
import { ref, onMounted, watch, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useApi } from '@/composables/useApi'
import { useUIStore } from '@/stores/ui'
import { Calendar, ChevronLeft, ChevronRight, Download, Users, Search, Filter, ArrowLeft, FileText } from 'lucide-vue-next'

const router = useRouter()
const authStore = useAuthStore()
const uiStore = useUIStore()
const api = useApi()

interface StudentReport {
  student: string
  student_name: string
  admission_no: string
  school_class: string
  section: string
  roll_no: string
  total_days: number
  present_days: number
  percentage: number
}

interface ClassReport {
  students: any[]
  attendance: Record<string, string>
  student_stats: Record<string, any>
  class_stats: any
  from_date: string
  to_date: string
}

const loading = ref(false)
const reportType = ref<'student' | 'class' | 'low'>('class')
const classes = ref<any[]>([])
const sections = ref<any[]>([])
const students = ref<any[]>([])

const selectedClass = ref('')
const selectedSection = ref('')
const selectedStudent = ref('')
const fromDate = ref(new Date(Date.now() - 30 * 24 * 60 * 60 * 1000).toISOString().split('T')[0])
const toDate = ref(new Date().toISOString().split('T')[0])
const lowThreshold = ref(75)

const studentReport = ref<any>(null)
const classReport = ref<ClassReport | null>(null)
const lowAttendanceStudents = ref<StudentReport[]>([])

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

async function fetchStudents() {
  if (!selectedClass.value || !selectedSection.value) {
    students.value = []
    return
  }
  try {
    const data = await api.resource.list<any>('Student', {
      filters: [['school_class', '=', selectedClass.value], ['section', '=', selectedSection.value], ['status', '=', 'Active']],
      fields: ['name', 'student_name', 'admission_no', 'roll_no'],
      limit_page_length: 500,
      order_by: 'roll_no asc'
    })
    students.value = data
  } catch (err) {
    console.error('Failed to fetch students:', err)
  }
}

async function generateReport() {
  if (!fromDate.value || !toDate.value) {
    uiStore.showError('Please select date range')
    return
  }

  loading.value = true
  try {
    if (reportType.value === 'student') {
      if (!selectedStudent.value) {
        uiStore.showError('Please select a student')
        return
      }
      const data = await api.call('school.api.attendance.get_student_attendance_report', {
        student: selectedStudent.value,
        from_date: fromDate.value,
        to_date: toDate.value
      })
      studentReport.value = data
      classReport.value = null
      lowAttendanceStudents.value = []
    } else if (reportType.value === 'class') {
      if (!selectedClass.value || !selectedSection.value) {
        uiStore.showError('Please select class and section')
        return
      }
      const data = await api.call<ClassReport>('school.api.attendance.get_class_attendance_report', {
        school_class: selectedClass.value,
        section: selectedSection.value,
        from_date: fromDate.value,
        to_date: toDate.value
      })
      classReport.value = data
      studentReport.value = null
      lowAttendanceStudents.value = []
    } else if (reportType.value === 'low') {
      const data = await api.call<StudentReport[]>('school.api.attendance.get_low_attendance_students', {
        threshold: lowThreshold.value,
        from_date: fromDate.value,
        to_date: toDate.value,
        school_class: selectedClass.value || undefined,
        section: selectedSection.value || undefined
      })
      lowAttendanceStudents.value = data
      studentReport.value = null
      classReport.value = null
    }
  } catch (err: any) {
    console.error('Failed to generate report:', err)
    uiStore.showError(err.message || 'Failed to generate report')
  } finally {
    loading.value = false
  }
}

async function exportReport() {
  try {
    let result: { file_url: string }
    if (reportType.value === 'student' && selectedStudent.value) {
      result = await api.call('school.api.attendance.export_student_attendance', {
        student: selectedStudent.value,
        from_date: fromDate.value,
        to_date: toDate.value
      })
    } else if (reportType.value === 'class' && selectedClass.value && selectedSection.value) {
      result = await api.call('school.api.attendance.export_class_attendance', {
        school_class: selectedClass.value,
        section: selectedSection.value,
        from_date: fromDate.value,
        to_date: toDate.value
      })
    } else if (reportType.value === 'low') {
      result = await api.call('school.api.attendance.export_low_attendance', {
        threshold: lowThreshold.value,
        from_date: fromDate.value,
        to_date: toDate.value,
        school_class: selectedClass.value || undefined,
        section: selectedSection.value || undefined
      })
    } else {
      return
    }
    if (result?.file_url) {
      window.open(result.file_url, '_blank')
    }
  } catch (err: any) {
    console.error('Failed to export report:', err)
    uiStore.showError(err.message || 'Failed to export report')
  }
}

function getPercentageColor(pct: number) {
  if (pct >= 95) return 'text-green-600'
  if (pct >= 75) return 'text-amber-600'
  return 'text-red-600'
}

function goBack() {
  router.push('/attendance')
}

watch([reportType,selectedClass,selectedSection,selectedStudent,fromDate,toDate,lowThreshold], () => {
  studentReport.value = null
  classReport.value = null
  lowAttendanceStudents.value = []
})

watch(() => selectedClass.value, () => {
  selectedSection.value = ''
  selectedStudent.value = ''
  fetchSections()
  fetchStudents()
})

watch(() => selectedSection.value, () => {
  selectedStudent.value = ''
  fetchStudents()
})

onMounted(async () => {
  await fetchClasses()
})
</script>

<template>
  <div class="space-y-6">
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <div>
        <button aria-label="Go back" @click="goBack" class="btn-icon mb-2 sm:mb-0 p-2 rounded-lg hover:bg-surface-2 transition-colors">
          <ArrowLeft class="w-5 h-5" />
        </button>
        <h1 class="text-2xl font-bold text-ink dark:text-white">Attendance Reports</h1>
        <p class="text-sm text-muted mt-1">Generate detailed attendance reports</p>
      </div>
      <div class="flex gap-2">
        <button @click="exportReport" :disabled="loading || (!studentReport && !classReport && lowAttendanceStudents.length === 0)" class="btn-secondary flex items-center gap-2">
          <Download class="w-4 h-4" />
          Export
        </button>
      </div>
    </div>

    <!-- Report Type Selector -->
    <div class="card p-4">
      <div class="flex gap-4">
        <label v-for="type in ['student', 'class', 'low']" :key="type" class="flex items-center gap-2 cursor-pointer">
          <input type="radio" v-model="reportType" :value="type" class="w-4 h-4 text-primary-600 border-line focus:ring-2 focus:ring-primary-500" />
          <span class="text-sm text-ink dark:text-white capitalize">{{ type === 'low' ? 'Low Attendance' : type }} Report</span>
        </label>
      </div>
    </div>

    <!-- Filters -->
    <div class="card p-4 space-y-4">
      <div class="flex flex-col sm:flex-row gap-4">
        <div class="w-full sm:w-48">
          <label class="block text-sm font-medium text-ink dark:text-white mb-1">Class</label>
          <select v-model="selectedClass" class="input-field" :disabled="loading">
            <option value="">Select Class</option>
            <option v-for="cls in classes" :key="cls.name" :value="cls.name">{{ cls.class_name }}</option>
          </select>
        </div>
        <div class="w-full sm:w-48">
          <label class="block text-sm font-medium text-ink dark:text-white mb-1">Section</label>
          <select v-model="selectedSection" class="input-field" :disabled="loading || !selectedClass">
            <option value="">Select Section</option>
            <option v-for="sec in sections" :key="sec.name" :value="sec.name">{{ sec.section_name }}</option>
          </select>
        </div>
        <div class="w-full sm:w-48" v-if="reportType === 'student'">
          <label class="block text-sm font-medium text-ink dark:text-white mb-1">Student</label>
          <select v-model="selectedStudent" class="input-field" :disabled="loading">
            <option value="">Select Student</option>
            <option v-for="stu in students" :key="stu.name" :value="stu.name">{{ stu.student_name }} ({{ stu.admission_no }})</option>
          </select>
        </div>
        <div class="w-full sm:w-40">
          <label class="block text-sm font-medium text-ink dark:text-white mb-1">From Date</label>
          <input v-model="fromDate" type="date" class="input-field" :disabled="loading" />
        </div>
        <div class="w-full sm:w-40">
          <label class="block text-sm font-medium text-ink dark:text-white mb-1">To Date</label>
          <input v-model="toDate" type="date" class="input-field" :disabled="loading" />
        </div>
        <div class="w-full sm:w-36" v-if="reportType === 'low'">
          <label class="block text-sm font-medium text-ink dark:text-white mb-1">Threshold %</label>
          <input v-model.number="lowThreshold" type="number" class="input-field" min="1" max="100" :disabled="loading" />
        </div>
        <div class="w-full sm:w-auto flex items-end">
          <button @click="generateReport" :disabled="loading" class="btn-primary flex items-center gap-2">
            <span v-if="loading" class="flex items-center gap-2">
              <div class="animate-spin h-4 w-4 border-2 border-white border-t-transparent rounded-full"></div>
              Generating...
            </span>
            <span v-else>
              <Filter class="w-4 h-4" />
              Generate Report
            </span>
          </button>
        </div>
      </div>
    </div>

    <!-- Report Results -->
    <div class="card">
      <!-- Student Report -->
      <div v-if="reportType === 'student' && studentReport" class="p-6">
        <div class="mb-6 p-4 bg-surface-1 rounded-lg">
          <h3 class="text-lg font-medium text-ink dark:text-white">{{ studentReport.student.student_name }}</h3>
          <div class="flex flex-wrap gap-4 mt-2 text-sm text-muted">
            <span>{{ studentReport.student.admission_no }}</span>
            <span>{{ studentReport.student.school_class }} - {{ studentReport.student.section }}</span>
            <span>Roll: {{ studentReport.student.roll_no }}</span>
          </div>
          <div class="grid grid-cols-2 sm:grid-cols-5 gap-4 mt-4">
            <div class="p-3 bg-green-50 dark:bg-green-900/20 rounded-lg">
              <p class="text-xs text-muted">Present</p>
              <p class="text-2xl font-bold text-green-600">{{ studentReport.stats.Present }}</p>
            </div>
            <div class="p-3 bg-red-50 dark:bg-red-900/20 rounded-lg">
              <p class="text-xs text-muted">Absent</p>
              <p class="text-2xl font-bold text-red-600">{{ studentReport.stats.Absent }}</p>
            </div>
            <div class="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
              <p class="text-xs text-muted">Leave</p>
              <p class="text-2xl font-bold text-blue-600">{{ studentReport.stats.Leave }}</p>
            </div>
            <div class="p-3 bg-orange-50 dark:bg-orange-900/20 rounded-lg">
              <p class="text-xs text-muted">Late</p>
              <p class="text-2xl font-bold text-orange-600">{{ studentReport.stats.Late }}</p>
            </div>
            <div class="p-3 bg-primary-50 dark:bg-primary-900/20 rounded-lg">
              <p class="text-xs text-muted">Attendance %</p>
              <p class="text-2xl font-bold" :class="getPercentageColor(studentReport.stats.attendance_percentage)">{{ studentReport.stats.attendance_percentage }}%</p>
            </div>
          </div>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full">
            <thead>
              <tr class="border-b border-line">
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Date</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Status</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Note</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Marked By</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Correction</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <tr v-for="record in studentReport.records" :key="record.name" class="hover:bg-gray-50 transition-colors">
                <td class="px-4 py-3 text-sm text-muted">{{ record.date }}</td>
                <td class="px-4 py-3">
                  <span :class="['badge', getStatusBadgeClass(record.status)]">{{ record.status }}</span>
                </td>
                <td class="px-4 py-3 text-sm text-muted">{{ record.note || '-' }}</td>
                <td class="px-4 py-3 text-sm text-muted">{{ record.marked_by }}</td>
                <td class="px-4 py-3 text-sm">
                  <span v-if="record.corrected_on" class="text-amber-600">Corrected: {{ record.correction_reason }}</span>
                  <span v-else class="text-muted">-</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Class Report -->
      <div v-else-if="reportType === 'class' && classReport" class="p-6">
        <div class="mb-6 p-4 bg-surface-1 rounded-lg">
          <h3 class="text-lg font-medium text-ink dark:text-white">{{ classes.find(c => c.name === selectedClass)?.class_name }} - {{ sections.find(s => s.name === selectedSection)?.section_name }}</h3>
          <div class="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-7 gap-4 mt-4">
            <div class="p-3 bg-green-50 dark:bg-green-900/20 rounded-lg">
              <p class="text-xs text-muted">Present</p>
              <p class="text-2xl font-bold text-green-600">{{ classReport.class_stats.present }}</p>
            </div>
            <div class="p-3 bg-red-50 dark:bg-red-900/20 rounded-lg">
              <p class="text-xs text-muted">Absent</p>
              <p class="text-2xl font-bold text-red-600">{{ classReport.class_stats.absent }}</p>
            </div>
            <div class="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
              <p class="text-xs text-muted">Leave</p>
              <p class="text-2xl font-bold text-blue-600">{{ classReport.class_stats.leave }}</p>
            </div>
            <div class="p-3 bg-orange-50 dark:bg-orange-900/20 rounded-lg">
              <p class="text-xs text-muted">Late</p>
              <p class="text-2xl font-bold text-orange-600">{{ classReport.class_stats.late }}</p>
            </div>
            <div class="p-3 bg-amber-50 dark:bg-amber-900/20 rounded-lg">
              <p class="text-xs text-muted">Half Day</p>
              <p class="text-2xl font-bold text-amber-600">{{ classReport.class_stats.half_day }}</p>
            </div>
            <div class="p-3 bg-primary-50 dark:bg-primary-900/20 rounded-lg">
              <p class="text-xs text-muted">Total</p>
              <p class="text-2xl font-bold text-primary-600">{{ classReport.class_stats.total }}</p>
            </div>
            <div class="p-3" :class="['rounded-lg', getPercentageColor(classReport.class_stats.percentage) === 'text-green-600' ? 'bg-green-50 dark:bg-green-900/20' : getPercentageColor(classReport.class_stats.percentage) === 'text-amber-600' ? 'bg-amber-50 dark:bg-amber-900/20' : 'bg-red-50 dark:bg-red-900/20']">
              <p class="text-xs text-muted">Class %</p>
              <p class="text-2xl font-bold" :class="getPercentageColor(classReport.class_stats.percentage)">{{ classReport.class_stats.percentage }}%</p>
            </div>
          </div>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full">
            <thead>
              <tr class="border-b border-line">
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Roll</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Adm No</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Name</th>
                <th class="px-4 py-3 text-center text-xs font-medium text-muted uppercase tracking-wider">P</th>
                <th class="px-4 py-3 text-center text-xs font-medium text-muted uppercase tracking-wider">A</th>
                <th class="px-4 py-3 text-center text-xs font-medium text-muted uppercase tracking-wider">L</th>
                <th class="px-4 py-3 text-center text-xs font-medium text-muted uppercase tracking-wider">LT</th>
                <th class="px-4 py-3 text-center text-xs font-medium text-muted uppercase tracking-wider">HD</th>
                <th class="px-4 py-3 text-center text-xs font-medium text-muted uppercase tracking-wider">Total</th>
                <th class="px-4 py-3 text-center text-xs font-medium text-muted uppercase tracking-wider">%</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <tr v-for="student in classReport.students" :key="student.name" class="hover:bg-gray-50 transition-colors">
                <td class="px-4 py-3 text-sm text-muted">{{ student.roll_no || '-' }}</td>
                <td class="px-4 py-3 text-sm font-medium text-ink dark:text-white">{{ student.admission_no }}</td>
                <td class="px-4 py-3 text-sm text-ink dark:text-white">{{ student.student_name }}</td>
                <td class="px-4 py-3 text-center text-green-600">{{ classReport.student_stats[student.name]?.present || 0 }}</td>
                <td class="px-4 py-3 text-center text-red-600">{{ classReport.student_stats[student.name]?.absent || 0 }}</td>
                <td class="px-4 py-3 text-center text-blue-600">{{ classReport.student_stats[student.name]?.leave || 0 }}</td>
                <td class="px-4 py-3 text-center text-orange-600">{{ classReport.student_stats[student.name]?.late || 0 }}</td>
                <td class="px-4 py-3 text-center text-amber-600">{{ classReport.student_stats[student.name]?.half_day || 0 }}</td>
                <td class="px-4 py-3 text-center text-muted">{{ classReport.student_stats[student.name]?.total || 0 }}</td>
                <td class="px-4 py-3 text-center">
                  <span :class="['font-medium', getPercentageColor(classReport.student_stats[student.name]?.percentage || 0)]">{{ (classReport.student_stats[student.name]?.percentage || 0).toFixed(1) }}%</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Low Attendance Report -->
      <div v-else-if="reportType === 'low' && lowAttendanceStudents.length > 0" class="p-6">
        <div class="mb-4 p-4 bg-amber-50 dark:bg-amber-900/20 rounded-lg border border-amber-200 dark:border-amber-800">
          <h3 class="text-lg font-medium text-amber-800 dark:text-amber-200">Students with Attendance Below {{ lowThreshold }}%</h3>
          <p class="text-sm text-amber-700 dark:text-amber-300 mt-1">{{ lowAttendanceStudents.length }} student(s) found</p>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full">
            <thead>
              <tr class="border-b border-line">
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Adm No</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Name</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Class</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Section</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Roll</th>
                <th class="px-4 py-3 text-center text-xs font-medium text-muted uppercase tracking-wider">Total Days</th>
                <th class="px-4 py-3 text-center text-xs font-medium text-muted uppercase tracking-wider">Present</th>
                <th class="px-4 py-3 text-center text-xs font-medium text-muted uppercase tracking-wider">%</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <tr v-for="stu in lowAttendanceStudents" :key="stu.student" class="hover:bg-gray-50 transition-colors">
                <td class="px-4 py-3 text-sm font-medium text-ink dark:text-white">{{ stu.admission_no }}</td>
                <td class="px-4 py-3 text-sm text-ink dark:text-white">{{ stu.student_name }}</td>
                <td class="px-4 py-3 text-sm text-muted">{{ stu.school_class }}</td>
                <td class="px-4 py-3 text-sm text-muted">{{ stu.section }}</td>
                <td class="px-4 py-3 text-sm text-muted">{{ stu.roll_no || '-' }}</td>
                <td class="px-4 py-3 text-center text-muted">{{ stu.total_days }}</td>
                <td class="px-4 py-3 text-center text-green-600">{{ stu.present_days }}</td>
                <td class="px-4 py-3 text-center">
                  <span :class="['font-medium', getPercentageColor(stu.percentage)]">{{ stu.percentage }}%</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Empty State -->
      <div v-else class="p-8 text-center text-muted">
        <FileText class="w-12 h-12 mx-auto mb-4 opacity-50" />
        <p class="text-lg font-medium">No report generated</p>
        <p class="mt-2">Select filters and click "Generate Report" to view attendance data</p>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
function getStatusBadgeClass(status: string) {
  const classes: Record<string, string> = {
    'Present': 'badge-green',
    'Absent': 'badge-red',
    'Leave': 'badge-blue',
    'Late': 'badge-orange',
    'Half Day': 'badge-amber'
  }
  return classes[status] || 'badge-gray'
}
</script>

<style scoped>
.input-field {
  @apply w-full px-4 py-2 text-sm bg-surface-1 border border-line rounded-lg placeholder:text-muted focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent;
}
.btn-primary {
  @apply flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-primary-600 hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed rounded-lg transition-colors;
}
.btn-secondary {
  @apply flex items-center gap-2 px-4 py-2 text-sm font-medium text-ink dark:text-white bg-surface-2 hover:bg-surface-3 rounded-lg transition-colors;
}
.btn-icon {
  @apply p-2 rounded-lg hover:bg-surface-2 transition-colors text-muted hover:text-ink;
}
.badge {
  @apply inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium;
}
.badge-green { @apply bg-green-100 text-green-700; }
.badge-red { @apply bg-red-100 text-red-700; }
.badge-blue { @apply bg-blue-100 text-blue-700; }
.badge-orange { @apply bg-orange-100 text-orange-700; }
.badge-amber { @apply bg-amber-100 text-amber-700; }
.badge-gray { @apply bg-gray-100 text-gray-700; }
</style>