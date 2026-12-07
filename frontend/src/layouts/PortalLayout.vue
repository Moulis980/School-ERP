<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useUIStore } from '@/stores/ui'
import PortalSidebar from '@/components/layout/PortalSidebar.vue'
import PortalNavbar from '@/components/layout/PortalNavbar.vue'

const route = useRoute()
const authStore = useAuthStore()
const uiStore = useUIStore()

const isParentPortal = computed(() => route.path.startsWith('/parent'))
const isDriverPortal = computed(() => route.path.startsWith('/driver'))

const portalConfig = computed(() => {
  if (isParentPortal.value) {
    return {
      title: 'Parent Portal',
      logo: 'GraduationCap',
      nav: [
        { href: '/parent', label: 'Dashboard', icon: 'LayoutDashboard' },
        { href: '/parent/child/1', label: 'My Children', icon: 'Users' },
        { href: '/parent/fees', label: 'Fees', icon: 'CreditCard' },
        { href: '/parent/attendance', label: 'Attendance', icon: 'Calendar' },
        { href: '/parent/uniforms', label: 'Uniform Orders', icon: 'Shirt' },
        { href: '/parent/transport', label: 'Bus Tracking', icon: 'Bus' },
        { href: '/parent/notifications', label: 'Notifications', icon: 'Bell' },
      ],
      user: authStore.user,
    }
  }
  return {
    title: 'Driver Portal',
    logo: 'Bus',
    nav: [
      { href: '/driver', label: 'Dashboard', icon: 'LayoutDashboard' },
      { href: '/driver/trips', label: 'My Trips', icon: 'MapPin' },
      { href: '/driver/boarding', label: 'Boarding', icon: 'ClipboardCheck' },
      { href: '/driver/emergency', label: 'Emergency', icon: 'AlertTriangle' },
      { href: '/driver/notifications', label: 'Notifications', icon: 'Bell' },
    ],
    user: authStore.user,
  }
})
</script>

<template>
  <div class="min-h-screen bg-surface-2 dark:bg-surface-1">
    <PortalSidebar 
      :title="portalConfig.title" 
      :logo="portalConfig.logo" 
      :nav="portalConfig.nav" 
      :open="uiStore.sidebarOpen" 
      @close="uiStore.closeSidebar"
      :user="portalConfig.user"
    />
    
    <div class="lg:pl-64">
      <PortalNavbar 
        :title="portalConfig.title" 
        :user="portalConfig.user" 
        @menu-click="uiStore.openSidebar"
      />
      
      <main class="p-4 sm:p-6 lg:p-8">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>
    </div>
  </div>
</template>