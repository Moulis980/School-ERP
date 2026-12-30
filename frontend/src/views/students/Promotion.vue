<script setup lang="ts">
import { ref, onMounted, computed, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useApi } from '@/composables/useApi'
import { useUIStore } from '@/stores/ui'
import { ChevronLeft, Users, GraduationCap, ArrowRight, Check, X, Loader2, Eye, FileText, Download, Filter, Search } from 'lucide-vue-next'

const router = useRouter()
const authStore = useAuthStore()
const uiStore = useUIStore()
const api = useApi()

interface Student {
  name: string
  admission_no: string
  student_name: string
  roll_no: string
  gender: string
}

interface PromotionStudent extends Student {
  selected: boolean
  to_class: string
  to_section: string
  outcome: string
}

interface PromotionData {
  current_academic_year: string
  target_academic_year: string
  source_class: string
  source_section: string
  target_class: string
  target_section: string
  students: PromotionStudent[]
}

const loading = ref(false)
const loadingStudents = ref(false)
const promoting = ref(false)

const currentAcademicYears = ref<any[]>([])
const targetAcademicYears = ref<any[]>([])
const classes = ref<any[]>([])
const sections = ref<any[]>([])
const targetClasses = ref<any[]>([])
const targetSections = ref<any[]>([])

const promotionData = ref<PromotionData>({
  current_academic_year: '',
  target_academic_year: '',
  source_class: '',
  source_section: '',
  target_class: '',
  target_section: '',
  students: []
})

const activeStep = ref<'configure' | 'preview' | 'confirm'>('configure')

async function fetchAcademicYears() {
  try {
    const data = await api.resource.list<any>('Academic Year', { fields: ['name', 'year_name'], order_by: 'year_start_date desc' })
    currentAcademicYears.value = data
    targetAcademicYears.value = data
  } catch (err) {
    console.error('Failed to fetch academic years:', err)
  }
}

async function fetchClasses(academicYear: string, target: boolean = false) {
  try {
    const data = await api.resource.list<any>('School Class', { fields: ['name', 'class_name', 'grade_level'], filters: [['is_active', '=', 1]], order_by: 'grade_level asc' })
    if (target) {
      targetClasses.value = data
    } else {
      classes.value = data
    }
  } catch (err) {
    console.error('Failed to fetch classes:', err)
  }
}

async function fetchSections(className: string, target: boolean = false) {
  if (!className) {
    if (target) targetSections.value = []
    else sections.value = []
    return
  }
  try {
    const data = await api.resource.list<any>('Section', {
      filters: [['school_class', '=', className], ['is_active', '=', 1]],
      fields: ['name', 'section_name']
    })
    if (target) {
      targetSections.value = data
    } else {
      sections.value = data
    }
  } catch (err) {
    console.error('Failed to fetch sections:', err)
  }
}

async function loadStudents() {
  if (!promotionData.value.current_academic_year || !promotionData.value.source_class || !promotionData.value.source_section) {
    uiStore.showError('Please select academic year, class, and section')
    return
  }
  
  loadingStudents.value = true
  try {
    const students = await api.resource.list<Student>('Student', {
      filters: [
        ['academic_year', '=', promotionData.value.current_academic_year],
        ['school_class', '=', promotionData.value.source_class],
        ['section', '=', promotionData.value.source_section],
        ['status', '=', 'Active']
      ],
      fields: ['name', 'admission_no', 'student_name', 'roll_no', 'gender'],
      order_by: 'roll_no asc'
    })
    
    promotionData.value.students = students.map(s => ({
      ...s,
      selected: true,
      to_class: promotionData.value.target_class,
      to_section: promotionData.value.target_section,
      outcome: 'Promoted'
    }))
    
    uiStore.showSuccess(`Loaded ${students.length} students for promotion`)
  } catch (err) {
    console.error('Failed to load students:', err)
    uiStore.showError('Failed to load students')
  } finally {
    loadingStudents.value = false
  }
}

function updateTargetClass() {
  promotionData.value.students.forEach(s => {
    s.to_class = promotionData.value.target_class
  })
  fetchSections(promotionData.value.target_class, true)
}

function updateTargetSection() {
  promotionData.value.students.forEach(s => {
    s.to_section = promotionData.value.target_section
  })
}

function toggleAllStudents() {
  const allSelected = promotionData.value.students.every(s => s.selected)
  promotionData.value.students.forEach(s => {
    s.selected = !allSelected
  })
}

