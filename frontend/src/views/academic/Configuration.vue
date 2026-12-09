<script setup lang="ts">
import { ref, onMounted, computed, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useApi } from '@/composables/useApi'
import { useUIStore } from '@/stores/ui'
import { Plus, Edit, Trash2, Calendar, Users, UserCheck, X, Check, ChevronLeft, ChevronRight, Save, Loader2, AlertTriangle } from 'lucide-vue-next'

const router = useRouter()
const authStore = useAuthStore()
const uiStore = useUIStore()
const api = useApi()

interface AcademicYear {
  name: string | null
  year_name: string
  year_start_date: string
  year_end_date: string
  is_current: boolean
  closed_on: string | null
  terms: AcademicYearTerm[]
}

interface AcademicYearTerm {
  name: string
  term_name: string
  sequence: number
  start_date: string
  end_date: string
  fee_due_date: string | null
  dues_generated_on: string | null
}

interface SchoolClass {
  name: string
  class_name: string
  grade_level: number
  description: string | null
  is_active: boolean
  sections: Section[]
}

interface Section {
  name: string
  section_name: string
  class_teacher: string | null
  class_teacher_name: string | null
  max_students: number | null
  is_active: boolean
}

interface Employee {
  name: string
  employee_name: string
  user_id: string | null
}

const activeTab = ref<'years' | 'classes' | 'current'>('years')
const loading = ref(false)
const saving = ref(false)

const academicYears = ref<AcademicYear[]>([])
const currentYear = ref<AcademicYear | null>(null)
const selectedYear = ref<AcademicYear | null>(null)
const showYearForm = ref(false)
const editingYear = ref<AcademicYear | null>(null)
const yearForm = ref({
  year_name: '',
  year_start_date: '',
  year_end_date: '',
  terms: [] as AcademicYearTerm[]
})

const classes = ref<SchoolClass[]>([])
const selectedClass = ref<SchoolClass | null>(null)
const showClassForm = ref(false)
const editingClass = ref<SchoolClass | null>(null)
const classForm = ref({
  class_name: '',
  grade_level: 0,
  description: '',
  is_active: true
})

const employees = ref<Employee[]>([])
const showSectionForm = ref(false)
const editingSection = ref<Section | null>(null)
const sectionForm = ref({
  section_name: '',
  class_teacher: '',
  max_students: 40,
  is_active: true
})

const currentAcademicYear = ref<string | null>(null)
const showSetCurrentDialog = ref(false)

async function fetchAcademicYears() {
  try {
    const data = await api.resource.list<AcademicYear>('Academic Year', {
      fields: ['name', 'year_name', 'year_start_date', 'year_end_date', 'is_current', 'closed_on'],
      order_by: 'year_start_date desc'
    })
    academicYears.value = data
    
    for (const year of data) {
      const terms = await api.resource.list<AcademicYearTerm>('Academic Year Term', {
        filters: [['parent', '=', year.name]],
        fields: ['name', 'term_name', 'sequence', 'start_date', 'end_date', 'fee_due_date', 'dues_generated_on'],
        order_by: 'sequence asc'
      })
      year.terms = terms
      if (year.is_current) {
        currentYear.value = year
      }
    }
    currentAcademicYear.value = currentYear.value?.name || null
  } catch (err) {
    console.error('Failed to fetch academic years:', err)
    uiStore.showError('Failed to load academic years')
  }
}

async function fetchClasses() {
  try {
    const data = await api.resource.list<SchoolClass>('School Class', {
      fields: ['name', 'class_name', 'grade_level', 'description', 'is_active'],
      order_by: 'grade_level asc'
    })
    classes.value = data
    
    for (const cls of data) {
      const sections = await api.resource.list<Section>('Section', {
        filters: [['school_class', '=', cls.name]],
        fields: ['name', 'section_name', 'class_teacher', 'max_students', 'is_active'],
        order_by: 'section_name asc'
      })
      for (const sec of sections) {
        if (sec.class_teacher) {
          const emp = await api.resource.get<any>('Employee', sec.class_teacher, ['employee_name', 'user_id'])
          sec.class_teacher_name = emp.employee_name
        }
      }
      cls.sections = sections
    }
  } catch (err) {
    console.error('Failed to fetch classes:', err)
    uiStore.showError('Failed to load classes')
  }
}

