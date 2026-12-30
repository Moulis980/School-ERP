<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { LayoutDashboard, ClipboardList, Users, ClipboardCheck, CalendarCheck, CheckSquare, GraduationCap,
  PencilRuler, Shirt, IndianRupee, IdCard, Bus, LibraryBig, BedDouble, Boxes, FileBarChart,
  Megaphone, Settings, LogOut, BookOpenCheck, CalendarRange, School } from 'lucide-vue-next'
import type { NavSection } from '@/components/layout/nav'
import { useAuthStore } from '@/stores/auth'
const props = defineProps<{items: NavSection[]; active?: string}>()
defineEmits<{ close: [] }>()
const router = useRouter()
const auth = useAuthStore()
const icons: Record<string, typeof Users> = {LayoutDashboard, ClipboardList, Users, ClipboardCheck, CalendarCheck,
  CheckSquare, GraduationCap, PencilRuler, Shirt, IndianRupee, IdCard, Bus, LibraryBig, BedDouble, Boxes,
  FileBarChart, Megaphone, Settings}
const groupName = (s:NavSection) => ['Insights','Communication','Administration'].includes(s.group) ? 'Management' : s.group
const groups = computed(() => [...new Set(props.items.map(groupName))].map(group => ({
  group, links: props.items.filter(s => groupName(s) === group)
})))
const name = computed(() => auth.user?.full_name || 'User')
async function signOut() {
  await auth.logout()
  await router.replace('/login')
}
</script>
<template>
  <div class="pc-rail">
    <div class="pc-logo"><span><School/></span>School ERP<slot/></div>
    <nav aria-label="School pages">
      <section v-for="group in groups" :key="group.group">
        <h2 v-if="group.group !== 'Overview'">{{ group.group }}</h2>
        <RouterLink v-for="s in group.links" :key="s.href" :to="s.href" :class="{chosen: s.href === active}" @click="$emit('close')">
          <component :is="s.href === '/teaching' ? BookOpenCheck : s.href === '/attendance' ? CalendarRange : icons[s.icon]"/>
          {{ s.key }}
        </RouterLink>
      </section>
    </nav>
    <footer>
      <span class="pc-avatar">{{ name.split(' ').slice(0,2).map(w => w[0]).join('').toUpperCase() }}</span>
      <div><strong>{{ name }}</strong><span>{{ auth.hasRole('Principal') ? 'Principal' : auth.user?.roles?.[0] }}</span></div>
      <button title="Sign out" aria-label="Sign out" @click="signOut"><LogOut/></button>
    </footer>
  </div>
</template>
