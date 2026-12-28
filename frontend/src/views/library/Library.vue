<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowUpRight, BookCheck, BookMarked, BookOpen, CalendarClock, CalendarDays, ChartNoAxesColumn,
  Check, ChevronLeft, ChevronRight, CircleAlert, ClipboardList, ClockAlert, Copy, ExternalLink,
  Grid2x2, LibraryBig, LogOut, Menu, Moon, Plus, RefreshCw, Search, Settings, SlidersHorizontal,
  Sun, Undo2, X,
} from 'lucide-vue-next'
import { useAuthStore } from '@/stores/auth'
import { useThemeStore } from '@/stores/theme'
import { NAV } from '@/components/layout/nav'
import ToastContainer from '@/components/feedback/ToastContainer.vue'
import IdleLogout from '@/components/layout/IdleLogout.vue'
import { BOOK, COPY, LOAN, kinds, titles, dateText, deskPath, filters, hints, newLabels, useLibrary, type Kind } from './desk'
import BookShelf from './BookShelf.vue'
import Records from './Records.vue'
import './library.css'

const auth = useAuthStore()
const theme = useThemeStore()
const route = useRoute()
const router = useRouter()
const { kind, data, term, status, busy, error, load, search, select } = useLibrary()
const panel = ref<HTMLElement>()
const finder = ref<HTMLInputElement>()
const mobileNav = ref<HTMLDialogElement>()
const launcher = ref<HTMLDialogElement>()
const notice = ref('')
const confirmationMessage = ref<HTMLElement>()
const viewingLoans = computed(() => kind.value === LOAN)
const canCreate = computed(() => data.value?.creatable.includes(kind.value))
const initials = computed(() => auth.user?.full_name.split(/\s+/).slice(0, 2).map(n => n[0]).join('').toUpperCase())
const role = computed(() => ['Librarian','School Administrator','Principal'].find(r => auth.hasRole(r)))
const otherAreas = computed(() => NAV.filter(link => link.href !== '/library' && auth.hasPermission(link.perm)))
const pages = computed(() => Math.max(1, Math.ceil((data.value?.total || 0) / (data.value?.size || 1))))
const metrics = [
  { label: 'Available copies', key: 'available', kind: COPY, icon: BookCheck, tone: 'teal' },
  { label: 'On loan', key: 'active', kind: LOAN, icon: BookOpen, tone: 'blue' },
  { label: 'Due today', key: 'today', kind: LOAN, icon: CalendarClock, tone: 'amber' },
  { label: 'Overdue', key: 'overdue', kind: LOAN, icon: ClockAlert, tone: 'red' },
] as const
const navIcons = { [LOAN]: ClipboardList, [BOOK]: LibraryBig, [COPY]: Copy }
const descriptions = {
  [LOAN]: 'Manage borrowing, renewals and returns.',
  [BOOK]: 'Browse titles and authors in your collection.',
  [COPY]: 'Check availability and find a copy on the shelf.',
}

function navigate(record: Kind, filter = 'all') {
  mobileNav.value?.close()
  notice.value = ''
  select(record, filter)
}
async function returnBooks() {
  await select(LOAN, 'active')
  await nextTick()
  panel.value?.scrollIntoView({ block: 'nearest' })
  finder.value?.focus({ preventScroll: true })
}
function turn(page: number) {
  load(page)
  panel.value?.scrollIntoView({ block: 'start' })
}
function refresh() {
  if (!busy.value) load(data.value?.page)
}
function updated(message: string) {
  notice.value = message
  refresh()
  nextTick(() => confirmationMessage.value?.scrollIntoView({ block: 'nearest' }))
}
async function signOut() {
  await auth.logout()
  await router.replace({ name: 'login' })
}
const previousTitle = document.title
watch(kind, (value) => { document.title = titles[value] + ' · Library · School ERP' }, { immediate: true })
watch(() => auth.isAuthenticated, signedIn => { if (!signedIn) router.replace({ name: 'login' }) })
watch(() => route.fullPath, () => { notice.value = ''; launcher.value?.close(); mobileNav.value?.close() })
onMounted(() => window.addEventListener('pageshow', refresh))
onUnmounted(() => {
  document.title = previousTitle
  window.removeEventListener('pageshow', refresh)
})
</script>

