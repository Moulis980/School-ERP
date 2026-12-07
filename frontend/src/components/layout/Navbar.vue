<script setup lang="ts">
import { ref } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { useThemeStore } from '@/stores/theme'
import { useUIStore } from '@/stores/ui'

const authStore = useAuthStore()
const themeStore = useThemeStore()
const uiStore = useUIStore()

const searchQuery = ref('')
const showUserMenu = ref(false)

function handleSearch() {
  if (searchQuery.value.trim()) {
    console.log('Search:', searchQuery.value)
  }
}

function handleLogout() {
  authStore.logout()
}
</script>

<template>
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
      
      <div class="relative flex-1 max-w-xl hidden sm:block">
        <label for="global-search" class="sr-only">Global search</label>
        <input
          id="global-search"
          v-model="searchQuery"
          @keydown.enter="handleSearch"
          type="search"
          placeholder="Search students, fees, transport..."
          class="w-full pl-10 pr-4 py-2 text-sm bg-surface-2 border border-line rounded-lg placeholder:text-muted focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
        />
        <svg class="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-muted" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
        </svg>
      </div>
      
      <div class="ml-auto flex items-center gap-1.5 sm:gap-2">
        <button
          @click="themeStore.toggle"
          :aria-label="themeStore.mode === 'dark' ? 'Switch to light mode' : themeStore.mode === 'light' ? 'Switch to dark mode' : 'Switch to system theme'"
          class="p-2 rounded-lg hover:bg-surface-2 transition-colors"
        >
          <svg v-if="themeStore.resolvedTheme === 'dark'" class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z" />
          </svg>
          <svg v-else-if="themeStore.resolvedTheme === 'light'" class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z" />
          </svg>
          <svg v-else class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z" />
          </svg>
        </button>
        
        <button class="relative p-2 rounded-lg hover:bg-surface-2 transition-colors" aria-label="Notifications">
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
          </svg>
          <span class="absolute top-1 right-1 w-4 h-4 bg-danger-500 rounded-full text-[10px] font-medium text-white flex items-center justify-center">3</span>
        </button>
        
        <div class="relative">
          <button 
            @click="showUserMenu = !showUserMenu"
            class="flex items-center gap-2 p-1.5 rounded-lg hover:bg-surface-2 transition-colors"
            aria-label="User menu"
            :aria-expanded="showUserMenu"
          >
            <div class="w-8 h-8 rounded-full bg-primary-100 dark:bg-primary-900 flex items-center justify-center">
              <span class="text-sm font-medium text-primary-700 dark:text-primary-300">
                {{ authStore.user?.full_name?.charAt(0) || 'U' }}
              </span>
            </div>
            <span class="hidden sm:block text-sm font-medium text-ink dark:text-white">{{ authStore.user?.full_name || 'User' }}</span>
            <svg class="w-4 h-4 text-muted" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
            </svg>
          </button>
          
          <div v-if="showUserMenu" class="absolute right-0 mt-2 w-56 bg-canvas border border-line rounded-lg shadow-lg py-1 z-50">
            <div class="px-4 py-3 border-b border-line">
              <p class="text-sm font-medium text-ink dark:text-white">{{ authStore.user?.full_name || 'User' }}</p>
              <p class="text-xs text-muted truncate">{{ authStore.user?.email }}</p>
              <p class="text-xs text-muted mt-1">{{ authStore.user?.roles?.join(', ') || '' }}</p>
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