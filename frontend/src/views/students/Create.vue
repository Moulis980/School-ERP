<script setup lang="ts">
import { ref, reactive, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useApi } from '@/composables/useApi'
import { useUIStore } from '@/stores/ui'
import { ChevronLeft, Plus, User, X, GraduationCap, Users } from 'lucide-vue-next'

const router = useRouter()
const authStore = useAuthStore()
const uiStore = useUIStore()
const api = useApi()

const loading = ref(false)
const submitting = ref(false)
const currentStep = ref(1)
const totalSteps = 3

const classes = ref<any[]>([])
const sections = ref<any[]>([])
const academicYears = ref<any[]>([])

const form = reactive({
  // Step 1: Personal Info
  first_name: '',
  last_name: '',
  gender: '',
  date_of_birth: '',
  blood_group: '',
  photo: null as File | null,
  admission_date: new Date().toISOString().split('T')[0],
  academic_year: '',
  school_class: '',
  section: '',
  roll_no: '',
  address: '',
  emergency_phone: '',
  medical_notes: '',
  is_staff_child: false,
  staff_parent: '',
  previous_school: '',
  transfer_certificate_no: '',
  transfer_certificate_date: '',
  // Step 2: Guardians
  guardians: [] as any[],
  // Step 3: Review
})

const bloodGroups = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
const genders = ['Male', 'Female', 'Other']
const relations = ['Father', 'Mother', 'Guardian', 'Other']

async function fetchClasses() {
  try {
    const data = await api.resource.list<any>('School Class', { fields: ['name', 'class_name'], filters: [['is_active', '=', 1]] })
    classes.value = data
  } catch (err) {
    console.error('Failed to fetch classes:', err)
  }
}

async function fetchSections() {
  if (!form.school_class) {
    sections.value = []
    return
  }
  try {
    const data = await api.resource.list<any>('Section', {
      filters: [['school_class', '=', form.school_class], ['is_active', '=', 1]],
      fields: ['name', 'section_name']
    })
    sections.value = data
  } catch (err) {
    console.error('Failed to fetch sections:', err)
  }
}

async function fetchAcademicYears() {
  try {
    const data = await api.resource.list<any>('Academic Year', { fields: ['name', 'year_name'], filters: [['is_current', '=', 1]] })
    academicYears.value = data
    if (data.length > 0) {
      form.academic_year = data[0].name
    }
  } catch (err) {
    console.error('Failed to fetch academic years:', err)
  }
}

function addGuardian() {
  form.guardians.push({
    guardian: '',
    relation: '',
    is_primary: false,
    is_emergency_contact: false,
    receives_notifications: true
  })
}

function removeGuardian(index: number) {
  form.guardians.splice(index, 1)
}

function validateStep(step: number): boolean {
  if (step === 1) {
    if (!form.first_name) { uiStore.showError('First name is required'); return false }
    if (!form.gender) { uiStore.showError('Gender is required'); return false }
    if (!form.admission_date) { uiStore.showError('Admission date is required'); return false }
    if (!form.academic_year) { uiStore.showError('Academic year is required'); return false }
    if (!form.school_class) { uiStore.showError('Class is required'); return false }
    return true
  }
  if (step === 2) {
    if (form.guardians.length === 0) { uiStore.showError('At least one guardian is required'); return false }
    const primaryCount = form.guardians.filter(g => g.is_primary).length
    if (primaryCount !== 1) { uiStore.showError('Exactly one primary guardian is required'); return false }
    for (const g of form.guardians) {
      if (!g.guardian) { uiStore.showError('All guardians must be selected'); return false }
      if (!g.relation) { uiStore.showError('All guardian relations must be selected'); return false }
    }
    return true
  }
  return true
}

interface CreateStudentResult {
  student: string
  admission_no: string
}

