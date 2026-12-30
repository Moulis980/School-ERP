<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useApi } from '@/composables/useApi'
import { useUIStore } from '@/stores/ui'
import { ChevronLeft, Save, X, User, Users, AlertTriangle, Loader2 } from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const uiStore = useUIStore()
const api = useApi()

interface Student {
  name: string
  admission_no: string
  student_name: string
  first_name: string
  last_name: string
  gender: string
  date_of_birth: string
  blood_group: string
  admission_date: string
  academic_year: string
  school_class: string
  section: string
  roll_no: string
  status: string
  left_on: string | null
  left_reason: string
  address: string
  emergency_phone: string
  medical_notes: string
  is_staff_child: boolean
  staff_parent: string
  previous_school: string
  transfer_certificate_no: string
  transfer_certificate_date: string
  guardians: any[]
  customer: string
}

interface Guardian {
  guardian: string
  relation: string
  is_primary: boolean
  is_emergency_contact: boolean
  receives_notifications: boolean
}

const loading = ref(true)
const saving = ref(false)
const studentId = route.params.id as string

const classes = ref<any[]>([])
const sections = ref<any[]>([])
const academicYears = ref<any[]>([])
const guardians = ref<any[]>([])

const form = ref({
  first_name: '',
  last_name: '',
  gender: '',
  date_of_birth: '',
  blood_group: '',
  admission_date: '',
  academic_year: '',
  school_class: '',
  section: '',
  roll_no: '',
  status: 'Active',
  left_on: '',
  left_reason: '',
  address: '',
  emergency_phone: '',
  medical_notes: '',
  is_staff_child: false,
  staff_parent: '',
  previous_school: '',
  transfer_certificate_no: '',
  transfer_certificate_date: '',
  guardians: [] as Guardian[]
})

const bloodGroups = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
const genders = ['Male', 'Female', 'Other']
const relations = ['Father', 'Mother', 'Guardian', 'Other']
const statuses = ['Active', 'Left', 'Graduated', 'Transferred']

async function fetchStudent() {
  try {
    const data = await api.call<Student>('school.api.students.get_student_profile', { student: studentId })
    form.value = {
      first_name: data.first_name,
      last_name: data.last_name || '',
      gender: data.gender,
      date_of_birth: data.date_of_birth || '',
      blood_group: data.blood_group || '',
      admission_date: data.admission_date,
      academic_year: data.academic_year,
      school_class: data.school_class,
      section: data.section || '',
      roll_no: data.roll_no || '',
      status: data.status,
      left_on: data.left_on || '',
      left_reason: data.left_reason || '',
      address: data.address || '',
      emergency_phone: data.emergency_phone || '',
      medical_notes: data.medical_notes || '',
      is_staff_child: data.is_staff_child || false,
      staff_parent: data.staff_parent || '',
      previous_school: data.previous_school || '',
      transfer_certificate_no: data.transfer_certificate_no || '',
      transfer_certificate_date: data.transfer_certificate_date || '',
      guardians: (data.guardians || []).map((g: any) => ({
        guardian: g.guardian,
        relation: g.relation,
        is_primary: g.is_primary,
        is_emergency_contact: g.is_emergency_contact,
        receives_notifications: g.receives_notifications
      }))
    }
    guardians.value = data.guardians || []
  } catch (err) {
    console.error('Failed to fetch student:', err)
    uiStore.showError('Failed to load student')
    router.push('/students')
  }
}

async function fetchMetadata() {
  try {
    const [classesData, yearsData] = await Promise.all([
      api.resource.list<any>('School Class', { fields: ['name', 'class_name'], filters: [['is_active', '=', 1]] }),
      api.resource.list<any>('Academic Year', { fields: ['name', 'year_name'], filters: [['is_current', '=', 1]] })
    ])
    classes.value = classesData
    academicYears.value = yearsData
    if (yearsData.length > 0 && !form.value.academic_year) {
      form.value.academic_year = yearsData[0].name
    }
  } catch (err) {
    console.error('Failed to fetch metadata:', err)
  }
}

async function fetchSections() {
  if (!form.value.school_class) {
    sections.value = []
    return
  }
  try {
    const data = await api.resource.list<any>('Section', {
      filters: [['school_class', '=', form.value.school_class], ['is_active', '=', 1]],
      fields: ['name', 'section_name']
    })
    sections.value = data
  } catch (err) {
    console.error('Failed to fetch sections:', err)
  }
}

async function fetchGuardians() {
  try {
    const data = await api.resource.list<any>('Guardian', {
      fields: ['name', 'first_name', 'last_name', 'phone', 'email', 'relation'],
      order_by: 'first_name asc'
    })
    guardians.value = data
  } catch (err) {
    console.error('Failed to fetch guardians:', err)
  }
}

