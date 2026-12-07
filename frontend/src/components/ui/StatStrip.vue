<script setup lang="ts">
interface Props {
  items: Array<{
    label: string
    value: string | number
    hint?: string
    href?: string
  }>
}

const props = defineProps<Props>()
</script>

<template>
  <div class="overflow-x-auto">
    <div class="flex gap-3 min-w-max px-1 pb-1">
      <a 
        v-for="item in items" 
        :key="item.label" 
        :href="item.href"
        class="flex flex-col items-center gap-1.5 px-4 py-3 min-w-[160px] bg-canvas border border-line rounded-xl transition-all duration-200 hover:shadow-md"
        :class="item.href ? 'cursor-pointer' : ''"
      >
        <span class="text-xs font-medium text-muted dark:text-gray-400 text-center">{{ item.label }}</span>
        <span class="text-xl font-bold text-ink dark:text-white tabular-nums">{{ item.value }}</span>
        <span v-if="item.hint" class="text-xs text-muted dark:text-gray-500 text-center">{{ item.hint }}</span>
      </a>
    </div>
  </div>
</template>