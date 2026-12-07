<script setup lang="ts">
import { useUIStore } from '@/stores/ui'

const uiStore = useUIStore()
</script>

<template>
  <div class="no-print fixed bottom-4 right-4 z-50 flex flex-col gap-2 w-full max-w-sm sm:max-w-md pointer-events-none">
    <transition-group name="toast" tag="div" class="flex flex-col gap-2">
      <div 
        v-for="toast in uiStore.toasts" 
        :key="toast.id"
        class="pointer-events-auto flex items-start gap-3 p-4 rounded-lg shadow-lg border border-line"
        :class="[
          'animate-slide-up',
          toast.type === 'success' && 'bg-success-50 dark:bg-success-900/30 border-success-200 dark:border-success-800',
          toast.type === 'error' && 'bg-danger-50 dark:bg-danger-900/30 border-danger-200 dark:border-danger-800',
          toast.type === 'warning' && 'bg-warning-50 dark:bg-warning-900/30 border-warning-200 dark:border-warning-800',
          toast.type === 'info' && 'bg-primary-50 dark:bg-primary-900/30 border-primary-200 dark:border-primary-800',
        ]"
      >
        <div class="flex-1 min-w-0">
          <div class="flex items-start gap-2">
            <div :class="[
              'flex-shrink-0 w-5 h-5 rounded-full flex items-center justify-center',
              toast.type === 'success' && 'bg-success-500',
              toast.type === 'error' && 'bg-danger-500',
              toast.type === 'warning' && 'bg-warning-500',
              toast.type === 'info' && 'bg-primary-500',
            ]">
              <svg v-if="toast.type === 'success'" class="w-3 h-3 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <svg v-else-if="toast.type === 'error'" class="w-3 h-3 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <svg v-else-if="toast.type === 'warning'" class="w-3 h-3 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
              <svg v-else class="w-3 h-3 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
            <p class="text-sm text-ink dark:text-white">{{ toast.message }}</p>
          </div>
          <button 
            @click="uiStore.removeToast(toast.id)"
            class="flex-shrink-0 p-1 rounded hover:bg-black/10 dark:hover:bg-white/10 transition-colors"
            aria-label="Dismiss"
          >
            <svg class="w-4 h-4 text-muted" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
      </div>
    </transition-group>
  </div>
</template>