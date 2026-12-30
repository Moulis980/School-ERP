<script setup lang="ts">
import { computed } from 'vue'
const props = defineProps<{ value: string }>()
const tone = computed(() => {
  if (/overdue|reject|absent|cancel|expired|low|fail|unpaid/i.test(props.value)) return 'red'
  if (/pending|draft|partial|waiting|due|open/i.test(props.value)) return 'gold'
  if (/active|approved|present|paid|complete|accept|issued|return|available/i.test(props.value)) return 'accent'
  return 'blue'
})
</script>
<template>
  <span class="pc-pill" :style="{color:'var(--' + tone + ')'}">{{ value }}</span>
</template>
