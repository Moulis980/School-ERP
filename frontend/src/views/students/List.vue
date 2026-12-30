<script setup lang="ts">
import { onMounted, onBeforeUnmount, ref, watch } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { useApi } from '@/composables/useApi'
import { useUIStore } from '@/stores/ui'
import { ChevronLeft, ChevronRight, Edit, Plus, Search, Trash2, Users } from 'lucide-vue-next'
import Status from '@/components/principal/Status.vue'

interface Student {
  name: string; admission_no: string; student_name: string; school_class: string
  section: string; roll_no: string; gender: string; status: string
}
interface ClassRow { name:string; class_name:string }
interface Section { name:string; section_name:string; school_class:string }
const auth = useAuthStore()
const ui = useUIStore()
const api = useApi()
const students = ref<Student[]>([])
const classes = ref<ClassRow[]>([])
const sections = ref<Section[]>([])
const query = ref('')
const schoolClass = ref('')
const section = ref('')
const status = ref('Active')
const page = ref(1)
const size = 20
const total = ref(0)
const loading = ref(true)
const failed = ref(false)
let sequence = 0
let timer:ReturnType<typeof setTimeout>
async function load() {
  clearTimeout(timer)
  const id = ++sequence
  loading.value = true
  failed.value = false
  const filters:string[][] = []
  if (query.value.trim()) filters.push(['student_name','like','%'+query.value.trim()+'%'])
  if (schoolClass.value) filters.push(['school_class','=',schoolClass.value])
  if (section.value) filters.push(['section','=',section.value])
  if (status.value) filters.push(['status','=',status.value])
  try {
    const [rows,count] = await Promise.all([
      api.resource.list<Student>('Student', {
        filters, fields: ['name','student_name','admission_no','school_class','section','gender','roll_no','status'],
        order_by:'student_name asc, name asc', limit_start:(page.value-1)*size, limit_page_length:size
      }),
      api.call<number>('frappe.client.get_count', { doctype:'Student', filters })
    ])
    if (id !== sequence) return
    students.value = rows
    total.value = Number(count)
    if (!rows.length && page.value > 1) move(Math.max(1, Math.ceil(total.value / size)))
  } catch {
    if (id === sequence) failed.value = true
  } finally {
    if (id === sequence) loading.value = false
  }
}
function move(n:number) {
  page.value = n
  void load()
}
async function remove(row:Student) {
  if (!confirm('Delete ' + row.student_name + ' (' + row.admission_no + ')?')) return
  try {
    await api.resource.delete('Student',row.name)
    ui.showSuccess('Student deleted')
    await load()
  } catch { ui.showError('The student could not be deleted.') }
}
onMounted(async () => {
  void load()
  const [years,groups] = await Promise.allSettled([
    api.resource.list<ClassRow>('School Class',{fields:['name','class_name'],limit_page_length:500}),
    api.resource.list<Section>('Section',{fields:['name','section_name','school_class'],filters:[['is_active','=',1]],limit_page_length:1000})
  ])
  if (years.status==='fulfilled') classes.value=years.value
  if (groups.status==='fulfilled') sections.value=groups.value
})
watch(schoolClass, () => { section.value = '' })
watch([query,schoolClass,section,status], () => {
  sequence++
  loading.value=true
  clearTimeout(timer)
  timer=setTimeout(() => move(1),220)
})
onBeforeUnmount(() => clearTimeout(timer))
</script>
<template>
  <div class="pc-stack">
    <header class="pc-title">
      <div><h1>Students</h1><p class="pc-sub">Find students by name, class, section or enrolment status.</p></div>
      <RouterLink v-if="auth.hasPermission('students.manage')" class="pc-action" to="/students/new"><Plus/>Add student</RouterLink>
    </header>
    <section class="pc-panel">
      <div class="filters">
        <label class="pc-search"><Search/><input type="search" v-model="query" placeholder="Search student names" aria-label="Student name" @keydown.enter="move(1)"></label>
        <select class="pc-select" v-model="schoolClass" aria-label="Class">
          <option value="">All classes</option><option v-for="c in classes" :key="c.name" :value="c.name">{{ c.class_name }}</option>
        </select>
        <select class="pc-select" v-model="section" :disabled="!schoolClass" aria-label="Section">
          <option value="">All sections</option><option v-for="s in sections.filter(s => s.school_class===schoolClass)" :key="s.name" :value="s.name">{{ s.section_name }}</option>
        </select>
        <select class="pc-select" v-model="status" aria-label="Enrolment status">
          <option value="">All statuses</option><option>Active</option><option>Left</option><option>Graduated</option><option>Transferred</option>
        </select>
      </div>
      <div v-if="loading" role="status" class="pc-empty">Loading students…</div>
      <div v-else-if="failed" class="pc-empty" role="alert">Couldn’t load students.<button class="pc-btn" @click="load">Retry</button></div>
      <div v-else-if="!students.length" class="pc-empty"><Users/><strong>No matching students</strong>
        <button class="pc-link" @click="query=''; schoolClass=''; section=''; status=''">Clear filters</button>
      </div>
      <template v-else>
        <div class="pc-scroll">
          <table class="pc-table">
            <thead><tr><th>Student</th><th>Class</th><th>Section</th><th>Roll no.</th><th>Gender</th><th>Status</th><th v-if="auth.hasPermission('students.manage')">Actions</th></tr></thead>
            <tbody>
              <tr v-for="row in students" :key="row.name">
                <td><RouterLink class="pc-line" :to="'/students/'+encodeURIComponent(row.name)">
                  <span class="pc-avatar">{{ row.student_name?.slice(0,1) }}</span>
                  <span>{{ row.student_name }}<small>{{ row.admission_no }}</small></span>
                </RouterLink></td>
                <td>{{ classes.find(c => c.name===row.school_class)?.class_name || row.school_class || '—' }}</td>
                <td>{{ sections.find(s => s.name===row.section)?.section_name || row.section || '—' }}</td>
                <td>{{ row.roll_no || '—' }}</td><td>{{ row.gender }}</td><td><Status :value="row.status"/></td>
                <td v-if="auth.hasPermission('students.manage')"><div class="pc-line">
                  <RouterLink :aria-label="'Edit '+row.student_name" :to="'/students/'+encodeURIComponent(row.name)+'/edit'"><Edit/></RouterLink>
                  <button v-if="auth.hasPermission('students.delete')" :aria-label="'Delete '+row.student_name" @click="remove(row)"><Trash2/></button>
                </div></td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="pc-panel-head">
          <small>{{ (page-1)*size + 1 }}–{{ Math.min(total,page*size) }} of {{ total }} students</small>
          <div class="pc-line">
            <button class="pc-btn" :disabled="page===1" aria-label="Previous" @click="move(page-1)"><ChevronLeft/></button>
            {{ page }}
            <button class="pc-btn" :disabled="page*size>=total" aria-label="Next" @click="move(page+1)"><ChevronRight/></button>
          </div>
        </div>
      </template>
    </section>
  </div>
</template>
<style scoped>
.filters { padding:18px; display:grid; grid-template-columns:2fr repeat(3,1fr); gap:12px }
.filters>* { min-width:0 }
@media(max-width:900px) { .filters { grid-template-columns:repeat(2,1fr); padding:14px } }
@media(max-width:570px) { .filters { grid-template-columns:1fr } }
</style>