async function fetchEmployees() {
  try {
    const data = await api.resource.list<Employee>('Employee', {
      fields: ['name', 'employee_name', 'user_id'],
      filters: [['status', '=', 'Active']],
      order_by: 'employee_name asc'
    })
    employees.value = data
  } catch (err) {
    console.error('Failed to fetch employees:', err)
  }
}

function openYearForm(year?: AcademicYear) {
  if (year) {
    editingYear.value = year
    yearForm.value = {
      year_name: year.year_name,
      year_start_date: year.year_start_date,
      year_end_date: year.year_end_date,
      terms: [...year.terms]
    }
  } else {
    editingYear.value = null
    yearForm.value = {
      year_name: '',
      year_start_date: '',
      year_end_date: '',
      terms: []
    }
  }
  showYearForm.value = true
}

function closeYearForm() {
  showYearForm.value = false
  editingYear.value = null
}

function addTerm() {
  yearForm.value.terms.push({
    name: '',
    term_name: `Term ${yearForm.value.terms.length + 1}`,
    sequence: yearForm.value.terms.length + 1,
    start_date: '',
    end_date: '',
    fee_due_date: '',
    dues_generated_on: ''
  })
}

function removeTerm(index: number) {
  yearForm.value.terms.splice(index, 1)
  yearForm.value.terms.forEach((t, i) => {
    t.sequence = i + 1
    t.term_name = `Term ${i + 1}`
  })
}

async function saveYear() {
  if (!yearForm.value.year_name || !yearForm.value.year_start_date || !yearForm.value.year_end_date) {
    uiStore.showError('Year name, start date, and end date are required')
    return
  }
  
  if (new Date(yearForm.value.year_start_date) >= new Date(yearForm.value.year_end_date)) {
    uiStore.showError('Year end date must be after start date')
    return
  }
  
  for (const term of yearForm.value.terms) {
    if (term.start_date && term.end_date && new Date(term.start_date) >= new Date(term.end_date)) {
      uiStore.showError(`Term ${term.term_name}: end date must be after start date`)
      return
    }
    if (term.start_date && (new Date(term.start_date) < new Date(yearForm.value.year_start_date) || new Date(term.end_date) > new Date(yearForm.value.year_end_date))) {
      uiStore.showError(`Term ${term.term_name}: dates must be within academic year range`)
      return
    }
  }
  
  saving.value = true
  try {
    if (editingYear.value) {
      const yearDoc = await api.resource.get<AcademicYear>('Academic Year', editingYear.value.name!)
      const updateData = {
        year_name: yearForm.value.year_name,
        year_start_date: yearForm.value.year_start_date,
        year_end_date: yearForm.value.year_end_date
      }
      await api.resource.update('Academic Year', editingYear.value.name!, updateData)
      
      await api.call('school.api.academic.update_terms', {
        year: editingYear.value.name!,
        terms: yearForm.value.terms
      })
      uiStore.showSuccess('Academic year updated successfully')
    } else {
      const result = await api.resource.create<{ name: string }>('Academic Year', {
        year_name: yearForm.value.year_name,
        year_start_date: yearForm.value.year_start_date,
        year_end_date: yearForm.value.year_end_date
      })
      
      if (yearForm.value.terms.length > 0) {
        await api.call('school.api.academic.update_terms', {
          year: result.name,
          terms: yearForm.value.terms
        })
      }
      uiStore.showSuccess('Academic year created successfully')
    }
    closeYearForm()
    await fetchAcademicYears()
  } catch (err) {
    console.error('Failed to save academic year:', err)
    uiStore.showError('Failed to save academic year')
  } finally {
    saving.value = false
  }
}

async function setAsCurrent(year: AcademicYear) {
  try {
    await api.call('school.api.academic.set_current_year', { year: year.name! })
    uiStore.showSuccess(`Academic year ${year.year_name} set as current`)
    await fetchAcademicYears()
  } catch (err) {
    console.error('Failed to set current year:', err)
    uiStore.showError('Failed to set current year')
  }
}