function addGuardian() {
  form.value.guardians.push({
    guardian: '',
    relation: '',
    is_primary: false,
    is_emergency_contact: false,
    receives_notifications: true
  })
}

function removeGuardian(index: number) {
  form.value.guardians.splice(index, 1)
}

function validateForm(): boolean {
  if (!form.value.first_name) { uiStore.showError('First name is required'); return false }
  if (!form.value.gender) { uiStore.showError('Gender is required'); return false }
  if (!form.value.admission_date) { uiStore.showError('Admission date is required'); return false }
  if (!form.value.academic_year) { uiStore.showError('Academic year is required'); return false }
  if (!form.value.school_class) { uiStore.showError('Class is required'); return false }
  
  if (form.value.guardians.length === 0) { uiStore.showError('At least one guardian is required'); return false }
  const primaryCount = form.value.guardians.filter(g => g.is_primary).length
  if (primaryCount !== 1) { uiStore.showError('Exactly one primary guardian is required'); return false }
  for (const g of form.value.guardians) {
    if (!g.guardian) { uiStore.showError('All guardians must be selected'); return false }
    if (!g.relation) { uiStore.showError('All guardian relations must be selected'); return false }
  }
  
  if (form.value.status === 'Left' && !form.value.left_on) { uiStore.showError('Left date is required for Left status'); return false }
  if (form.value.status === 'Left' && !form.value.left_reason) { uiStore.showError('Left reason is required for Left status'); return false }
  
  return true
}

async function saveStudent() {
  if (!validateForm()) return
  
  saving.value = true
  try {
    const data = {
      student: studentId,
      first_name: form.value.first_name,
      last_name: form.value.last_name,
      gender: form.value.gender,
      date_of_birth: form.value.date_of_birth || undefined,
      blood_group: form.value.blood_group || undefined,
      admission_date: form.value.admission_date,
      academic_year: form.value.academic_year,
      school_class: form.value.school_class,
      section: form.value.section || undefined,
      roll_no: form.value.roll_no || undefined,
      status: form.value.status,
      left_on: form.value.left_on || undefined,
      left_reason: form.value.left_reason || undefined,
      address: form.value.address || undefined,
      emergency_phone: form.value.emergency_phone || undefined,
      medical_notes: form.value.medical_notes || undefined,
      is_staff_child: form.value.is_staff_child,
      staff_parent: form.value.staff_parent || undefined,
      previous_school: form.value.previous_school || undefined,
      transfer_certificate_no: form.value.transfer_certificate_no || undefined,
      transfer_certificate_date: form.value.transfer_certificate_date || undefined,
      guardians: form.value.guardians
    }
    
    await api.call('school.api.students.update_student', data)
    uiStore.showSuccess('Student updated successfully')
    router.push(`/students/${studentId}`)
  } catch (err: any) {
    console.error('Failed to update student:', err)
    uiStore.showError(err.message || 'Failed to update student')
  } finally {
    saving.value = false
  }
}

async function leaveStudent() {
  if (!confirm('Mark this student as Left? This will update their status and record the leaving date.')) return
  
  form.value.status = 'Left'
  form.value.left_on = new Date().toISOString().split('T')[0]
  if (!form.value.left_reason) {
    const reason = prompt('Please enter the reason for leaving:')
    if (!reason) {
      form.value.status = 'Active'
      form.value.left_on = ''
      return
    }
    form.value.left_reason = reason
  }
  await saveStudent()
}

async function reactivateStudent() {
  if (!confirm('Reactivate this student? This will change their status back to Active.')) return
  
  form.value.status = 'Active'
  form.value.left_on = ''
  form.value.left_reason = ''
  await saveStudent()
}

function goBack() {
  router.push(`/students/${studentId}`)
}

watch(() => form.value.school_class, () => {
  form.value.section = ''
  fetchSections()
})

onMounted(async () => {
  await Promise.all([fetchStudent(), fetchMetadata(), fetchGuardians()])
  if (form.value.school_class) {
    await fetchSections()
  }
  loading.value = false
})
</script>

