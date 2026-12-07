<script setup lang="ts">
import { computed } from 'vue'
import { ChevronRight, CheckCircle2 } from 'lucide-vue-next'

interface Props {
  items: Array<{
    level: 'red' | 'amber' | 'blue'
    label: string
    detail?: string
    value: string | number
    href: string
  }>
}

const props = defineProps<Props>()

const ORDER = { red: 0, amber: 1, blue: 2 }
const LIGHT_CLASS = { 
  red: 'bg-red-500 shadow-[0_0_0_4px] shadow-red-500/20', 
  amber: 'bg-amber-500 shadow-[0_0_0_4px] shadow-amber-500/20', 
  blue: 'bg-sky-500 shadow-[0_0_0_4px] shadow-sky-500/20' 
}
const WORD = { red: 'Act now', amber: 'Soon', blue: 'Follow up' }

const sortedItems = computed(() => {
  return [...props.items].sort((a, b) => ORDER[a.level] - ORDER[b.level])
})

const urgentCount = computed(() => props.items.filter(i => i.level === 'red').length)
</script>

<template>
  <section aria-labelledby="attention-title" class="overflow-hidden rounded-2xl border border-line bg-surface shadow-card">
    <div class="flex flex-wrap items-center justify-between gap-2 border-b border-line px-4 py-3.5 sm:px-5">
      <h2 id="attention-title" class="text-[15px] font-semibold text-ink dark:text-white">Needs attention today</h2>
      <p v-if="props.items.length > 0" class="text-xs text-muted">
        <span class="font-semibold text-ink dark:text-white tabular-nums">{{ props.items.length }}</span> item{{ props.items.length === 1 ? '' : 's' }}
        <span v-if="urgentCount > 0"> · <span class="font-semibold text-red-700 dark:text-red-400 tabular-nums">{{ urgentCount }}</span> to act on now</span>
      </p>
    </div>
    
    <div v-if="props.items.length === 0" class="flex items-center gap-3 px-5 py-6 text-sm text-muted">
      <CheckCircle2 class="w-5 h-5 text-emerald-600 dark:text-emerald-400" />
      All clear. Nothing is overdue or waiting for you today.
    </div>
    
    <ul v-else class="grid grid-cols-1 divide-y divide-line/70 lg:grid-flow-col lg:grid-cols-2 lg:divide-y-0"
      :style="{ '--rows': Math.ceil(sortedItems.length / 2) }">
      <li 
        v-for="(item, n) in sortedItems" 
        :key="item.label"
        :class="[
          'lg:border-line/70',
          n < Math.ceil(sortedItems.length / 2) && 'lg:border-r',
          n !== 0 && n !== Math.ceil(sortedItems.length / 2) && 'lg:border-t',
        ]"
      >
        <a :href="item.href" class="group flex items-center gap-4 px-4 py-3.5 transition-colors duration-150 hover:bg-surface-2/70 sm:px-5">
          <span aria-hidden="true" :class="['size-2 shrink-0 rounded-full', LIGHT_CLASS[item.level]]" />
          <span class="min-w-0 flex-1">
            <span class="flex flex-wrap items-baseline gap-x-2">
              <span class="min-w-0 text-sm font-medium text-ink dark:text-white">{{ item.label }}</span>
              <span :class="['shrink-0 text-[11px] font-medium', item.level === 'red' ? 'text-red-700' : item.level === 'amber' ? 'text-amber-700' : 'text-sky-700']">{{ WORD[item.level] }}</span>
            </span>
            <span v-if="item.detail" class="mt-0.5 block truncate text-xs text-muted dark:text-gray-500">{{ item.detail }}</span>
          </span>
          <span class="shrink-0 text-base font-semibold text-ink dark:text-white tabular-nums">{{ item.value }}</span>
          <ChevronRight class="w-4 h-4 shrink-0 text-muted transition-transform duration-150 group-hover:translate-x-0.5" />
        </a>
      </li>
    </ul>
  </section>
</template>