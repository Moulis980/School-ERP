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
    d.fees && { label: 'Collected Today', value: d.fees.collected_today, icon: IndianRupee, color: 'green', href: '/fees/payments' },
    d.fees && { label: 'Pending Dues', value: d.fees.pending_dues, icon: IndianRupee, color: 'red', href: '/fees/defaulters' },
    d.students && { label: 'Active Students', value: d.students.total_active, icon: GraduationCap, color: 'blue', href: '/students' },
    d.transport && { label: 'Bus Seats Filled', value: `${d.transport.seats_filled} / ${d.transport.seats_total}`, icon: Bus, color: 'indigo', href: '/transport/buses' },
    d.staff && { label: 'Total Staff', value: d.staff.total, icon: Users, color: 'purple', href: '/hr/staff' },
    d.stationery && { label: 'Low Stock Items', value: d.stationery.low_stock_count, icon: AlertTriangle, color: 'amber', href: '/stationery/items?stock=low' },
  ].filter(Boolean)
})

const quickActions = [
  { label: 'Add Student', icon: Plus, href: '/students/new', perm: 'students.manage' },
  { label: 'Collect Fee', icon: HandCoins, href: '/fees/collect', perm: 'fees.collect' },
  { label: 'Mark Attendance', icon: ClipboardCheck, href: '/attendance/mark', perm: 'attendance.manage' },
  { label: 'Stationery Request', icon: PencilRuler, href: '/stationery/requests', perm: 'stationery.request' },
  { label: 'Uniform Order', icon: Shirt, href: '/uniforms/orders/new', perm: 'uniforms.orders' },
  { label: 'Issue Book', icon: BookOpen, href: '/library/issue', perm: 'library.circulate' },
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
      <div class="flex gap-2">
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
      
      <StatStrip 
        :items="[
          { label: 'Stationery Stock Value', value: dashboardData?.stationery?.stock_value || '₹0', hint: `${dashboardData?.stationery?.total_items || 0} items`, href: '/stationery/items' },
          { label: 'Low Stock Alerts', value: dashboardData?.stationery?.low_stock_count || 0, hint: `${dashboardData?.stationery?.pending_requests || 0} pending requests`, href: '/stationery/items?stock=low' },
          { label: 'Uniform Orders', value: dashboardData?.uniforms?.open_orders || 0, hint: `${dashboardData?.uniforms?.ready_for_pickup || 0} ready for pickup`, href: '/uniforms/orders' },
          { label: 'Transport Alerts', value: (dashboardData?.transport?.docs_expiring || 0) + (dashboardData?.transport?.buses_due_service || 0), hint: 'Documents & maintenance', href: '/transport/documents' },
          { label: 'Library Overdue', value: dashboardData?.library?.overdue || 0, hint: 'Books overdue', href: '/library/loans?tab=overdue' },
          { label: 'Hostel Alerts', value: dashboardData?.hostel?.overdue_outpasses || 0, hint: 'Overdue outpasses', href: '/hostel/outpasses' },
        ]" 
      />
    </div>
  </div>
</template>

<style>
.btn-primary {
  @apply flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-primary-600 hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed rounded-lg transition-colors;
}
</style>