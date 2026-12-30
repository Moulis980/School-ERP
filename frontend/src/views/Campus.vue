<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import Status from '@/components/principal/Status.vue'
import { ArrowUpRight, Plus, RefreshCw, Search, Bus, Users, Settings, Boxes, Wallet, BookOpenCheck,
  IdCard, ChartColumn, Megaphone, FileText, ChevronRight, Inbox, ListFilter } from 'lucide-vue-next'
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
  fees: 'Review student balances, generate fee drafts and record collections.',
  transport: 'Assign seats, plan stops and monitor daily bus trips.',
  assets: 'Verify locations and follow up with a movement or repair.',
  hr: 'Manage employees, departments and staff operations.',
  office: 'Review applications, issue certificates and track visits and support requests.',
  teaching: 'Plan lessons and exams, record marks and review homework.',
  settings: 'Maintain your school profile and administrative settings.',
  circulars: 'Publish school notices and review notification delivery.',
  reports: 'Open a report in Desk to filter, print or export it.',
}
const icons:Record<string,typeof Bus> = {
  transport:Bus, office:IdCard, teaching:BookOpenCheck, fees:Wallet, reports:ChartColumn,
  settings:Settings, circulars:Megaphone, hr:Users, assets:Boxes
}
const tones:Record<string,string> = {
  fees:'accent', teaching:'violet', transport:'gold', circulars:'gold', hr:'violet', settings:'accent'
}
const source = ref('')
const sources = computed(() => [...new Set(result.value?.reports?.map(r => r.source))].sort())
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
const reports = computed(() => result.value?.reports?.filter(r => (!source.value || r.source === source.value) && [r.name,r.source].join(' ').toLowerCase().includes(term.value)) || [])
const slug = computed(() => result.value?.record?.toLowerCase().replaceAll(' ', '-') || '')
const desk = computed(() => '/desk/' + slug.value)
let serial = 0
async function load(record = '') {
  const id = ++serial
  loading.value = true
  error.value = ''
  search.value = ''
  source.value = ''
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
  <div class="pc-stack" :style="{ '--tone':'var(--'+(tones[moduleKey] || 'blue')+')' }">
    <header class="pc-title">
      <div class="heading">
        <span class="pc-icon"><component :is="icons[moduleKey]"/></span>
        <div><h1>{{ title }}</h1><p class="pc-sub">{{ descriptions[moduleKey] }}</p></div>
      </div>
      <button class="pc-btn" aria-label="Refresh" :disabled="loading" @click="load(result?.record)"><RefreshCw :class="{'animate-spin':loading}"/>Refresh</button>
    </header>
    <p v-if="error" role="alert" class="pc-error">{{ error }} <button class="pc-link" @click="load()">Retry</button></p>
    <p v-else-if="loading && !result" role="status">Loading records…</p>
    <template v-if="result">
      <aside v-if="moduleKey==='hr' && !result.has_hrms" class="pc-tile">Use School Staff Day for attendance and full-day leave. Set annual leave on Employee. Payroll requires Frappe HR.</aside>
      <template v-if="result.reports">
        <div class="pc-line">
          <label class="pc-search"><Search/><input type="search" v-model="search" placeholder="Search reports" aria-label="Find a report"></label>
          <select class="pc-select" v-model="source" aria-label="Report source">
            <option value="">All sources</option><option v-for="s in sources" :key="s">{{ s }}</option>
          </select>
          <span class="pc-note" role="status">{{ reports.length }} of {{ result.reports.length }} reports</span>
        </div>
        <div class="pc-grid report-grid">
          <a v-for="report in reports" :key="report.name" class="pc-tile" :href="'/desk/query-report/'+encodeURIComponent(report.name)">
            <span class="pc-icon"><FileText/></span>
            <div><small>{{ report.source }}</small><strong>{{ report.name }}</strong></div><ArrowUpRight/>
          </a>
        </div>
        <div v-if="!reports.length" class="pc-panel pc-empty"><Inbox/><strong>{{ result.reports.length ? 'No matching reports' : 'No reports available' }}</strong>
          <button v-if="search || source" class="pc-link" @click="source='';search=''">Clear filters</button>
        </div>
      </template>
      <div v-else class="area" :aria-busy="loading">
        <nav class="pc-panel types" aria-label="Record type" v-if="result.types.length > 1">
          <h2 class="pc-caption">Records</h2>
          <RouterLink v-for="item in result.types" :key="item" :class="{chosen: item===result.record}"
            :to="{ path: $route.path, query:{record:item} }" :aria-current="item===result.record ? 'page' : undefined">
            {{ item }}<ChevronRight/>
          </RouterLink>
          <label class="pc-line"><ListFilter/>
            <select class="pc-select" aria-label="Record type" :value="result.record"
              @change="$router.push({path:$route.path,query:{record:($event.target as HTMLSelectElement).value}})">
              <option v-for="item in result.types" :key="item">{{ item }}</option>
            </select>
          </label>
        </nav>
        <section class="pc-panel records">
          <div v-if="result.single" class="pc-empty single">
            <span class="pc-icon"><Settings/></span><h2>{{ result.record }}</h2>
            <p>Review school details and preferences in Desk.</p>
            <a class="pc-action" :href="desk">Open {{ result.record }}<ArrowUpRight/></a>
          </div>
          <template v-else>
            <header class="pc-panel-head">
              <div><h2>{{ result.record }}</h2><small>Up to 15 recently updated records</small></div>
              <div class="pc-line">
                <a class="pc-btn" :href="desk">Open list<ArrowUpRight/></a>
                <a v-if="result.create" class="pc-action" :href="desk + '/new-' + slug"><Plus/>New {{ result.record }}</a>
              </div>
            </header>
            <div class="pc-line filters">
              <label class="pc-search"><Search/><input type="search" v-model="search" placeholder="Filter recent records" aria-label="Filter records"></label>
              <span role="status" class="pc-note">{{ matches.length }} of {{ result.rows.length }} shown</span>
            </div>
            <div class="pc-scroll" v-if="matches.length">
              <table class="pc-table">
                <thead><tr><th v-for="key in result.columns" :key="key">{{ key==='name' ? 'ID' : key.replaceAll('_',' ') }}</th></tr></thead>
                <tbody>
                  <tr v-for="row in matches" :key="row.name">
                    <td v-for="key in result.columns" :key="key">
                      <a v-if="key==='name'" :href="desk + '/' + encodeURIComponent(row.name)">{{ row.name }}</a>
                      <Status v-else-if="['status','decision','workflow_state'].includes(key) && row[key]" :value="String(row[key])"/>
                      <span v-else>{{ row[key] ?? '—' }}</span>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div v-else class="pc-empty">
              <Inbox/><strong>{{ search ? 'No matches in recent records' : 'No records yet' }}</strong>
              <button v-if="search" class="pc-link" @click="search=''">Clear search</button>
              <small v-else>Records you can access will appear here.</small>
            </div>
          </template>
        </section>
      </div>
    </template>
  </div>
</template>
<style scoped>
.heading { display:flex; align-items:center; gap:16px; flex:1 1 380px }
.pc-icon { color:var(--tone) }
.heading .pc-icon { width:58px; height:58px; border-radius:17px }
.heading .pc-icon svg { width:28px; height:28px }
.report-grid { grid-template-columns:repeat(auto-fill,minmax(min(310px,100%),1fr)) }
.report-grid a:nth-child(3n+2) .pc-icon { color:var(--violet) }
.report-grid a:nth-child(3n) .pc-icon { color:var(--accent) }
.area { display:flex; align-items:flex-start; gap:20px }
.records { flex:1; width:100%; min-width:0 }
.types { flex:0 0 220px; padding:10px }
.types h2 { padding:11px 12px; font-size:11px; letter-spacing:1px }
.types a { display:flex; align-items:center; justify-content:space-between; color:var(--muted); padding:12px; border-radius:9px; font-weight:550; font-size:13px }
.types a:hover { background:var(--soft) }
.types a.chosen { color:var(--tone); background:color-mix(in srgb,var(--tone) 10%,transparent) }
.types svg { width:16px; height:16px }
.types label { display:none }
.filters { padding:0 22px 18px; justify-content:space-between }
.single { padding:60px 25px; gap:12px }
.single h2 { color:var(--ink) }
.single a { margin-top:10px }
@media(max-width:1190px) {
  .area { flex-direction:column; gap:14px }
  .types { flex:auto; width:100%; padding:0; background:transparent!important; border:none!important; box-shadow:none!important }
  .types h2,.types a { display:none }
  .types label { display:flex }
  .types select { flex:1; min-width:0 }
}
@media(max-width:720px) {
  .filters { padding:0 15px 16px }
  .heading .pc-icon { width:44px; height:44px }
}
</style>