async function closeYear(year: AcademicYear) {
  if (!confirm(`Close academic year ${year.year_name}? This action cannot be undone.`)) return
  try {
    await api.call('school.api.academic.close_year', { year: year.name! })
    uiStore.showSuccess(`Academic year ${year.year_name} closed`)
    await fetchAcademicYears()
  } catch (err) {
    console.error('Failed to close year:', err)
    uiStore.showError('Failed to close year')
  }
}

async function deleteYear(year: AcademicYear) {
  if (!confirm(`Delete academic year ${year.year_name}? This will also delete all terms.`)) return
  try {
    await api.resource.delete('Academic Year', year.name!)
    uiStore.showSuccess('Academic year deleted')
    await fetchAcademicYears()
  } catch (err) {
    console.error('Failed to delete year:', err)
    uiStore.showError('Failed to delete year')
  }
}

function openClassForm(cls?: SchoolClass) {
  if (cls) {
    editingClass.value = cls
    classForm.value = {
      class_name: cls.class_name,
      grade_level: cls.grade_level,
      description: cls.description || '',
      is_active: cls.is_active
    }
  } else {
    editingClass.value = null
    classForm.value = {
      class_name: '',
      grade_level: classes.value.length + 1,
      description: '',
      is_active: true
    }
  }
  showClassForm.value = true
}

function closeClassForm() {
  showClassForm.value = false
  editingClass.value = null
}

async function saveClass() {
  if (!classForm.value.class_name || classForm.value.grade_level <= 0) {
    uiStore.showError('Class name and grade level are required')
    return
  }
  
  saving.value = true
  try {
    if (editingClass.value) {
      const clsDoc = await api.resource.get<SchoolClass>('School Class', editingClass.value.name)
      const updateData = { ...classForm.value }
      await api.resource.update('School Class', editingClass.value.name, updateData)
      uiStore.showSuccess('Class updated successfully')
    } else {
      await api.resource.create('School Class', classForm.value)
      uiStore.showSuccess('Class created successfully')
    }
    closeClassForm()
    await fetchClasses()
  } catch (err) {
    console.error('Failed to save class:', err)
    uiStore.showError('Failed to save class')
  } finally {
    saving.value = false
  }
}

async function deleteClass(cls: SchoolClass) {
  if (!confirm(`Delete class ${cls.class_name}? This will also delete all sections.`)) return
  try {
    await api.resource.delete('School Class', cls.name)
    uiStore.showSuccess('Class deleted')
    await fetchClasses()
  } catch (err) {
    console.error('Failed to delete class:', err)
    uiStore.showError('Failed to delete class')
  }
}

function openSectionForm(cls: SchoolClass, sec?: Section) {
  selectedClass.value = cls
  if (sec) {
    editingSection.value = sec
    sectionForm.value = {
      section_name: sec.section_name,
      class_teacher: sec.class_teacher || '',
      max_students: sec.max_students || 40,
      is_active: sec.is_active
    }
  } else {
    editingSection.value = null
    sectionForm.value = {
      section_name: '',
      class_teacher: '',
      max_students: 40,
      is_active: true
    }
  }
  showSectionForm.value = true
}

function closeSectionForm() {
  showSectionForm.value = false
  editingSection.value = null
  selectedClass.value = null
}

async function saveSection() {
  if (!selectedClass.value || !sectionForm.value.section_name) {
    uiStore.showError('Section name is required')
    return
  }
  
  saving.value = true
  try {
    if (editingSection.value) {
      const secDoc = await api.resource.get<Section>('Section', editingSection.value.name)
      const updateData = { ...sectionForm.value }
      await api.resource.update('Section', editingSection.value.name, updateData)
      uiStore.showSuccess('Section updated successfully')
    } else {
      await api.resource.create('Section', {
        ...sectionForm.value,
        school_class: selectedClass.value.name
      })
      uiStore.showSuccess('Section created successfully')
    }
    closeSectionForm()
    await fetchClasses()
  } catch (err) {
    console.error('Failed to save section:', err)
    uiStore.showError('Failed to save section')
  } finally {
    saving.value = false
  }
}