<template>
  <div class="lib-shell min-h-screen">
    <aside class="fixed inset-y-0 left-0 hidden w-[234px] border-r lg:block">
      <div id="library-side" class="h-full"/>
    </aside>
    <dialog ref="mobileNav" class="lib-drawer" aria-label="Library navigation" @click.self="mobileNav?.close()">
      <div id="library-drawer" class="h-full"/>
    </dialog>
    <template v-for="target in ['#library-side', '#library-drawer']" :key="target">
      <Teleport :to="target" defer>
        <div class="lib-surface flex h-full flex-col">
          <div class="flex h-[68px] shrink-0 items-center gap-3 border-b px-6">
            <span class="lib-logo"><BookOpen :size="23" stroke-width="2.2"/></span>
            <span class="text-[19px] font-bold tracking-[-.04em]">School ERP</span>
            <button class="lib-icon ml-auto lg:!hidden" aria-label="Close menu" @click="mobileNav?.close()"><X/></button>
          </div>
          <nav class="flex-1 overflow-y-auto px-4 py-7" aria-label="Library">
            <p class="lib-group">Library</p>
            <button v-for="item in kinds.filter(k => data?.readable.includes(k) || k === LOAN)" :key="item"
              class="lib-nav" :aria-current="kind === item ? 'page' : undefined" @click="navigate(item)">
              <component :is="navIcons[item]"/>{{ titles[item] }}
            </button>
            <p class="lib-group mt-8">Shortcuts</p>
            <a v-if="data?.overdue_report" class="lib-nav" href="/desk/query-report/School%20Overdue%20Books">
              <ClockAlert/>Overdue report<ArrowUpRight class="ml-auto opacity-60"/>
            </a>
            <RouterLink v-if="auth.hasPermission('reports.view')" class="lib-nav" to="/reports"><ChartNoAxesColumn/>Reports</RouterLink>
            <a v-if="data?.settings" class="lib-nav" href="/desk/school-settings"><Settings/>School settings<ArrowUpRight class="ml-auto opacity-60"/></a>
            <a class="lib-nav" href="/desk"><ExternalLink/>Open Desk</a>
          </nav>
          <div class="flex items-center gap-3 border-t px-5 py-5">
            <span class="lib-avatar">{{ initials }}</span>
            <div class="min-w-0 flex-1">
              <div class="truncate font-semibold">{{ auth.user?.full_name }}</div>
              <div class="lib-muted mt-0.5 truncate text-[13px]">{{ role }}</div>
            </div>
            <button class="lib-icon" title="Sign out" aria-label="Sign out" @click="signOut"><LogOut/></button>
          </div>
        </div>
      </Teleport>
    </template>

    <div class="lg:pl-[234px]">
      <header class="lib-surface border-b">
        <div class="mx-auto flex h-[68px] max-w-[1520px] items-center gap-2 px-4 sm:px-9 xl:px-12">
          <button class="lib-icon lg:!hidden" aria-label="Open menu" @click="mobileNav?.showModal()"><Menu/></button>
          <button class="lib-campus" title="Campus menu" @click="launcher?.showModal()"><Grid2x2 :size="17"/>Campus</button>
          <ChevronRight class="lib-muted" :size="15"/><span class="font-semibold">Library</span>
          <div class="ml-auto flex items-center gap-2">
            <span v-if="data" class="lib-muted mr-2 hidden items-center gap-2 border-r py-1 pr-5 text-[14px] sm:flex">
              <CalendarDays :size="17"/>{{ dateText(data.today, true) }}
            </span>
            <button class="lib-icon" aria-label="Refresh library" title="Refresh library" :disabled="busy" @click="refresh">
              <RefreshCw :class="{'animate-spin': busy}"/>
            </button>
            <button class="lib-icon" aria-label="Switch colour theme" title="Switch colour theme" @click="theme.setMode(theme.resolvedTheme === 'dark' ? 'light' : 'dark')">
              <Sun v-if="theme.resolvedTheme === 'dark'"/><Moon v-else/>
            </button>
          </div>
        </div>
      </header>
      <main class="mx-auto max-w-[1520px] space-y-5 px-4 py-5 sm:space-y-6 sm:px-9 sm:py-8 xl:px-12">
        <section class="lib-banner">
          <BookShelf class="lib-art"/>
          <div class="relative">
            <h1 class="text-[29px] font-bold leading-tight tracking-[-.04em] sm:text-[34px]">{{ viewingLoans ? 'Library desk' : titles[kind] }}</h1>
            <p class="lib-muted mt-1.5 max-w-[70%] text-[14px] sm:max-w-none sm:text-[15px]">{{ descriptions[kind] }}</p>
            <div class="mt-6 flex flex-wrap gap-3">
              <a v-if="canCreate" :href="deskPath(kind, undefined, true)" class="lib-btn lib-primary"><Plus/>{{ newLabels[kind] }}</a>
              <button v-if="data?.can_manage && viewingLoans" class="lib-btn" @click="returnBooks"><Undo2/>Return or renew</button>
              <a v-else-if="data" class="lib-btn" :href="deskPath(kind)">Open in Desk<ArrowUpRight/></a>
            </div>
          </div>
        </section>
        <div v-if="error" role="alert" class="lib-panel flex flex-wrap items-center gap-4 p-6">
          <CircleAlert/>{{ error }}<button class="lib-btn" @click="load()">Try again</button>
        </div>
        <p v-else-if="!data" class="lib-muted py-12 text-center" role="status">Loading library…</p>
        <template v-else>
          <nav class="grid grid-cols-2 gap-3 sm:gap-5 md:grid-cols-4" aria-label="Library totals">
            <button v-for="metric in metrics.filter(m => data?.counts[m.key] != null)" :key="metric.key"
              class="lib-panel lib-metric group" :aria-pressed="metric.kind === kind && status === metric.key" @click="navigate(metric.kind, metric.key)">
              <span :class="['lib-tile', metric.tone]"><component :is="metric.icon"/></span>
              <span>
                <span class="lib-muted block text-[13px] font-medium xl:text-[14px]">{{ metric.label }}</span>
                <strong class="mt-1 block text-[25px] leading-tight tracking-tight tabular-nums">{{ data.counts[metric.key].toLocaleString() }}</strong>
              </span>
              <ChevronRight :size="16" class="lib-muted ml-auto hidden opacity-60 transition-transform group-hover:translate-x-1 xl:block"/>
            </button>
          </nav>
          <div v-if="notice" ref="confirmationMessage" role="status" class="lib-panel flex items-center gap-3 px-5 py-2">
            <Check class="text-teal-500" :size="19"/>{{ notice }}<button class="lib-icon ml-auto" aria-label="Dismiss" @click="notice = ''"><X/></button>
          </div>
          <section ref="panel" class="lib-panel scroll-mt-4" :aria-busy="busy">
            <div class="flex flex-wrap items-center justify-between gap-4 p-5 sm:p-6">
              <div class="flex items-center gap-3">
                <h2 class="text-[19px] font-semibold tracking-tight">{{ titles[kind] }}</h2>
                <span class="lib-count" aria-live="polite">{{ data.total.toLocaleString() }}</span>
              </div>
              <div class="lib-search flex w-full flex-wrap items-center gap-3 md:w-auto">
                <label class="lib-field min-w-0 flex-1 md:w-[285px] md:flex-auto">
                  <Search/><input ref="finder" type="search" :value="term" maxlength="140" :placeholder="hints[kind]" :aria-label="hints[kind]"
                    @input="search(($event.target as HTMLInputElement).value)" @keydown.enter="load()"/>
                </label>
                <label v-if="kind !== BOOK" class="lib-field">
                  <SlidersHorizontal/>
                  <select :value="status" aria-label="Filter by status" @change="select(kind, ($event.target as HTMLSelectElement).value, true)">
                    <option v-for="(label, value) in filters[kind]" :key="value" :value="value">{{ label }}</option>
                  </select>
                </label>
              </div>
            </div>
            <div v-if="busy" class="lib-muted border-t py-16 text-center" role="status">Loading records…</div>
            <div v-else-if="!data.rows.length" class="border-t px-5 py-14 text-center">
              <BookMarked class="lib-muted mx-auto mb-3" :size="32"/>
              <h3 class="text-[17px] font-semibold">{{ term || status !== 'all' ? 'No matching records' : 'No records yet' }}</h3>
              <button v-if="term || status !== 'all'" class="lib-link mt-2" @click="navigate(kind)">Clear search and filters</button>
              <a v-else-if="canCreate" class="lib-link mt-2 inline-block" :href="deskPath(kind, undefined, true)">{{ newLabels[kind] }}</a>
            </div>
            <Records v-else :kind="kind" :data="data" @updated="updated"/>
            <footer class="lib-muted flex flex-wrap items-center justify-between gap-3 border-t px-5 py-4 text-[13px] sm:px-6">
              <span>{{ data.total ? (data.page - 1) * data.size + 1 : 0 }}–{{ Math.min(data.page * data.size, data.total) }} of {{ data.total }}</span>
              <div v-if="pages > 1" class="flex items-center gap-2">
                <button class="lib-icon" aria-label="Previous page" :disabled="busy || data.page <= 1" @click="turn(data.page - 1)"><ChevronLeft/></button>
                Page {{ data.page }} of {{ pages }}
                <button class="lib-icon" aria-label="Next page" :disabled="busy || data.page >= pages" @click="turn(data.page + 1)"><ChevronRight/></button>
              </div>
              <a class="lib-link inline-flex items-center gap-1" :href="deskPath(kind)">Open list in Desk <ArrowUpRight :size="15"/></a>
            </footer>
          </section>
        </template>
      </main>
    </div>
    <dialog ref="launcher" class="lib-dialog" aria-label="Campus menu" @click.self="launcher?.close()">
      <div class="p-6">
        <div class="mb-4 flex items-center justify-between"><h2 class="text-xl font-semibold">Campus menu</h2>
          <button class="lib-icon" aria-label="Close" @click="launcher?.close()"><X/></button>
        </div>
        <RouterLink v-for="area in otherAreas" :key="area.href" class="lib-nav" :to="area.href">{{ area.key }}<ChevronRight class="ml-auto"/></RouterLink>
        <a class="lib-nav" href="/desk">Open Desk<ArrowUpRight class="ml-auto"/></a>
      </div>
    </dialog>
    <ToastContainer/>
    <IdleLogout :minutes="auth.user?.idle_minutes || 30"/>
  </div>
</template>
