<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useThemeStore } from '@/stores/theme'
import { useUIStore } from '@/stores/ui'
import Sidebar from '@/components/layout/Sidebar.vue'
import Navbar from '@/components/layout/Navbar.vue'
import SectionNav from '@/components/layout/SectionNav.vue'
import ToastContainer from '@/components/feedback/ToastContainer.vue'
import Modal from '@/components/feedback/Modal.vue'
import IdleLogout from '@/components/layout/IdleLogout.vue'
import { activeSection } from '@/components/layout/nav'
import { NAV } from '@/components/layout/nav'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const themeStore = useThemeStore()
const uiStore = useUIStore()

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
    }))
})

const currentSection = computed(() => {
  const within = (href: string) => route.path === href || (href !== '/' && route.path.startsWith(href + '/'))
  return filteredNav.value
    .filter(s => within(s.href) || s.children?.some(c => within(c.href)))
    .sort((a, b) => b.href.length - a.href.length)[0]
})

const hasSectionNav = computed(() => (currentSection.value?.children?.length ?? 0) > 1)

function handleLogout() {
  authStore.logout()
  router.push('/login')
}

function handleThemeToggle() {
  themeStore.toggle()
}
</script>

<template>
  <div class="min-h-screen bg-surface-2 dark:bg-surface-1">
    <Sidebar 
      :nav="NAV" 
      :schoolName="authStore.user?.full_name || 'School ERP'" 
      :open="uiStore.sidebarOpen" 
      @close="uiStore.closeSidebar"
    />
    
    <div class="lg:pl-64">
      <header class="no-print sticky top-0 z-20 border-b border-line bg-canvas/85 backdrop-blur-md">
        <div class="mx-auto flex h-16 max-w-7xl items-center gap-3 px-3 sm:px-6">
          <button 
            @click="uiStore.openSidebar" 
            class="lg:hidden p-2 rounded-md hover:bg-surface-2 transition-colors"
            aria-label="Open menu"
          >
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
            </svg>
          </button>
          
          <GlobalSearch :enabled="authStore.hasPermission('search.global')" />
          
          <div class="ml-auto flex items-center gap-1.5 sm:gap-2">
            <ThemeToggle class="hidden sm:flex" />
            <NotificationBell />
            <UserMenu 
              :name="authStore.user?.full_name || 'User'" 
              :roleName="authStore.user?.roles?.[0] || 'User'"
              @logout="handleLogout"
            />
          </div>
        </div>
        
        <SectionNav v-if="hasSectionNav" :nav="NAV" />
      </header>
      
      <main class="print-full mx-auto max-w-7xl px-3 py-6 sm:px-6 sm:py-8">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>
    </div>
    
    <ToastContainer />
    <Modal />
    
    <IdleLogout :minutes="authStore.user?.idle_minutes || 30" />
  </div>
</template>