async function submitForm() {
  if (!validateStep(1) || !validateStep(2)) return

  submitting.value = true
  try {
    const data = {
      first_name: form.first_name,
      last_name: form.last_name,
      gender: form.gender,
      date_of_birth: form.date_of_birth || undefined,
      blood_group: form.blood_group || undefined,
      admission_date: form.admission_date,
      academic_year: form.academic_year,
      school_class: form.school_class,
      section: form.section || undefined,
      roll_no: form.roll_no || undefined,
      address: form.address || undefined,
      emergency_phone: form.emergency_phone || undefined,
      medical_notes: form.medical_notes || undefined,
      is_staff_child: form.is_staff_child,
      staff_parent: form.staff_parent || undefined,
      previous_school: form.previous_school || undefined,
      transfer_certificate_no: form.transfer_certificate_no || undefined,
      transfer_certificate_date: form.transfer_certificate_date || undefined,
      guardians: form.guardians.map(g => ({
        guardian: g.guardian,
        relation: g.relation,
        is_primary: g.is_primary,
        is_emergency_contact: g.is_emergency_contact,
        receives_notifications: g.receives_notifications
      }))
    }

    const result = await api.call<CreateStudentResult>('school.api.students.create_student', data)
    uiStore.showSuccess('Student created successfully')
    router.push(`/students/${result.student}`)
  } catch (err: any) {
    console.error('Failed to create student:', err)
    uiStore.showError(err.message || 'Failed to create student')
  } finally {
    submitting.value = false
  }
}

function nextStep() {
  if (validateStep(currentStep.value)) {
    currentStep.value++
  }
}

function prevStep() {
  currentStep.value--
}

function goBack() {
  router.push('/students')
}

watch(() => form.school_class, () => {
  form.section = ''
  fetchSections()
})

onMounted(async () => {
  await Promise.all([fetchClasses(), fetchAcademicYears()])
  // Add first guardian by default
  addGuardian()
})
</script>

