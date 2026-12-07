<script setup lang="ts">
import { ref } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { useUIStore } from '@/stores/ui'

interface Props {
  title: string
  user: any
  onMenuClick: () => void
}

const props = defineProps<Props>()
const authStore = useAuthStore()
const uiStore = useUIStore()

const showUserMenu = ref(false)

function handleLogout() {
  authStore.logout()
}

function handleMenuClick() {
  uiStore.openSidebar()
}
</script>

<template>
  <header class="no-print sticky top-0 z-20 border-b border-line bg-canvas/85 backdrop-blur-md">
    <div class="mx-auto flex h-16 max-w-7xl items-center gap-3 px-3 sm:px-6">
      <button 
        @click="handleMenuClick"
        class="lg:hidden p-2 rounded-md hover:bg-surface-2 transition-colors"
        aria-label="Open menu"
      >
        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
        </svg>
      </button>
      
      <h1 class="text-lg font-semibold text-ink dark:text-white">{{ title }}</h1>
      
      <div class="ml-auto flex items-center gap-2">
        <div class="relative">
          <button 
            @click="showUserMenu = !showUserMenu"
            class="flex items-center gap-2 p-1.5 rounded-lg hover:bg-surface-2 transition-colors"
            aria-label="User menu"
            :aria-expanded="showUserMenu"
          >
            <div class="w-8 h-8 rounded-full bg-primary-100 dark:bg-primary-900 flex items-center justify-center">
              <span class="text-sm font-medium text-primary-700 dark:text-primary-300">
                {{ user?.full_name?.charAt(0) || 'U' }}
              </span>
            </div>
            <span class="hidden sm:block text-sm font-medium text-ink dark:text-white">{{ user?.full_name || 'User' }}</span>
            <svg class="w-4 h-4 text-muted" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
            </svg>
          </button>
          
          <div v-if="showUserMenu" class="absolute right-0 mt-2 w-56 bg-canvas border border-line rounded-lg shadow-lg py-1 z-50">
            <div class="px-4 py-3 border-b border-line">
              <p class="text-sm font-medium text-ink dark:text-white">{{ user?.full_name || 'User' }}</p>
              <p class="text-xs text-muted truncate">{{ user?.email }}</p>
              <p class="text-xs text-muted mt-1">{{ user?.roles?.join(', ') || '' }}</p>
            </div>
            <a href="#" class="block px-4 py-2 text-sm text-ink dark:text-white hover:bg-surface-2">Profile</a>
            <a href="#" class="block px-4 py-2 text-sm text-ink dark:text-white hover:bg-surface-2">Settings</a>
            <hr class="my-1 border-line" />
            <button @click="handleLogout" class="block w-full text-left px-4 py-2 text-sm text-danger-600 hover:bg-surface-2">Sign out</button>
          </div>
        </div>
      </div>
    </div>
  </header>
</template>