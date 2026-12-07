<script setup lang="ts">
import { useRoute } from 'vue-router'

const route = useRoute()
</script>

<template>
  <div class="space-y-6">
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold text-ink dark:text-white">{{ route.meta.title || route.name }}</h1>
        <p class="text-sm text-muted mt-1">This page is under construction</p>
      </div>
    </div>
    
    <div class="rounded-xl border border-line bg-surface p-8 text-center">
      <svg class="w-16 h-16 mx-auto text-muted" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
      </svg>
      <h3 class="mt-4 text-lg font-medium text-ink dark:text-white">Page Under Construction</h3>
      <p class="mt-2 text-muted">This feature is being developed. Check back soon!</p>
      <div class="mt-6 text-sm text-muted">
        Route: {{ $route.fullPath }}
      </div>
    </div>
  </div>
</template>