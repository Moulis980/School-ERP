import { ref } from 'vue'
import { useAuthStore } from '@/stores/auth'

const apiBase = '/api'

export interface ApiError extends Error {
  type: string
  status?: number
}

export function useApi() {
  const authStore = useAuthStore()
  const loading = ref(false)
  const error = ref<ApiError | null>(null)

  async function request<T>(
    method: 'GET' | 'POST' | 'PUT' | 'DELETE' | 'PATCH' | 'HEAD',
    endpoint: string,
    data?: any,
    params?: Record<string, string>
  ): Promise<T> {
    loading.value = true
    error.value = null
    
    const url = new URL(`${apiBase}${endpoint}`, window.location.origin)
    if (params) {
      Object.entries(params).forEach(([k, v]) => url.searchParams.append(k, v))
    }
    
    const options: RequestInit = {
      method,
      headers: {
        'Content-Type': 'application/json',
        'X-Frappe-CSRF-Token': authStore.csrfToken,
        'Accept': 'application/json',
      } as HeadersInit,
      credentials: 'include',
    }
    
    if (data && method !== 'GET' && method !== 'HEAD') {
      if (data instanceof FormData) {
        delete (options.headers as Record<string, string>)['Content-Type']
        options.body = data
      } else {
        options.body = JSON.stringify(data)
      }
    }
    
    try {
      const response = await fetch(url, options)
      
      if (response.status === 401 || response.status === 403) {
        await authStore.fetchSession()
        if (!authStore.isAuthenticated) {
          window.location.href = `/school/login?redirect=${encodeURIComponent(window.location.pathname)}`
          throw new Error('Session expired')
        }
        // Retry once after session refresh
        options.headers = {
          ...options.headers,
          'X-Frappe-CSRF-Token': authStore.csrfToken,
        }
        const retryResponse = await fetch(url, options)
        return handleResponse<T>(retryResponse)
      }
      
      return handleResponse<T>(response)
    } catch (e) {
      const err = e instanceof Error ? e : new Error('Unknown error')
      error.value = err as ApiError
      throw err
    } finally {
      loading.value = false
    }
  }

  async function handleResponse<T>(response: Response): Promise<T> {
    const contentType = response.headers.get('content-type')
    let result: any
    
    if (contentType?.includes('application/json')) {
      result = await response.json()
    } else {
      result = await response.text()
    }
    
    if (!response.ok) {
      const message = result?.message || result?.exc || result || `HTTP ${response.status}`
      const type = result?.exc_type || 'Error'
      const apiError = new Error(message) as ApiError
      apiError.type = type
      apiError.status = response.status
      throw apiError
    }
    
    if (result?.exc) {
      const apiError = new Error(result.message) as ApiError
      apiError.type = result.exc_type
      throw apiError
    }
    
    return result?.message ?? result
  }

  function resourceList<T>(doctype: string, options?: {
    filters?: any[]
    fields?: string[]
    order_by?: string
    limit_page_length?: number
    limit_start?: number
  }): Promise<T[]> {
    const params: Record<string, string> = {}
    if (options?.filters) params.filters = JSON.stringify(options.filters)
    if (options?.fields) params.fields = JSON.stringify(options.fields)
    if (options?.order_by) params.order_by = options.order_by
    if (options?.limit_page_length) params.limit_page_length = options.limit_page_length.toString()
    if (options?.limit_start) params.limit_start = options.limit_start.toString()
    return request<T[]>('GET', `/resource/${doctype}`, null, params)
  }

  function resourceGet<T>(doctype: string, name: string, fields?: string[]): Promise<T> {
    const params: Record<string, string> = {}
    if (fields) params.fields = JSON.stringify(fields)
    return request<T>('GET', `/resource/${doctype}/${name}`, null, params)
  }

  function resourceCreate<T>(doctype: string, data: any): Promise<T> {
    return request<T>('POST', `/resource/${doctype}`, data)
  }

  function resourceUpdate<T>(doctype: string, name: string, data: any): Promise<T> {
    return request<T>('PUT', `/resource/${doctype}/${name}`, data)
  }

  function resourceDelete<T>(doctype: string, name: string): Promise<T> {
    return request<T>('DELETE', `/resource/${doctype}/${name}`)
  }

  function resourceSubmit<T>(doctype: string, name: string): Promise<T> {
    return request<T>('POST', `/resource/${doctype}/${name}/submit`)
  }

  function resourceCancel<T>(doctype: string, name: string): Promise<T> {
    return request<T>('POST', `/resource/${doctype}/${name}/cancel`)
  }

  return {
    loading,
    error,
    get: <T>(endpoint: string, params?: Record<string, string>) => request<T>('GET', endpoint, null, params),
    post: <T>(endpoint: string, data: any) => request<T>('POST', endpoint, data),
    put: <T>(endpoint: string, data: any) => request<T>('PUT', endpoint, data),
    patch: <T>(endpoint: string, data: any) => request<T>('PATCH', endpoint, data),
    delete: <T>(endpoint: string, params?: Record<string, string>) => request<T>('DELETE', endpoint, null, params),
    call: <T>(method: string, args: any) => request<T>('POST', `/method/${method}`, args),
    resource: {
      list: resourceList,
      get: resourceGet,
      create: resourceCreate,
      update: resourceUpdate,
      delete: resourceDelete,
      submit: resourceSubmit,
      cancel: resourceCancel,
    }
  }
}