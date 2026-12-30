<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { useApi } from '@/composables/useApi'
import Banner from '@/components/principal/Banner.vue'
import { Plus, HandCoins, GraduationCap, Users, ClipboardCheck, Bus, PencilRuler, Shirt, BookOpen,
  RefreshCw, ArrowUpRight, Wallet, FileText, CircleCheck, CircleAlert, Clock, UserPlus } from 'lucide-vue-next'

interface Overview {
  students: {total_active:number; new_admissions_this_month:number; class_distribution:{class_name:string; section_name:string; count:number}[]}
  attendance: {attendance_percentage_today:number; present_today:number; absent_today:number; late_today:number; leave_today:number; half_day_today:number; unmarked_sections:number}
  transport: {seats_filled:number; seats_total:number}
  fees?: {collected_today:number; pending_dues:number}
  stationery?: {low_stock_count:number}
  staff?: {total:number}
  campus: Record<string,number>
}
type Item = {level:string; label:string; detail?:string; value:string | number; href:string}
const auth = useAuthStore()
const api = useApi()
const data = ref<Overview>()
const items = ref<Item[]>([])
const loading = ref(true)
const failed = ref(false)
const alertsFailed = ref(false)
async function load() {
  loading.value = true
  const [overview, alerts] = await Promise.allSettled([
    api.call<Overview>('school.api.dashboard.get_dashboard_data', {}),
    api.call<Item[]>('school.api.dashboard.get_needs_attention', {})
  ])
  failed.value = overview.status === 'rejected'
  alertsFailed.value = alerts.status === 'rejected'
  data.value = overview.status === 'fulfilled' ? overview.value : undefined
  items.value = alerts.status === 'fulfilled' ? alerts.value : []
  loading.value = false
}
onMounted(load)
const number = (n:number) => n.toLocaleString(undefined,{maximumFractionDigits:2})
const stats = computed(() => {
  const d = data.value
  if (!d) return []
  const cards = [
    {label:'Active students',value:number(d.students.total_active),icon:GraduationCap,tone:'blue', to:'/students'},
    {label:'New this month',value:number(d.students.new_admissions_this_month),icon:UserPlus,tone:'accent', to:'/students'},
    {label:'Bus seats filled',value:d.transport.seats_filled + ' / ' + d.transport.seats_total,icon:Bus,tone:'violet', to:'/transport'},
    {label:'Unmarked sections',value:number(d.attendance.unmarked_sections),icon:ClipboardCheck,tone:'gold', to:'/attendance'}
  ]
  return cards.filter(c => auth.hasPermission(c.to.slice(1)+'.view'))
})
const campus = computed(() => {
  const d = data.value
  if (!d) return []
  return [
    {label:'Pending applications',value:d.campus.pending_applications, to:'/office'},
    {label:'Transport documents expiring in 30 days',value:d.campus.transport_expiry, to:'/transport?record=Transport%20Document'},
    {label:'Pending uniform requests',value:d.campus.pending_uniforms, to:'/uniforms'},
    {label:'Overdue library loans',value:d.campus.overdue_books, to:'/library'},
    {label:'Late hostel returns',value:d.campus.late_returns, to:'/hostel?record=Hostel%20Outpass'},
    {label:'Active staff',value:d.staff?.total, to:'/hr'},
    {label:'Low stock items',value:d.stationery?.low_stock_count, to:'/stationery/items?stock=low'}
  ].filter(c => c.value != null && auth.hasPermission(c.to.slice(1).split('/')[0].split('?')[0]+'.view'))
})
const shortcuts = computed(() => [
  {label:'Add student',icon:Plus,to:'/students/new',perm:'students.manage'},
  {label:'Student fees',icon:HandCoins,to:'/fees',perm:'fees.view'},
  {label:'Mark attendance',icon:ClipboardCheck,to:'/attendance/mark',perm:'attendance.manage'},
  {label:'Stationery requests',icon:PencilRuler,to:'/stationery/requests',perm:'stationery.request'},
  {label:'Uniform requests',icon:Shirt,to:'/uniforms',perm:'uniforms.view'},
  {label:'Library loans',icon:BookOpen,to:'/library',perm:'library.view'}
].filter(c => auth.hasPermission(c.perm)))
const counts = computed(() => {
  const a = data.value?.attendance
  return a ? [
    ['Present',a.present_today,'accent'], ['Absent',a.absent_today,'red'], ['Late',a.late_today,'gold'],
    ['On leave',a.leave_today,'blue'], ['Half day',a.half_day_today,'violet']
  ] : []
})
const classes = computed(() => {
  const rows = data.value?.students.class_distribution || []
  const max = Math.max(1,...rows.map(r => r.count))
  return rows.map(r => ({label:[r.class_name,r.section_name].filter(Boolean).join(' · '), count:r.count, width:100*r.count/max+'%'}))
})
</script>
<template>
  <div class="pc-stack">
    <Banner :title="'Welcome, ' + (auth.user?.full_name?.split(' ')[0] || 'Principal')" subtitle="Here’s what’s happening at school today.">
      <RouterLink v-if="auth.hasPermission('reports.view')" class="pc-action" to="/reports"><FileText/>View reports</RouterLink>
      <button class="pc-btn" :disabled="loading" @click="load"><RefreshCw :class="{'animate-spin':loading}"/>Refresh</button>
    </Banner>
    <p v-if="loading" role="status">Updating school overview…</p>
    <p v-else-if="failed" role="alert" class="pc-error">School figures are unavailable. Refresh to try again.</p>
    <div class="pc-kpis" v-if="stats.length">
      <RouterLink v-for="s in stats" :key="s.label" class="pc-tile" :to="s.to">
        <span class="pc-icon" :style="{color:'var(--'+s.tone+')'}"><component :is="s.icon"/></span>
        <div><small>{{ s.label }}</small><b>{{ s.value }}</b></div>
      </RouterLink>
    </div>
    <div class="overview">
      <div class="pc-stack">
        <section v-if="data && auth.hasPermission('attendance.view')" class="pc-panel">
          <header class="pc-panel-head"><h2>Today’s attendance</h2><RouterLink to="/attendance" class="pc-line pc-link">View details <ArrowUpRight/></RouterLink></header>
          <div class="attendance">
            <div class="attendance-ring" :style="{'--rate': Math.min(100,data.attendance.attendance_percentage_today)+'%'}">
              <div><strong>{{ data.attendance.attendance_percentage_today }}%</strong><small>Attendance</small></div>
            </div>
            <div class="legend">
              <div v-for="[label,n,tone] in counts" :key="label" class="pc-line">
                <i :style="{background:'var(--'+tone+')'}"/>{{ label }}<b>{{ n }}</b>
              </div>
            </div>
          </div>
        </section>
        <section v-if="data?.fees && auth.hasPermission('fees.view')" class="pc-panel">
          <header class="pc-panel-head"><h2>Fee summary</h2><Wallet/></header>
          <div class="money">
            <RouterLink to="/fees?record=Payment%20Entry"><small>Collected today</small>{{ number(data.fees.collected_today) }}</RouterLink>
            <a href="/desk/query-report/Outstanding%20Fee%20Report"><small>Pending dues</small>{{ number(data.fees.pending_dues) }}</a>
          </div>
        </section>
        <section class="pc-panel" v-if="classes.length">
          <header class="pc-panel-head"><h2>Students by class</h2><Users/></header>
          <div class="listing">
            <div class="class-row" v-for="(c,i) in classes" :key="i">{{ c.label }}<div><i :style="{width:c.width}"/></div><b>{{ c.count }}</b></div>
          </div>
        </section>
      </div>
      <div class="pc-stack">
        <section class="pc-panel" v-if="!loading">
          <header class="pc-panel-head"><h2>Needs attention</h2><span v-if="!alertsFailed" class="count">{{ items.length }}</span></header>
          <p v-if="alertsFailed" role="alert" class="pc-error">Couldn’t load alerts. Try refreshing.</p>
          <div v-else-if="!items.length" class="pc-empty"><CircleCheck/>No outstanding alerts.</div>
          <div v-else class="listing">
            <a v-for="(item,i) in items" :key="i" :href="item.href" class="pc-line alert-row">
              <span class="pc-icon" :style="{ color: item.level==='red' ? 'var(--red)' : 'var(--gold)' }"><CircleAlert v-if="item.level==='red'"/><Clock v-else/></span>
              <div><strong>{{ item.label }}</strong><small>{{ item.detail }}</small></div>
              <span>{{ item.value }}</span><ArrowUpRight/>
            </a>
          </div>
        </section>
        <section v-if="shortcuts.length" class="pc-panel">
          <header class="pc-panel-head"><h2>Quick actions</h2></header>
          <div class="shortcuts">
            <RouterLink class="pc-line" v-for="s in shortcuts" :key="s.to" :to="s.to"><component :is="s.icon"/>{{ s.label }}</RouterLink>
          </div>
        </section>
        <section v-if="campus.length" class="pc-panel">
          <header class="pc-panel-head"><h2>Campus overview</h2></header>
          <div class="listing"><RouterLink v-for="c in campus" :key="c.to" class="pc-line alert-row" :to="c.to">{{ c.label }}<b>{{ c.value }}</b><ArrowUpRight/></RouterLink></div>
        </section>
      </div>
    </div>
  </div>
