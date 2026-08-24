<template>
  <div class="min-h-screen bg-background">
    <header class="sticky top-0 z-20 border-b border-border bg-surface/95 backdrop-blur">
      <div class="max-w-[1600px] mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
        <div class="flex items-center gap-3 min-w-0">
          <div class="w-9 h-9 rounded-lg bg-foreground text-white flex items-center justify-center flex-shrink-0">
            <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.7" aria-hidden="true">
              <path stroke-linecap="round" stroke-linejoin="round" d="M9 12.75 11.25 15 15 9.75m-3-7.036A11.959 11.959 0 0 1 3.598 6 11.99 11.99 0 0 0 3 9.749c0 5.592 3.824 10.29 9 11.623 5.176-1.332 9-6.03 9-11.622 0-1.31-.21-2.571-.598-3.751h-.152c-3.196 0-6.1-1.248-8.25-3.285Z" />
            </svg>
          </div>
          <div class="min-w-0">
            <div class="flex items-center gap-2">
              <h1 class="text-base font-bold text-foreground truncate">HCheck Audit</h1>
              <span class="px-2 py-0.5 rounded-md bg-muted text-foreground/60 text-[11px] font-semibold">READ ONLY</span>
            </div>
            <p class="text-xs text-foreground/45 truncate">สำหรับผู้ตรวจสอบที่ได้รับสิทธิ์เท่านั้น</p>
          </div>
        </div>
        <div class="flex items-center gap-3">
          <div class="hidden sm:block text-right">
            <p class="text-sm font-medium text-foreground">{{ auth.state.user?.full_name }}</p>
            <p class="text-xs text-foreground/45">{{ auth.state.user?.employee_id }}</p>
          </div>
          <button
            type="button"
            class="min-h-[44px] px-4 rounded-lg border border-border text-sm font-semibold text-foreground/70 hover:bg-muted focus:outline-none focus:ring-2 focus:ring-primary/30"
            @click="logout"
          >
            ออกจากระบบ
          </button>
        </div>
      </div>
    </header>

    <main class="max-w-[1600px] mx-auto px-4 sm:px-6 lg:px-8 py-6 lg:py-8">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { useAuth } from '../stores/auth'

const router = useRouter()
const auth = useAuth()

async function logout() {
  await auth.logout()
  router.replace('/login')
}
</script>
