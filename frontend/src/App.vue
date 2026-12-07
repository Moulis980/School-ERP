<script setup lang="ts">
import { useThemeStore } from '@/stores/theme'
import { useAuthStore } from '@/stores/auth'

const themeStore = useThemeStore()
const authStore = useAuthStore()

// Initialize theme on app start
themeStore.init()
</script>

<template>
  <div class="min-h-screen">
    <router-view />
  </div>
</template>