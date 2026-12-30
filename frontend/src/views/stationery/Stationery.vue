<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useApi } from '@/composables/useApi'

import { ArrowUpRight, Boxes, ClipboardList, Clock, CircleCheck, Plus, RefreshCw, Search, TriangleAlert, PackageOpen, Store } from 'lucide-vue-next'
import Banner from '@/components/principal/Banner.vue'
import Status from '@/components/principal/Status.vue'

interface Supply {
  name: string
  supply_label: string
  uom: string
  warehouse: string
  available?: number
  projected_qty?: number
  check_warehouse?: string
  on_hand?: number
  low?: boolean
  reorder_level: number
}
interface RequestRow {
  name: string
  requested_by: string
  status: string
  expected_date: string
  warehouse: string
  stock_entry?: string
}
interface Summary {
  supplies: Supply[]
  requests: RequestRow[]
  pending: number
  approved: number
  low_stock: number | null
  company_totals: Record<string, { stock_value: number; consumption: number }>
  read_item: boolean
  read_bundle: boolean
  stock_visible: boolean
  staff: boolean
  store: boolean
  can_create: boolean
}
const route = useRoute()
const api = useApi()
const data = ref<Summary>()
const query = ref('')
const lowOnly = ref(route.query.stock === 'low')
const status = ref(String(route.query.status || ''))
const pending = ref(true)
const failed = ref(false)
const page = computed(() => route.path.split('/')[2] || 'overview')
const titles: Record<string, string> = {
  overview: 'School stationery', requests: 'Requests', items: 'Items & stock', issue: 'Issue and return',
  purchases: 'Purchasing', suppliers: 'Suppliers', kits: 'Class kits', budgets: 'Annual budgets',
  audits: 'Stock audits', movements: 'Stock movements', scan: 'Scan supplies', import: 'Import stock',
}
const destinations: Record<string, string[]> = {
  purchases: ['Material Request', 'Purchase Order', 'Purchase Receipt', 'Purchase Invoice'],
  suppliers: ['Supplier'], kits: ['Product Bundle'], budgets: ['Stationery Budget'],
  audits: ['Stock Reconciliation'], movements: ['Stock Entry', 'Stationery Return'],
  scan: ['Stationery Request', 'Stationery Return', 'Stock Reconciliation'], import: ['Data Import', 'Stock Reconciliation'],
  issue: ['Stationery Return', 'Stock Entry'],
}
const entries = computed(() => {
  if (page.value === 'kits' && !data.value?.read_bundle) return ['Stationery Request']
  if (page.value === 'items' && data.value?.read_item) return ['Item']
  return destinations[page.value] || []
})
const desk = (type: string, name?: string) => '/desk/' + type.toLowerCase().replaceAll(' ', '-') +
  (name ? '/' + encodeURIComponent(name) : '')
const matches = (text: string) => text.toLowerCase().includes(query.value.trim().toLowerCase())
const supplies = computed(() => (data.value?.supplies || []).filter(row =>
  (!data.value?.stock_visible || !lowOnly.value || row.low) && matches(row.supply_label + ' ' + row.warehouse)))
