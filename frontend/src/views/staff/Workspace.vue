<script setup lang="ts">
import { computed, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowUpRight, BedDouble, Building2, ChartColumn, ChevronLeft, ChevronRight, CircleUserRound,
  ClipboardCheck, DoorOpen, GraduationCap, Grid2x2, Inbox, LogOut, Moon, Plus, RefreshCw,
  Ruler, Search, Shirt, Sun, Utensils, X, Package, ShoppingBasket,
} from 'lucide-vue-next'
import { NAV } from '@/components/layout/nav'
import { useAuthStore } from '@/stores/auth'
import { useThemeStore } from '@/stores/theme'
import { useApi } from '@/composables/useApi'
import IdleLogout from '@/components/layout/IdleLogout.vue'
import ToastContainer from '@/components/feedback/ToastContainer.vue'
import CampusArt from './CampusArt.vue'
import { STAY, PASS, ROLL, REQUEST, SIZE, registers, desk, date, cells, state, metrics, type Data, type Register } from './registers'
import './staff.css'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const api = useApi()
const theme = useThemeStore()
const data = ref<Data>()
const menu = ref<HTMLDialogElement>()
const busy = ref(false)
const error = ref(false)
const search = ref('')
const hostel = computed(() => route.name === 'hostel')
const area = computed(() => hostel.value ? 'hostel' : 'uniforms')
const title = computed(() => hostel.value ? 'Hostel office' : 'Uniform store')
const primary = computed(() => hostel.value ? STAY : REQUEST)
const sections = computed<Register[]>(() => hostel.value ? [STAY, PASS, ROLL] : [REQUEST, SIZE])
const record = computed(() => sections.value.find(t => route.query.record === t) || primary.value)
const choices = computed(() => registers[record.value])
const filter = computed(() => Object.hasOwn(choices.value.filters, String(route.query.status)) ? String(route.query.status) : 'all')
const pages = computed(() => data.value ? Math.max(1, Math.ceil(data.value.total / data.value.size)) : 1)
const initials = (s: string) => s.trim().split(/\s+/).slice(0,2).map(t => t[0]).join('').toUpperCase()
const areas = computed(() => NAV.filter(a => auth.hasPermission(a.perm) && a.href !== '/' + area.value))
const quick = computed(() => (hostel.value ? [
  [ROLL, 'Record roll call', ClipboardCheck], [PASS, 'Issue outpass', DoorOpen], ['Mess Menu', 'Plan meals', Utensils],
  ['Hostel Room', 'Add a room', BedDouble], ['Hostel', 'Add a hostel', Building2],
] as const : [
  [SIZE, 'Record sizes', Ruler], ['Item', 'Add an item', Shirt], ['Material Request', 'Request stock', Package],
  ['Purchase Order', 'Order stock', ShoppingBasket],
] as const).filter(([dt]) => data.value?.creatable.includes(dt)))
const hint = computed(() => 'Search ' + (data.value?.student_names ? 'student' : 'student ID') +
  (record.value === REQUEST ? ', item or ID' : record.value === STAY ? ', room or ID' : ' or record ID'))
let timer: ReturnType<typeof setTimeout>
let serial = 0
async function load(page = 1) {
  clearTimeout(timer)
  const id = ++serial
  busy.value = true
  error.value = false
  try {
    const result = await api.get<Data>('/method/school.api.staff_portal.register', {
      module: area.value, record: record.value, status: filter.value, term: search.value.trim(), page: String(page),
    })
    if (id === serial) data.value = result
  } catch {
    if (id === serial) error.value = true
  } finally {
    if (id === serial) busy.value = false
  }
}
function find() {
  clearTimeout(timer)
  serial++
  busy.value = true
  timer = setTimeout(() => load(), 260)
}
function select(kind: Register, status = 'all') {
  search.value = ''
  if (record.value === kind && filter.value === status) return load()
  router.push({ name: area.value, query: { record: kind, status } })
}
watch(() => route.fullPath, () => {
  menu.value?.close()
  search.value = ''
  data.value = undefined
  load()
}, { immediate: true })
onUnmounted(() => { serial++; clearTimeout(timer) })
async function logout() {
  menu.value?.close()
  await auth.logout()
  await router.replace({ name: 'login', query: { redirect: '/' + area.value } })
}
</script>

