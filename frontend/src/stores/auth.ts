import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { useApi } from '@/composables/useApi'

export interface User {
  name: string
  full_name: string
  email: string
  roles: string[]
  permissions: string[]
  branch?: string
  language: string
  idle_minutes: number
  user_image?: string
}

export const useAuthStore = defineStore('auth', () => {
  const api = useApi()
  
  const user = ref<User | null>(null)
  const csrfToken = ref('')
  const isLoading = ref(false)
  const loginError = ref<string | null>(null)

  const isAuthenticated = computed(() => !!user.value)
  
  const hasPermission = (perm: string | string[]): boolean => {
    if (!user.value) return false
    const perms = Array.isArray(perm) ? perm : [perm]
    return perms.some(p => user.value!.permissions.includes(p))
  }

  const hasRole = (role: string | string[]): boolean => {
    if (!user.value) return false
    const roles = Array.isArray(role) ? role : [role]
    return roles.some(r => user.value!.roles.includes(r))
  }

  async function fetchSession(): Promise<void> {
    if (isLoading.value) return
    isLoading.value = true
    try {
      const session: any = await api.get('/method/frappe.auth.get_logged_user')
      // Stock Frappe returns a username. Keep enriched session responses intact.
      const data = typeof session === 'string' && session !== 'Guest'
        ? { user: session, permissions: await api.get<string[]>('/method/school.api.stationery.navigation_permissions') }
        : session === 'Guest' ? null : session
      if (data) {
        user.value = {
          name: data.user,
          full_name: data.full_name || data.user,
          email: data.email || '',
          roles: data.roles || [],
          permissions: data.permissions || [],
          branch: data.branch,
          language: data.language || 'en',
          idle_minutes: data.idle_minutes || 30,
          user_image: data.user_image,
        }
        csrfToken.value = data.csrf_token || ''
        loginError.value = null
      } else {
        user.value = null
        csrfToken.value = ''
      }
    } catch (error) {
      user.value = null
      csrfToken.value = ''
      throw error
    } finally {
      isLoading.value = false
    }
  }

  async function login(usr: string, pwd: string): Promise<void> {
    isLoading.value = true
    loginError.value = null
    try {
      const data: any = await api.post('/api/method/login', { usr, pwd })
      user.value = {
        name: data.user,
        full_name: data.full_name || data.user,
        email: data.email || '',
        roles: data.roles || [],
        permissions: data.permissions || [],
        branch: data.branch,
        language: data.language || 'en',
        idle_minutes: data.idle_minutes || 30,
        user_image: data.user_image,
      }
      csrfToken.value = data.csrf_token || ''
      loginError.value = null
    } catch (error: any) {
      loginError.value = error.message || 'Login failed'
      throw error
    } finally {
      isLoading.value = false
    }
  }

  async function logout(): Promise<void> {
    try {
      await api.post('/api/method/logout', {})
    } catch {
      // Ignore logout errors
    } finally {
      user.value = null
      csrfToken.value = ''
      loginError.value = null
    }
  }

  function clearError(): void {
    loginError.value = null
  }

  return {
    user,
    csrfToken,
    isLoading,
    loginError,
    isAuthenticated,
    hasPermission,
    hasRole,
    fetchSession,
    login,
    logout,
    clearError,
  }
})