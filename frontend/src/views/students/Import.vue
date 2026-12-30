<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import Metric from '@/components/principal/Metric.vue'
import { useAuthStore } from '@/stores/auth'
import { useApi } from '@/composables/useApi'
import { useUIStore } from '@/stores/ui'
import { ChevronLeft, Download, Upload, FileText, CheckCircle, AlertCircle, Loader2, X, Eye } from 'lucide-vue-next'

const router = useRouter()
const authStore = useAuthStore()
const uiStore = useUIStore()
const api = useApi()

interface ImportResult {
  success: boolean
  imported: number
  errors: Array<{ row: number; message: string; data: any }>
  file_url?: string
}

interface PreviewRow {
  row: number
  data: Record<string, any>
  valid: boolean
  error?: string
}

const loading = ref(false)
const uploading = ref(false)
const previewing = ref(false)
const file = ref<File | null>(null)
const fileName = ref('')
const previewData = ref<PreviewRow[]>([])
const importResult = ref<ImportResult | null>(null)
const showPreview = ref(false)
const activeStep = ref<'upload' | 'preview' | 'result'>('upload')

const requiredHeaders = [
  'first_name', 'last_name', 'gender', 'date_of_birth', 'blood_group',
  'admission_date', 'academic_year', 'school_class', 'section', 'roll_no',
  'address', 'emergency_phone', 'medical_notes', 'is_staff_child',
  'staff_parent', 'previous_school', 'transfer_certificate_no', 'transfer_certificate_date',
  'guardian_1_first_name', 'guardian_1_last_name', 'guardian_1_phone', 'guardian_1_email',
  'guardian_1_relation', 'guardian_1_is_primary', 'guardian_1_is_emergency', 'guardian_1_receives_notifications'
]

function handleFileChange(event: Event) {
  const target = event.target as HTMLInputElement
  if (target.files && target.files[0]) {
    file.value = target.files[0]
    fileName.value = target.files[0].name
    importResult.value = null
    showPreview.value = false
    activeStep.value = 'upload'
  }
}

function removeFile() {
  file.value = null
  fileName.value = ''
  importResult.value = null
  showPreview.value = false
  activeStep.value = 'upload'
}

async function downloadTemplate() {
  try {
    loading.value = true
    const result = await api.call<{ file_url: string }>('school.api.students.get_student_import_template', {})
    if (result.file_url) {
      window.open(result.file_url, '_blank')
    }
    uiStore.showSuccess('Template downloaded')
  } catch (err: any) {
    console.error('Failed to download template:', err)
    uiStore.showError(err.message || 'Failed to download template')
  } finally {
    loading.value = false
  }
}

async function previewFile() {
  if (!file.value) {
    uiStore.showError('Please select a file first')
    return
  }
  
  if (!file.value.name.endsWith('.csv') && !file.value.name.endsWith('.xlsx') && !file.value.name.endsWith('.xls')) {
    uiStore.showError('Please select a CSV or Excel file')
    return
  }
  
  previewing.value = true
  try {
    const formData = new FormData()
    formData.append('file', file.value)
    
    const result = await api.call<{ preview: PreviewRow[] }>('school.api.students.preview_import_students', {
      file_content: await fileToBase64(file.value),
      file_type: file.value.name.endsWith('.csv') ? 'csv' : 'excel'
    })
    
    previewData.value = result.preview || []
    showPreview.value = true
    activeStep.value = 'preview'
  } catch (err: any) {
    console.error('Failed to preview file:', err)
    uiStore.showError(err.message || 'Failed to preview file')
  } finally {
    previewing.value = false
  }
}

function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.readAsDataURL(file)
    reader.onload = () => resolve(reader.result as string)
    reader.onerror = reject
  })
}

async function importStudents() {
  if (!file.value) {
    uiStore.showError('Please select a file first')
    return
  }
  
  const invalidRows = previewData.value.filter(r => !r.valid)
  if (invalidRows.length > 0 && !confirm(`${invalidRows.length} rows have errors and will be skipped. Continue?`)) {
    return
  }
  
  uploading.value = true
  try {
    const result = await api.call<ImportResult>('school.api.students.import_students', {
      file_content: await fileToBase64(file.value),
      file_type: file.value.name.endsWith('.csv') ? 'csv' : 'excel'
    })
    
    importResult.value = result
    activeStep.value = 'result'
    uiStore.showSuccess(`Import completed: ${result.imported} imported, ${result.errors.length} errors`)
  } catch (err: any) {
    console.error('Failed to import students:', err)
    uiStore.showError(err.message || 'Failed to import students')
  } finally {
    uploading.value = false
  }
}

