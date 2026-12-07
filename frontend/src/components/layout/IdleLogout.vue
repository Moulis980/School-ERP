<script setup lang="ts">
import { onMounted, onUnmounted, watch } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { useUIStore } from '@/stores/ui'

interface Props {
  minutes: number
}

const props = defineProps<Props>()
const authStore = useAuthStore()
const uiStore = useUIStore()

let timeoutId: ReturnType<typeof setTimeout> | null = null

function resetTimer() {
  if (timeoutId) {
    clearTimeout(timeoutId)
  }
  
  if (!authStore.isAuthenticated) return
  
  timeoutId = window.setTimeout(() => {
    uiStore.showWarning(`Session will expire in 1 minute due to inactivity.`)
    
    setTimeout(() => {
      authStore.logout()
      uiStore.showInfo('You have been logged out due to inactivity.')
    }, 60000)
  }, (props.minutes - 1) * 60000)
}

function handleActivity() {
  resetTimer()
}

onMounted(() => {
  if (!authStore.isAuthenticated) return
  
  const events = ['mousedown', 'keydown', 'touchstart', 'scroll', 'click']
  events.forEach(event => {
    document.addEventListener(event, handleActivity, { passive: true })
  })
  
  resetTimer()
})

onUnmounted(() => {
  if (timeoutId) {
    clearTimeout(timeoutId)
  }
  
  const events = ['mousedown', 'keydown', 'touchstart', 'scroll', 'click']
  events.forEach(event => {
    document.removeEventListener(event, handleActivity)
  })
})

watch(() => authStore.isAuthenticated, (isAuth) => {
  if (isAuth) {
    resetTimer()
  } else if (timeoutId) {
    clearTimeout(timeoutId)
    timeoutId = null
  }
})
</script>

<template>
  <!-- This component doesn't render anything -->
</template>