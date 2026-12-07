<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useUIStore } from '@/stores/ui'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const uiStore = useUIStore()

const username = ref('')
const password = ref('')
const isLoading = ref(false)
const error = ref('')
const rememberMe = ref(false)

const redirect = route.query.redirect as string || '/dashboard'

async function handleLogin() {
  error.value = ''
  isLoading.value = true
  
  try {
    await authStore.login(username.value, password.value)
    uiStore.showSuccess('Welcome back!')
    router.push(redirect)
  } catch (err: any) {
    error.value = err.message || 'Invalid username or password'
    uiStore.showError(error.value)
  } finally {
    isLoading.value = false
  }
}

function handleKeyDown(e: KeyboardEvent) {
  if (e.key === 'Enter') {
    handleLogin()
  }
}

onMounted(() => {
  // Focus username field
  const usernameInput = document.getElementById('username')
  usernameInput?.focus()
})
</script>

<template>
  <div class="w-full max-w-md">
    <form @submit.prevent="handleLogin" class="space-y-6">
      <div v-if="error" class="p-4 rounded-lg bg-danger-50 dark:bg-danger-900/30 border border-danger-200 dark:border-danger-800 text-danger-700 dark:text-danger-300 text-sm" role="alert">
        {{ error }}
      </div>
      
      <div>
        <label for="username" class="block text-sm font-medium text-ink dark:text-white mb-1.5">Username</label>
        <input
          id="username"
          v-model="username"
          @keydown="handleKeyDown"
          type="text"
          autocomplete="username"
          required
          class="w-full px-4 py-2.5 text-sm bg-surface-1 border border-line rounded-lg placeholder:text-muted focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
          placeholder="Enter your username"
          :disabled="isLoading"
        />
      </div>
      
      <div>
        <label for="password" class="block text-sm font-medium text-ink dark:text-white mb-1.5">Password</label>
        <input
          id="password"
          v-model="password"
          @keydown="handleKeyDown"
          type="password"
          autocomplete="current-password"
          required
          class="w-full px-4 py-2.5 text-sm bg-surface-1 border border-line rounded-lg placeholder:text-muted focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
          placeholder="Enter your password"
          :disabled="isLoading"
        />
      </div>
      
      <div class="flex items-center justify-between">
        <label class="flex items-center gap-2 text-sm text-muted cursor-pointer">
          <input
            v-model="rememberMe"
            type="checkbox"
            class="w-4 h-4 rounded border-line text-primary-600 focus:ring-2 focus:ring-primary-500"
          />
          <span>Remember me</span>
        </label>
        <a href="#" class="text-sm text-primary-600 hover:text-primary-700">Forgot password?</a>
      </div>
      
      <button
        type="submit"
        :disabled="isLoading || !username || !password"
        class="w-full py-2.5 px-4 text-sm font-medium text-white bg-primary-600 hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed rounded-lg transition-colors"
      >
        <span v-if="isLoading" class="flex items-center justify-center gap-2">
          <svg class="animate-spin h-5 w-5" fill="none" viewBox="0 0 24 24">
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
            <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
          </svg>
          Signing in...
        </span>
        <span v-else>Sign in</span>
      </button>
    </form>
    
    <div class="mt-6 text-center text-sm text-muted">
      <p>School ERP v0.0.1</p>
    </div>
  </div>
</template>