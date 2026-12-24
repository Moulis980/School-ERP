<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useApi } from '@/composables/useApi'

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
const lowOnly = ref(false)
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
  (!lowOnly.value || row.low) && matches(row.supply_label + ' ' + row.warehouse)))
const requests = computed(() => (data.value?.requests || []).filter(row => {
  if (page.value === 'issue' && !['Approved', 'Partially Approved', 'Issued', 'Partially Returned'].includes(row.status)) return false
  if (page.value === 'movements' && !row.stock_entry) return false
  return matches([row.name, row.requested_by, row.status, row.warehouse].join(' '))
}))
const showRequests = computed(() => ['overview', 'requests', 'issue', 'movements'].includes(page.value))
const showItems = computed(() => ['overview', 'items'].includes(page.value))
const amount = (value: number) => value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
async function refresh() {
  try {
    data.value = await api.get<Summary>('/method/school.api.stationery.get_overview')
  } catch {
    data.value = undefined
  }
}
onMounted(refresh)
watch(page, () => { query.value = ''; lowOnly.value = false; void refresh() })
</script>

<template>
  <main class="mx-auto max-w-7xl space-y-6 p-5 text-slate-900">
    <header class="flex flex-wrap items-center justify-between gap-3">
      <h1 class="text-2xl font-semibold">{{ titles[page] }}</h1>
      <div class="flex items-center gap-4">
        <button class="text-sm font-medium text-teal-800" :disabled="api.loading.value" @click="refresh">Refresh</button>
        <a v-if="data?.can_create" class="rounded-lg bg-teal-800 px-4 py-2 text-sm text-white"
          href="/desk/stationery-request/new-stationery-request">New request</a>
      </div>
    </header>
    <p v-if="api.error.value" role="alert">Unable to load stationery. Check your session and access, then refresh.</p>
    <p v-else-if="!data" role="status">Loading stationery…</p>
    <template v-else>
      <div v-if="page === 'overview'" class="grid grid-cols-2 gap-3 md:grid-cols-4">
        <div v-for="(value, label) in { Requests: data.requests.length, Pending: data.pending,
          'Ready to issue': data.approved, 'Low stock': data.low_stock }" :key="label"
          class="rounded-xl border border-slate-200 bg-white p-4">
          <p class="text-sm text-slate-600">{{ label }}</p>
          <strong class="text-2xl">{{ value ?? '—' }}</strong>
        </div>
      </div>
      <section v-if="page === 'overview' && data.stock_visible">
        <p v-for="(values, company) in data.company_totals" :key="company" class="mb-2 text-sm">
          <b>{{ company }}</b> · Stock value {{ amount(values.stock_value) }} · Net consumption this month
          {{ amount(values.consumption) }} at budget rates, in company currency
        </p>
      </section>
      <p v-if="page === 'scan'">Use an Item barcode on a draft request or return. For counts use the scanner in Stock Reconciliation.</p>
      <p v-if="page === 'import'">Import stationery through ERPNext Item and its Auto re-order rows. Use Stock Reconciliation for opening balances.</p>
      <p v-if="page === 'kits'">Select a Product Bundle for the class and academic year on a request. Enter the student count to calculate quantities.</p>
      <p v-if="page === 'purchases'">Check existing Material Requests and incoming orders. ERPNext uses projected stock for automatic replenishment.</p>
      <p v-if="page === 'audits'">Enter physical counts and review differences in ERPNext Stock Reconciliation before submitting.</p>
      <nav v-if="entries.length" aria-label="Desk actions" class="flex flex-wrap gap-2">
        <a v-for="type in entries" :key="type" :href="desk(type)"
          class="rounded-lg border border-teal-700 bg-white px-4 py-3 text-sm font-medium text-teal-800">Open {{ type }} ↗</a>
      </nav>
      <input v-if="showRequests || showItems" v-model="query" type="search" placeholder="Find by name, status or warehouse"
        aria-label="Search stationery" class="w-full rounded-lg border border-slate-300 bg-white px-4 py-2 md:w-96">
      <section v-if="showRequests" class="overflow-x-auto rounded-xl border bg-white p-4">
        <h2 class="mb-3 font-semibold">Requests</h2>
        <table class="w-full whitespace-nowrap text-left text-sm">
          <thead class="text-slate-500"><tr><th>Request</th><th>Requested by</th><th>Needed by</th><th>Store</th><th>Status</th></tr></thead>
          <tbody><tr v-for="row in requests" :key="row.name" class="border-t">
            <td class="py-3 pr-6"><a class="font-medium text-teal-800 underline" :href="desk('Stationery Request', row.name)">{{ row.name }}</a></td>
            <td class="pr-6">{{ row.requested_by }}</td><td class="pr-6">{{ row.expected_date }}</td>
            <td class="pr-6">{{ row.warehouse }}</td><td>{{ row.status }}</td>
          </tr></tbody>
        </table>
        <p v-if="!requests.length" class="py-4 text-sm">No matching requests.</p>
      </section>
      <section v-if="showItems" class="overflow-x-auto rounded-xl border bg-white p-4">
        <div class="mb-3 flex justify-between">
          <h2 class="font-semibold">Supplies</h2>
          <label v-if="data.stock_visible" class="text-sm"><input v-model="lowOnly" type="checkbox"> Low local stock only</label>
        </div>
        <table class="w-full whitespace-nowrap text-left text-sm">
          <thead class="text-slate-500"><tr><th>Item and warehouse</th><th>Unit</th>
            <template v-if="data.stock_visible"><th>On hand</th><th>Available</th><th>Projected</th><th>Reorder at</th></template>
          </tr></thead>
          <tbody><tr v-for="row in supplies" :key="JSON.stringify([row.name, row.warehouse])" class="border-t">
            <td class="py-3 pr-6"><a v-if="data.read_item" class="text-teal-800 underline" :href="desk('Item', row.name)">{{ row.supply_label }}</a><span v-else>{{ row.supply_label }}</span></td>
            <td class="pr-6">{{ row.uom }}</td>
            <template v-if="data.stock_visible">
              <td>{{ row.on_hand }}</td><td>{{ row.available }}</td><td :class="row.low ? 'font-semibold text-amber-800' : ''">{{ row.projected_qty }} {{ row.low ? ' · Low' : '' }}</td>
              <td>{{ row.reorder_level }}<span v-if="row.check_warehouse !== row.warehouse"> · {{ row.check_warehouse }}</span></td>
            </template>
          </tr></tbody>
        </table>
        <p v-if="!supplies.length" class="py-4 text-sm">No matching supplies.</p>
      </section>
    </template>
  </main>
</template>
