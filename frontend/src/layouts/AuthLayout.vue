<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { GraduationCap } from 'lucide-vue-next'
import CampusArt from '@/views/staff/CampusArt.vue'
import '@/views/staff/staff.css'

const route = useRoute()
const target = computed(() => String(route.query.redirect || '').split(/[?#]/)[0])
const store = computed(() => target.value === '/uniforms')
const title = computed(() => store.value ? 'Uniform store' : target.value === '/hostel' ? 'Hostel office' : 'School portal')
</script>

<template>
  <main class="sp sp-auth" :class="{ store }">
    <div class="sp-login">
      <section class="sp-hero">
        <strong><GraduationCap/> School ERP</strong>
        <h1>{{ title }}</h1>
        <CampusArt :hostel="!store"/>
      </section>
      <section>
        <h2>Welcome back</h2>
        <p>Sign in with your school account.</p>
        <router-view/>
      </section>
    </div>
  </main>
</template>
