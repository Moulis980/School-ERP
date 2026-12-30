<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { CalendarDays, ChevronRight, Ellipsis, Menu, Moon, Search, Sun, X } from 'lucide-vue-next'
import { useAuthStore } from '@/stores/auth'
import { useThemeStore } from '@/stores/theme'
import ToastContainer from '@/components/feedback/ToastContainer.vue'
import Modal from '@/components/feedback/Modal.vue'
import IdleLogout from '@/components/layout/IdleLogout.vue'
import { NAV, activeSection } from '@/components/layout/nav'
import Rail from '@/components/principal/Rail.vue'
import '@/components/principal/workspace.css'

const auth = useAuthStore()
const theme = useThemeStore()
const route = useRoute()
const router = useRouter()
const drawer = ref<HTMLDialogElement>()
const finder = ref<HTMLDialogElement>()
const term = ref('')
const local = ref(false)
const today = new Date().toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' })
const nav = computed(() => NAV.filter(s => auth.hasPermission(s.perm)).map(s => ({
  ...s, children: s.children?.filter(c => !c.perm || auth.hasPermission(c.perm))
})))
const selected = computed(() => activeSection(nav.value, route.path))
// A shortcut like My Requests still belongs to its parent module.
const section = computed(() => nav.value.find(s => s.children && (route.path === s.href || route.path.startsWith(s.href + '/'))) || selected.value)
const tabs = computed(() => section.value?.children || [])
const shortcuts = computed(() => {
  const first = tabs.value.slice(0, 4)
  const current = tabs.value.find(t => t.href === route.path)
  if (current && !first.includes(current)) first.splice(3, 1, current)
  return first
})
const results = computed(() => {
  const items = local.value ? tabs.value : nav.value.flatMap(s => [
    { href: s.href, label: s.key },
    ...(s.children || []).filter(c => !nav.value.some(n => n.href === c.href))
      .map(c => ({ href: c.href, label: s.key + ' · ' + c.label }))
  ])
  return items.filter(i => i.label.toLowerCase().includes(term.value.trim().toLowerCase()))
})
function find(inSection = false) {
  term.value = ''
  local.value = inSection
  finder.value?.showModal()
  finder.value?.querySelector('input')?.focus()
}
function shortcut(e: KeyboardEvent) {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k' && !drawer.value?.open) {
    e.preventDefault()
    find()
  }
}
function go(href: string) {
  finder.value?.close()
  router.push(href)
}
onMounted(() => window.addEventListener('keydown', shortcut))
onBeforeUnmount(() => window.removeEventListener('keydown', shortcut))
watch(() => route.path, () => {
  drawer.value?.close()
  finder.value?.close()
  window.scrollTo(0, 0)
})
</script>

<template>
  <div class="pc">
    <aside class="pc-side no-print"><Rail :items="nav" :active="selected?.href" /></aside>
    <dialog class="pc-drawer" ref="drawer" aria-label="Navigation" @click.self="drawer?.close()">
      <Rail :items="nav" :active="selected?.href" @close="drawer?.close()">
        <button class="pc-btn" aria-label="Close menu" @click="drawer?.close()"><X/></button>
      </Rail>
    </dialog>
    <div class="pc-body">
      <header class="pc-bar no-print">
        <div class="pc-wrap pc-line">
          <button class="pc-btn pc-menu" aria-label="Open menu" @click="drawer?.showModal()"><Menu/></button>
          <div class="pc-crumbs"><span>{{ section?.group }}</span><ChevronRight/><strong>{{ section?.key }}</strong></div>
          <button class="pc-btn pc-find" aria-label="Find a page" @click="find()"><Search/><span>Find a page</span><kbd>Ctrl K</kbd></button>
          <span class="pc-date"><CalendarDays/>{{ today }}</span>
          <button class="pc-btn" :aria-label="theme.resolvedTheme === 'dark' ? 'Use light theme' : 'Use dark theme'"
            @click="theme.setMode(theme.resolvedTheme === 'dark' ? 'light' : 'dark')">
            <Sun v-if="theme.resolvedTheme === 'dark'"/><Moon v-else/>
          </button>
        </div>
      </header>
      <main class="pc-wrap pc-main">
        <nav v-if="tabs.length > 1" class="pc-tabs no-print" :aria-label="section?.key">
          <RouterLink v-for="tab in shortcuts" :key="tab.href" :to="tab.href"
            :class="{chosen: route.path === tab.href}">{{ tab.label }}</RouterLink>
          <button v-if="tabs.length > shortcuts.length" @click="find(true)"><Ellipsis/> All tools</button>
        </nav>
        <div :class="{ 'pc-forms': /^\/(students|attendance|academic)(\/|$)/.test(route.path) }">
          <RouterView/>
        </div>
      </main>
    </div>
    <dialog ref="finder" class="pc-finder" :aria-label="local ? 'All tools' : 'Find a page'" @click.self="finder?.close()">
      <div>
        <div class="pc-line"><Search/>
          <input v-model="term" type="search" autofocus :placeholder="local ? 'Find a tool' : 'Find a page'" aria-label="Search pages"
            @keydown.enter.prevent="results[0] && go(results[0].href)">
          <button class="pc-btn" aria-label="Close search" @click="finder?.close()"><X/></button>
        </div>
        <div class="pc-hits">
          <button v-for="item in results" :key="item.href" @click="go(item.href)">{{ item.label }}<ChevronRight/></button>
          <p v-if="!results.length" role="status">No pages match your search.</p>
        </div>
      </div>
    </dialog>
    <ToastContainer/><Modal/><IdleLogout :minutes="auth.user?.idle_minutes || 30"/>
  </div>
</template>
