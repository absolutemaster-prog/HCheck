<template>
  <div>
    <div class="mb-8">
      <h1 class="text-2xl font-bold text-foreground">ตรวจสอบหลักฐาน</h1>
      <p class="text-sm text-foreground/50 mt-1">รายการที่พนักงานอัปโหลดรูปหลักฐานเข้ามา</p>
    </div>

    <div v-if="loading" class="space-y-4">
      <div v-for="i in 3" :key="i" class="bg-surface rounded-xl border border-border p-6 animate-pulse">
        <div class="flex items-start gap-6">
          <div class="flex-1 space-y-3">
            <div class="h-5 bg-muted rounded w-48"></div>
            <div class="h-4 bg-muted rounded w-64"></div>
          </div>
          <div class="w-48 h-32 bg-muted rounded-lg"></div>
        </div>
      </div>
    </div>

    <div v-else-if="pending.length === 0" class="bg-surface rounded-xl border border-border border-dashed p-16 text-center">
      <svg class="w-12 h-12 text-foreground/15 mx-auto mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1">
        <path stroke-linecap="round" stroke-linejoin="round" d="M9 12.75L11.25 15 15 9.75M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
      <p class="text-foreground/40 font-medium">ไม่มีหลักฐานที่ต้องตรวจสอบ</p>
      <p class="text-sm text-foreground/30 mt-1">รายการทั้งหมดได้รับการตรวจสอบแล้ว</p>
    </div>

    <div v-else class="space-y-4">
      <div
        v-for="item in pending"
        :key="item.id"
        class="bg-surface rounded-xl border border-border p-6 transition-all duration-200 hover:shadow-sm"
      >
        <div class="flex items-start gap-5">
          <div class="flex-1 min-w-0">
            <div class="flex items-center gap-2 mb-2">
              <span class="px-2.5 py-1 bg-warning-light text-warning rounded-lg text-xs font-semibold">
                รอตรวจสอบ
              </span>
              <span class="text-xs text-foreground/40">
                {{ item.record_type === 'vaccination' ? 'วัคซีน' : 'ภูมิคุ้มกัน' }}
              </span>
            </div>
            <h3 class="font-bold text-foreground">{{ item.employee_name }}</h3>
            <p class="text-sm text-foreground/50 mt-1">{{ item.detail }}</p>
          </div>

          <div v-if="item.evidence_file_url" class="w-40 h-28 bg-muted rounded-xl overflow-hidden flex-shrink-0 border border-border">
            <img :src="item.evidence_file_url" class="w-full h-full object-cover" @error="e => e.target.style.display='none'" alt="หลักฐาน" />
          </div>

          <div class="flex flex-col gap-2 flex-shrink-0">
            <button
              @click="verify(item, true)"
              :disabled="verifying[item.id]"
              class="px-5 py-2.5 bg-success hover:bg-success/90 disabled:bg-foreground/10 text-white rounded-xl text-sm font-semibold transition-all duration-200 min-h-[44px] flex items-center justify-center gap-1.5"
            >
              <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M4.5 12.75l6 6 9-13.5" />
              </svg>
              อนุมัติ
            </button>
            <button
              @click="verify(item, false)"
              :disabled="verifying[item.id]"
              class="px-5 py-2.5 bg-danger hover:bg-danger/90 disabled:bg-foreground/10 text-white rounded-xl text-sm font-semibold transition-all duration-200 min-h-[44px] flex items-center justify-center gap-1.5"
            >
              <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
              ปฏิเสธ
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import api from '../api'

const loading = ref(true)
const pending = ref([])
const verifying = reactive({})

async function loadData() {
  loading.value = true
  try {
    const res = await api.get('/admin/evidence', { params: { limit: 100 } })
    pending.value = res.data.items
  } finally {
    loading.value = false
  }
}

async function verify(item, approved) {
  verifying[item.id] = true
  try {
    await api.put(`/admin/evidence/${item.record_type}/${item.id}/verify?approved=${approved}`)
    pending.value = pending.value.filter(i => i.id !== item.id)
  } catch {
    alert('เกิดข้อผิดพลาด กรุณาลองใหม่')
  } finally {
    verifying[item.id] = false
  }
}

onMounted(loadData)
</script>