<template>
  <div class="max-w-4xl mx-auto space-y-6">
    <div v-if="loading" class="flex justify-center py-12">
      <Loader2 class="w-8 h-8 animate-spin text-primary-600" />
    </div>
    
    <div v-else class="space-y-6">
      <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <button aria-label="Go back" @click="goBack" class="btn-icon mb-2 sm:mb-0 p-2 rounded-lg hover:bg-surface-2 transition-colors">
            <ChevronLeft class="w-5 h-5" />
          </button>
          <h1 class="text-2xl font-bold text-ink dark:text-white">Edit Student</h1>
          <p class="text-sm text-muted mt-1">Update student information</p>
        </div>
        <div class="flex gap-2">
          <button v-if="form.status === 'Active'" @click="leaveStudent" class="btn-secondary flex items-center gap-2">
            <AlertTriangle class="w-4 h-4" />
            Mark as Left
          </button>
          <button v-if="form.status === 'Left'" @click="reactivateStudent" class="btn-primary flex items-center gap-2">
            <User class="w-4 h-4" />
            Reactivate
          </button>
        </div>
      </div>

      <div class="card p-6 space-y-6">
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">First Name <span class="text-red-500">*</span></label>
            <input v-model="form.first_name" type="text" class="input-field" placeholder="Enter first name" required />
          </div>
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Last Name</label>
            <input v-model="form.last_name" type="text" class="input-field" placeholder="Enter last name" />
          </div>
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Gender <span class="text-red-500">*</span></label>
            <select v-model="form.gender" class="input-field" required>
              <option value="">Select gender</option>
              <option v-for="g in genders" :key="g" :value="g">{{ g }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Date of Birth</label>
            <input v-model="form.date_of_birth" type="date" class="input-field" />
          </div>
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Blood Group</label>
            <select v-model="form.blood_group" class="input-field">
              <option value="">Select blood group</option>
              <option v-for="bg in bloodGroups" :key="bg" :value="bg">{{ bg }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Admission Date <span class="text-red-500">*</span></label>
            <input v-model="form.admission_date" type="date" class="input-field" required />
          </div>
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Academic Year <span class="text-red-500">*</span></label>
            <select v-model="form.academic_year" class="input-field" required>
              <option value="">Select academic year</option>
              <option v-for="ay in academicYears" :key="ay.name" :value="ay.name">{{ ay.year_name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Class <span class="text-red-500">*</span></label>
            <select v-model="form.school_class" @change="fetchSections" class="input-field" required>
              <option value="">Select class</option>
              <option v-for="cls in classes" :key="cls.name" :value="cls.name">{{ cls.class_name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Section</label>
            <select v-model="form.section" class="input-field" :disabled="!form.school_class">
              <option value="">Select section</option>
              <option v-for="sec in sections" :key="sec.name" :value="sec.name">{{ sec.section_name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Roll No</label>
            <input v-model="form.roll_no" type="text" class="input-field" placeholder="Enter roll number" />
          </div>
          <div>
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Status <span class="text-red-500">*</span></label>
            <select v-model="form.status" class="input-field" required>
              <option v-for="s in statuses" :key="s" :value="s">{{ s }}</option>
            </select>
          </div>
          <div v-if="form.status === 'Left'" class="sm:col-span-2">
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Left On <span class="text-red-500">*</span></label>
            <input v-model="form.left_on" type="date" class="input-field" required />
          </div>
          <div v-if="form.status === 'Left'" class="sm:col-span-2">
            <label class="block text-sm font-medium text-ink dark:text-white mb-1">Left Reason <span class="text-red-500">*</span></label>
            <textarea v-model="form.left_reason" rows="2" class="input-field" placeholder="Reason for leaving" required />
          </div>
        </div>

        <div class="mt-6 border-t border-line pt-6">
          <h3 class="text-sm font-medium text-muted mb-4">Contact & Medical Information</h3>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div class="sm:col-span-2">
              <label class="block text-sm font-medium text-ink dark:text-white mb-1">Address</label>
              <textarea v-model="form.address" rows="3" class="input-field" placeholder="Enter address" />
            </div>
            <div>
              <label class="block text-sm font-medium text-ink dark:text-white mb-1">Emergency Phone</label>
              <input v-model="form.emergency_phone" type="tel" class="input-field" placeholder="Enter emergency contact" />
            </div>
            <div>
              <label class="block text-sm font-medium text-ink dark:text-white mb-1">Medical Notes</label>
              <textarea v-model="form.medical_notes" rows="2" class="input-field" placeholder="Any medical conditions or allergies" />
            </div>
          </div>
        </div>

        <div class="mt-6 border-t border-line pt-6">
          <h3 class="text-sm font-medium text-muted mb-4">Additional Information</h3>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div class="flex items-center gap-2">
              <input v-model="form.is_staff_child" type="checkbox" id="is_staff_child" class="w-4 h-4 rounded border-line text-primary-600 focus:ring-2 focus:ring-primary-500" />
              <label for="is_staff_child" class="text-sm text-ink dark:text-white">Staff Child</label>
            </div>
            <div v-show="form.is_staff_child">
              <label class="block text-sm font-medium text-ink dark:text-white mb-1">Staff Parent</label>
              <input v-model="form.staff_parent" type="text" class="input-field" placeholder="Staff parent name/ID" />
            </div>
            <div class="sm:col-span-2">
              <label class="block text-sm font-medium text-ink dark:text-white mb-1">Previous School</label>
              <input v-model="form.previous_school" type="text" class="input-field" placeholder="Previous school name" />
            </div>
            <div>
              <label class="block text-sm font-medium text-ink dark:text-white mb-1">Transfer Certificate No</label>
              <input v-model="form.transfer_certificate_no" type="text" class="input-field" placeholder="TC number" />
            </div>
            <div>
              <label class="block text-sm font-medium text-ink dark:text-white mb-1">Transfer Certificate Date</label>
              <input v-model="form.transfer_certificate_date" type="date" class="input-field" />
            </div>
          </div>
        </div>

        <div class="mt-6 border-t border-line pt-6">
          <div class="flex items-center justify-between mb-4">
            <h3 class="text-lg font-medium text-ink dark:text-white flex items-center gap-2">
              <Users class="w-5 h-5" />
              Guardians
            </h3>
            <button @click="addGuardian" class="btn-secondary flex items-center gap-2 text-sm">
              <Plus class="w-4 h-4" />
              Add Guardian
            </button>
          </div>
          
          <div v-for="(guardian, index) in form.guardians" :key="index" class="card p-4 border border-line mb-4">
            <div class="flex items-center justify-between mb-4">
              <h4 class="font-medium text-ink dark:text-white">Guardian {{ index + 1 }}</h4>
              <button v-if="form.guardians.length > 1" @click="removeGuardian(index)" class="btn-icon text-red-500 hover:bg-red-50">
                <X class="w-5 h-5" />
              </button>
            </div>
            
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label class="block text-sm font-medium text-ink dark:text-white mb-1">Guardian <span class="text-red-500">*</span></label>
                <select v-model="guardian.guardian" class="input-field" required>
                  <option value="">Select guardian</option>
                  <option v-for="g in guardians" :key="g.name" :value="g.name">{{ g.first_name }} {{ g.last_name }} ({{ g.phone }})</option>
                </select>
              </div>
              <div>
                <label class="block text-sm font-medium text-ink dark:text-white mb-1">Relation <span class="text-red-500">*</span></label>
                <select v-model="guardian.relation" class="input-field" required>
                  <option value="">Select relation</option>
                  <option v-for="r in relations" :key="r" :value="r">{{ r }}</option>
                </select>
              </div>
              <div class="sm:col-span-2 flex items-center gap-4">
                <label class="flex items-center gap-2 cursor-pointer">
                  <input v-model="guardian.is_primary" type="checkbox" class="w-4 h-4 rounded border-line text-primary-600 focus:ring-2 focus:ring-primary-500" />
                  <span class="text-sm text-ink dark:text-white">Primary Guardian</span>
                </label>
                <label class="flex items-center gap-2 cursor-pointer">
                  <input v-model="guardian.is_emergency_contact" type="checkbox" class="w-4 h-4 rounded border-line text-primary-600 focus:ring-2 focus:ring-primary-500" />
                  <span class="text-sm text-ink dark:text-white">Emergency Contact</span>
                </label>
                <label class="flex items-center gap-2 cursor-pointer">
                  <input v-model="guardian.receives_notifications" type="checkbox" class="w-4 h-4 rounded border-line text-primary-600 focus:ring-2 focus:ring-primary-500" checked />
                  <span class="text-sm text-ink dark:text-white">Receives Notifications</span>
                </label>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="flex justify-between">
        <button aria-label="Go back" @click="goBack" class="btn-secondary flex items-center gap-2">
          <ChevronLeft /> Back
        </button>
        <button @click="saveStudent" :disabled="saving" class="btn-primary flex items-center gap-2">
          <span v-if="saving" class="flex items-center gap-2">
            <Loader2 class="w-4 h-4 animate-spin" />
            Saving...
          </span>
          <span v-else>
            <Save class="w-4 h-4 mr-1" />
            Save Changes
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
.btn-secondary {
  @apply flex items-center gap-2 px-4 py-2 text-sm font-medium text-ink dark:text-white bg-surface-2 hover:bg-surface-3 rounded-lg transition-colors;
}
.btn-icon {
  @apply p-2 rounded-lg hover:bg-surface-2 transition-colors text-muted hover:text-ink;
}
</style>