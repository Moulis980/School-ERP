<script setup lang="ts">
import { onMounted, ref, computed, watch, h } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useApi } from '@/composables/useApi'
import { useUIStore } from '@/stores/ui'
import StatCard from '@/components/ui/StatCard.vue'
import { Plus, Search, Filter, ChevronDown, GraduationCap, Users, Eye, Edit, Trash2, MoreHorizontal } from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const uiStore = useUIStore()
const api = useApi()

interface Student {
  name: string
  admission_no: string
  student_name: string
  school_class: string
  section: string
  roll_no: string
  gender: string
  status: string
}

const loading = ref(false)
const students = ref<Student[]>([])
const totalCount = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)
const searchQuery = ref('')
const selectedClass = ref('')
const selectedSection = ref('')
const selectedStatus = ref('Active')

const classes = ref<any[]>([])
const sections = ref<any[]>([])

const columns = [
  { key: 'admission_no', label: 'Admission No', sortable: true },
  { key: 'student_name', label: 'Name', sortable: true },
  { key: 'school_class', label: 'Class', sortable: true },
  { key: 'section', label: 'Section', sortable: true },
  { key: 'roll_no', label: 'Roll No', sortable: true },
  { key: 'gender', label: 'Gender' },
  { key: 'status', label: 'Status' },
  { key: 'actions', label: 'Actions', render: (row: Student) => h('div', { class: 'flex items-center gap-1' }, [
    h('button', { class: 'btn-icon', onClick: () => viewStudent(row.name) }, [h(Eye)]),
    h('button', { class: 'btn-icon', onClick: () => editStudent(row.name) }, [h(Edit)]),
    h('button', { class: 'btn-icon text-red-500', onClick: () => deleteStudent(row.name) }, [h(Trash2)])
  ])}
]

