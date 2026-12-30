<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import Metric from '@/components/principal/Metric.vue'
import { useAuthStore } from '@/stores/auth'
import { useApi } from '@/composables/useApi'
import { useUIStore } from '@/stores/ui'
import { Calendar, Users, AlertTriangle, CheckCircle, XCircle, MinusCircle, Clock, Download, Filter } from 'lucide-vue-next'

import { dailyStats, type ClassAttendanceSummary } from './dailyStats'

const router = useRouter()
const authStore = useAuthStore()
const uiStore = useUIStore()
const api = useApi()

const loading = ref(false)
function localDate() {
  return new Date().toLocaleDateString('sv-SE')
}
const selectedDate = ref(localDate())
const selectedClass = ref('')
const selectedSection = ref('')

const classes = ref<any[]>([])
const sections = ref<any[]>([])
const todayStats = ref<ReturnType<typeof dailyStats> | null>(null)
const classSummaries = ref<ClassAttendanceSummary[]>([])
const unmarkedClasses = ref<ClassAttendanceSummary[]>([])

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

// Use the same date- and class-filtered sections for both the totals and the table.
let requestId = 0
async function fetchAttendanceOverview() {
  const id = ++requestId
  loading.value = true
  todayStats.value = null
  classSummaries.value = []
  unmarkedClasses.value = []
  if (!selectedDate.value) { loading.value = false; return }
  try {
    const summaries = await api.call<ClassAttendanceSummary[]>('school.api.attendance.get_class_summaries', {
      date: selectedDate.value, school_class: selectedClass.value, section: selectedSection.value
    })
    if (id !== requestId) return
    classSummaries.value = summaries
    unmarkedClasses.value = summaries.filter(s => !s.marked && s.total_students > 0)
    todayStats.value = dailyStats(summaries)
  } catch {
    if (id === requestId) uiStore.showError('Failed to load attendance overview')
  } finally {
    if (id === requestId) loading.value = false
  }
}

function navigateToMark(className?: string, section?: string) {
  const params = new URLSearchParams()
  if (className) params.set('class', className)
  if (section) params.set('section', section)
  params.set('date', selectedDate.value)
  router.push(`/attendance/mark?${params.toString()}`)
}

function getPercentageColor(pct: number) {
  if (pct >= 95) return 'green'
  if (pct >= 85) return 'amber'
  return 'red'
}

onMounted(async () => {
  await Promise.all([fetchClasses(), fetchAttendanceOverview()])
})

watch(() => selectedDate.value, () => {
  fetchAttendanceOverview()
})

watch(() => selectedClass.value, () => {
  selectedSection.value = ''
  fetchSections()
  fetchAttendanceOverview()
})

watch(() => selectedSection.value, () => {
  fetchAttendanceOverview()
})
</script>

