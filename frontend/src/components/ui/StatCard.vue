<script setup lang="ts">
import { computed } from 'vue'

interface Props {
  label: string
  value: string | number
  hint?: string
  icon: any
  color?: string
  href?: string
}

const props = defineProps<Props>()

const colorClasses: Record<string, string> = {
  blue: 'bg-blue-50 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 border-blue-200 dark:border-blue-800',
  green: 'bg-green-50 dark:bg-green-900/30 text-green-700 dark:text-green-300 border-green-200 dark:border-green-800',
  red: 'bg-red-50 dark:bg-red-900/30 text-red-700 dark:text-red-300 border-red-200 dark:border-red-800',
  amber: 'bg-amber-50 dark:bg-amber-900/30 text-amber-700 dark:text-amber-300 border-amber-200 dark:border-amber-800',
  purple: 'bg-purple-50 dark:bg-purple-900/30 text-purple-700 dark:text-purple-300 border-purple-200 dark:border-purple-800',
  indigo: 'bg-indigo-50 dark:bg-indigo-900/30 text-indigo-700 dark:text-indigo-300 border-indigo-200 dark:border-indigo-800',
  gray: 'bg-gray-50 dark:bg-gray-900/30 text-gray-700 dark:text-gray-300 border-gray-200 dark:border-gray-800',
}

const colorClass = computed(() => {
  const color = props.color || 'blue'
  return (colorClasses as Record<string, string>)[color] || colorClasses.blue
})
</script>

<template>
  <a v-if="href" :href="href" class="block">
    <div 
      class="rounded-xl border p-5 transition-all duration-200 hover:shadow-lg"
      :class="[colorClass, href && 'cursor-pointer']"
    >
      <div class="flex items-start justify-between gap-4">
        <div class="min-w-0 flex-1">
          <p class="text-sm font-medium text-muted dark:text-gray-400 truncate">{{ label }}</p>
          <p class="mt-1 text-2xl font-bold text-ink dark:text-white tabular-nums">{{ value }}</p>
          <p v-if="hint" class="mt-1 text-xs text-muted dark:text-gray-500">{{ hint }}</p>
        </div>
        <div class="shrink-0 p-2.5 rounded-lg" :class="colorClass">
          <component :is="icon" class="w-5 h-5" />
        </div>
      </div>
    </div>
  </a>
  <div v-else>
    <div 
      class="rounded-xl border p-5"
      :class="colorClass"
    >
      <div class="flex items-start justify-between gap-4">
        <div class="min-w-0 flex-1">
          <p class="text-sm font-medium text-muted dark:text-gray-400 truncate">{{ label }}</p>
          <p class="mt-1 text-2xl font-bold text-ink dark:text-white tabular-nums">{{ value }}</p>
          <p v-if="hint" class="mt-1 text-xs text-muted dark:text-gray-500">{{ hint }}</p>
        </div>
        <div class="shrink-0 p-2.5 rounded-lg" :class="colorClass">
          <component :is="icon" class="w-5 h-5" />
        </div>
      </div>
    </div>
  </div>
</template>