const ready = ['Approved','Partially Approved']
const requests = computed(() => (data.value?.requests || []).filter(row => {
  if (page.value === 'issue' && !['Approved', 'Partially Approved', 'Issued', 'Partially Returned'].includes(row.status)) return false
  if (page.value === 'movements' && !row.stock_entry) return false
  if (status.value === 'ready' ? !ready.includes(row.status) : status.value && status.value !== row.status) return false
  return matches([row.name, row.requested_by, row.status, row.warehouse].join(' '))
}))
const showRequests = computed(() => ['overview', 'requests', 'issue', 'movements'].includes(page.value))
const showItems = computed(() => ['overview', 'items'].includes(page.value))
const amount = (value: number) => value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const hints:Record<string,string> = {
  overview:'Track requests, issue supplies and check stock across stores.',
  requests:'Follow each request from approval through issue and return.',
  items:'Find supplies by item name or warehouse.',
  issue:'Open an approved request to issue supplies. Record returns against issued stock.',
  purchases:'Check existing material requests and incoming orders before ordering more stock.',
  suppliers:'Review supplier details and purchasing contacts in ERPNext.',
  kits:'Choose a Product Bundle, class and academic year on a request. Enter the student count to calculate quantities.',
  budgets:'Review yearly spending limits before approving requests.',
  audits:'Enter physical counts and review differences before submitting a reconciliation.',
  movements:'Trace each issue to a stock entry and review returns.',
  scan:'Scan an item barcode on a draft request or return. Use Stock Reconciliation for counts.',
  import:'Import items with their auto reorder rows, then enter opening balances in Stock Reconciliation.'
}
const descriptions:Record<string,string> = {
  'Material Request':'Review demand and reorder suggestions', 'Purchase Order':'Check orders placed with suppliers',
  'Purchase Receipt':'Confirm deliveries to the store', 'Purchase Invoice':'Review bills and payment status',
  'Supplier':'Open the supplier directory', 'Stationery Budget':'Review limits by year and department',
  'Item':'Review item codes, units and reorder levels', 'Product Bundle':'Review kit contents and quantities',
  'Stationery Return':'Record supplies coming back to the store', 'Stock Entry':'Check inventory transactions',
  'Stationery Request':'Open requests for school supplies', 'Stock Reconciliation':'Compare physical and recorded quantities',
  'Data Import':'Upload items from a spreadsheet'
}
const statuses = computed(() => [...new Set([...(data.value?.requests || []).map(r => r.status), 'Pending'])])
const metrics = computed(() => {
  const d = data.value
  if (!d) return []
  return [
    {label:'Requests', value:d.requests.length, icon:ClipboardList,tone:'blue',href:'/stationery/requests'},
    {label:'Pending', value:d.pending, icon:Clock,tone:'gold',href:'/stationery/requests?status=Pending'},
    {label:'Ready to issue',value:d.approved, icon:CircleCheck,tone:'accent',href:'/stationery/requests?status=ready'},
    d.stock_visible ? {label:'Low stock',value:d.low_stock, icon:TriangleAlert,tone:'red',href:'/stationery/items?stock=low'}
      : {label:'Supply listings',value:d.supplies.length,icon:Boxes,tone:'violet',href:'/stationery/items'}
  ]
})
let serial = 0
async function refresh() {
  const id = ++serial
  pending.value = true
  failed.value = false
  try {
    const result = await api.get<Summary>('/method/school.api.stationery.get_overview')
    if (id === serial) data.value = result
  } catch {
    if (id === serial) { data.value = undefined; failed.value = true }
  } finally {
    if (id === serial) pending.value = false
  }
}
onMounted(refresh)
watch(() => route.fullPath, () => {
  query.value = ''
  status.value = String(route.query.status || '')
  lowOnly.value = route.query.stock === 'low'
  void refresh()
})
</script>
<template>
  <div class="pc-stack">
    <Banner :plain="page !== 'overview'" :title="titles[page]" :subtitle="hints[page]" stationery>
      <div class="pc-line">
        <a v-if="data?.can_create" class="pc-action" href="/desk/stationery-request/new-stationery-request"><Plus/>New request</a>
        <button class="pc-btn" :disabled="pending" @click="refresh"><RefreshCw :class="{'animate-spin':pending}"/>Refresh</button>
      </div>
    </Banner>
    <p v-if="failed" role="alert" class="pc-error">Unable to load stationery. Check your access and refresh.</p>
    <p v-else-if="!data" role="status">Loading stationery…</p>
    <template v-else>
      <div v-if="page === 'overview'" class="pc-kpis">
        <RouterLink v-for="m in metrics" :key="m.label" :to="m.href" class="pc-tile">
          <span class="pc-icon" :style="{color:'var(--'+m.tone+')'}"><component :is="m.icon"/></span>
          <div><small>{{ m.label }}</small><b>{{ m.value }}</b></div><ArrowUpRight/>
        </RouterLink>
      </div>
      <nav v-if="entries.length" class="pc-grid" aria-label="Desk actions">
        <a v-for="type in entries" :key="type" class="pc-tile" :href="desk(type)">
          <span class="pc-icon" style="color:var(--accent)"><Store/></span>
          <div><strong>{{ type }}</strong><small>{{ descriptions[type] }}</small></div><ArrowUpRight/>
        </a>
      </nav>
      <div v-if="showRequests || showItems" class="pc-line">
        <label class="pc-search"><Search/><input v-model="query" type="search" placeholder="Search by name, status or store" aria-label="Search stationery"></label>
        <select v-if="showRequests" class="pc-select" v-model="status" aria-label="Request status">
          <option value="">All request statuses</option><option value="ready">Ready to issue</option>
          <option v-for="s in statuses" :key="s" :value="s">{{ s }}</option>
        </select>
        <button class="pc-link" v-if="query || status || lowOnly" @click="query=''; status=''; lowOnly=false">Clear filters</button>
      </div>
      <section v-if="showRequests" class="pc-panel">
        <header class="pc-panel-head">
          <h2>Requests <span class="pc-note">({{ requests.length }})</span></h2>
          <RouterLink v-if="page === 'overview'" class="pc-line pc-link" to="/stationery/requests">View requests<ArrowUpRight/></RouterLink>
        </header>
        <div v-if="requests.length" class="pc-scroll">
          <table class="pc-table">
            <thead><tr><th>Request</th><th>Requested by</th><th>Needed by</th><th>Store</th><th>Status</th><th v-if="page==='movements'">Stock entry</th></tr></thead>
            <tbody><tr v-for="r in requests" :key="r.name">
              <td><a :href="desk('Stationery Request', r.name)">{{ r.name }}</a></td>
              <td>{{ r.requested_by }}</td><td>{{ r.expected_date || '—' }}</td><td>{{ r.warehouse || '—' }}</td>
              <td><Status :value="r.status"/></td><td v-if="page==='movements'"><a :href="desk('Stock Entry',r.stock_entry)">{{ r.stock_entry }}</a></td>
            </tr></tbody>
          </table>
        </div>
        <div v-else class="pc-empty"><ClipboardList/><strong>{{ query || status ? 'No matching requests' : 'No requests to show' }}</strong>
          <small>{{ query || status ? 'Try another name or status.' : page==='issue' ? 'Approved and issued requests appear here.' : 'Requests you can access will appear here.' }}</small>
        </div>
      </section>
      <section v-if="showItems" class="pc-panel">
        <header class="pc-panel-head">
          <h2>Supplies <span class="pc-note">({{ supplies.length }})</span></h2>
          <label v-if="data.stock_visible" class="pc-line"><input v-model="lowOnly" type="checkbox">Low local stock only</label>
        </header>
        <div v-if="supplies.length" class="pc-scroll">
          <table class="pc-table">
            <thead><tr><th>Item and warehouse</th><th>Unit</th>
              <template v-if="data.stock_visible"><th>On hand</th><th>Available</th><th>Projected</th><th>Reorder at</th></template>
            </tr></thead>
            <tbody><tr v-for="r in supplies" :key="JSON.stringify([r.name,r.warehouse])">
              <td><a v-if="data.read_item" :href="desk('Item',r.name)">{{ r.supply_label }}</a><span v-else>{{ r.supply_label }}</span>
                <small v-if="!r.supply_label.includes(r.warehouse)">{{ r.warehouse }}</small></td>
              <td>{{ r.uom }}</td>
              <template v-if="data.stock_visible">
                <td>{{ r.on_hand }}</td><td>{{ r.available }}</td><td>{{ r.projected_qty }} <Status v-if="r.low" value="Low"/></td>
                <td>{{ r.reorder_level }}<small v-if="r.check_warehouse !== r.warehouse">{{ r.check_warehouse }}</small></td>
              </template>
            </tr></tbody>
          </table>
        </div>
        <div v-else class="pc-empty"><PackageOpen/><strong>{{ query || lowOnly ? 'No matching supplies' : 'No supplies to show' }}</strong>
          <small>{{ query || lowOnly ? 'Clear the filters to see all available items.' : 'Items available to your account will appear here.' }}</small>
        </div>
      </section>
      <template v-if="page==='overview' && data.stock_visible">
        <section v-for="(values, company) in data.company_totals" :key="company" class="pc-panel">
          <div class="pc-panel-head">
            <div><h2>{{ company }}</h2><small>Budget rates in company currency</small></div>
            <div><small>Stock value</small><strong>{{ amount(values.stock_value) }}</strong></div>
            <div><small>Net consumption this month</small><strong>{{ amount(values.consumption) }}</strong></div>
          </div>
        </section>
      </template>
    </template>
  </div>
</template>
<style scoped>
.pc-note { display:inline }
.pc-search { flex:0 1 360px }
input[type=checkbox] { accent-color:var(--accent); height:16px; width:16px }
</style>
