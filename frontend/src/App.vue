<template>
  <div class="min-h-screen bg-background flex">
    <aside class="w-64 bg-foreground text-white flex flex-col fixed h-screen z-20">
      <div class="p-6 border-b border-white/10">
        <div class="flex items-center gap-3">
          <div class="w-9 h-9 bg-primary rounded-lg flex items-center justify-center">
            <svg class="w-5 h-5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
              <path stroke-linecap="round" stroke-linejoin="round" d="M9 12.75L11.25 15 15 9.75m-3-7.036A11.959 11.959 0 013.598 6 11.99 11.99 0 003 9.749c0 5.592 3.824 10.29 9 11.623 5.176-1.332 9-6.03 9-11.622 0-1.31-.21-2.571-.598-3.751h-.152c-3.196 0-6.1-1.248-8.25-3.285z" />
            </svg>
          </div>
          <div>
            <h1 class="text-base font-bold">HCheck</h1>
            <p class="text-xs text-white/50">Admin Dashboard</p>
          </div>
        </div>
      </div>
      <nav class="flex-1 p-3 space-y-0.5 overflow-auto">
        <div v-for="group in navGroups" :key="group.label" class="mb-4">
          <div class="text-[11px] text-white/30 uppercase tracking-wider px-3 mb-1.5 font-semibold">{{ group.label }}</div>
          <router-link
            v-for="item in group.items"
            :key="item.to"
            :to="adminRoute(item.to)"
            class="flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-all duration-150 min-h-[40px]"
            :class="isActive(adminRoute(item.to)) ? 'bg-primary text-white font-semibold' : 'text-white/60 hover:text-white hover:bg-white/5'"
          >
            <span v-html="item.icon" class="w-5 h-5 flex-shrink-0"></span>
            {{ item.label }}
          </router-link>
        </div>
      </nav>
      <div class="p-3 border-t border-white/10">
        <button
          type="button"
          class="w-full px-3 py-2.5 rounded-lg text-sm text-white/60 hover:text-white hover:bg-white/5 text-left"
          @click="logout"
        >
          ออกจากระบบ
        </button>
      </div>
    </aside>
    <main class="flex-1 ml-64 p-8 overflow-auto min-h-screen">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { useRoute, useRouter } from 'vue-router'
import { useAuth } from './stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuth()

const navGroups = [
  {
    label: 'ภาพรวม',
    items: [
      { to: '/dashboard', label: 'Dashboard', icon: '<svg fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5"><path stroke-linecap="round" stroke-linejoin="round" d="M3.75 6A2.25 2.25 0 016 3.75h2.25A2.25 2.25 0 0110.5 6v2.25a2.25 2.25 0 01-2.25 2.25H6a2.25 2.25 0 01-2.25-2.25V6zM3.75 15.75A2.25 2.25 0 016 13.5h2.25a2.25 2.25 0 012.25 2.25V18a2.25 2.25 0 01-2.25 2.25H6A2.25 2.25 0 013.75 18v-2.25zM13.5 6a2.25 2.25 0 012.25-2.25H18A2.25 2.25 0 0120.25 6v2.25A2.25 2.25 0 0118 10.5h-2.25a2.25 2.25 0 01-2.25-2.25V6zM13.5 15.75a2.25 2.25 0 012.25-2.25H18a2.25 2.25 0 012.25 2.25V18A2.25 2.25 0 0118 20.25h-2.25A2.25 2.25 0 0113.5 18v-2.25z" /></svg>' },
    ],
  },
  {
    label: 'นำเข้าข้อมูล',
    items: [
      { to: '/upload', label: 'Upload Excel', icon: '<svg fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5"><path stroke-linecap="round" stroke-linejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" /></svg>' },
    ],
  },
  {
    label: 'จัดการข้อมูล',
    items: [
      { to: '/manage/personnel', label: 'พนักงาน', icon: '<svg fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5"><path stroke-linecap="round" stroke-linejoin="round" d="M15 19.128a9.38 9.38 0 002.625.372 9.337 9.337 0 004.121-.952 4.125 4.125 0 00-7.533-2.493M15 19.128v-.003c0-1.113-.285-2.16-.786-3.07M15 19.128v.106A12.318 12.318 0 018.624 21c-2.331 0-4.512-.645-6.374-1.766l-.001-.109a6.375 6.375 0 0111.964-3.07M12 6.375a3.375 3.375 0 11-6.75 0 3.375 3.375 0 016.75 0zm8.25 2.25a2.625 2.625 0 11-5.25 0 2.625 2.625 0 015.25 0z" /></svg>' },
      { to: '/manage/vaccinations', label: 'ประวัติวัคซีน', icon: '<svg fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5"><path stroke-linecap="round" stroke-linejoin="round" d="M21 8.25c0-2.485-2.099-4.5-4.688-4.5-1.935 0-3.597 1.126-4.312 2.733-.715-1.607-2.377-2.733-4.313-2.733C5.1 3.75 3 5.765 3 8.25c0 7.22 9 12 9 12s9-4.78 9-12z" /></svg>' },
      { to: '/manage/immunities', label: 'ประวัติภูมิคุ้มกัน', icon: '<svg fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5"><path stroke-linecap="round" stroke-linejoin="round" d="M9.75 3.104v5.714a2.25 2.25 0 01-.659 1.591L5 14.5M9.75 3.104c-.251.023-.501.05-.75.082m.75-.082a24.301 24.301 0 014.5 0m0 0v5.714c0 .597.237 1.17.659 1.591L19.8 15.3M14.25 3.104c.251.023.501.05.75.082M19.8 15.3l-1.57.393A9.065 9.065 0 0112 15a9.065 9.065 0 00-6.23.693L5 14.5" /></svg>' },
    ],
  },
  {
    label: 'แคมเปญ & หลักฐาน',
    items: [
      { to: '/campaigns', label: 'จัดการแคมเปญ', icon: '<svg fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5"><path stroke-linecap="round" stroke-linejoin="round" d="M6.75 3v2.25M17.25 3v2.25M3 18.75V7.5a2.25 2.25 0 012.25-2.25h13.5A2.25 2.25 0 0121 7.5v11.25m-18 0A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75m-18 0v-7.5A2.25 2.25 0 015.25 9h13.5A2.25 2.25 0 0121 11.25v7.5" /></svg>' },
      { to: '/evidence', label: 'ตรวจสอบหลักฐาน', icon: '<svg fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5"><path stroke-linecap="round" stroke-linejoin="round" d="M2.036 12.322a1.012 1.012 0 010-.639C3.423 7.51 7.36 4.5 12 4.5c4.638 0 8.573 3.007 9.963 7.178.07.207.07.431 0 .639C20.577 16.49 16.64 19.5 12 19.5c-4.638 0-8.573-3.007-9.963-7.178z" /><path stroke-linecap="round" stroke-linejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" /></svg>' },
    ],
  },
]

function isActive(to) {
  return route.path === to || route.path.startsWith(to + '/')
}

function adminRoute(to) {
  if (to === '/upload') return '/admin/import'
  return `/admin${to}`
}

async function logout() {
  await auth.logout()
  router.replace('/login')
}
</script>
