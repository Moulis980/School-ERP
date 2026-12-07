<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { activeSection, type ClientNavSection } from './nav'
import { useAuthStore } from '@/stores/auth'

interface Props {
  nav: ClientNavSection[]
}

const props = defineProps<Props>()
const route = useRoute()
const authStore = useAuthStore()

const currentSection = computed(() => activeSection(props.nav, route.path))
</script>

<template>
  <div v-if="currentSection && currentSection.children && currentSection.children.length > 0" class="mx-auto max-w-7xl px-3 pb-3 sm:px-6">
    <nav class="flex gap-1 overflow-x-auto pb-2" aria-label="Section navigation">
      <router-link
        v-for="child in currentSection.children"
        :key="child.href"
        :to="child.href"
        :aria-current="route.path === child.href ? 'page' : undefined"
        class="whitespace-nowrap px-3 py-1.5 text-sm font-medium rounded-lg transition-colors duration-150"
        :class="route.path === child.href 
          ? 'bg-brand-300 text-on-brand' 
          : 'text-muted hover:bg-surface-2 hover:text-ink'"
      >
        {{ child.label }}
      </router-link>
    </nav>
  </div>
</template>