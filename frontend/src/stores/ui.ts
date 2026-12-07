import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export interface Toast {
  id: string
  type: 'success' | 'error' | 'warning' | 'info'
  message: string
  duration?: number
}

export interface ModalState {
  isOpen: boolean
  title?: string
  content?: any
  size?: 'sm' | 'md' | 'lg' | 'xl' | 'full'
  onConfirm?: () => void
  onCancel?: () => void
}

export const useUIStore = defineStore('ui', () => {
  const sidebarOpen = ref(false)
  const sidebarCollapsed = ref(false)
  const toasts = ref<Toast[]>([])
  const modal = ref<ModalState>({
    isOpen: false,
  })
  const loading = ref<Record<string, boolean>>({})
  const globalSearchQuery = ref('')

  const hasToasts = computed(() => toasts.value.length > 0)

  function toggleSidebar(): void {
    sidebarOpen.value = !sidebarOpen.value
  }

  function openSidebar(): void {
    sidebarOpen.value = true
  }

  function closeSidebar(): void {
    sidebarOpen.value = false
  }

  function toggleSidebarCollapse(): void {
    sidebarCollapsed.value = !sidebarCollapsed.value
  }

  function addToast(toast: Omit<Toast, 'id'>): string {
    const id = `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`
    const newToast: Toast = {
      id,
      duration: 5000,
      ...toast,
    }
    toasts.value.push(newToast)
    
    // Auto-remove after duration
    if (newToast.duration && newToast.duration > 0) {
      setTimeout(() => removeToast(id), newToast.duration)
    }
    
    return id
  }

  function removeToast(id: string): void {
    const index = toasts.value.findIndex(t => t.id === id)
    if (index > -1) {
      toasts.value.splice(index, 1)
    }
  }

  function clearToasts(): void {
    toasts.value = []
  }

  function showSuccess(message: string, duration?: number): string {
    return addToast({ type: 'success', message, duration })
  }

  function showError(message: string, duration?: number): string {
    return addToast({ type: 'error', message, duration: duration || 8000 })
  }

  function showWarning(message: string, duration?: number): string {
    return addToast({ type: 'warning', message, duration })
  }

  function showInfo(message: string, duration?: number): string {
    return addToast({ type: 'info', message, duration })
  }

  function openModal(options: Omit<ModalState, 'isOpen'>): void {
    modal.value = {
      isOpen: true,
      ...options,
    }
  }

  function closeModal(): void {
    modal.value = {
      isOpen: false,
    }
  }

  function confirmDialog(
    title: string,
    content: string,
    onConfirm: () => void,
    onCancel?: () => void
  ): void {
    openModal({
      title,
      content,
      size: 'md',
      onConfirm: () => {
        onConfirm()
        closeModal()
      },
      onCancel: () => {
        onCancel?.()
        closeModal()
      },
    })
  }

  function setLoading(key: string, value: boolean): void {
    loading.value[key] = value
  }

  function isLoading(key: string): boolean {
    return !!loading.value[key]
  }

  return {
    sidebarOpen,
    sidebarCollapsed,
    toasts,
    modal,
    loading,
    globalSearchQuery,
    hasToasts,
    toggleSidebar,
    openSidebar,
    closeSidebar,
    toggleSidebarCollapse,
    addToast,
    removeToast,
    clearToasts,
    showSuccess,
    showError,
    showWarning,
    showInfo,
    openModal,
    closeModal,
    confirmDialog,
    setLoading,
    isLoading,
  }
})