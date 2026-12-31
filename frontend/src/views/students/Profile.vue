<script setup lang="ts">
import { onMounted, ref, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Status from '@/components/principal/Status.vue'
import Metric from '@/components/principal/Metric.vue'
import { useAuthStore } from '@/stores/auth'
import { useApi } from '@/composables/useApi'
import { useUIStore } from '@/stores/ui'
import { ChevronLeft, Eye, Edit, GraduationCap, Users, Calendar, MapPin, Phone, Mail, AlertTriangle, Shield, CreditCard, Bus, BookOpen, BedDouble, Boxes, LogOut, RotateCcw, IdCard, Download, Upload } from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const uiStore = useUIStore()
const api = useApi()

const loading = ref(true)
const student = ref<any>(null)
const activeTab = ref('info')
const actionLoading = ref(false)

const tabs = [
  { key: 'info', label: 'Info', icon: Eye },
  { key: 'guardians', label: 'Guardians', icon: Users },
  { key: 'enrolments', label: 'Enrolments', icon: GraduationCap },
  { key: 'attendance', label: 'Attendance', icon: Calendar },
  { key: 'fees', label: 'Fees', icon: CreditCard },
  { key: 'transport', label: 'Transport', icon: Bus },
  { key: 'library', label: 'Library', icon: BookOpen },
  { key: 'hostel', label: 'Hostel', icon: BedDouble },
  { key: 'uniforms', label: 'Uniforms', icon: Boxes }
]

async function fetchStudent() {
  loading.value = true
  try {
    const data = await api.call('school.api.students.get_student_profile', { student: route.params.id })
    student.value = data
  } catch (err) {
    console.error('Failed to fetch student:', err)
    uiStore.showError('Failed to load student profile')
    router.push('/students')
  } finally {
    loading.value = false
  }
}

function goBack() {
  router.push('/students')
}

function editStudent() {
  router.push(`/students/${route.params.id}/edit`)
}

async function transferStudent() {
  if (!confirm('Transfer this student to another class/section?')) return
  
  const toClass = prompt('Enter target class name:')
  if (!toClass) return
  
  const toSection = prompt('Enter target section (optional):') || undefined
  const reason = prompt('Enter reason for transfer:') || ''
  
  actionLoading.value = true
  try {
    await api.call('school.api.students.transfer_student', {
      student: route.params.id,
      to_class: toClass,
      to_section: toSection,
      reason
    })
    uiStore.showSuccess('Student transferred successfully')
    await fetchStudent()
  } catch (err: any) {
    console.error('Failed to transfer student:', err)
    uiStore.showError(err.message || 'Failed to transfer student')
  } finally {
    actionLoading.value = false
  }
}

async function leaveStudent() {
  if (!confirm('Mark this student as Left? This will update their status and record the leaving date.')) return
  
  const leftOn = prompt('Enter leaving date (YYYY-MM-DD):', new Date().toISOString().split('T')[0])
  if (!leftOn) return
  
  const leftReason = prompt('Enter reason for leaving:')
  if (!leftReason) return
  
  actionLoading.value = true
  try {
    await api.call('school.api.students.leave_student', {
      student: route.params.id,
      left_on: leftOn,
      left_reason: leftReason
    })
    uiStore.showSuccess('Student marked as left')
    await fetchStudent()
  } catch (err: any) {
    console.error('Failed to mark student as left:', err)
    uiStore.showError(err.message || 'Failed to mark student as left')
  } finally {
    actionLoading.value = false
  }
}

async function reactivateStudent() {
  if (!confirm('Reactivate this student? This will change their status back to Active.')) return
  
  actionLoading.value = true
  try {
    await api.call('school.api.students.reactivate_student', {
      student: route.params.id
    })
    uiStore.showSuccess('Student reactivated')
    await fetchStudent()
  } catch (err: any) {
    console.error('Failed to reactivate student:', err)
    uiStore.showError(err.message || 'Failed to reactivate student')
  } finally {
    actionLoading.value = false
  }
}

async function generateIdCard() {
  actionLoading.value = true
  try {
    const result = await api.call<{ print_format: string }>('school.api.students.generate_id_cards', {
      student_names: [route.params.id]
    })
    if (result.print_format) {
      // Open print format in new window
      const url = `/api/method/frappe.utils.print_format.download_pdf?doctype=Student&name=${route.params.id}&format=${encodeURIComponent(result.print_format)}`
      window.open(url, '_blank')
    }
    uiStore.showSuccess('ID card generated')
  } catch (err: any) {
    console.error('Failed to generate ID card:', err)
    uiStore.showError(err.message || 'Failed to generate ID card')
  } finally {
    actionLoading.value = false
  }
}

async function exportStudent() {
  actionLoading.value = true
  try {
    const result = await api.call<{ file_url: string }>('school.api.students.export_students', {
      filters: [['name', '=', route.params.id]]
    })
    if (result.file_url) {
      window.open(result.file_url, '_blank')
    }
    uiStore.showSuccess('Student data exported')
  } catch (err: any) {
    console.error('Failed to export student:', err)
    uiStore.showError(err.message || 'Failed to export student')
  } finally {
    actionLoading.value = false
  }
}

function getStatusColor(status: string) {
  const colors: Record<string, string> = {
    'Active': 'green',
    'Left': 'red',
    'Graduated': 'blue',
    'Transferred': 'orange'
  }
  return colors[status] || 'gray'
}

function getOutcomeColor(outcome: string) {
  const colors: Record<string, string> = {
    'Active': 'badge-green',
    'Promoted': 'badge-blue',
    'Graduated': 'badge-purple',
    'Left': 'badge-red',
    'Transferred': 'badge-orange',
    'Detained': 'badge-amber'
  }
  return colors[outcome] || 'badge-gray'
}

onMounted(() => {
  fetchStudent()
})
</script>

<template>
  <div class="space-y-6">
    <div v-if="loading" class="flex items-center justify-center h-64">
      <div class="animate-spin rounded-full h-8 w-8 border-2 border-primary-500 border-t-transparent"></div>
    </div>

    <div v-else-if="student" class="space-y-6">
      <!-- Header -->
      <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div class="flex items-center gap-4">
          <button aria-label="Go back" @click="goBack" class="btn-icon p-2 rounded-lg hover:bg-surface-2 transition-colors">
            <ChevronLeft class="w-5 h-5" />
          </button>
          <div>
            <h1 class="text-2xl font-bold text-ink dark:text-white">{{ student.student_name }}</h1>
            <div class="flex items-center gap-3 mt-1 text-sm text-muted">
              <span>{{ student.admission_no }}</span>
              <Status :value="student.status"/>
            </div>
          </div>
        </div>
        <div class="flex gap-2 flex-wrap">
          <button v-if="authStore.hasPermission('students.manage')" @click="editStudent" class="btn-secondary flex items-center gap-2">
            <Edit class="w-4 h-4" />
            Edit
          </button>
          <button v-if="authStore.hasPermission('students.manage') && student.status === 'Active'" @click="transferStudent" :disabled="actionLoading" class="btn-secondary flex items-center gap-2">
            <LogOut class="w-4 h-4" />
            Transfer
          </button>
          <button v-if="authStore.hasPermission('students.manage') && student.status === 'Active'" @click="leaveStudent" :disabled="actionLoading" class="btn-secondary flex items-center gap-2 text-red-600">
            <AlertTriangle class="w-4 h-4" />
            Mark Left
          </button>
          <button v-if="authStore.hasPermission('students.manage') && student.status === 'Left'" @click="reactivateStudent" :disabled="actionLoading" class="btn-primary flex items-center gap-2">
            <RotateCcw class="w-4 h-4" />
            Reactivate
          </button>
          <button v-if="authStore.hasPermission('students.view')" @click="generateIdCard" :disabled="actionLoading" class="btn-secondary flex items-center gap-2">
            <IdCard class="w-4 h-4" />
            ID Card
          </button>
          <button v-if="authStore.hasPermission('students.export')" @click="exportStudent" :disabled="actionLoading" class="btn-secondary flex items-center gap-2">
            <Download class="w-4 h-4" />
            Export
          </button>
        </div>
      </div>

      <!-- Quick Stats -->
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <Metric label="Class" :value="student.class_name || '—'" :icon="GraduationCap" color="blue" />
        <Metric label="Section" :value="student.section_name || '—'" :icon="Users" color="indigo" />
        <Metric label="Roll No" :value="student.roll_no || '-'" :icon="Calendar" color="purple" />
        <Metric label="Gender" :value="student.gender" :icon="Shield" color="pink" />
      </div>

      <!-- Tabs -->
      <div class="card">
        <div class="border-b border-line">
          <nav class="flex flex-wrap gap-1 p-2" aria-label="Student profile tabs">
            <button
              v-for="tab in tabs"
              :key="tab.key"
              @click="activeTab = tab.key"
              :class="[
                'flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 -mb-px transition-colors whitespace-nowrap',
                activeTab === tab.key
                  ? 'text-primary-600 border-primary-600'
                  : 'text-muted hover:text-ink'
              ]"
            >
              <component :is="tab.icon" class="w-4 h-4" />
              {{ tab.label }}
            </button>
          </nav>
        </div>

        <div class="p-6">
          <!-- Info Tab -->
          <div v-if="activeTab === 'info'" class="space-y-6">
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-6">
              <div>
                <h3 class="text-sm font-medium text-muted mb-3">Personal Information</h3>
                <dl class="space-y-3">
                  <div class="grid grid-cols-3 gap-2">
                    <dt class="text-sm text-muted">First Name</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.first_name }}</dd>
                    <dt class="text-sm text-muted">Last Name</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.last_name }}</dd>
                    <dt class="text-sm text-muted">Gender</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.gender }}</dd>
                    <dt class="text-sm text-muted">Date of Birth</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.date_of_birth ? new Date(student.date_of_birth).toLocaleDateString() : '-' }}</dd>
                    <dt class="text-sm text-muted">Blood Group</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.blood_group || '-' }}</dd>
                  </div>
                </dl>
              </div>
              <div>
                <h3 class="text-sm font-medium text-muted mb-3">Academic Information</h3>
                <dl class="space-y-3">
                  <div class="grid grid-cols-3 gap-2">
                    <dt class="text-sm text-muted">Admission No</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.admission_no }}</dd>
                    <dt class="text-sm text-muted">Admission Date</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.admission_date ? new Date(student.admission_date).toLocaleDateString() : '-' }}</dd>
                    <dt class="text-sm text-muted">Academic Year</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.year_name || '—' }}</dd>
                    <dt class="text-sm text-muted">Class</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.class_name || '—' }}</dd>
                    <dt class="text-sm text-muted">Section</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.section_name || '—' }}</dd>
                    <dt class="text-sm text-muted">Roll No</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.roll_no || '-' }}</dd>
                  </div>
                </dl>
              </div>
              <div>
                <h3 class="text-sm font-medium text-muted mb-3">Contact Information</h3>
                <dl class="space-y-3">
                  <div class="grid grid-cols-3 gap-2">
                    <dt class="text-sm text-muted">Address</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.address || '-' }}</dd>
                    <dt class="text-sm text-muted">Emergency Phone</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.emergency_phone || '-' }}</dd>
                    <dt class="text-sm text-muted">Medical Notes</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.medical_notes || '-' }}</dd>
                  </div>
                </dl>
              </div>
              <div>
                <h3 class="text-sm font-medium text-muted mb-3">Additional Information</h3>
                <dl class="space-y-3">
                  <div class="grid grid-cols-3 gap-2">
                    <dt class="text-sm text-muted">Staff Child</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.is_staff_child ? 'Yes' : 'No' }}</dd>
                    <dt class="text-sm text-muted">Staff Parent</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.staff_parent || '-' }}</dd>
                    <dt class="text-sm text-muted">Previous School</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.previous_school || '-' }}</dd>
                    <dt class="text-sm text-muted">TC No</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.transfer_certificate_no || '-' }}</dd>
                    <dt class="text-sm text-muted">TC Date</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.transfer_certificate_date ? new Date(student.transfer_certificate_date).toLocaleDateString() : '-' }}</dd>
                  </div>
                </dl>
              </div>
            </div>
          </div>

          <!-- Guardians Tab -->
            <div v-else-if="activeTab === 'guardians'" class="space-y-4">
              <div v-if="student.guardians && student.guardians.length > 0" class="space-y-4">
                <div v-for="g in student.guardians" :key="g.guardian" class="card p-4">
                  <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                    <div class="flex items-center gap-4">
                      <div class="w-12 h-12 rounded-full bg-primary-100 flex items-center justify-center">
                        <Users class="w-6 h-6 text-primary-600" />
                      </div>
                      <div>
                        <h4 class="font-medium text-ink dark:text-white">{{ g.guardian }}</h4>
                        <p class="text-sm text-muted">{{ g.relation }}</p>
                      </div>
                    </div>
                    <div class="flex items-center gap-3">
                      <span v-if="g.is_primary" class="badge badge-primary">Primary</span>
                      <span v-if="g.is_emergency_contact" class="badge badge-red">Emergency</span>
                      <span v-if="g.receives_notifications" class="badge badge-green">Notifications</span>
                    </div>
                  </div>
                </div>
              </div>
              <div v-else class="text-center py-8 text-muted">
                No guardians linked
              </div>
            </div>

            <!-- Enrolments Tab -->
            <div v-else-if="activeTab === 'enrolments'" class="space-y-4">
              <div v-if="student.enrolments && student.enrolments.length > 0" class="space-y-4">
                <div v-for="e in student.enrolments" :key="e.name" class="card p-4">
                  <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                    <div class="flex items-center gap-4">
                      <div class="w-12 h-12 rounded-full bg-blue-100 flex items-center justify-center">
                        <GraduationCap class="w-6 h-6 text-blue-600" />
                      </div>
                      <div>
                        <h4 class="font-medium text-ink dark:text-white">{{ e.class_name || '—' }} - {{ e.section_name || '—' }}</h4>
                        <p class="text-sm text-muted">{{ e.year_name || '—' }} | {{ e.enrolment_date ? new Date(e.enrolment_date).toLocaleDateString() : '' }}</p>
                      </div>
                    </div>
                    <div class="flex items-center gap-3">
                      <span class="badge" :class="getOutcomeColor(e.outcome)">{{ e.outcome }}</span>
                    </div>
                  </div>
                  <div v-if="e.remarks" class="mt-2 text-sm text-muted">
                    {{ e.remarks }}
                  </div>
                </div>
              </div>
              <div v-else class="text-center py-8 text-muted">
                No enrolment history
              </div>
            </div>

            <!-- Open the corresponding workspace with its existing permissions. -->
            <div v-else class="text-center py-8 text-muted">
              <component :is="tabs.find(t => t.key === activeTab)?.icon" class="w-12 h-12 mx-auto mb-4 opacity-50" />
              <p class="text-lg font-medium">{{ tabs.find(t => t.key === activeTab)?.label }}</p>
              <RouterLink v-if="authStore.hasPermission(activeTab + '.view')" class="pc-link" :to="'/'+activeTab">Open {{ tabs.find(t => t.key === activeTab)?.label }}</RouterLink>
              <p v-else class="mt-2">This module isn’t available to your account.</p>
            </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.badge {
  @apply inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium;
}
.badge-primary { @apply bg-primary-100 text-primary-700; }
.badge-red { @apply bg-red-100 text-red-700; }
.badge-green { @apply bg-green-100 text-green-700; }
.badge-blue { @apply bg-blue-100 text-blue-700; }
.badge-purple { @apply bg-purple-100 text-purple-700; }
.badge-orange { @apply bg-orange-100 text-orange-700; }
.badge-amber { @apply bg-amber-100 text-amber-700; }
.badge-gray { @apply bg-gray-100 text-gray-700; }
.btn-secondary {
  @apply flex items-center gap-2 px-4 py-2 text-sm font-medium text-ink dark:text-white bg-surface-2 hover:bg-surface-3 rounded-lg transition-colors;
}
</style>