<template>
  <main class="sp" :class="{store: !hostel}">
    <header>
      <div class="sp-wrap">
        <strong><span class="sp-mark"><GraduationCap/></span>School ERP</strong>
        <button class="sp-switch" @click="menu?.showModal()"><Grid2x2/> Workspaces</button>
        <div class="sp-tools">
          <button aria-label="Refresh" title="Refresh" :disabled="busy" @click="load(data?.page)"><RefreshCw :class="{'animate-spin': busy}"/></button>
          <button aria-label="Change theme" @click="theme.setMode(theme.resolvedTheme === 'dark' ? 'light' : 'dark')">
            <Sun v-if="theme.resolvedTheme === 'dark'"/><Moon v-else/>
          </button>
          <button class="sp-account" aria-label="Account and sign out" @click="menu?.showModal()">
            <span class="sp-initial">{{ initials(auth.user?.full_name || 'User') }}</span>
            <span>{{ auth.user?.full_name }}<small>{{ auth.hasRole('Principal') ? 'Principal' : auth.hasRole('School Administrator') ? 'School Administrator' : hostel ? 'Hostel Warden' : 'Store Manager' }}</small></span>
          </button>
        </div>
      </div>
    </header>
    <div class="sp-wrap sp-body">
      <section class="sp-hero">
        <CampusArt :hostel="hostel"/>
        <div class="sp-kicker"><component :is="hostel ? BedDouble : Shirt"/> {{ hostel ? 'Residence' : 'School supplies' }} <span v-if="data">• &nbsp; {{ date(data.today, true) }}</span></div>
        <h1>{{ title }}</h1>
        <div class="sp-buttons">
          <a v-if="data?.creatable.includes(primary)" :href="desk(primary,'new')"><Plus/>New {{ hostel ? 'allocation' : 'request' }}</a>
          <a v-if="data?.report" class="sp-report" :href="'/desk/query-report/' + encodeURIComponent(data.report)"><ChartColumn/>{{ hostel ? 'Occupancy' : 'Demand' }} report</a>
        </div>
      </section>
      <div v-if="error" class="sp-panel sp-message" role="alert">
        This register is unavailable. Check your access or try again.
        <button @click="load()">Retry</button>
        <button @click="select(primary)">Back to {{ registers[primary].label.toLowerCase() }}</button>
      </div>
      <div v-else-if="!data" class="sp-panel sp-message" role="status">Loading {{ choices.label.toLowerCase() }}…</div>
      <template v-if="data && !error">
        <section class="sp-metrics" aria-label="Overview">
          <template v-for="[dt,key,label,icon,tone] in metrics[area]" :key="key">
            <button v-if="data.counts[key] != null" class="sp-panel" :aria-pressed="record === dt && filter === key" @click="select(dt,key)">
              <span class="sp-tile" :class="tone"><component :is="icon"/></span>
              <span><small>{{ label }}</small><b>{{ data.counts[key] }}</b></span><ArrowUpRight/>
            </button>
          </template>
        </section>
        <div class="sp-grid">
          <section class="sp-panel sp-list" :aria-busy="busy">
            <nav aria-label="Registers">
              <template v-for="dt in sections" :key="dt">
                <button v-if="data.readable.includes(dt)" :aria-pressed="record === dt" @click="select(dt)">{{ registers[dt].label }}</button>
              </template>
            </nav>
            <div class="sp-bar">
              <label><Search/><input type="search" v-model="search" :placeholder="hint" :aria-label="hint" maxlength="140" @input="find" @keydown.enter="load()"></label>
              <select :value="filter" :key="record" aria-label="Filter records" @change="select(record, ($event.target as HTMLSelectElement).value)">
                <option value="all">All {{ record === ROLL || record === SIZE ? 'dates' : 'statuses' }}</option>
                <option v-for="(label,key) in choices.filters" :key="key" :value="key">{{ label }}</option>
              </select>
            </div>
            <table v-if="data.rows.length">
              <thead><tr><th>Student</th><th v-for="col in choices.columns" :key="col">{{ col }}</th><th v-if="record !== SIZE">Status</th><th><span class="sr-only">Actions</span></th></tr></thead>
              <tbody>
                <tr v-for="row in data.rows" :key="row.name">
                  <td><a class="sp-name" :href="desk(record,row.name)">
                    <span class="sp-initial"><template v-if="row.student_name">{{ initials(row.student_name) }}</template><CircleUserRound v-else/></span>
                    <span>{{ row.student_name || row.student }}<small>{{ row.name }}</small></span>
                  </a></td>
                  <td v-for="(value,i) in cells(record,row)" :key="i" :data-label="choices.columns[i]">{{ value }}</td>
                  <td v-if="record !== SIZE"><span class="sp-pill" :data-state="state(row,data.today)">{{ state(row,data.today) }}</span></td>
                  <td>
                    <a v-if="data.can_review && row.decision === 'Accepted'" class="sp-order" :href="desk(record,row.name) + '?prepare_order=' + encodeURIComponent(row.name)">Prepare sales order</a>
                    <a v-else :href="desk(record,row.name)" class="sp-open" :aria-label="'Open '+row.name"><ArrowUpRight/></a>
                  </td>
                </tr>
              </tbody>
            </table>
            <div v-else class="sp-message" role="status">
              <Inbox/> {{ search || filter !== 'all' ? 'No matches in this view.' : 'No ' + choices.label.toLowerCase() + ' records yet.' }}
              <button v-if="search || filter !== 'all'" @click="select(record)">Clear filters</button>
              <a v-else-if="data.creatable.includes(record)" :href="desk(record,'new')">New {{ record }}</a>
            </div>
            <footer>
              <span>{{ data.total ? (data.page - 1) * data.size + 1 : 0 }}–{{ Math.min(data.page*data.size,data.total) }} of {{ data.total }}</span>
              <button :disabled="data.page === 1 || busy" aria-label="Previous page" @click="load(data.page-1)"><ChevronLeft/></button>
              <button :disabled="data.page >= pages || busy" aria-label="Next page" @click="load(data.page+1)"><ChevronRight/></button>
            </footer>
          </section>
          <aside class="sp-panel">
            <template v-if="quick.length">
              <h2>Quick actions</h2>
              <a v-for="[dt,label,icon] in quick" :key="dt" :href="desk(dt,'new')"><component :is="icon"/>{{ label }}<Plus/></a>
            </template>
            <h2>Records</h2>
            <a v-for="dt in data.readable" :key="dt" :href="desk(dt)">{{ dt }}<ArrowUpRight/></a>
          </aside>
        </div>
      </template>
    </div>
    <dialog ref="menu" class="sp-panel" @click.self="menu?.close()" aria-label="School workspaces">
      <div>
        <h2>Workspaces<button aria-label="Close" @click="menu?.close()"><X/></button></h2>
        <RouterLink v-for="a in areas" :key="a.href" :to="a.href">{{ a.key }}<ChevronRight/></RouterLink>
        <a href="/desk">Open ERPNext Desk<ArrowUpRight/></a>
        <button @click="logout"><LogOut/>Sign out</button>
      </div>
    </dialog>
    <ToastContainer/><IdleLogout :minutes="auth.user?.idle_minutes || 30"/>
  </main>
</template>
