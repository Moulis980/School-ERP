import { defineStore } from 'pinia'
import { ref, watchEffect } from 'vue'

export type ThemeMode = 'light' | 'dark' | 'system'

export const useThemeStore = defineStore('theme', () => {
  const mode = ref<ThemeMode>('system')
  const resolvedTheme = ref<'light' | 'dark'>('light')

  function init(): void {
    const stored = localStorage.getItem('school-theme-mode') as ThemeMode | null
    if (stored) {
      mode.value = stored
    }
    updateResolvedTheme()
  }

  function updateResolvedTheme(): void {
    if (mode.value === 'system') {
      resolvedTheme.value = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
    } else {
      resolvedTheme.value = mode.value
    }
    applyTheme()
  }

  function applyTheme(): void {
    const html = document.documentElement
    if (resolvedTheme.value === 'dark') {
      html.classList.add('dark')
    } else {
      html.classList.remove('dark')
    }
  }

  function setMode(newMode: ThemeMode): void {
    mode.value = newMode
    localStorage.setItem('school-theme-mode', newMode)
    updateResolvedTheme()
  }

  function toggle(): void {
    const modes: ThemeMode[] = ['light', 'dark', 'system']
    const currentIndex = modes.indexOf(mode.value)
    const nextIndex = (currentIndex + 1) % modes.length
    setMode(modes[nextIndex])
  }

  // Watch for system theme changes when in 'system' mode
  watchEffect(() => {
    if (mode.value === 'system') {
      const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)')
      const handler = () => updateResolvedTheme()
      mediaQuery.addEventListener('change', handler)
      return () => mediaQuery.removeEventListener('change', handler)
    }
  })

  return {
    mode,
    resolvedTheme,
    init,
    setMode,
    toggle,
  }
})