<template>
  <div class="max-w-4xl mx-auto space-y-6">
    <!-- Header -->
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <div>
        <button @click="goBack" class="btn-icon mb-2 sm:mb-0 p-2 rounded-lg hover:bg-surface-2 transition-colors">
          <ChevronLeft class="w-5 h-5" />
        </button>
        <h1 class="text-2xl font-bold text-ink dark:text-white">Add Student</h1>
        <p class="text-sm text-muted mt-1">Fill in the student details step by step</p>
      </div>
    </div>

    <!-- Progress Steps -->
    <div class="card p-4">
      <div class="flex items-center justify-between">
        <div v-for="step in totalSteps" :key="step" class="flex items-center">
          <div
            :class="[
              'w-10 h-10 rounded-full flex items-center justify-center text-sm font-medium transition-colors',
              step < currentStep ? 'bg-green-500 text-white' :
              step === currentStep ? 'bg-primary-500 text-white' :
              'bg-surface-2 text-muted'
            ]"
          >
            <span v-if="step < currentStep"><ChevronLeft class="w-5 h-5" /></span>
            <span v-else>{{ step }}</span>
          </div>
          <div v-if="step < totalSteps" class="flex-1 h-1 mx-2" :class="step < currentStep ? 'bg-green-500' : 'bg-line'"></div>
        </div>
      </div>
      <div class="flex justify-between mt-2 text-xs text-muted">
        <span>Personal Info</span>
        <span>Guardians</span>
        <span>Review & Submit</span>
      </div>
    </div>

    <!-- Step 1: Personal Information -->
    <div v-if="currentStep === 1" class="space-y-6">
      <div class="card p-6">
        <h2 class="text-lg font-medium text-ink dark:text-white mb-4 flex items-center gap-2">
          <User class="w-5 h-5" />
          Step 1: Personal Information
        </h2>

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
      </div>

      <!-- Navigation -->
      <div class="flex justify-end gap-2">
        <button @click="nextStep" class="btn-primary flex items-center gap-2">
          Next
          <ChevronLeft class="w-4 h-4 rotate-180" />
        </button>
      </div>
    </div>

    <!-- Step 2: Guardians -->
    <div v-else-if="currentStep === 2" class="space-y-6">
      <div class="card p-6">
        <h2 class="text-lg font-medium text-ink dark:text-white mb-4 flex items-center gap-2">
          <Users class="w-5 h-5" />
          Step 2: Guardians
        </h2>
        <p class="text-sm text-muted mb-4">Add at least one guardian. Exactly one must be marked as primary.</p>

        <div v-for="(guardian, index) in form.guardians" :key="index" class="card p-4 border border-line">
          <div class="flex items-center justify-between mb-4">
            <h3 class="font-medium text-ink dark:text-white">Guardian {{ index + 1 }}</h3>
            <button v-if="form.guardians.length > 1" @click="removeGuardian(index)" class="btn-icon text-red-500 hover:bg-red-50">
              <X class="w-5 h-5" />
            </button>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium text-ink dark:text-white mb-1">Guardian <span class="text-red-500">*</span></label>
              <select v-model="guardian.guardian" class="input-field" required>
                <option value="">Select guardian</option>
                <!-- Guardians will be loaded dynamically -->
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

        <div class="mt-4">
          <button @click="addGuardian" class="btn-secondary flex items-center gap-2">
            <Plus class="w-4 h-4" />
            Add Another Guardian
          </button>
        </div>
      </div>

      <!-- Navigation -->
      <div class="flex justify-between">
        <button @click="prevStep" class="btn-secondary flex items-center gap-2">
          <ChevronLeft /> Back
        </button>
        <button @click="nextStep" class="btn-primary flex items-center gap-2">
          Next
          <ChevronLeft class="w-4 h-4 rotate-180" />
        </button>
      </div>
    </div>

    <!-- Step 3: Review & Submit -->
    <div v-else-if="currentStep === 3" class="space-y-6">
      <div class="card p-6">
        <h2 class="text-lg font-medium text-ink dark:text-white mb-4 flex items-center gap-2">
          <GraduationCap class="w-5 h-5" />
          Step 3: Review & Submit
        </h2>

        <div class="space-y-6">
          <div>
            <h3 class="text-sm font-medium text-muted mb-3">Personal Information</h3>
            <dl class="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
              <dt class="text-muted">Name</dt>
              <dd class="font-medium">{{ form.first_name }} {{ form.last_name }}</dd>
              <dt class="text-muted">Gender</dt>
              <dd>{{ form.gender }}</dd>
              <dt class="text-muted">Date of Birth</dt>
              <dd>{{ form.date_of_birth || '-' }}</dd>
              <dt class="text-muted">Blood Group</dt>
              <dd>{{ form.blood_group || '-' }}</dd>
              <dt class="text-muted">Admission Date</dt>
              <dd>{{ form.admission_date }}</dd>
              <dt class="text-muted">Academic Year</dt>
              <dd>{{ academicYears.find(ay => ay.name === form.academic_year)?.year_name || form.academic_year }}</dd>
              <dt class="text-muted">Class</dt>
              <dd>{{ classes.find(c => c.name === form.school_class)?.class_name || form.school_class }}</dd>
              <dt class="text-muted">Section</dt>
              <dd>{{ sections.find(s => s.name === form.section)?.section_name || form.section }}</dd>
              <dt class="text-muted">Roll No</dt>
              <dd>{{ form.roll_no || '-' }}</dd>
            </dl>
          </div>

          <div>
            <h3 class="text-sm font-medium text-muted mb-3">Guardians</h3>
            <div v-for="(g, index) in form.guardians" :key="index" class="card p-3 mb-2">
              <div class="flex items-center justify-between">
                <div>
                  <p class="font-medium">{{ g.guardian }}</p>
                  <p class="text-sm text-muted">{{ g.relation }}{{ g.is_primary ? ' (Primary)' : '' }}{{ g.is_emergency_contact ? ' (Emergency)' : '' }}</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Navigation -->
      <div class="flex justify-between">
        <button @click="prevStep" class="btn-secondary flex items-center gap-2">
          <ChevronLeft /> Back
        </button>
        <button @click="submitForm" :disabled="submitting" class="btn-primary flex items-center gap-2">
          <span v-if="submitting" class="flex items-center gap-2">
            <div class="animate-spin h-4 w-4 border-2 border-white border-t-transparent rounded-full"></div>
            Creating...
          </span>
          <span v-else>Create Student</span>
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