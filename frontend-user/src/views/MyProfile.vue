<template>
  <div class="min-h-dvh bg-background">
    <header class="bg-surface border-b border-border sticky top-0 z-10">
      <div class="max-w-lg mx-auto px-5 py-4 flex items-center justify-between">
        <h1 class="text-xl font-bold text-foreground">ข้อมูลของฉัน</h1>
        <button @click="logout" class="text-sm text-foreground/50 hover:text-danger transition-colors min-h-[44px] min-w-[44px] flex items-center justify-center" aria-label="ออกจากระบบ">
          <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
            <path stroke-linecap="round" stroke-linejoin="round" d="M15.75 9V5.25A2.25 2.25 0 0013.5 3h-6a2.25 2.25 0 00-2.25 2.25v13.5A2.25 2.25 0 007.5 21h6a2.25 2.25 0 002.25-2.25V15m3 0l3-3m0 0l-3-3m3 3H9" />
          </svg>
        </button>
      </div>
    </header>

    <main class="max-w-lg mx-auto px-5 py-6 pb-24">
      <div v-if="loading" class="space-y-4">
        <div class="bg-surface rounded-2xl border border-border p-6 animate-pulse">
          <div class="flex items-center gap-4">
            <div class="w-14 h-14 bg-muted rounded-full"></div>
            <div class="flex-1 space-y-2">
              <div class="h-5 bg-muted rounded w-32"></div>
              <div class="h-4 bg-muted rounded w-48"></div>
            </div>
          </div>
        </div>
      </div>

      <template v-else>
        <!-- Profile Card -->
        <div class="bg-surface rounded-2xl border border-border p-6 mb-5">
          <div class="flex items-center gap-4">
            <div class="w-14 h-14 bg-primary-light rounded-full flex items-center justify-center flex-shrink-0">
              <span class="text-xl font-bold text-primary">{{ profile?.full_name?.charAt(0) }}</span>
            </div>
            <div class="min-w-0">
              <h2 class="text-lg font-bold text-foreground truncate">{{ profile?.full_name }}</h2>
              <p class="text-sm text-foreground/50 truncate">{{ profile?.employee_id }} · {{ profile?.department || '-' }}</p>
            </div>
          </div>
        </div>

        <!-- Active Survey Banner -->
        <div v-if="activeSurvey && !surveySubmitted" class="bg-primary-light border-2 border-primary/20 rounded-2xl p-5 mb-5">
          <div class="flex items-center gap-2 mb-3">
            <span class="w-2.5 h-2.5 bg-primary rounded-full animate-pulse flex-shrink-0"></span>
            <span class="text-sm font-semibold text-primary">แบบสำรวจวัคซีน</span>
          </div>
          <h3 class="font-bold text-foreground mb-1">{{ activeSurvey.campaign_name }}</h3>
          <p class="text-sm text-foreground/60 mb-4">{{ activeSurvey.vaccine_type || 'วัคซีนทั่วไป' }}</p>

          <div class="space-y-3">
            <button
              @click="submitSurvey(true)"
              :disabled="surveyLoading"
              class="w-full py-3.5 bg-primary hover:bg-primary-dark disabled:bg-foreground/20 text-white rounded-xl font-semibold transition-all duration-200 active:scale-[0.98] min-h-[52px] flex items-center justify-center gap-2"
            >
              <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M4.5 12.75l6 6 9-13.5" />
              </svg>
              ต้องการฉีดวัคซีน
            </button>
            <button
              @click="showDeclineForm = true"
              class="w-full py-3.5 bg-surface border-2 border-border hover:border-foreground/20 text-foreground rounded-xl font-semibold transition-all duration-200 active:scale-[0.98] min-h-[52px]"
            >
              ไม่ต้องการฉีด
            </button>
          </div>

          <div v-if="showDeclineForm" class="mt-4 space-y-3">
            <textarea
              v-model="declineReason"
              placeholder="กรุณาระบุเหตุผล (ไม่บังคับ)"
              rows="2"
              class="w-full px-4 py-3 border-2 border-border rounded-xl text-sm focus:border-primary border-none outline-2 outline-border focus:outline-primary transition-colors resize-none"
            ></textarea>
            <button
              @click="submitSurvey(false)"
              :disabled="surveyLoading"
              class="w-full py-3 bg-danger hover:bg-danger/90 disabled:bg-foreground/20 text-white rounded-xl font-semibold text-sm transition-all duration-200 active:scale-[0.98] min-h-[48px]"
            >
              {{ surveyLoading ? 'กำลังบันทึก...' : 'ยืนยันไม่ต้องการฉีด' }}
            </button>
          </div>
        </div>

        <div v-if="surveySubmitted" class="bg-success-light border-2 border-success/20 rounded-2xl p-4 mb-5 flex items-center gap-3">
          <svg class="w-6 h-6 text-success flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M9 12.75L11.25 15 15 9.75M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <span class="text-sm font-semibold text-success">ตอบแบบสำรวจแล้ว</span>
        </div>

        <!-- Vaccination Records -->
        <div class="mb-6">
          <div class="flex items-center justify-between mb-3">
            <h3 class="text-lg font-bold text-foreground">ประวัติวัคซีน</h3>
            <router-link to="/upload" class="text-sm font-semibold text-primary hover:text-primary-dark transition-colors min-h-[44px] flex items-center gap-1">
              <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M12 4.5v15m7.5-7.5h-15" />
              </svg>
              แจ้งผล
            </router-link>
          </div>
          <div v-if="vaccinations.length === 0" class="bg-surface rounded-2xl border border-border border-dashed p-8 text-center">
            <svg class="w-10 h-10 text-foreground/20 mx-auto mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1">
              <path stroke-linecap="round" stroke-linejoin="round" d="M20.25 7.5l-.625 10.632a2.25 2.25 0 01-2.247 2.118H6.622a2.25 2.25 0 01-2.247-2.118L3.75 7.5m8.25 3v6.75m0 0l-3-3m3 3l3-3M3.375 7.5h17.25c.621 0 1.125-.504 1.125-1.125v-1.5c0-.621-.504-1.125-1.125-1.125H3.375c-.621 0-1.125.504-1.125 1.125v1.5c0 .621.504 1.125 1.125 1.125z" />
            </svg>
            <p class="text-sm text-foreground/40">ยังไม่มีประวัติ</p>
          </div>
          <div v-else class="space-y-3">
            <div v-for="v in vaccinations" :key="v.id" class="bg-surface rounded-2xl border border-border p-4">
              <div class="flex items-start justify-between gap-3">
                <div class="min-w-0 flex-1">
                  <h4 class="font-semibold text-foreground">{{ v.vaccine_name }}</h4>
                  <p class="text-sm text-foreground/50 mt-0.5">เข็มที่ {{ v.dose_number || '-' }} · {{ v.date_administered }}</p>
                  <p v-if="v.location" class="text-xs text-foreground/40 mt-1">{{ v.location }}</p>
                </div>
                <span v-if="v.is_verified" class="px-2.5 py-1 bg-success-light text-success rounded-lg text-xs font-semibold flex-shrink-0">
                  ยืนยันแล้ว
                </span>
                <span v-else class="px-2.5 py-1 bg-warning-light text-warning rounded-lg text-xs font-semibold flex-shrink-0">
                  รอตรวจสอบ
                </span>
              </div>
            </div>
          </div>
        </div>

        <!-- Immunity Records -->
        <div>
          <div class="flex items-center justify-between mb-3">
            <h3 class="text-lg font-bold text-foreground">ประวัติภูมิคุ้มกัน</h3>
            <router-link to="/upload" class="text-sm font-semibold text-primary hover:text-primary-dark transition-colors min-h-[44px] flex items-center gap-1">
              <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M12 4.5v15m7.5-7.5h-15" />
              </svg>
              แจ้งผล
            </router-link>
          </div>
          <div v-if="immunities.length === 0" class="bg-surface rounded-2xl border border-border border-dashed p-8 text-center">
            <svg class="w-10 h-10 text-foreground/20 mx-auto mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1">
              <path stroke-linecap="round" stroke-linejoin="round" d="M9.75 3.104v5.714a2.25 2.25 0 01-.659 1.591L5 14.5M9.75 3.104c-.251.023-.501.05-.75.082m.75-.082a24.301 24.301 0 014.5 0m0 0v5.714c0 .597.237 1.17.659 1.591L19.8 15.3M14.25 3.104c.251.023.501.05.75.082M19.8 15.3l-1.57.393A9.065 9.065 0 0112 15a9.065 9.065 0 00-6.23.693L5 14.5m14.8.8l1.402 1.402c1.232 1.232.65 3.318-1.067 3.611A48.309 48.309 0 0112 21c-2.773 0-5.491-.235-8.135-.687-1.718-.293-2.3-2.379-1.067-3.61L5 14.5" />
            </svg>
            <p class="text-sm text-foreground/40">ยังไม่มีประวัติ</p>
          </div>
          <div v-else class="space-y-3">
            <div v-for="i in immunities" :key="i.id" class="bg-surface rounded-2xl border border-border p-4">
              <div class="flex items-start justify-between gap-3">
                <div class="min-w-0 flex-1">
                  <h4 class="font-semibold text-foreground">{{ i.disease_name }}</h4>
                  <p class="text-sm text-foreground/50 mt-0.5">{{ i.test_date }} · {{ i.result_status }}</p>
                  <p v-if="i.result_value" class="text-xs text-foreground/40 mt-1">ค่า: {{ i.result_value }}</p>
                </div>
                <span v-if="i.is_verified" class="px-2.5 py-1 bg-success-light text-success rounded-lg text-xs font-semibold flex-shrink-0">
                  ยืนยันแล้ว
                </span>
                <span v-else class="px-2.5 py-1 bg-warning-light text-warning rounded-lg text-xs font-semibold flex-shrink-0">
                  รอตรวจสอบ
                </span>
              </div>
            </div>
          </div>
        </div>
      </template>
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'