async function downloadErrorReport() {
  if (!importResult.value?.file_url) return
  window.open(importResult.value.file_url, '_blank')
}

function goBack() {
  router.push('/students')
}

function formatErrorRow(row: PreviewRow) {
  return `${row.row}: ${row.error}`
}

const validCount = computed(() => previewData.value.filter(r => r.valid).length)
const invalidCount = computed(() => previewData.value.filter(r => !r.valid).length)
</script>

<template>
  <div class="max-w-4xl mx-auto space-y-6">
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <div>
        <button aria-label="Go back" @click="goBack" class="btn-icon mb-2 sm:mb-0 p-2 rounded-lg hover:bg-surface-2 transition-colors">
          <ChevronLeft class="w-5 h-5" />
        </button>
        <h1 class="text-2xl font-bold text-ink dark:text-white">Import Students</h1>
        <p class="text-sm text-muted mt-1">Upload CSV/Excel file to bulk import students</p>
      </div>
      <div class="flex gap-2">
        <button @click="downloadTemplate" :disabled="loading" class="btn-secondary flex items-center gap-2">
          <Download class="w-4 h-4" />
          Download Template
        </button>
      </div>
    </div>

    <!-- Step 1: Upload -->
    <div v-if="activeStep === 'upload'" class="card p-6 space-y-6">
      <div class="text-center">
        <FileText class="w-16 h-16 mx-auto text-muted mb-4" />
        <h3 class="text-lg font-medium text-ink dark:text-white mb-2">Upload Student Data</h3>
        <p class="text-sm text-muted mb-6">Select a CSV or Excel file to import students</p>
      </div>

      <div class="border-2 border-dashed border-line rounded-xl p-8 text-center hover:border-primary-500 transition-colors">
        <input 
          type="file" 
          @change="handleFileChange" 
          accept=".csv,.xlsx,.xls"
          class="hidden" 
          id="file-input"
          :disabled="loading"
        />
        <label for="file-input" class="cursor-pointer">
          <Upload class="w-12 h-12 mx-auto text-muted mb-4" />
          <p class="text-ink dark:text-white">Click to select file or drag and drop</p>
          <p class="text-sm text-muted mt-1">CSV, XLSX, XLS formats supported</p>
        </label>
      </div>

      <div v-if="fileName" class="flex items-center justify-between p-4 bg-surface-1 rounded-lg">
        <div class="flex items-center gap-3">
          <FileText class="w-5 h-5 text-primary-600" />
          <span class="text-sm font-medium text-ink dark:text-white">{{ fileName }}</span>
        </div>
        <button @click="removeFile" class="btn-icon text-red-500">
          <X class="w-5 h-5" />
        </button>
      </div>

      <div class="flex gap-2 justify-center">
        <button @click="previewFile" :disabled="previewing || !fileName" class="btn-primary flex items-center gap-2">
          <span v-if="previewing" class="flex items-center gap-2">
            <Loader2 class="w-4 h-4 animate-spin" />
            Previewing...
          </span>
          <span v-else>
            <Eye class="w-4 h-4" />
            Preview Data
          </span>
        </button>
      </div>
    </div>

    <!-- Step 2: Preview -->
    <div v-else-if="activeStep === 'preview'" class="space-y-6">
      <div class="card p-6">
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
          <div>
            <h3 class="text-lg font-medium text-ink dark:text-white">Preview Data</h3>
            <p class="text-sm text-muted">Review the data before importing. {{ invalidCount }} rows have errors.</p>
          </div>
          <div class="flex gap-2">
            <button @click="activeStep = 'upload'" class="btn-secondary flex items-center gap-2">
              <ChevronLeft class="w-4 h-4" />
              Back
            </button>
            <button @click="importStudents" :disabled="uploading || invalidCount === previewData.length" class="btn-primary flex items-center gap-2">
              <Upload class="w-4 h-4" />
              Import {{ validCount }} Students
            </button>
          </div>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full">
            <thead>
              <tr class="border-b border-line">
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Row</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">First Name</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Last Name</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Gender</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Class</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Section</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Status</th>
                <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Actions</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line">
              <tr v-for="row in previewData" :key="row.row" :class="row.valid ? '' : 'bg-red-50 dark:bg-red-900/20'">
                <td class="px-4 py-3 text-sm text-muted">{{ row.row }}</td>
                <td class="px-4 py-3 text-sm text-ink dark:text-white">{{ row.data.first_name }}</td>
                <td class="px-4 py-3 text-sm text-ink dark:text-white">{{ row.data.last_name }}</td>
                <td class="px-4 py-3 text-sm text-ink dark:text-white">{{ row.data.gender }}</td>
                <td class="px-4 py-3 text-sm text-ink dark:text-white">{{ row.data.school_class }}</td>
                <td class="px-4 py-3 text-sm text-ink dark:text-white">{{ row.data.section }}</td>
                <td class="px-4 py-3">
                  <span v-if="row.valid" class="badge badge-green">Valid</span>
                  <span v-else class="badge badge-red">Invalid</span>
                </td>
                <td class="px-4 py-3">
                  <button v-if="!row.valid" @click="formatErrorRow(row)" class="btn-icon text-red-500" title="View error">
                    <AlertCircle class="w-4 h-4" />
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="previewData.length === 0" class="text-center py-8 text-muted">
          <FileText class="w-12 h-12 mx-auto mb-4 opacity-50" />
          <p class="text-lg font-medium">No data to preview</p>
        </div>
      </div>
    </div>

    <!-- Step 3: Result -->
    <div v-else-if="activeStep === 'result'" class="space-y-6">
      <div v-if="importResult" class="card p-6">
        <div class="flex items-center gap-4 mb-6">
          <div v-if="importResult.success" class="w-12 h-12 rounded-full bg-green-100 flex items-center justify-center">
            <CheckCircle class="w-6 h-6 text-green-600" />
          </div>
          <div v-else class="w-12 h-12 rounded-full bg-red-100 flex items-center justify-center">
            <AlertCircle class="w-6 h-6 text-red-600" />
          </div>
          <div>
            <h3 class="text-lg font-medium text-ink dark:text-white">Import Complete</h3>
            <p class="text-sm text-muted">{{ importResult.imported }} students imported, {{ importResult.errors.length }} errors</p>
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
          <Metric label="Total Rows" :value="importResult.imported + importResult.errors.length" :icon="FileText" color="blue" />
          <Metric label="Successful" :value="importResult.imported" :icon="CheckCircle" color="green" />
          <Metric label="Errors" :value="importResult.errors.length" :icon="AlertCircle" color="red" />
        </div>

        <div v-if="importResult.errors.length > 0" class="space-y-4">
          <h4 class="font-medium text-ink dark:text-white">Error Details</h4>
          <div class="overflow-x-auto">
            <table class="w-full">
              <thead>
                <tr class="border-b border-line">
                  <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Row</th>
                  <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Error</th>
                  <th class="px-4 py-3 text-left text-xs font-medium text-muted uppercase tracking-wider">Data</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-line">
                <tr v-for="(err, index) in importResult.errors" :key="index" class="hover:bg-gray-50 transition-colors">
                  <td class="px-4 py-3 text-sm text-muted">{{ err.row }}</td>
                  <td class="px-4 py-3 text-sm text-red-600">{{ err.message }}</td>
                  <td class="px-4 py-3 text-sm text-muted max-w-xs truncate">{{ JSON.stringify(err.data) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <button @click="downloadErrorReport" v-if="importResult.file_url" class="btn-secondary flex items-center gap-2">
            <Download class="w-4 h-4" />
            Download Error Report
          </button>
        </div>

        <div class="flex gap-2 justify-end mt-6">
          <button aria-label="Go back" @click="goBack" class="btn-secondary flex items-center gap-2">
            <ChevronLeft class="w-4 h-4" />
            Back to Students
          </button>
          <button @click="() => { activeStep = 'upload'; importResult = null; file = null; fileName = '' }" class="btn-primary flex items-center gap-2">
            <Upload class="w-4 h-4" />
            Import More
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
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
</style>