<template>
  <div class="space-y-6">
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold text-ink dark:text-white">Attendance Overview</h1>
        <p class="text-sm text-muted mt-1">Attendance is based on active students in the selected sections.</p>
      </div>
      <div class="flex gap-2">
        <button @click="selectedDate = localDate()" class="btn-secondary flex items-center gap-2">
          <Calendar class="w-4 h-4" />
          Today
        </button>
      </div>
    </div>

    <!-- Date & Class Filters -->
    <div class="card p-4">
      <div class="flex flex-col sm:flex-row gap-4">
        <div class="w-full sm:w-48">
          <label class="block text-sm font-medium text-ink dark:text-white mb-1">Date</label>
          <input v-model="selectedDate" type="date" class="input-field" />
        </div>
        <div class="w-full sm:w-48">
          <label class="block text-sm font-medium text-ink dark:text-white mb-1">Class</label>
          <select v-model="selectedClass" class="input-field">
            <option value="">All Classes</option>
            <option v-for="cls in classes" :key="cls.name" :value="cls.name">{{ cls.class_name }}</option>
          </select>
        </div>
        <div class="w-full sm:w-48">
          <label class="block text-sm font-medium text-ink dark:text-white mb-1">Section</label>
          <select v-model="selectedSection" class="input-field" :disabled="!selectedClass">
            <option value="">All Sections</option>
            <option v-for="sec in sections" :key="sec.name" :value="sec.name">{{ sec.section_name }}</option>
          </select>
        </div>
      </div>
    </div>

    <!-- Today's Stats -->
    <div v-if="todayStats" class="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-6 gap-4">
      <Metric :label="'Present'" :value="todayStats.Present" :icon="CheckCircle" color="green" />
      <Metric :label="'Absent'" :value="todayStats.Absent" :icon="XCircle" color="red" />
      <Metric :label="'Leave'" :value="todayStats.Leave" :icon="MinusCircle" color="blue" />
      <Metric :label="'Late'" :value="todayStats.Late" :icon="Clock" color="orange" />
      <Metric :label="'Half Day'" :value="todayStats['Half Day']" :icon="Clock" color="amber" />
      <Metric :label="'Attendance %'" :value="todayStats.attendance_percentage + '%'" :icon="Users" :color="getPercentageColor(todayStats.attendance_percentage)" />
    </div>

    <!-- Unmarked sections Alert -->
    <div v-if="unmarkedClasses.length > 0" class="card p-4 border-l-4 border-amber-500 bg-amber-50 dark:bg-amber-900/20">
      <div class="flex items-start gap-3">
        <AlertTriangle class="w-6 h-6 text-amber-600 mt-0.5" />
        <div class="flex-1">
          <h4 class="font-medium text-amber-800 dark:text-amber-200">Unmarked sections</h4>
          <p class="text-sm text-amber-700 dark:text-amber-300 mt-1">{{ unmarkedClasses.length }} {{ unmarkedClasses.length === 1 ? "section" : "sections" }} without submitted attendance on {{ selectedDate }}</p>
          <div class="flex flex-wrap gap-2 mt-3">
            <button :disabled="!authStore.hasPermission('attendance.manage')" v-for="cls in unmarkedClasses" :key="cls.school_class + '-' + cls.section" @click="navigateToMark(cls.school_class, cls.section)" class="btn-secondary text-sm flex items-center gap-1">
              <Clock class="w-3 h-3" />
              {{ cls.school_class }} - {{ cls.section }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Class Summaries -->
    <div class="card">
      <div class="p-4 border-b border-line flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <h3 class="text-lg font-medium text-ink dark:text-white">Class-wise Attendance</h3>
        <div class="flex gap-2">
          <button v-if="authStore.hasPermission('attendance.manage')" @click="() => navigateToMark()" class="btn-primary flex items-center gap-2">
            <Users class="w-4 h-4" />
            Mark Attendance
          </button>
        </div>
      </div>

      <div v-if="loading" class="p-8 text-center">
        <div class="animate-spin rounded-full h-8 w-8 border-2 border-primary-500 border-t-transparent mx-auto"></div>
        <p class="mt-2 text-muted">Loading class summaries...</p>
      </div>

      <div v-else-if="classSummaries.length === 0" class="p-8 text-center text-muted">
        <Users class="w-12 h-12 mx-auto mb-4 opacity-50" />
        <p class="text-lg font-medium">No attendance data found</p>
        <p class="mt-2">Select a date to view class summaries</p>
      </div>

      <div v-else class="overflow-x-auto">
        <table class="w-full">
          <thead>
            <tr class="border-b border-line">
              <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Class</th>
              <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Section</th>
              <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Total</th>
              <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Present</th>
              <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Absent</th>
              <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Leave</th>
              <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Late</th>
              <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Half Day</th>
              <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">%</th>
              <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Status</th>
              <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Actions</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-line">
            <tr v-for="cls in classSummaries" :key="cls.school_class + '-' + cls.section" class="hover:bg-gray-50 transition-colors">
              <td class="px-4 py-3 font-medium text-ink dark:text-white">{{ cls.school_class }}</td>
              <td class="px-4 py-3 text-sm text-ink dark:text-white">{{ cls.section }}</td>
              <td class="px-4 py-3 text-sm text-muted">{{ cls.total_students }}</td>
              <td class="px-4 py-3 text-sm text-green-600">{{ cls.present }}</td>
              <td class="px-4 py-3 text-sm text-red-600">{{ cls.absent }}</td>
              <td class="px-4 py-3 text-sm text-blue-600">{{ cls.leave }}</td>
              <td class="px-4 py-3 text-sm text-orange-600">{{ cls.late }}</td>
              <td class="px-4 py-3 text-sm text-amber-600">{{ cls.half_day }}</td>
              <td class="px-4 py-3">
                <span :class="'font-medium ' + getPercentageColor(cls.attendance_percentage)">{{ cls.attendance_percentage.toFixed(1) }}%</span>
              </td>
              <td class="px-4 py-3">
                <span v-if="cls.marked" class="badge badge-green">Marked</span>
                <span v-else class="badge badge-amber">Not Marked</span>
              </td>
              <td class="px-4 py-3">
                <button v-if="authStore.hasPermission('attendance.manage')" @click="navigateToMark(cls.school_class, cls.section)" class="btn-secondary text-sm flex items-center gap-1">
                  <Clock class="w-3 h-3" />
                  {{ cls.marked ? 'View' : 'Mark' }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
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
.btn-secondary {
  @apply flex items-center gap-2 px-4 py-2 text-sm font-medium text-ink dark:text-white bg-surface-2 hover:bg-surface-3 rounded-lg transition-colors;
}
.badge {
  @apply inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium;
}
.badge-green { @apply bg-green-100 text-green-700; }
.badge-amber { @apply bg-amber-100 text-amber-700; }
</style>