</template>
<style scoped>
.overview { display:grid; gap:20px; grid-template-columns:minmax(0,1.15fr) minmax(0,1fr); align-items:start }
.attendance { display:flex; align-items:center; justify-content:space-evenly; gap:28px; padding:8px 30px 29px }
.attendance-ring { width:min(44%,187px); aspect-ratio:1; border-radius:50%; display:grid; place-items:center; background:conic-gradient(var(--accent) var(--rate),var(--line) 0) }
.attendance-ring div { background:var(--paper); width:84%; height:84%; border-radius:50%; display:flex; flex-direction:column; align-items:center; justify-content:center }
.attendance-ring strong { font-size:clamp(19px,2.2vw,32px); letter-spacing:-1px }
.legend { width:44%; color:var(--muted) }
.legend .pc-line { padding:6px 0 }
.legend i { width:10px; height:10px; border-radius:50% }
.legend b,.alert-row b,.alert-row>span:last-of-type { margin-left:auto; color:var(--ink) }
.money,.shortcuts { display:grid; grid-template-columns:1fr 1fr; padding:0 22px 20px; gap:10px }
.money a { font-size:23px; font-weight:650; overflow-wrap:anywhere }
.money a:last-child { color:var(--red) }
.listing { max-height:249px; overflow:auto; padding:0 22px 10px }
.class-row { display:grid; grid-template-columns:minmax(82px,1fr) 2fr 38px; gap:12px; align-items:center; padding:10px 0; font-size:13px }
.class-row div,.class-row i { height:11px; border-radius:6px; background:var(--soft); display:block }
.class-row i { background:var(--blue) }
.class-row b { text-align:right }
.count { background:var(--soft); font-weight:650; border-radius:8px; padding:3px 9px }
.pc .alert-row { color:var(--ink); border-top:1px solid var(--line); padding:14px 0; font-size:13px; flex-wrap:nowrap; overflow-wrap:anywhere }
.alert-row>span:last-of-type { font-size:12px; white-space:nowrap }
.alert-row svg { color:var(--muted) }
.pc .alert-row .pc-icon { width:36px; height:36px; border-radius:11px }
.pc .alert-row .pc-icon svg { width:18px; color:inherit }
.pc .shortcuts a { background:var(--soft); color:var(--ink); border-radius:10px; padding:13px 12px; font-weight:550; font-size:13px; flex-wrap:nowrap }
.pc .shortcuts svg,.pc .alert-row:hover { color:var(--accent) }
.pc .shortcuts a:hover { background:var(--mint) }
@media(max-width:900px) { .overview { grid-template-columns:minmax(0,1fr) } }
@media(max-width:550px) {
  .attendance { padding:2px 15px 22px; gap:14px }
  .legend { width:50%; font-size:13px }
  .attendance-ring small { font-size:11px }
  .money,.shortcuts,.listing { padding-inline:15px }
  .pc .shortcuts a { padding:10px 9px; font-size:12px }
}
</style>