const router = useRouter()
const loading = ref(true)
const profile = ref(null)
const vaccinations = ref([])
const immunities = ref([])
const activeSurvey = ref(null)
const surveySubmitted = ref(false)
const surveyLoading = ref(false)
const showDeclineForm = ref(false)
const declineReason = ref('')

function logout() {
  localStorage.removeItem('employee_id')
  localStorage.removeItem('full_name')
  router.push('/')
}

async function submitSurvey(wantsVaccine) {
  surveyLoading.value = true
  try {
    await api.post('/survey/submit', {
      campaign_id: activeSurvey.value.id,
      employee_id: profile.value.id,
      wants_vaccine: wantsVaccine,
      reason: wantsVaccine ? null : declineReason.value || null,
    })
    surveySubmitted.value = true
    showDeclineForm.value = false
  } catch (err) {
    alert(err.response?.data?.detail || 'เกิดข้อผิดพลาด')
  } finally {
    surveyLoading.value = false
  }
}

onMounted(async () => {
  const employeeId = localStorage.getItem('employee_id')
  if (!employeeId) {
    router.push('/')
    return
  }

  try {
    const profileRes = await api.get(`/employee/${employeeId}`)
    profile.value = profileRes.data.personnel
    vaccinations.value = profileRes.data.vaccinations
    immunities.value = profileRes.data.immunities

    const campaignsRes = await api.get('/campaigns/')
    const active = campaignsRes.data.find(c => c.status === 'Active')
    if (active) {
      activeSurvey.value = active
      try {
        const surveyRes = await api.get(`/campaigns/${active.id}/surveys`)
        const mySurvey = surveyRes.data.find(s => s.employee_id === profile.value.id)
        if (mySurvey) surveySubmitted.value = true
      } catch {}
    }
  } finally {
    loading.value = false
  }
})
</script>
