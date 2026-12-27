<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ArrowUpRight, Plus, RefreshCw, Search } from 'lucide-vue-next'
import { useApi } from '@/composables/useApi'
import { NAV } from '@/components/layout/nav'

interface Result {
  types: string[]
  record: string
  reports?: { name: string; source: string }[]
  rows: Record<string, string | number>[]
  columns: string[]
  single: boolean
  create: boolean
  has_hrms: boolean
}
const descriptions: Record<string,string> = {
  uniforms: 'Review family requests, order sizes and fulfil sales through ERPNext.',
  fees: 'Review student balances, generate fee drafts and record collections.',
  library: 'Issue by accession number. Open a submitted loan to renew or return it.',
  transport: 'Assign seats, plan stops and monitor daily bus trips.',
  hostel: 'Manage room allocations, roll calls, meals and outpasses.',
  assets: 'Verify locations and follow up with a movement or repair.',
  hr: 'Manage employees, departments and staff operations.',
  office: 'Review applications, issue certificates and track visits and support requests.',
  teaching: 'Plan lessons and exams, record marks and review homework.',
  settings: 'Maintain your school profile and administrative settings.',
  circulars: 'Publish school notices and review notification delivery.',
  reports: 'Open a report in Desk to filter, print or export it.',
}
const api = useApi()
const route = useRoute()
const moduleKey = computed(() => String(route.name || ''))
const title = computed(() => NAV.find(s => s.href === '/' + moduleKey.value)?.key)
const result = ref<Result>()
const loading = ref(false)
const error = ref('')
const search = ref('')
const term = computed(() => search.value.trim().toLowerCase())
const matches = computed(() => result.value?.rows?.filter(row => Object.values(row).some(v => String(v ?? '').toLowerCase().includes(term.value))) || [])
const reports = computed(() => result.value?.reports?.filter(r => r.name.toLowerCase().includes(term.value)) || [])
const slug = computed(() => result.value?.record?.toLowerCase().replaceAll(' ', '-') || '')
const desk = computed(() => '/desk/' + slug.value)
let serial = 0
async function load(record = '') {
  const id = ++serial
  loading.value = true
  error.value = ''
  search.value = ''
  try {
    const data = await api.get<Result>('/method/school.api.navigation.area', {module: moduleKey.value, record})
    if (id === serial) result.value = data
  } catch {
    if (id === serial) error.value = 'Unable to load this page. Check your permissions and try again.'
  } finally {
    if (id === serial) loading.value = false
  }
}
watch(() => route.fullPath, () => {
  result.value = undefined
  load(typeof route.query.record === 'string' ? route.query.record : '')
}, {immediate:true})
</script>

<template>
  <div class="space-y-6">
    <header class="flex items-center justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold text-ink dark:text-white">{{ title }}</h1>
        <p class="mt-1 text-sm text-muted">{{ descriptions[moduleKey] }}</p>
      </div>
      <button class="rounded-lg border border-line p-3" aria-label="Refresh" :disabled="loading" @click="load(result?.record)"><RefreshCw class="h-4 w-4" :class="{'animate-spin': loading}"/></button>
    </header>
    <p v-if="error" role="alert" class="text-red-600">{{ error }}</p>
    <p v-else-if="loading && !result" role="status">Loading records…</p>
    <template v-if="result">
      <aside v-if="moduleKey==='hr' && !result.has_hrms" class="rounded-lg bg-amber-50 p-3 text-sm text-amber-900">Use School Staff Day for attendance and full-day leave. Set annual leave on Employee. Payroll requires Frappe HR.</aside>
      <nav class="flex flex-wrap gap-2" v-if="result.types" aria-label="Record type">
        <button v-for="item in result.types" :key="item" @click="load(item)" :disabled="loading" :aria-pressed="item===result.record"
          class="rounded-lg border px-3 py-2 text-sm font-medium" :class="item===result.record ? 'border-primary-600 bg-primary-600 text-white' : 'border-line bg-white dark:bg-surface-1'">{{ item }}</button>
      </nav>
      <div class="rounded-xl border border-line bg-white p-5 dark:bg-surface-1" :aria-busy="loading">
        <div class="mb-4 flex flex-wrap items-center justify-between gap-3">
          <label v-if="!result.single" class="flex items-center gap-2 rounded-lg border border-line px-3 py-2 text-muted">
            <Search class="h-4 w-4"/><input type="search" class="bg-transparent text-sm" v-model="search" :placeholder="result.reports ? 'Find a report' : 'Filter recent records'" aria-label="Filter records"/>
          </label>
          <div class="flex gap-3" v-if="result.record">
            <a class="flex items-center gap-1 text-sm font-semibold text-primary-600" :href="desk">Open {{ result.record }} <ArrowUpRight class="h-4 w-4"/></a>
            <a v-if="result.create" class="flex items-center gap-2 rounded-lg bg-primary-600 px-3 py-2 text-sm text-white" :href="desk + '/new-' + slug"><Plus class="h-4 w-4"/>New</a>
          </div>
        </div>
        <div v-if="result.reports" class="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          <a v-for="report in reports" :key="report.name" class="rounded-xl border border-line p-4 hover:border-primary-500" :href="'/desk/query-report/' + encodeURIComponent(report.name)">
            <div class="text-xs text-muted">{{ report.source }}</div><div class="mt-2 font-semibold">{{ report.name }}</div>
          </a>
          <p v-if="!reports.length">No matching reports.</p>
        </div>
        <div v-else-if="!result.single" class="overflow-x-auto">
          <p class="mb-2 text-xs text-muted">Up to 15 recently updated records</p>
          <table class="w-full text-left text-sm">
            <thead class="text-xs uppercase text-muted"><tr><th v-for="key in result.columns" :key="key" class="py-3 pr-5">{{ key==='name' ? 'ID' : key.replaceAll('_', ' ') }}</th></tr></thead>
            <tbody>
              <tr v-for="row in matches" :key="row.name" class="border-t border-line">
                <td v-for="key in result.columns" :key="key" class="whitespace-nowrap py-3 pr-5">
                  <a v-if="key==='name'" :href="desk + '/' + encodeURIComponent(row.name)" class="font-medium text-primary-600">{{ row.name }}</a>
                  <span v-else>{{ row[key] ?? '—' }}</span>
                </td>
              </tr>
            </tbody>
          </table>
          <p v-if="!matches.length" class="py-6 text-sm text-muted">{{ search ? 'No matches in recent records.' : 'No records yet.' }}</p>
        </div>
      </div>
    </template>
  </div>
</template>
