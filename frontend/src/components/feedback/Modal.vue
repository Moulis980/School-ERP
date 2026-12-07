<script setup lang="ts">
import { useUIStore } from '@/stores/ui'
import { watch, ref } from 'vue'

const uiStore = useUIStore()
const show = ref(false)

watch(() => uiStore.modal.isOpen, (val) => {
  show.value = val
  if (val) {
    document.body.style.overflow = 'hidden'
  } else {
    document.body.style.overflow = ''
  }
})

function handleClose() {
  uiStore.closeModal()
}

function handleOverlayClick(e: MouseEvent) {
  if (e.target === e.currentTarget) {
    handleClose()
  }
}

function handleConfirm() {
  uiStore.modal.onConfirm?.()
}

function handleCancel() {
  uiStore.modal.onCancel?.()
}
</script>

<template>
  <Transition name="modal" appear>
    <div v-if="show" class="no-print fixed inset-0 z-50 overflow-y-auto" @click="handleOverlayClick">
      <div class="flex min-h-full items-center justify-center p-4 text-center">
        <div class="fixed inset-0 bg-black/50 transition-opacity" aria-hidden="true" />
        
        <div 
          class="relative w-full max-w-lg transform overflow-hidden rounded-xl bg-canvas shadow-xl transition-all text-left"
          :class="[
            uiStore.modal.size === 'sm' && 'max-w-md',
            uiStore.modal.size === 'lg' && 'max-w-2xl',
            uiStore.modal.size === 'xl' && 'max-w-4xl',
            uiStore.modal.size === 'full' && 'max-w-full',
          ]"
          @click="($event) => $event.stopPropagation()"
        >
          <div v-if="uiStore.modal.title" class="flex items-center justify-between border-b border-line px-4 py-3">
            <h3 class="text-lg font-semibold text-ink dark:text-white">{{ uiStore.modal.title }}</h3>
            <button 
              @click="handleClose"
              class="p-1 rounded-lg hover:bg-surface-2 transition-colors text-muted hover:text-ink"
              aria-label="Close"
            >
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
          
          <div class="p-4 max-h-[70vh] overflow-y-auto">
            <component v-if="uiStore.modal.content" :is="uiStore.modal.content" />
            <slot v-else />
          </div>
          
          <div v-if="uiStore.modal.onConfirm || uiStore.modal.onCancel" class="flex items-center justify-end gap-2 border-t border-line px-4 py-3">
            <button 
              v-if="uiStore.modal.onCancel"
              @click="handleCancel"
              class="px-4 py-2 text-sm font-medium text-muted hover:text-ink hover:bg-surface-2 rounded-lg transition-colors"
            >
              Cancel
            </button>
            <button 
              v-if="uiStore.modal.onConfirm"
              @click="handleConfirm"
              class="px-4 py-2 text-sm font-medium text-white bg-primary-600 hover:bg-primary-700 rounded-lg transition-colors"
            >
              Confirm
            </button>
          </div>
        </div>
      </div>
    </div>
  </Transition>
</template>