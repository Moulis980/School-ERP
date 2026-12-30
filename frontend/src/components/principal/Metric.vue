<script setup lang="ts">
import type { Component } from 'vue'
defineProps<{label:string;value:string | number;icon:Component;color:string}>()
const tones:Record<string,string> = {green:'accent',orange:'gold',amber:'gold',purple:'violet',indigo:'violet',pink:'red'}
</script>
<template>
  <div class="pc-panel metric">
    <div class="pc-line"><component :is="icon" :style="{color:'var(--'+(tones[color] || color)+')'}"/>{{ label }}</div>
    <strong>{{ value ?? '—' }}</strong>
  </div>
</template>
<style scoped>
.metric { padding:17px; min-width:0 }
.metric div { color:var(--muted); font-size:13px; font-weight:500 }
.metric strong { display:block; margin-top:8px; font-size:23px; letter-spacing:-.5px; overflow-wrap:anywhere }
</style>
