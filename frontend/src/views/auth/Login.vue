<script setup lang="ts">
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ArrowRight, Eye, EyeOff, LoaderCircle } from 'lucide-vue-next'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const username = ref('')
const password = ref('')
const busy = ref(false)
const reveal = ref(false)
const error = ref('')

async function login() {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    await auth.login(username.value.trim(), password.value)
    if (!auth.isAuthenticated) throw new Error()
    const target = String(route.query.redirect || '')
    await router.replace(/^\/[a-z]/i.test(target) && !target.startsWith('/login') ? target : '/dashboard')
  } catch {
    error.value = 'Sign-in failed. Check your details or use the standard login below.'
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <form @submit.prevent="login">
    <label for="username">Email or username</label>
    <input id="username" v-model="username" autocomplete="username" autofocus required :disabled="busy">
    <label for="password">Password</label>
    <div class="sp-password">
      <input id="password" v-model="password" :type="reveal ? 'text' : 'password'" autocomplete="current-password" required :disabled="busy">
      <button type="button" :aria-label="reveal ? 'Hide password' : 'Show password'" @click="reveal = !reveal">
        <EyeOff v-if="reveal"/><Eye v-else/>
      </button>
    </div>
    <p v-if="error" role="alert">{{ error }}</p>
    <button class="sp-submit" type="submit" :disabled="busy">
      {{ busy ? 'Signing in…' : 'Sign in' }} <LoaderCircle v-if="busy" class="animate-spin"/><ArrowRight v-else/>
    </button>
    <div class="sp-links"><a href="/login#forgot">Forgot password?</a><a href="/login?redirect-to=/school">Standard login</a></div>
  </form>
</template>
