<template>
  <div>
    <div class="mb-8">
      <h1 class="text-2xl font-bold text-foreground">Dashboard</h1>
      <p class="text-sm text-foreground/50 mt-1">ภาพรวมระบบ HCheck</p>
    </div>

    <div v-if="loading" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      <div v-for="i in 4" :key="i" class="bg-surface rounded-xl border border-border p-6 animate-pulse">
        <div class="h-4 bg-muted rounded w-24 mb-3"></div>
        <div class="h-8 bg-muted rounded w-16"></div>
      </div>
    </div>

    <template v-else>
      <!-- Stats Cards -->
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <div class="bg-surface rounded-xl border border-border p-6">
          <div class="flex items-center gap-3 mb-3">
            <div class="w-10 h-10 bg-primary-light rounded-lg flex items-center justify-center">
              <svg class="w-5 h-5 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
                <path stroke-linecap="round" stroke-linejoin="round" d="M15 19.128a9.38 9.38 0 002.625.372 9.337 9.337 0 004.121-.952 4.125 4.125 0 00-7.533-2.493M15 19.128v-.003c0-1.113-.285-2.16-.786-3.07M15 19.128v.106A12.318 12.318 0 018.624 21c-2.331 0-4.512-.645-6.374-1.766l-.001-.109a6.375 6.375 0 0111.964-3.07M12 6.375a3.375 3.375 0 11-6.75 0 3.375 3.375 0 016.75 0zm8.25 2.25a2.625 2.625 0 11-5.25 0 2.625 2.625 0 015.25 0z" />
              </svg>
            </div>
            <span class="text-sm font-medium text-foreground/60">พนักงานทั้งหมด</span>
          </div>
          <div class="text-3xl font-bold text-foreground">{{ stats.totalPersonnel }}</div>
        </div>

        <div class="bg-surface rounded-xl border border-border p-6">
          <div class="flex items-center gap-3 mb-3">
            <div class="w-10 h-10 bg-success-light rounded-lg flex items-center justify-center">
              <svg class="w-5 h-5 text-success" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
                <path stroke-linecap="round" stroke-linejoin="round" d="M9 12.75L11.25 15 15 9.75M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
            <span class="text-sm font-medium text-foreground/60">มีภูมิคุ้มกันแล้ว</span>
          </div>
          <div class="text-3xl font-bold text-success">{{ stats.withImmunity }}</div>
        </div>

        <div class="bg-surface rounded-xl border border-border p-6">
          <div class="flex items-center gap-3 mb-3">
            <div class="w-10 h-10 bg-warning-light rounded-lg flex items-center justify-center">
              <svg class="w-5 h-5 text-warning" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
                <path stroke-linecap="round" stroke-linejoin="round" d="M12 9v3.75m9-.75a9 9 0 11-18 0 9 9 0 0118 0zm-9 3.75h.008v.008H12v-.008z" />
              </svg>
            </div>
            <span class="text-sm font-medium text-foreground/60">รอตรวจสอบหลักฐาน</span>
          </div>
          <div class="text-3xl font-bold text-warning">{{ stats.pendingEvidence }}</div>
        </div>

        <div class="bg-surface rounded-xl border border-border p-6">
          <div class="flex items-center gap-3 mb-3">
            <div class="w-10 h-10 bg-primary-light rounded-lg flex items-center justify-center">
              <svg class="w-5 h-5 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
                <path stroke-linecap="round" stroke-linejoin="round" d="M6.75 3v2.25M17.25 3v2.25M3 18.75V7.5a2.25 2.25 0 012.25-2.25h13.5A2.25 2.25 0 0121 7.5v11.25m-18 0A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75m-18 0v-7.5A2.25 2.25 0 015.25 9h13.5A2.25 2.25 0 0121 11.25v7.5" />
              </svg>
            </div>
            <span class="text-sm font-medium text-foreground/60">แคมเปญ Active</span>
          </div>
          <div class="text-3xl font-bold text-primary">{{ stats.activeCampaigns }}</div>
        </div>
      </div>

      <!-- Quick Actions -->
      <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
        <router-link to="/upload" class="bg-surface rounded-xl border border-border p-6 hover:border-primary/30 hover:shadow-md transition-all duration-200 group cursor-pointer">
          <div class="w-10 h-10 bg-primary-light rounded-lg flex items-center justify-center mb-3 group-hover:bg-primary group-hover:text-white transition-colors">
            <svg class="w-5 h-5 text-primary group-hover:text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
              <path stroke-linecap="round" stroke-linejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
            </svg>
          </div>
          <h3 class="font-semibold text-foreground mb-1">นำเข้าข้อมูล</h3>
          <p class="text-sm text-foreground/50">อัปโหลดไฟล์ Excel พนักงาน / วัคซีน / ภูมิคุ้มกัน</p>
        </router-link>

        <router-link to="/campaigns" class="bg-surface rounded-xl border border-border p-6 hover:border-primary/30 hover:shadow-md transition-all duration-200 group cursor-pointer">
          <div class="w-10 h-10 bg-primary-light rounded-lg flex items-center justify-center mb-3 group-hover:bg-primary group-hover:text-white transition-colors">
            <svg class="w-5 h-5 text-primary group-hover:text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
              <path stroke-linecap="round" stroke-linejoin="round" d="M6.75 3v2.25M17.25 3v2.25M3 18.75V7.5a2.25 2.25 0 012.25-2.25h13.5A2.25 2.25 0 0121 7.5v11.25m-18 0A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75m-18 0v-7.5A2.25 2.25 0 015.25 9h13.5A2.25 2.25 0 0121 11.25v7.5" />
            </svg>
          </div>
          <h3 class="font-semibold text-foreground mb-1">จัดการแคมเปญ</h3>
          <p class="text-sm text-foreground/50">สร้างแบบสำรวจวัคซีนและดูผลลัพธ์</p>
        </router-link>

        <router-link to="/evidence" class="bg-surface rounded-xl border border-border p-6 hover:border-primary/30 hover:shadow-md transition-all duration-200 group cursor-pointer">
          <div class="w-10 h-10 bg-warning-light rounded-lg flex items-center justify-center mb-3 group-hover:bg-warning group-hover:text-white transition-colors">
            <svg class="w-5 h-5 text-warning group-hover:text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
              <path stroke-linecap="round" stroke-linejoin="round" d="M2.036 12.322a1.012 1.012 0 010-.639C3.423 7.51 7.36 4.5 12 4.5c4.638 0 8.573 3.007 9.963 7.178.07.207.07.431 0 .639C20.577 16.49 16.64 19.5 12 19.5c-4.638 0-8.573-3.007-9.963-7.178z" /><path stroke-linecap="round" stroke-linejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
            </svg>
          </div>
          <h3 class="font-semibold text-foreground mb-1">ตรวจสอบหลักฐาน</h3>
          <p class="text-sm text-foreground/50">อนุมัติหรือปฏิเสธหลักฐานที่พนักงานอัปโหลด</p>
        </router-link>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '../api'

const loading = ref(true)
const stats = ref({
  totalPersonnel: 0,
  withImmunity: 0,
  pendingEvidence: 0,
  activeCampaigns: 0,
})

onMounted(async () => {
  try {
    const res = await api.get('/admin/dashboard')
    stats.value.totalPersonnel = res.data.total_personnel
    stats.value.withImmunity = res.data.with_immunity
    stats.value.pendingEvidence = res.data.pending_evidence
    stats.value.activeCampaigns = res.data.active_campaigns
  } finally {
    loading.value = false
  }
})
</script>