async function deleteSection(sec: Section) {
  if (!confirm(`Delete section ${sec.section_name}?`)) return
  try {
    await api.resource.delete('Section', sec.name)
    uiStore.showSuccess('Section deleted')
    await fetchClasses()
  } catch (err) {
    console.error('Failed to delete section:', err)
    uiStore.showError('Failed to delete section')
  }
}

function getYearName(year: AcademicYear): string {
  return year.name || ''
}

const yearNameMap = computed(() => {
  const map: Record<string, string> = {}
  academicYears.value.forEach((year, index) => {
    map[year.name || index.toString()] = year.name || ''
  })
  return map
})

onMounted(async () => {
  await Promise.all([fetchAcademicYears(), fetchClasses(), fetchEmployees()])
})
</script>

<template>
  <div class="space-y-6">
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold text-ink dark:text-white">Academic Configuration</h1>
        <p class="text-sm text-muted mt-1">Manage academic years, classes, sections, and teachers</p>
      </div>
    </div>

    <!-- Tab Navigation -->
    <div class="card">
      <div class="border-b border-line">
        <nav class="flex gap-1 p-1" aria-label="Academic configuration tabs">
          <button
            @click="activeTab = 'years'"
            :class="[
              'px-4 py-2 text-sm font-medium rounded-lg transition-colors',
              activeTab === 'years' ? 'bg-primary-500 text-white' : 'text-muted hover:text-ink hover:bg-surface-2'
            ]"
          >
            <Calendar class="w-4 h-4 inline mr-2" />
            Academic Years
          </button>
          <button
            @click="activeTab = 'classes'"
            :class="[
              'px-4 py-2 text-sm font-medium rounded-lg transition-colors',
              activeTab === 'classes' ? 'bg-primary-500 text-white' : 'text-muted hover:text-ink hover:bg-surface-2'
            ]"
          >
            <Users class="w-4 h-4 inline mr-2" />
            Classes & Sections
          </button>
          <button
            @click="activeTab = 'current'"
            :class="[
              'px-4 py-2 text-sm font-medium rounded-lg transition-colors',
              activeTab === 'current' ? 'bg-primary-500 text-white' : 'text-muted hover:text-ink hover:bg-surface-2'
            ]"
          >
            <UserCheck class="w-4 h-4 inline mr-2" />
            Current Year
          </button>
        </nav>
      </div>

      <!-- Academic Years Tab -->
      <div v-if="activeTab === 'years'" class="p-6 space-y-6">
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <h2 class="text-lg font-medium text-ink dark:text-white">Academic Years</h2>
          <button @click="() => openYearForm()" class="btn-primary flex items-center gap-2">
            <Plus class="w-4 h-4" />
            Add Academic Year
          </button>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full">
            <thead>
              <tr class="border-b border-line">
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Year</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Start Date</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">End Date</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Terms</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Status</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Actions</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <tr v-for="(year, index) in academicYears" :key="year.name || index" class="hover:bg-gray-50 transition-colors">
                <td class="px-4 py-3">
                  <div class="font-medium text-ink dark:text-white">{{ year.year_name }}</div>
                </td>
                <td class="px-4 py-3 text-sm text-muted">{{ year.year_start_date }}</td>
                <td class="px-4 py-3 text-sm text-muted">{{ year.year_end_date }}</td>
                <td class="px-4 py-3 text-sm text-muted">{{ year.terms.length }} term(s)</td>
                <td class="px-4 py-3">
                  <span v-if="year.closed_on" class="badge badge-gray">Closed</span>
                  <span v-else-if="year.is_current" class="badge badge-green">Current</span>
                  <span v-else class="badge badge-gray">Inactive</span>
                </td>
                <td class="px-4 py-3">
                  <div class="flex items-center gap-1">
                    <button @click="openYearForm(year)" class="btn-icon" title="Edit">
                      <Edit class="w-4 h-4" />
                    </button>
                    <button v-if="!year.is_current && !year.closed_on" @click="setAsCurrent(year)" class="btn-icon text-primary-600" title="Set as Current">
                      <Check class="w-4 h-4" />
                    </button>
                    <button v-if="year.is_current && !year.closed_on" @click="closeYear(year)" class="btn-icon text-amber-600" title="Close Year">
                      <X class="w-4 h-4" />
                    </button>
                    <button v-if="!year.is_current && !year.closed_on" @click="deleteYear(year)" class="btn-icon text-red-500" title="Delete">
                      <Trash2 class="w-4 h-4" />
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="academicYears.length === 0" class="text-center py-12 text-muted">
          <Calendar class="w-12 h-12 mx-auto mb-4 opacity-50" />
          <p class="text-lg font-medium">No academic years configured</p>
          <p class="mt-2">Create your first academic year to get started</p>
        </div>
      </div>

      <!-- Classes & Sections Tab -->
      <div v-else-if="activeTab === 'classes'" class="p-6 space-y-6">
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <h2 class="text-lg font-medium text-ink dark:text-white">Classes & Sections</h2>
          <button @click="() => openClassForm()" class="btn-primary flex items-center gap-2">
            <Plus class="w-4 h-4" />
            Add Class
          </button>
        </div>

        <div v-for="cls in classes" :key="cls.name" class="card">
          <div class="p-4 border-b border-line flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div class="flex items-center gap-4">
              <div class="w-10 h-10 rounded-lg bg-primary-100 dark:bg-primary-900 flex items-center justify-center">
                <GraduationCap class="w-5 h-5 text-primary-600 dark:text-primary-400" />
              </div>
              <div>
                <h3 class="font-medium text-ink dark:text-white">{{ cls.class_name }}</h3>
                <p class="text-sm text-muted">Grade Level: {{ cls.grade_level }}</p>
              </div>
            </div>
            <div class="flex items-center gap-2">
              <button @click="openSectionForm(cls)" class="btn-secondary flex items-center gap-2 text-sm">
                <Plus class="w-4 h-4" />
                Add Section
              </button>
              <button @click="openClassForm(cls)" class="btn-icon" title="Edit Class">
                <Edit class="w-4 h-4" />
              </button>
              <button @click="deleteClass(cls)" class="btn-icon text-red-500" title="Delete Class">
                <Trash2 class="w-4 h-4" />
              </button>
            </div>
          </div>

          <div class="p-4" v-if="cls.sections.length > 0">
            <div class="overflow-x-auto">
              <table class="w-full">
                <thead>
                  <tr class="border-b border-line">
                    <th class="px-4 py-2 text-left text-xs font-medium text-muted uppercase tracking-wider">Section</th>
                    <th class="px-4 py-2 text-left text-xs font-medium text-muted uppercase tracking-wider">Class Teacher</th>
                    <th class="px-4 py-2 text-left text-xs font-medium text-muted uppercase tracking-wider">Max Students</th>
                    <th class="px-4 py-2 text-left text-xs font-medium text-muted uppercase tracking-wider">Status</th>
                    <th class="px-4 py-2 text-left text-xs font-medium text-muted uppercase tracking-wider">Actions</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-line">
                  <tr v-for="sec in cls.sections" :key="sec.name" class="hover:bg-gray-50 transition-colors">
                    <td class="px-4 py-2 font-medium text-ink dark:text-white">{{ sec.section_name }}</td>
                    <td class="px-4 py-2 text-sm">
                      <span v-if="sec.class_teacher_name">{{ sec.class_teacher_name }}</span>
                      <span v-else class="text-muted">Not assigned</span>
                    </td>
                    <td class="px-4 py-2 text-sm text-muted">{{ sec.max_students || 40 }}</td>
                    <td class="px-4 py-2">
                      <span :class="sec.is_active ? 'badge badge-green' : 'badge badge-gray'">
                        {{ sec.is_active ? 'Active' : 'Inactive' }}
                      </span>
                    </td>
                    <td class="px-4 py-2">
                      <div class="flex items-center gap-1">
                        <button @click="openSectionForm(cls, sec)" class="btn-icon" title="Edit">
                          <Edit class="w-4 h-4" />
                        </button>
                        <button @click="deleteSection(sec)" class="btn-icon text-red-500" title="Delete">
                          <Trash2 class="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
          <div v-else class="p-4 text-center text-muted">
            No sections configured for this class
          </div>
        </div>

        <div v-if="classes.length === 0" class="text-center py-12 text-muted">
          <Users class="w-12 h-12 mx-auto mb-4 opacity-50" />
          <p class="text-lg font-medium">No classes configured</p>
          <p class="mt-2">Create classes to organize students by grade level</p>
        </div>
      </div>

      <!-- Current Year Tab -->
      <div v-else-if="activeTab === 'current'" class="p-6 space-y-6">
        <div class="card p-6">
          <h2 class="text-lg font-medium text-ink dark:text-white mb-4">Current Academic Year</h2>
          
          <div v-if="currentYear" class="space-y-4">
            <div class="p-4 bg-green-50 dark:bg-green-900/20 rounded-lg border border-green-200 dark:border-green-800">
              <div class="flex items-center justify-between">
                <div>
                  <p class="text-sm text-muted">Current Academic Year</p>
                  <p class="text-2xl font-bold text-green-700 dark:text-green-400">{{ currentYear.year_name }}</p>
                  <p class="text-sm text-muted mt-1">{{ currentYear.year_start_date }} - {{ currentYear.year_end_date }}</p>
                </div>
                <div class="flex items-center gap-2">
                  <button v-if="!currentYear.closed_on" @click="closeYear(currentYear)" class="btn-secondary flex items-center gap-2">
                    <X class="w-4 h-4" />
                    Close Year
                  </button>
                </div>
              </div>
            </div>

            <div class="space-y-2" v-if="currentYear.terms.length > 0">
              <h4 class="text-sm font-medium text-muted">Terms</h4>
              <div v-for="term in currentYear.terms" :key="term.name" class="p-3 bg-surface-1 rounded-lg border border-line">
                <div class="flex items-center justify-between">
                  <div>
                    <p class="font-medium text-ink dark:text-white">{{ term.term_name }}</p>
                    <p class="text-sm text-muted">{{ term.start_date }} - {{ term.end_date }}</p>
                  </div>
                  <span v-if="term.dues_generated_on" class="badge badge-green">Dues Generated</span>
                  <span v-else class="badge badge-gray">Pending</span>
                </div>
              </div>
            </div>
          </div>

          <div v-else class="text-center py-8 text-muted">
            <AlertTriangle class="w-12 h-12 mx-auto mb-4 opacity-50" />
            <p class="text-lg font-medium">No current academic year set</p>
            <p class="mt-2">Select an academic year to set as current</p>
            <button @click="activeTab = 'years'" class="btn-primary mt-4 flex items-center gap-2 mx-auto">
              <ChevronLeft class="w-4 h-4" />
              Manage Academic Years
            </button>
          </div>
        </div>

        <div class="card p-6">
          <h3 class="text-lg font-medium text-ink dark:text-white mb-4">Set Current Academic Year</h3>
          <p class="text-sm text-muted mb-4">Only one academic year can be current at a time. Changing this will affect new admissions, fee generation, and reporting.</p>
          
          <div class="space-y-3">
            <div v-for="(year, index) in academicYears" :key="year.name || index" 
                 class="p-4 border border-line rounded-lg hover:bg-surface-1 transition-colors cursor-pointer"
                 @click="year.is_current || year.closed_on ? null : setAsCurrent(year)"
                 :class="year.is_current ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20' : ''">
              <div class="flex items-center justify-between">
                <div class="flex items-center gap-3">
                  <input 
                    type="radio" 
                    name="currentAcademicYear" 
                    value="year" 
                    :checked="year.is_current"
                    :disabled="!!year.closed_on"
                    class="w-4 h-4 text-primary-600 border-line focus:ring-primary-500"
                  />
                  <div>
                    <p class="font-medium text-ink dark:text-white">{{ year.year_name }}</p>
                    <p class="text-sm text-muted">{{ year.year_start_date }} - {{ year.year_end_date }}</p>
                  </div>
                </div>
                <div class="flex items-center gap-2">
                  <span v-if="year.is_current" class="badge badge-green">Current</span>
                  <span v-else-if="year.closed_on" class="badge badge-gray">Closed</span>
                  <span v-else class="badge badge-gray">Available</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Year Form Modal -->
    <div v-if="showYearForm" class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50">
      <div class="bg-surface-1 rounded-xl shadow-xl w-full max-w-3xl max-h-[90vh] overflow-y-auto">
        <div class="p-6 border-b border-line flex items-center justify-between">
          <h2 class="text-xl font-bold text-ink dark:text-white">
            {{ editingYear ? 'Edit Academic Year' : 'Create Academic Year' }}
          </h2>
          <button @click="closeYearForm" class="btn-icon">
            <X class="w-5 h-5" />
          </button>
        </div>
        <div class="p-6 space-y-6">
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium text-ink dark:text-white mb-1">Year Name <span class="text-red-500">*</span></label>
              <input v-model="yearForm.year_name" type="text" class="input-field" placeholder="e.g., 2026-27" required />
            </div>
            <div>
              <label class="block text-sm font-medium text-ink dark:text-white mb-1">Start Date <span class="text-red-500">*</span></label>
              <input v-model="yearForm.year_start_date" type="date" class="input-field" required />
            </div>
            <div>
              <label class="block text-sm font-medium text-ink dark:text-white mb-1">End Date <span class="text-red-500">*</span></label>
              <input v-model="yearForm.year_end_date" type="date" class="input-field" required />
            </div>
          </div>

          <div class="space-y-4">
            <div class="flex items-center justify-between">
              <h3 class="font-medium text-ink dark:text-white">Terms</h3>
              <button @click="addTerm" class="btn-secondary text-sm flex items-center gap-1">
                <Plus class="w-4 h-4" />
                Add Term
              </button>
            </div>
            <div v-for="(term, index) in yearForm.terms" :key="index" class="card p-4 border border-line">
              <div class="flex items-center justify-between mb-3">
                <h4 class="font-medium text-ink dark:text-white">Term {{ index + 1 }}</h4>
                <button @click="removeTerm(index)" class="btn-icon text-red-500" title="Remove Term">
                  <Trash2 class="w-4 h-4" />
                </button>
              </div>
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label class="block text-sm font-medium text-ink dark:text-white mb-1">Term Name</label>
                  <input v-model="term.term_name" type="text" class="input-field" placeholder="e.g., Term 1" />
                </div>
                <div>
                  <label class="block text-sm font-medium text-ink dark:text-white mb-1">Sequence</label>
                  <input v-model="term.sequence" type="number" class="input-field" min="1" />
                </div>
                <div>
                  <label class="block text-sm font-medium text-ink dark:text-white mb-1">Start Date</label>
                  <input v-model="term.start_date" type="date" class="input-field" />
                </div>
                <div>
                  <label class="block text-sm font-medium text-ink dark:text-white mb-1">End Date</label>
                  <input v-model="term.end_date" type="date" class="input-field" />
                </div>
                <div>
                  <label class="block text-sm font-medium text-ink dark:text-white mb-1">Fee Due Date</label>
                  <input v-model="term.fee_due_date" type="date" class="input-field" />
                </div>
              </div>
            </div>
            <div v-if="yearForm.terms.length === 0" class="text-center py-4 text-muted">
              No terms added. Add at least one term for fee scheduling.
            </div>
          </div>
        </div>
        <div class="p-6 border-t border-line flex justify-end gap-2">
          <button @click="closeYearForm" class="btn-secondary">Cancel</button>
          <button @click="saveYear" :disabled="saving" class="btn-primary flex items-center gap-2">
            <span v-if="saving" class="flex items-center gap-2">
              <Loader2 class="w-4 h-4 animate-spin" />
              Saving...
            </span>
            <span v-else>Save</span>
          </button>
        </div>
      </div>
    </div>

    <!-- Class Form Modal -->
    <div v-if="showClassForm" class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50">
      <div class="bg-surface-1 rounded-xl shadow-xl w-full max-w-md">
        <div class="p-6 border-b border-line flex items-center justify-between">
          <h2 class="text-xl font-bold text-ink dark:text-white">
            {{ editingClass ? 'Edit Class' : 'Create Class' }}
          </h2>
          <button @click="closeClassForm" class="btn-icon">
            <X class="w-5 h-5" />
          </button>
        </div>
        <div class="p-6 space-y-4">
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Class Name <span class="text-red-500">*</span></label>
            <input v-model="classForm.class_name" type="text" class="input-field" placeholder="e.g., Class 1, LKG, UKG" required />
          </div>
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Grade Level <span class="text-red-500">*</span></label>
            <input v-model="classForm.grade_level" type="number" class="input-field" min="-2" max="12" required />
            <p class="text-xs text-muted mt-1">Use -2 for UKG, -1 for LKG, 1-12 for standard grades</p>
          </div>
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Description</label>
            <textarea v-model="classForm.description" rows="3" class="input-field" placeholder="Optional description" />
          </div>
          <div class="flex items-center gap-2">
            <input v-model="classForm.is_active" type="checkbox" id="class_active" class="w-4 h-4 rounded border-line text-primary-600 focus:ring-2 focus:ring-primary-500" />
            <label for="class_active" class="text-sm text-ink dark:text-white">Active</label>
          </div>
        </div>
        <div class="p-6 border-t border-line flex justify-end gap-2">
          <button @click="closeClassForm" class="btn-secondary">Cancel</button>
          <button @click="saveClass" :disabled="saving" class="btn-primary flex items-center gap-2">
            <span v-if="saving" class="flex items-center gap-2">
              <Loader2 class="w-4 h-4 animate-spin" />
              Saving...
            </span>
            <span v-else>Save</span>
          </button>
        </div>
      </div>
    </div>

    <!-- Section Form Modal -->
    <div v-if="showSectionForm" class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50">
      <div class="bg-surface-1 rounded-xl shadow-xl w-full max-w-md">
        <div class="p-6 border-b border-line flex items-center justify-between">
          <h2 class="text-xl font-bold text-ink dark:text-white">
            {{ editingSection ? 'Edit Section' : 'Create Section' }}
          </h2>
          <button @click="closeSectionForm" class="btn-icon">
            <X class="w-5 h-5" />
          </button>
        </div>
        <div class="p-6 space-y-4">
          <p class="text-sm text-muted">Class: {{ selectedClass?.class_name }}</p>
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Section Name <span class="text-red-500">*</span></label>
            <input v-model="sectionForm.section_name" type="text" class="input-field" placeholder="e.g., A, B, C" required />
          </div>
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Class Teacher</label>
            <select v-model="sectionForm.class_teacher" class="input-field">
              <option value="">Select teacher</option>
              <option v-for="emp in employees" :key="emp.name" :value="emp.name">{{ emp.employee_name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Max Students</label>
            <input v-model="sectionForm.max_students" type="number" class="input-field" min="1" max="100" />
          </div>
          <div class="flex items-center gap-2">
            <input v-model="sectionForm.is_active" type="checkbox" id="section_active" class="w-4 h-4 rounded border-line text-primary-600 focus:ring-2 focus:ring-primary-500" />
            <label for="section_active" class="text-sm text-ink dark:text-white">Active</label>
          </div>
        </div>
        <div class="p-6 border-t border-line flex justify-end gap-2">
          <button @click="closeSectionForm" class="btn-secondary">Cancel</button>
          <button @click="saveSection" :disabled="saving" class="btn-primary flex items-center gap-2">
            <span v-if="saving" class="flex items-center gap-2">
              <Loader2 class="w-4 h-4 animate-spin" />
              Saving...
            </span>
            <span v-else>Save</span>
          </button>
        </div>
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
.btn-icon {
  @apply p-2 rounded-lg hover:bg-surface-2 transition-colors text-muted hover:text-ink;
}
.badge {
  @apply inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium;
}
.badge-green {
  @apply bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300;
}
.badge-gray {
  @apply bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300;
}
.badge-amber {
  @apply bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-300;
}
</style>