function goToPreview() {
  if (promotionData.value.students.filter(s => s.selected).length === 0) {
    uiStore.showError('Please select at least one student')
    return
  }
  if (!promotionData.value.target_class) {
    uiStore.showError('Please select target class')
    return
  }
  activeStep.value = 'preview'
}

function goToConfigure() {
  activeStep.value = 'configure'
}

async function executePromotion() {
  const selectedStudents = promotionData.value.students.filter(s => s.selected)
  if (selectedStudents.length === 0) {
    uiStore.showError('No students selected for promotion')
    return
  }
  
  if (!confirm(`Promote ${selectedStudents.length} students to ${promotionData.value.target_class}${promotionData.value.target_section ? ' - ' + promotionData.value.target_section : ''}?`)) {
    return
  }
  
  promoting.value = true
  try {
    const promotions = selectedStudents.map(s => ({
      student: s.name,
      to_class: s.to_class,
      to_section: s.to_section || undefined,
      academic_year: promotionData.value.target_academic_year,
      outcome: s.outcome
    }))
    
    await api.call('school.api.students.promote_students', { promotions })
    uiStore.showSuccess(`Successfully promoted ${selectedStudents.length} students`)
    
    // Reset form
    promotionData.value = {
      current_academic_year: '',
      target_academic_year: '',
      source_class: '',
      source_section: '',
      target_class: '',
      target_section: '',
      students: []
    }
    activeStep.value = 'configure'
  } catch (err: any) {
    console.error('Failed to promote students:', err)
    uiStore.showError(err.message || 'Failed to promote students')
  } finally {
    promoting.value = false
  }
}

function goBack() {
  router.push('/students')
}

function getOutcomeColor(outcome: string) {
  const colors: Record<string, string> = {
    'Promoted': 'green',
    'Detained': 'amber',
    'Transferred': 'blue',
    'Left': 'red'
  }
  return colors[outcome] || 'gray'
}

onMounted(async () => {
  await Promise.all([fetchAcademicYears(), fetchClasses('')])
})

watch(() => promotionData.value.current_academic_year, () => {
  fetchClasses(promotionData.value.current_academic_year, false)
})

watch(() => promotionData.value.target_academic_year, () => {
  fetchClasses(promotionData.value.target_academic_year, true)
})

watch(() => promotionData.value.source_class, () => {
  promotionData.value.source_section = ''
  fetchSections(promotionData.value.source_class, false)
})

watch(() => promotionData.value.target_class, () => {
  promotionData.value.target_section = ''
  updateTargetClass()
})

watch(() => promotionData.value.source_section, () => {
  loadStudents()
})
</script>

