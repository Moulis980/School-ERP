<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { NAV, activeSection, type ClientNavSection, type NavGroup } from './nav'
import { useAuthStore } from '@/stores/auth'

interface Props {
  schoolName: string
  open: boolean
  onClose: () => void
}

const props = defineProps<Props>()
const route = useRoute()
const authStore = useAuthStore()

const filteredNav = computed(() => {
  return NAV
    .filter(section => {
      if (!section.perm) return true
      const perms = Array.isArray(section.perm) ? section.perm : [section.perm]
      return perms.some(p => authStore.hasPermission(p))
    })
    .map(section => ({
      ...section,
      children: section.children?.filter(child => {
        if (!child.perm) return true
        const perms = Array.isArray(child.perm) ? child.perm : [child.perm]
        return perms.some(p => authStore.hasPermission(p))
      })
    })) as ClientNavSection[]
})

const currentSection = computed(() => activeSection(filteredNav.value, route.path))

const groups = computed(() => [...new Set(filteredNav.value.map(s => s.group))] as NavGroup[])

const iconPaths: Record<string, string> = {
  LayoutDashboard: 'M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 14a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 14a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z',
  ClipboardList: 'M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 002-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4',
  Users: 'M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197M13 7a4 4 0 11-8 0 4 4 0 018 0z',
  ClipboardCheck: 'M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 002-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4',
  CalendarCheck: 'M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 002-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 6l3 3 6-6',
  CheckSquare: 'M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z',
  GraduationCap: 'M12 14l9-5-9-5-9 5 9 5zM12 14l9 5-9 5',
  PencilRuler: 'M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z',
  Shirt: 'M20.38 3.465a.988.988 0 00-1.408-.292c-.333.082-.686.105-1.011.024l-2.36 5.848a.988.988 0 01-.47.389h-.006a.988.988 0 01-.502-.133l-.81-1.618a1.977 1.977 0 00-.862-.58H7.184a1.977 1.977 0 00-.862.58l-.81-1.618a.988.988 0 01-.502.133h-.006a.988.988 0 01-.47-.388l-2.36-5.848a.987.987 0 00-1.011-.024.988.988 0 00-1.408.292 5.407 5.407 0 00-.164 2.227l.089 6.572a.988.988 0 001.444.944h12.736a.988.988 0 00.96-.368l.088-6.572a5.407 5.407 0 00-.165-2.227zM8 13.5a.5.5 0 111 0 .5.5 0 01-1 0zM12 13.5a.5.5 0 111 0 .5.5 0 01-1 0zM16 13.5a.5.5 0 111 0 .5.5 0 01-1 0z',
  IndianRupee: 'M20.87 12.66a10.21 10.21 0 01-2.71 3.8A10.13 10.13 0 0112 20.87a10.13 10.13 0 01-6.16-2.16 10.21 10.21 0 01-2.71-3.8 10.22 10.22 0 01.06-5.06c.39-.39.9-.58 1.5-.58h.08a10.25 10.25 0 012.42-.58c.72 0 1.29.26 1.78.7l2.14 2.14a10.2 10.2 0 003.86-3.86 10.27 10.27 0 01.52-4.39 10.32 10.32 0 014.37.52 10.21 10.21 0 01.06 5.06z',
  Bus: 'M18.484 6.322a.749.749 0 00-1.133-.618l-2.061.412a.75.75 0 01-.657-.326l-.037-.369C14.239 3.458 12.837 3 11.307 3c-1.737 0-3.282.524-4.478 1.48l-.12.369a.75.75 0 01-.657.326l-2.121-.412a.749.749 0 00-1.133.618l-.142.51a.75.75 0 00.287.687h.639l.436 2.266a.75.75 0 00.74.577h13.18a.75.75 0 00.74-.577l.436-2.266h.639a.75.75 0 00.287-.687l-.142-.51zM6.5 14.25a1.75 1.75 0 113.5 0 1.75 1.75 0 01-3.5 0zm9.5 0a1.75 1.75 0 113.5 0 1.75 1.75 0 01-3.5 0z',
  IdCard: 'M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z',
  LibraryBig: 'M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253v-13z',
  Boxes: 'M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4',
  BedDouble: 'M2 18v2a2 2 0 002 2h16a2 2 0 002-2V6a2 2 0 00-2-2H4a2 2 0 00-2 2v12a2 2 0 002 2zM4 6h16v12H4V6zm10-4h1a1 1 0 011 1v3a1 1 0 01-1 1h-1v-3a1 1 0 011-1z',
  FileBarChart: 'M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z',
  LineChart: 'M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2zm4 0v-4a2 2 0 00-2-2h-2a2 2 0 00-2 2v4a2 2 0 002 2h2zm4 0v-2a2 2 0 00-2-2h-2a2 2 0 00-2 2v2a2 2 0 002 2h2z',
  Megaphone: 'M11 5.882V19.24a1.76 1.76 0 01-3.417.153l-3.147-2.44a1.76 1.76 0 01-1.13-2.571V6.279a1.76 1.76 0 011.13-2.57l3.147-2.44a1.76 1.76 0 013.417.153v13.36zM11 19.938v-2.018l1.581-1.226',
  Send: 'M12 19l9 2-9-18-9 18 9-2zm0 0v-8',
  History: 'M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z',
  Settings: 'M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z',
  MapPin: 'M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z',
  AlertTriangle: 'M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-2.694 0L3.34 16c-.77 1.333.192 3 1.732 3z',
  User: 'M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z',
  Bell: 'M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9',
  Search: 'M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z',
}

