import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { createRouter, createWebHistory } from 'vue-router'
import './style.css'
import App from './App.vue'

// Import stores
import { useAuthStore } from './stores/auth'
import { useThemeStore } from './stores/theme'
import { useUIStore } from './stores/ui'

// Import router
import router from './router'

// Create pinia
const pinia = createPinia()

// Create app
const app = createApp(App)

app.use(pinia)
app.use(router)

// Initialize stores after pinia is installed
const authStore = useAuthStore(pinia)
const themeStore = useThemeStore(pinia)
const uiStore = useUIStore(pinia)

// Initialize theme from localStorage or system preference
themeStore.init()

// Check for existing session on app mount
authStore.fetchSession().catch(() => {
  // Session fetch failed, user will be redirected to login by route guards
})

// Global error handler
app.config.errorHandler = (err, instance, info) => {
  console.error('Global error:', err, info)
  uiStore.addToast({
    type: 'error',
    message: 'An unexpected error occurred. Please try again.',
  })
}

// Mount app
app.mount('#app')

// Export for debugging
if (import.meta.env.DEV) {
  (window as any).__APP__ = app
  ;(window as any).__ROUTER__ = router
  ;(window as any).__STORES__ = { authStore, themeStore, uiStore }
}