async function fetchClasses() {
  try {
    const data = await api.resource.list<any>('School Class', { fields: ['name', 'class_name'] })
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
  loading.value = true
  try {
    const filters: any[] = []
    if (searchQuery.value) {
      filters.push(['student_name', 'like', `%${searchQuery.value}%`])
    }
    if (selectedClass.value) {
      filters.push(['school_class', '=', selectedClass.value])
    }
    if (selectedSection.value) {
      filters.push(['section', '=', selectedSection.value])
    }
    if (selectedStatus.value) {
      filters.push(['status', '=', selectedStatus.value])
    }

    const [data, count] = await Promise.all([
      api.resource.list<Student>('Student', {
        filters,
        fields: ['name', 'admission_no', 'student_name', 'school_class', 'section', 'roll_no', 'gender', 'status'],
        order_by: 'roll_no asc',
        limit_page_length: pageSize.value,
        limit_start: (currentPage.value - 1) * pageSize.value
      }),
      api.resource.list<any>('Student', {
        filters,
        fields: ['name']
      })
    ])
    students.value = data
    totalCount.value = count.length
  } catch (err) {
    console.error('Failed to fetch students:', err)
    uiStore.showError('Failed to load students')
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  currentPage.value = 1
  fetchStudents()
}

function handlePageChange(page: number) {
  currentPage.value = page
  fetchStudents()
}

function handleClassChange() {
  selectedSection.value = ''
  fetchSections()
  handleSearch()
}

function handleSectionChange() {
  handleSearch()
}

function handleStatusChange() {
  handleSearch()
}

function viewStudent(name: string) {
  router.push(`/students/${name}`)
}

function editStudent(name: string) {
  router.push(`/students/${name}/edit`)
}

async function deleteStudent(name: string) {
  if (!confirm('Are you sure you want to delete this student?')) return
  try {
    await api.resource.delete('Student', name)
    uiStore.showSuccess('Student deleted successfully')
    fetchStudents()
  } catch (err) {
    console.error('Failed to delete student:', err)
    uiStore.showError('Failed to delete student')
  }
}

function goToCreate() {
  router.push('/students/new')
}

onMounted(async () => {
  await fetchClasses()
  await fetchStudents()
})

// Watch for route query changes
watch(() => route.query.page, (newPage) => {
  if (newPage) {
    currentPage.value = parseInt(newPage as string)
    fetchStudents()
  }
})
</script>

<template>
  <div class="space-y-6">
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold text-ink dark:text-white">Students</h1>
        <p class="text-sm text-muted mt-1">Manage student records</p>
      </div>
      <div class="flex gap-2">
        <button v-if="authStore.hasPermission('students.manage')" @click="goToCreate" class="btn-primary flex items-center gap-2">
          <Plus class="w-4 h-4" />
          Add Student
        </button>
      </div>
    </div>

    <!-- Filters -->
    <div class="card p-4 space-y-4">
      <div class="flex flex-col sm:flex-row gap-4">
        <div class="flex-1">
          <label class="block text-sm font-medium text-ink dark:text-white mb-1">Search</label>
          <div class="relative">
            <Search class="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-muted" />
            <input
              v-model="searchQuery"
              @keyup.enter="handleSearch"
              type="text"
              placeholder="Search by name..."
              class="w-full pl-10 pr-4 py-2 text-sm bg-surface-1 border border-line rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            />
          </div>
        </div>
        <div class="w-full sm:w-48">
          <label class="block text-sm font-medium text-ink dark:text-white mb-1">Class</label>
          <select
            v-model="selectedClass"
            @change="handleClassChange"
            class="w-full px-4 py-2 text-sm bg-surface-1 border border-line rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
          >
            <option value="">All Classes</option>
            <option v-for="cls in classes" :key="cls.name" :value="cls.name">{{ cls.class_name }}</option>
          </select>
        </div>
        <div class="w-full sm:w-48">
          <label class="block text-sm font-medium text-ink dark:text-white mb-1">Section</label>
          <select
            v-model="selectedSection"
            @change="handleSectionChange"
            class="w-full px-4 py-2 text-sm bg-surface-1 border border-line rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            :disabled="!selectedClass"
          >
            <option value="">All Sections</option>
            <option v-for="sec in sections" :key="sec.name" :value="sec.name">{{ sec.section_name }}</option>
          </select>
        </div>
        <div class="w-full sm:w-40">
          <label class="block text-sm font-medium text-ink dark:text-white mb-1">Status</label>
          <select
            v-model="selectedStatus"
            @change="handleStatusChange"
            class="w-full px-4 py-2 text-sm bg-surface-1 border border-line rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
          >
            <option value="Active">Active</option>
            <option value="Left">Left</option>
            <option value="Graduated">Graduated</option>
            <option value="Transferred">Transferred</option>
          </select>
        </div>
      </div>
    </div>

    <!-- Student Table -->
    <div class="card">
      <DataTable
        v-if="!loading"
        :columns="columns"
        :data="students"
        :pagination="{
          page: currentPage,
          pageSize: pageSize,
          total: totalCount
        }"
        @page-change="handlePageChange"
        @row-click="viewStudent"
      />
      <div v-else class="p-8 text-center">
        <div class="animate-spin rounded-full h-8 w-8 border-2 border-primary-500 border-t-transparent mx-auto"></div>
        <p class="mt-2 text-muted">Loading students...</p>
      </div>
    </div>

    <!-- Pagination Info -->
    <div v-if="!loading" class="flex items-center justify-between text-sm text-muted">
      <span>Showing {{ (currentPage - 1) * pageSize + 1 }} to {{ Math.min(currentPage * pageSize, totalCount) }} of {{ totalCount }}</span>
    </div>
  </div>
</template>

<style scoped>
.btn-primary {
  @apply flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-primary-600 hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed rounded-lg transition-colors;
}
.btn-icon {
  @apply p-2 rounded-lg hover:bg-surface-2 transition-colors text-muted hover:text-ink;
}
</style>