<template>
  <div class="max-w-6xl mx-auto space-y-6">
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <div>
        <button aria-label="Go back" @click="goBack" class="btn-icon mb-2 sm:mb-0 p-2 rounded-lg hover:bg-surface-2 transition-colors">
          <ChevronLeft class="w-5 h-5" />
        </button>
        <h1 class="text-2xl font-bold text-ink dark:text-white">Student Promotion</h1>
        <p class="text-sm text-muted mt-1">Promote students to the next academic year</p>
      </div>
    </div>

    <!-- Progress Steps -->
    <div class="card p-4">
      <div class="flex items-center justify-between">
        <div v-for="(step, index) in ['Configure', 'Preview', 'Confirm']" :key="step" class="flex items-center">
          <div
            :class="[
              'w-10 h-10 rounded-full flex items-center justify-center text-sm font-medium transition-colors',
              index + 1 < (['configure', 'preview', 'confirm'].indexOf(activeStep) + 1) ? 'bg-green-500 text-white' :
              ['configure', 'preview', 'confirm'].indexOf(activeStep) === index ? 'bg-primary-500 text-white' :
              'bg-surface-2 text-muted'
            ]"
          >
            <span v-if="index + 1 < (['configure', 'preview', 'confirm'].indexOf(activeStep) + 1)"><Check class="w-5 h-5" /></span>
            <span v-else>{{ index + 1 }}</span>
          </div>
          <div v-if="index < 2" class="flex-1 h-1 mx-2" :class="index + 1 < (['configure', 'preview', 'confirm'].indexOf(activeStep) + 1) ? 'bg-green-500' : 'bg-line'"></div>
        </div>
      </div>
      <div class="flex justify-between mt-2 text-xs text-muted">
        <span>Configure</span>
        <span>Preview</span>
        <span>Confirm</span>
      </div>
    </div>

    <!-- Step 1: Configure -->
    <div v-if="activeStep === 'configure'" class="space-y-6">
      <div class="card p-6">
        <h2 class="text-lg font-medium text-ink dark:text-white mb-4 flex items-center gap-2">
          <GraduationCap class="w-5 h-5" />
          Step 1: Configure Promotion
        </h2>

        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Current Academic Year <span class="text-red-500">*</span></label>
            <select v-model="promotionData.current_academic_year" class="input-field" required>
              <option value="">Select current academic year</option>
              <option v-for="ay in currentAcademicYears" :key="ay.name" :value="ay.name">{{ ay.year_name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Target Academic Year <span class="text-red-500">*</span></label>
            <select v-model="promotionData.target_academic_year" class="input_field" required>
              <option value="">Select target academic year</option>
              <option v-for="ay in targetAcademicYears" :key="ay.name" :value="ay.name">{{ ay.year_name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Source Class <span class="text-red-500">*</span></label>
            <select v-model="promotionData.source_class" class="input_field" required>
              <option value="">Select source class</option>
              <option v-for="cls in classes" :key="cls.name" :value="cls.name">{{ cls.class_name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Source Section <span class="text-red-500">*</span></label>
            <select v-model="promotionData.source_section" class="input_field" required :disabled="!promotionData.source_class">
              <option value="">Select source section</option>
              <option v-for="sec in sections" :key="sec.name" :value="sec.name">{{ sec.section_name }}</option>
            </select>
          </div>
        </div>

        <div class="border-t border-line pt-6 mb-6">
          <h3 class="text-sm font-medium text-muted mb-4">Target Class & Section</h3>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium text-ink dark:text-white mb-1">Target Class <span class="text-red-500">*</span></label>
              <select v-model="promotionData.target_class" class="input_field" required>
                <option value="">Select target class</option>
                <option v-for="cls in targetClasses" :key="cls.name" :value="cls.name">{{ cls.class_name }}</option>
              </select>
            </div>
            <div>
              <label class="block text-sm font-medium text-ink dark:text-white mb-1">Target Section</label>
              <select v-model="promotionData.target_section" class="input_field" :disabled="!promotionData.target_class">
                <option value="">Select target section (optional)</option>
                <option v-for="sec in targetSections" :key="sec.name" :value="sec.name">{{ sec.section_name }}</option>
              </select>
            </div>
          </div>
        </div>

        <div class="flex justify-end gap-2">
          <button @click="goToPreview" :disabled="loadingStudents || !promotionData.source_section" class="btn-primary flex items-center gap-2">
            <ArrowRight class="w-4 h-4" />
            Next: Preview Students
          </button>
        </div>
      </div>

      <!-- Load Students -->
      <div v-if="promotionData.source_section" class="card p-6">
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-4">
          <h3 class="text-lg font-medium text-ink dark:text-white">Students to Promote</h3>
          <button @click="loadStudents" :disabled="loadingStudents" class="btn-secondary flex items-center gap-2">
            <span v-if="loadingStudents" class="flex items-center gap-2">
              <Loader2 class="w-4 h-4 animate-spin" />
              Loading...
            </span>
            <span v-else>
              <Users class="w-4 h-4" />
              Load Students
            </span>
          </button>
        </div>

        <div v-if="promotionData.students.length > 0" class="overflow-x-auto">
          <table class="w-full">
            <thead>
              <tr class="border-b border-line">
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider w-12">
                  <label class="flex items-center gap-2 cursor-pointer">
                    <input type="checkbox" :checked="promotionData.students.every(s => s.selected)" @change="toggleAllStudents" class="w-4 h-4 rounded border-line text-primary-600 focus:ring-2 focus:ring-primary-500" />
                    <span class="text-sm">All</span>
                  </label>
                </th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Admission No</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Student Name</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Roll No</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Gender</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <tr v-for="student in promotionData.students" :key="student.name" class="hover:bg-gray-50 transition-colors">
                <td class="px-4 py-3">
                  <label class="flex items-center cursor-pointer">
                    <input type="checkbox" v-model="student.selected" class="w-4 h-4 rounded border-line text-primary-600 focus:ring-2 focus:ring-primary-500" />
                  </label>
                </td>
                <td class="px-4 py-3 text-sm font-medium text-ink dark:text-white">{{ student.admission_no }}</td>
                <td class="px-4 py-3 text-sm text-ink dark:text-white">{{ student.student_name }}</td>
                <td class="px-4 py-3 text-sm text-muted">{{ student.roll_no || '-' }}</td>
                <td class="px-4 py-3 text-sm text-muted">{{ student.gender }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-else class="text-center py-8 text-muted">
          <Users class="w-12 h-12 mx-auto mb-4 opacity-50" />
          <p class="text-lg font-medium">No students loaded</p>
          <p class="mt-2">Click "Load Students" to fetch students from the selected class/section</p>
        </div>
      </div>
    </div>

    <!-- Step 2: Preview -->
    <div v-else-if="activeStep === 'preview'" class="space-y-6">
      <div class="card p-6">
        <h2 class="text-lg font-medium text-ink dark:text-white mb-4 flex items-center gap-2">
          <Eye class="w-5 h-5" />
          Step 2: Preview Promotion
        </h2>

        <div class="grid grid-cols-1 sm:grid-cols-4 gap-4 mb-6">
          <div class="p-4 bg-primary-50 dark:bg-primary-900/20 rounded-lg">
            <p class="text-sm text-muted">Current Year</p>
            <p class="font-medium text-ink dark:text-white">{{ currentAcademicYears.find(ay => ay.name === promotionData.current_academic_year)?.year_name || promotionData.current_academic_year }}</p>
          </div>
          <div class="p-4 bg-primary-50 dark:bg-primary-900/20 rounded-lg">
            <p class="text-sm text-muted">Target Year</p>
            <p class="font-medium text-ink dark:text-white">{{ targetAcademicYears.find(ay => ay.name === promotionData.target_academic_year)?.year_name || promotionData.target_academic_year }}</p>
          </div>
          <div class="p-4 bg-primary-50 dark:bg-primary-900/20 rounded-lg">
            <p class="text-sm text-muted">From Class</p>
            <p class="font-medium text-ink dark:text-white">{{ classes.find(c => c.name === promotionData.source_class)?.class_name }} - {{ sections.find(s => s.name === promotionData.source_section)?.section_name }}</p>
          </div>
          <div class="p-4 bg-primary-50 dark:bg-primary-900/20 rounded-lg">
            <p class="text-sm text-muted">To Class</p>
            <p class="font-medium text-ink dark:text-white">{{ targetClasses.find(c => c.name === promotionData.target_class)?.class_name }} - {{ targetSections.find(s => s.name === promotionData.target_section)?.section_name || 'Same section' }}</p>
          </div>
        </div>

        <div class="flex justify-between items-center mb-4">
          <h3 class="text-lg font-medium text-ink dark:text-white">Selected Students ({{ promotionData.students.filter(s => s.selected).length }})</h3>
          <div class="flex gap-2">
            <button @click="goToConfigure" class="btn-secondary flex items-center gap-2">
              <ChevronLeft class="w-4 h-4" />
              Back
            </button>
            <button @click="executePromotion" :disabled="promoting" class="btn-primary flex items-center gap-2">
              <span v-if="promoting" class="flex items-center gap-2">
                <Loader2 class="w-4 h-4 animate-spin" />
                Promoting...
              </span>
              <span v-else>
                <Check class="w-4 h-4" />
                Confirm Promotion
              </span>
            </button>
          </div>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full">
            <thead>
              <tr class="border-b border-line">
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Admission No</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Student Name</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Roll No</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Target Class</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Target Section</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Outcome</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <template v-for="student in promotionData.students" :key="student.name">
                <tr v-if="student.selected" class="hover:bg-gray-50 transition-colors">
                  <td class="px-4 py-3 text-sm font-medium text-ink dark:text-white">{{ student.admission_no }}</td>
                  <td class="px-4 py-3 text-sm text-ink dark:text-white">{{ student.student_name }}</td>
                  <td class="px-4 py-3 text-sm text-muted">{{ student.roll_no || '-' }}</td>
                  <td class="px-4 py-3 text-sm text-ink dark:text-white">{{ targetClasses.find(c => c.name === student.to_class)?.class_name || student.to_class }}</td>
                  <td class="px-4 py-3 text-sm text-ink dark:text-white">{{ targetSections.find(s => s.name === student.to_section)?.section_name || student.to_section || 'Same' }}</td>
                  <td class="px-4 py-3">
                    <select v-model="student.outcome" class="input-field w-auto" :class="'text-' + getOutcomeColor(student.outcome)">
                      <option value="Promoted">Promoted</option>
                      <option value="Detained">Detained</option>
                      <option value="Transferred">Transferred</option>
                      <option value="Left">Left</option>
                    </select>
                  </td>
                </tr>
              </template>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- Step 3: Confirm (handled in preview step) -->
  </div>
</template>

<script lang="ts">
const input_field = 'input_field'
</script>

<style scoped>
.input_field {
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