function getIconPath(name: string) {
  return iconPaths[name] || ''
}
</script>

<template>
  <aside class="no-print fixed inset-y-0 left-0 z-30 hidden w-64 border-r border-line bg-rail lg:block">
    <div class="flex h-full flex-col">
      <div class="flex h-16 items-center gap-3 border-b border-line px-5">
        <div class="grid size-9 shrink-0 place-items-center rounded-xl border border-line bg-surface-2 text-ink">
          <svg class="size-[18px]" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="1.75">
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 14l9-5-9-5-9 5 9 5zM12 14l9 5-9 5" />
          </svg>
        </div>
        <span class="line-clamp-2 text-sm font-semibold leading-tight text-ink">{{ schoolName }}</span>
      </div>
      
      <nav class="flex-1 overflow-y-auto px-3 pb-6 pt-2" aria-label="Main navigation">
        <template v-for="group in groups" :key="group">
          <div class="mt-4 first:mt-2">
            <p v-if="group !== 'Overview'" class="px-3 pb-1.5 text-[11px] font-semibold uppercase tracking-[0.08em] text-muted/80">{{ group }}</p>
            <ul class="space-y-0.5">
              <li v-for="section in filteredNav.filter(s => s.group === group)" :key="section.href">
                <router-link
                  :to="section.href"
                  :aria-current="currentSection?.href === section.href ? 'page' : undefined"
                  class="flex items-center gap-3 rounded-full px-3 py-2 text-sm font-medium transition-colors duration-150"
                  :class="currentSection?.href === section.href 
                    ? 'bg-brand-300 text-on-brand' 
                    : 'text-muted hover:bg-surface-2 hover:text-ink'"
                >
                  <span class="size-[18px] shrink-0">
                    <svg fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="1.75">
                      <path stroke-linecap="round" stroke-linejoin="round" :d="getIconPath(section.icon)" />
                    </svg>
                  </span>
                  <span class="min-w-0 leading-snug">{{ section.key }}</span>
                </router-link>
              </li>
            </ul>
          </div>
        </template>
      </nav>
    </div>
  </aside>
  
  <div v-if="open" class="no-print fixed inset-0 z-40 lg:hidden">
    <div class="absolute inset-0 bg-black/60" @click="onClose" />
    <aside class="absolute inset-y-0 left-0 w-72 max-w-[85vw] border-r border-line bg-rail shadow-2xl">
      <div class="flex h-full flex-col">
        <div class="flex h-16 items-center gap-3 border-b border-line px-5">
          <div class="grid size-9 shrink-0 place-items-center rounded-xl border border-line bg-surface-2 text-ink">
            <svg class="size-[18px]" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="1.75">
              <path stroke-linecap="round" stroke-linejoin="round" d="M12 14l9-5-9-5-9 5 9 5zM12 14l9 5-9 5" />
            </svg>
          </div>
          <span class="line-clamp-2 text-sm font-semibold leading-tight text-ink">{{ schoolName }}</span>
        </div>
        <nav class="flex-1 overflow-y-auto px-3 pb-6 pt-2" aria-label="Main navigation">
          <template v-for="group in groups" :key="group">
            <div class="mt-4 first:mt-2">
              <p v-if="group !== 'Overview'" class="px-3 pb-1.5 text-[11px] font-semibold uppercase tracking-[0.08em] text-muted/80">{{ group }}</p>
              <ul class="space-y-0.5">
                <li v-for="section in filteredNav.filter(s => s.group === group)" :key="section.href">
                  <router-link
                    :to="section.href"
                    :aria-current="currentSection?.href === section.href ? 'page' : undefined"
                    @click="onClose"
                    class="flex items-center gap-3 rounded-full px-3 py-2 text-sm font-medium transition-colors duration-150"
                    :class="currentSection?.href === section.href 
                      ? 'bg-brand-300 text-on-brand' 
                      : 'text-muted hover:bg-surface-2 hover:text-ink'"
                  >
                    <span class="size-[18px] shrink-0">
                      <svg fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="1.75">
                        <path stroke-linecap="round" stroke-linejoin="round" :d="getIconPath(section.icon)" />
                      </svg>
                    </span>
                    <span class="min-w-0 leading-snug">{{ section.key }}</span>
                  </router-link>
                </li>
              </ul>
            </div>
          </template>
        </nav>
      </div>
    </aside>
  </div>
</template>