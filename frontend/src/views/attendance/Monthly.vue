<script setup lang="ts">
import { ref, onMounted, watch, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useApi } from '@/composables/useApi'
import { useUIStore } from '@/stores/ui'
import { Calendar, ChevronLeft, ChevronRight, Download, Filter, ArrowLeft } from 'lucide-vue-next'

const router = useRouter()
const authStore = useAuthStore()
const uiStore = useUIStore()
const api = useApi()

interface Student {
  name: string
  admission_no: string
  student_name: string
  roll_no: string
}

interface MonthlyRegister {
  students: Student[]
  attendance: Record<string, string>
  start_date: string
  end_date: string
}

const loading = ref(false)
const classes = ref<any[]>([])
const sections = ref<any[]>([])
const register = ref<MonthlyRegister | null>(null)
const selectedClass = ref('')
const selectedSection = ref('')
const selectedMonth = ref(new Date().getMonth() + 1)
const selectedYear = ref(new Date().getFullYear())

const months = [
  { value: 1, label: 'January' }, { value: 2, label: 'February' },
  { value: 3, label: 'March' }, { value: 4, label: 'April' },
  { value: 5, label: 'May' }, { value: 6, label: 'June' },
  { value: 7, label: 'July' }, { value: 8, label: 'August' },
  { value: 9, label: 'September' }, { value: 10, label: 'October' },
  { value: 11, label: 'November' }, { value: 12, label: 'December' }
]

const years = Array.from({ length: 10 }, (_, i) => new Date().getFullYear() - 5 + i)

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

async function fetchRegister() {
  if (!selectedClass.value || !selectedSection.value) {
    register.value = null
    return
  }

  loading.value = true
  try {
    const data = await api.call<MonthlyRegister>('school.api.attendance.get_monthly_register', {
      school_class: selectedClass.value,
      section: selectedSection.value,
      month: selectedMonth.value,
      year: selectedYear.value
    })
    register.value = data
  } catch (err) {
    console.error('Failed to fetch monthly register:', err)
    uiStore.showError('Failed to load monthly register')
  } finally {
    loading.value = false
  }
}

function getDaysInMonth(): number {
  return new Date(selectedYear.value, selectedMonth.value, 0).getDate()
}

function getDayName(day: number): string {
  const date = new Date(selectedYear.value, selectedMonth.value - 1, day)
  return date.toLocaleDateString('en-US', { weekday: 'short' })
}

function getStatusColor(status: string) {
  const colors: Record<string, string> = {
    'Present': 'bg-green-100 text-green-800',
    'Absent': 'bg-red-100 text-red-800',
    'Leave': 'bg-blue-100 text-blue-800',
    'Late': 'bg-orange-100 text-orange-800',
    'Half Day': 'bg-amber-100 text-amber-800'
  }
  return colors[status] || 'bg-gray-100 text-gray-800'
}

function getStatusLabel(status: string) {
  const labels: Record<string, string> = {
    'Present': 'P',
    'Absent': 'A',
    'Leave': 'L',
    'Late': 'LT',
    'Half Day': 'HD'
  }
  return labels[status] || ''
}

const summaries = computed(() => {
  const values: Record<string,Record<string,number>> = {}
  for (const [key,status] of Object.entries(register.value?.attendance || {})) {
    const id = key.slice(0,-11)
    const row = values[id] ??= {total:0}
    row[status] = (row[status] || 0) + 1
    row.total++
  }
  return values
})
function percent(id:string) {
  const row = summaries.value[id]
  if (!row?.total) return '—'
  return (100 * ((row.Present || 0) + (row.Late || 0) + (row['Half Day'] || 0) / 2) / row.total).toFixed(1) + '%'
}

function prevMonth() {
  if (selectedMonth.value === 1) {
    selectedMonth.value = 12
    selectedYear.value--
  } else {
    selectedMonth.value--
  }
}

function nextMonth() {
  if (selectedMonth.value === 12) {
    selectedMonth.value = 1
    selectedYear.value++
  } else {
    selectedMonth.value++
  }
}

function goBack() {
  router.push('/attendance')
}

async function exportRegister() {
  if (!register.value) return
  
  try {
    const result = await api.call<{ file_url: string }>('school.api.attendance.export_monthly_register', {
      school_class: selectedClass.value,
      section: selectedSection.value,
      month: selectedMonth.value,
      year: selectedYear.value
    })
    if (result.file_url) {
      window.open(result.file_url, '_blank')
    }
  } catch (err: any) {
    console.error('Failed to export register:', err)
    uiStore.showError(err.message || 'Failed to export register')
  }
}

watch(() => selectedClass.value, () => {
  selectedSection.value = ''
  fetchSections()
})

