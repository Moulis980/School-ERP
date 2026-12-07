<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

interface Props {
  title: string
  logo: string
  nav: Array<{ href: string; label: string; icon: string }>
  open: boolean
  onClose: () => void
  user: any
}

const props = defineProps<Props>()
const route = useRoute()
const authStore = useAuthStore()

const iconPaths: Record<string, string> = {
  LayoutDashboard: 'M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 14a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 14a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z',
  Users: 'M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197M13 7a4 4 0 11-8 0 4 4 0 018 0z',
  CreditCard: 'M3 10h18a2 2 0 012 2v6a2 2 0 01-2 2H3a2 2 0 01-2-2v-6a2 2 0 012-2zm0-4v4h18V6H3z',
  Calendar: 'M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z',
  Shirt: 'M20.38 3.465a.988.988 0 00-1.408-.292c-.333.082-.686.105-1.011.024l-2.36 5.848a.988.988 0 01-.47.389h-.006a.988.988 0 01-.502-.133l-.81-1.618a1.977 1.977 0 00-.862-.58H7.184a1.977 1.977 0 00-.862.58l-.81 1.618a.988.988 0 01-.502.133h-.006a.988.988 0 01-.47-.388l-2.36-5.848a.987.987 0 00-1.011-.024.988.988 0 00-1.408.292 5.407 5.407 0 00-.164 2.227l.089 6.572a.988.988 0 001.444.944h12.736a.988.988 0 00.96-.368l.088-6.572a5.407 5.407 0 00-.165-2.227zM8 13.5a.5.5 0 111 0 .5.5 0 01-1 0zM12 13.5a.5.5 0 111 0 .5.5 0 01-1 0zM16 13.5a.5.5 0 111 0 .5.5 0 01-1 0z',
  Bus: 'M18.484 6.322a.749.749 0 00-1.133-.618l-2.061.412a.75.75 0 01-.657-.326l-.037-.369C14.239 3.458 12.837 3 11.307 3c-1.737 0-3.282.524-4.478 1.48l-.12.369a.75.75 0 01-.657.326l-2.121-.412a.749.749 0 00-1.133.618l-.142.51a.75.75 0 00.287.687h.639l.436 2.266a.75.75 0 00.74.577h13.18a.75.75 0 00.74-.577l.436-2.266h.639a.75.75 0 00.287-.687l-.142-.51zM6.5 14.25a1.75 1.75 0 113.5 0 1.75 1.75 0 01-3.5 0zm9.5 0a1.75 1.75 0 113.5 0 1.75 1.75 0 01-3.5 0z',
  MapPin: 'M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z',
  AlertTriangle: 'M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-2.694 0L3.34 16c-.77 1.333.192 3 1.732 3z',
  Bell: 'M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9',
  GraduationCap: 'M12 14l9-5-9-5-9 5 9 5zM12 14l9 5-9 5',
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
            <path stroke-linecap="round" stroke-linejoin="round" :d="getIconPath(logo)" />
          </svg>
        </div>
        <span class="line-clamp-2 text-sm font-semibold leading-tight text-ink">{{ title }}</span>
      </div>
      
      <nav class="flex-1 overflow-y-auto px-3 pb-6 pt-2" aria-label="Portal navigation">
        <ul class="space-y-0.5">
          <li v-for="item in nav" :key="item.href">
            <router-link
              :to="item.href"
              :aria-current="route.path === item.href ? 'page' : undefined"
              class="flex items-center gap-3 rounded-full px-3 py-2 text-sm font-medium transition-colors duration-150"
              :class="route.path === item.href 
                ? 'bg-brand-300 text-on-brand' 
                : 'text-muted hover:bg-surface-2 hover:text-ink'"
            >
              <span class="size-[18px] shrink-0">
                <svg fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="1.75">
                  <path stroke-linecap="round" stroke-linejoin="round" :d="getIconPath(item.icon)" />
                </svg>
              </span>
              <span class="min-w-0 leading-snug">{{ item.label }}</span>
            </router-link>
          </li>
        </ul>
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
              <path stroke-linecap="round" stroke-linejoin="round" :d="getIconPath(logo)" />
            </svg>
          </div>
          <span class="line-clamp-2 text-sm font-semibold leading-tight text-ink">{{ title }}</span>
        </div>
        <nav class="flex-1 overflow-y-auto px-3 pb-6 pt-2" aria-label="Portal navigation">
          <ul class="space-y-0.5">
            <li v-for="item in nav" :key="item.href">
              <router-link
                :to="item.href"
                :aria-current="route.path === item.href ? 'page' : undefined"
                @click="onClose"
                class="flex items-center gap-3 rounded-full px-3 py-2 text-sm font-medium transition-colors duration-150"
                :class="route.path === item.href 
                  ? 'bg-brand-300 text-on-brand' 
                  : 'text-muted hover:bg-surface-2 hover:text-ink'"
              >
                <span class="size-[18px] shrink-0">
                  <svg fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="1.75">
                    <path stroke-linecap="round" stroke-linejoin="round" :d="getIconPath(item.icon)" />
                  </svg>
                </span>
                <span class="min-w-0 leading-snug">{{ item.label }}</span>
              </router-link>
            </li>
          </ul>
        </nav>
      </div>
    </aside>
  </div>
</template>