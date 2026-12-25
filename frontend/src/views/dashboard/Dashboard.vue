<script setup lang="ts">
import { onMounted, ref, computed } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { useUIStore } from '@/stores/ui'
import { useApi } from '@/composables/useApi'
import StatCard from '@/components/ui/StatCard.vue'
import StatStrip from '@/components/ui/StatStrip.vue'
import NeedsAttention from '@/components/dashboard/NeedsAttention.vue'
import { Plus, HandCoins, GraduationCap, Users, ClipboardCheck, IndianRupee, Bus, AlertTriangle, PencilRuler, Shirt, BookOpen, BedDouble, Boxes } from 'lucide-vue-next'

const authStore = useAuthStore()
const uiStore = useUIStore()
const api = useApi()

type NeedsAttentionItem = {
  level: 'red' | 'amber' | 'blue'
  label: string
  detail?: string
  value: string | number
  href: string
}

const loading = ref(true)
const dashboardData = ref<any>(null)
const attentionItems = ref<NeedsAttentionItem[]>([])

async function fetchDashboard() {
  try {
    loading.value = true
    const [data, attention] = await Promise.all([
      api.call('school.api.dashboard.get_dashboard_data', {}),
      api.call('school.api.dashboard.get_needs_attention', {}),
    ])
    dashboardData.value = data
    attentionItems.value = (attention as NeedsAttentionItem[]) || []
  } catch (err) {
    console.error('Failed to fetch dashboard:', err)
    uiStore.showError('Failed to load dashboard data')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchDashboard()
})

const stats = computed(() => {
  if (!dashboardData.value) return []
  const d = dashboardData.value
  return [
    d.fees && { label: 'Collected Today', value: d.fees.collected_today, icon: IndianRupee, color: 'green', href: '/school/fees?record=Payment%20Entry' },
    d.fees && { label: 'Pending Dues', value: d.fees.pending_dues, icon: IndianRupee, color: 'red', href: '/desk/query-report/Outstanding%20Fee%20Report' },
    d.students && { label: 'Active Students', value: d.students.total_active, icon: GraduationCap, color: 'blue', href: '/school/students' },
    d.transport && { label: 'Bus Seats Filled', value: `${d.transport.seats_filled} / ${d.transport.seats_total}`, icon: Bus, color: 'indigo', href: '/school/transport' },
    d.staff && { label: 'Total Staff', value: d.staff.total, icon: Users, color: 'purple', href: '/school/hr' },
    d.stationery && { label: 'Low Stock Items', value: d.stationery.low_stock_count, icon: AlertTriangle, color: 'amber', href: '/school/stationery/items?stock=low' },
  ].filter(Boolean)
})

const campusStats = computed(() => {
  const data = dashboardData.value?.campus || {}
  return [
    { label: 'Admissions', value: data.pending_applications, hint: 'Awaiting review', href: '/school/office' },
    { label: 'Uniform requests', value: data.pending_uniforms, hint: 'Awaiting review', href: '/school/uniforms' },
    { label: 'Transport documents', value: data.transport_expiry, hint: 'Expiring within 30 days', href: '/school/transport?record=Transport%20Document' },
    { label: 'Library loans', value: data.overdue_books, hint: 'Past due', href: '/desk/query-report/School%20Overdue%20Books' },
    { label: 'Hostel returns', value: data.late_returns, hint: 'Overdue outpasses', href: '/school/hostel?record=Hostel%20Outpass' },
  ].filter(item => item.value != null)
})

const quickActions = [
  { label: 'Add Student', icon: Plus, href: '/school/students/new', perm: 'students.manage' },
  { label: 'Student fees', icon: HandCoins, href: '/school/fees', perm: 'fees.view' },
  { label: 'Mark Attendance', icon: ClipboardCheck, href: '/school/attendance/mark', perm: 'attendance.manage' },
  { label: 'Stationery Request', icon: PencilRuler, href: '/school/stationery/requests', perm: 'stationery.request' },
  { label: 'Uniform requests', icon: Shirt, href: '/school/uniforms', perm: 'uniforms.view' },
  { label: 'Library loans', icon: BookOpen, href: '/school/library', perm: 'library.view' },
]

const permittedQuickActions = computed(() => {
  return quickActions.filter(qa => authStore.hasPermission(qa.perm))
})
</script>

<template>
  <div class="space-y-6">
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold text-ink dark:text-white">Dashboard</h1>
        <p class="text-sm text-muted mt-1">School status overview</p>
      </div>
      <div class="flex flex-wrap gap-2">
        <a v-for="qa in permittedQuickActions" :key="qa.label" :href="qa.href" class="btn-primary flex items-center gap-2">
          <component :is="qa.icon" class="w-4 h-4" />
          {{ qa.label }}
        </a>
      </div>
    </div>
    
    <div v-if="loading" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
      <div v-for="i in 6" :key="i" class="animate-pulse">
        <div class="h-24 bg-surface-2 rounded-xl" />
      </div>
    </div>
    
    <div v-else class="space-y-6">
      <NeedsAttention :items="attentionItems" />
      
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
        <StatCard 
          v-for="stat in stats" 
          :key="stat.label"
          :label="stat.label"
          :value="stat.value"
          :icon="stat.icon"
          :color="stat.color"
          :href="stat.href"
        />
      </div>
      
      <StatStrip v-if="campusStats.length" :items="campusStats" />
    </div>
  </div>
</template>

<style>
.btn-primary {
  @apply flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-primary-600 hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed rounded-lg transition-colors;
}
</style>