watch(() => selectedSection.value, fetchRegister)
watch(() => selectedMonth.value, fetchRegister)
watch(() => selectedYear.value, fetchRegister)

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
        <h1 class="text-2xl font-bold text-ink dark:text-white">Monthly Attendance Register</h1>
        <p class="text-sm text-muted mt-1">View and export monthly attendance for a class/section</p>
      </div>
      <div class="flex gap-2">
        <button @click="exportRegister" :disabled="loading || !register" class="btn-secondary flex items-center gap-2">
          <Download class="w-4 h-4" />
          Export
        </button>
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
        <div class="w-full sm:w-36">
          <label class="block text-sm font-medium text-ink dark:text-white mb-1">Month</label>
          <select v-model="selectedMonth" class="input-field" :disabled="loading">
            <option v-for="m in months" :key="m.value" :value="m.value">{{ m.label }}</option>
          </select>
        </div>
        <div class="w-full sm:w-36">
          <label class="block text-sm font-medium text-ink dark:text-white mb-1">Year</label>
          <select v-model="selectedYear" class="input-field" :disabled="loading">
            <option v-for="y in years" :key="y" :value="y">{{ y }}</option>
          </select>
        </div>
        <div class="w-full sm:w-auto flex items-end">
          <div class="flex gap-2">
            <button @click="prevMonth" :disabled="loading" class="btn-secondary">
              <ChevronLeft class="w-4 h-4" />
            </button>
            <button @click="nextMonth" :disabled="loading" class="btn-secondary">
              <ChevronRight class="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Monthly Register -->
    <div class="card">
      <div v-if="loading" class="p-8 text-center">
        <div class="animate-spin rounded-full h-8 w-8 border-2 border-primary-500 border-t-transparent mx-auto"></div>
        <p class="mt-2 text-muted">Loading register...</p>
      </div>

      <div v-else-if="!register" class="p-8 text-center text-muted">
        <Calendar class="w-12 h-12 mx-auto mb-4 opacity-50" />
        <p class="text-lg font-medium">Select class and section to view register</p>
      </div>

      <div v-else class="overflow-x-auto overflow-y-auto max-h-[600px]" tabindex="0" role="region" aria-label="Monthly attendance">
        <div class="pc-line legend"><span v-for="s in ['Present','Absent','Leave','Late','Half Day']" :key="s"><b>{{ getStatusLabel(s) }}</b> {{ s }}</span></div>
        <table class="w-full min-w-max month-grid">
          <thead class="sticky top-0 bg-surface-1 z-20">
            <tr class="border-b border-line">
              <th class="px-3 py-2 text-left text-xs font-medium text-muted uppercase tracking-wider w-12">Roll</th>
              <th class="px-3 py-2 text-left text-xs font-medium text-muted uppercase tracking-wider w-24">Adm No</th>
              <th class="px-3 py-2 text-left text-xs font-medium text-muted uppercase tracking-wider min-w-[150px]">Name</th>
              <template v-for="day in getDaysInMonth()" :key="day">
                <th class="px-2 py-2 text-center text-xs font-medium text-muted uppercase tracking-wider w-10 border-l border-line">
                  <div class="text-xs">{{ day }}</div>
                  <div class="text-[10px]">{{ getDayName(day) }}</div>
                </th>
              </template>
              <th class="px-3 py-2 text-center text-xs font-medium text-muted uppercase tracking-wider w-20 border-l border-line">
                <div>P</div>
                <div>A</div>
                <div>L</div>
              </th>
              <th class="px-3 py-2 text-center text-xs font-medium text-muted uppercase tracking-wider w-16 border-l border-line">
                <div class="text-xs">%</div>
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-line">
            <tr v-for="student in register.students" :key="student.name" class="hover:bg-gray-50 transition-colors">
              <td class="px-3 py-2 text-sm text-muted sticky left-0 bg-white dark:bg-surface-1 z-10">{{ student.roll_no || '-' }}</td>
              <td class="px-3 py-2 text-sm font-medium text-ink dark:text-white sticky left-12 bg-white dark:bg-surface-1 z-10">{{ student.admission_no }}</td>
              <td class="px-3 py-2 text-sm text-ink dark:text-white sticky left-36 bg-white dark:bg-surface-1 z-10">{{ student.student_name }}</td>
              <template v-for="day in getDaysInMonth()" :key="day">
                <td class="px-1 py-1 text-center border-l border-line">
                  <span 
                    :class="['inline-flex items-center justify-center w-full h-6 text-[10px] font-medium rounded', getStatusColor(register.attendance[`${student.name}-${selectedYear}-${String(selectedMonth).padStart(2, '0')}-${String(day).padStart(2, '0')}`] || '')]"
                  >
                    {{ getStatusLabel(register.attendance[`${student.name}-${selectedYear}-${String(selectedMonth).padStart(2, '0')}-${String(day).padStart(2, '0')}`] || '') }}
                  </span>
                </td>
              </template>
              <td class="px-2 py-1 text-center border-l border-line">
                <div class="text-xs text-green-600">{{ summaries[student.name]?.Present || 0 }}</div>
                <div class="text-xs text-red-600">{{ summaries[student.name]?.Absent || 0 }}</div>
                <div class="text-xs text-blue-600">{{ summaries[student.name]?.Leave || 0 }}</div>
              </td>
              <td class="px-2 py-1 text-center border-l border-line">
                <span class="text-sm font-medium" >{{ percent(student.name) }}</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-if="register && register.students.length === 0" class="p-8 text-center text-muted">
        <p class="text-lg font-medium">No students in this class/section</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.legend { padding:14px; color:var(--muted); font-size:12px; position:sticky; left:0 }
.legend b { color:var(--accent) }
.month-grid td:nth-child(-n+3),.month-grid th:nth-child(-n+3) { position:static; white-space:nowrap }
.month-grid td:nth-child(3),.month-grid th:nth-child(3) { position:sticky; left:0; box-shadow:2px 0 var(--line); background:var(--paper) }
.dark .month-grid tr td .bg-blue-100 { color:var(--blue) }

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
</style>