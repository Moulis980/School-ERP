<script setup lang="ts">
import { onMounted, ref, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useApi } from '@/composables/useApi'
import { useUIStore } from '@/stores/ui'
import { ChevronLeft, Eye, Edit, GraduationCap, Users, Calendar, MapPin, Phone, Mail, AlertTriangle, Shield, CreditCard, Bus, BookOpen, BedDouble, Boxes } from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const uiStore = useUIStore()
const api = useApi()

const loading = ref(true)
const student = ref<any>(null)
const activeTab = ref('info')
const tabs = [
  { key: 'info', label: 'Info', icon: Eye },
  { key: 'guardians', label: 'Guardians', icon: Users },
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

function getStatusColor(status: string) {
  const colors: Record<string, string> = {
    'Active': 'green',
    'Left': 'red',
    'Graduated': 'blue',
    'Transferred': 'orange'
  }
  return colors[status] || 'gray'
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
          <button @click="goBack" class="btn-icon p-2 rounded-lg hover:bg-surface-2 transition-colors">
            <ChevronLeft class="w-5 h-5" />
          </button>
          <div>
            <h1 class="text-2xl font-bold text-ink dark:text-white">{{ student.student_name }}</h1>
            <div class="flex items-center gap-3 mt-1 text-sm text-muted">
              <span>{{ student.admission_no }}</span>
              <span class="px-2 py-0.5 rounded-full text-xs font-medium" :class="getStatusColor(student.status)">{{ student.status }}</span>
            </div>
          </div>
        </div>
        <div class="flex gap-2">
          <button v-if="authStore.hasPermission('students.manage')" @click="editStudent" class="btn-secondary flex items-center gap-2">
            <Edit class="w-4 h-4" />
            Edit
          </button>
        </div>
      </div>

      <!-- Quick Stats -->
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <StatCard label="Class" :value="student.school_class" icon="GraduationCap" color="blue" />
        <StatCard label="Section" :value="student.section" icon="Users" color="indigo" />
        <StatCard label="Roll No" :value="student.roll_no || '-'" icon="Calendar" color="purple" />
        <StatCard label="Gender" :value="student.gender" icon="Shield" color="pink" />
      </div>

      <!-- Tabs -->
      <div class="card">
        <div class="border-b border-line">
          <nav class="flex gap-4 overflow-x-auto" aria-label="Student profile tabs">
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
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.academic_year }}</dd>
                    <dt class="text-sm text-muted">Class</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.school_class }}</dd>
                    <dt class="text-sm text-muted">Section</dt>
                    <dd class="col-span-2 text-sm text-ink dark:text-white">{{ student.section }}</dd>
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
          <div v-if="activeTab === 'guardians'" class="space-y-4">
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

          <!-- Other Tabs (Placeholder) -->
          <div v-else class="text-center py-8 text-muted">
            <component :is="tabs.find(t => t.key === activeTab)?.icon" class="w-12 h-12 mx-auto mb-4 opacity-50" />
            <p class="text-lg font-medium">{{ tabs.find(t => t.key === activeTab)?.label }}</p>
            <p class="mt-2">Content coming soon...</p>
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
.btn-secondary {
  @apply flex items-center gap-2 px-4 py-2 text-sm font-medium text-ink dark:text-white bg-surface-2 hover:bg-surface-3 rounded-lg transition-colors;
}
</style>