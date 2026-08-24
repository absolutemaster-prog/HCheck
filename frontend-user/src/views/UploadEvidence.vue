<template>
  <div class="min-h-dvh bg-background">
    <header class="bg-surface border-b border-border sticky top-0 z-10">
      <div class="max-w-lg mx-auto px-5 py-4 flex items-center gap-3">
        <button @click="$router.back()" class="min-h-[44px] min-w-[44px] flex items-center justify-center -ml-2 text-foreground/60 hover:text-foreground transition-colors" aria-label="กลับ">
          <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M15.75 19.5L8.25 12l7.5-7.5" />
          </svg>
        </button>
        <h1 class="text-lg font-bold text-foreground">แจ้งผลการฉีดวัคซีน / ตรวจภูมิคุ้มกัน</h1>
      </div>
    </header>

    <main class="max-w-lg mx-auto px-5 py-6">
      <!-- Type Toggle -->
      <div class="flex gap-2 mb-6 bg-muted rounded-xl p-1.5">
        <button
          @click="formType = 'vaccination'"
          class="flex-1 py-3 rounded-lg text-sm font-semibold transition-all duration-200 min-h-[48px] flex items-center justify-center gap-2"
          :class="formType === 'vaccination' ? 'bg-surface text-foreground shadow-sm' : 'text-foreground/50 hover:text-foreground/70'"
        >
          <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
            <path stroke-linecap="round" stroke-linejoin="round" d="M21 8.25c0-2.485-2.099-4.5-4.688-4.5-1.935 0-3.597 1.126-4.312 2.733-.715-1.607-2.377-2.733-4.313-2.733C5.1 3.75 3 5.765 3 8.25c0 7.22 9 12 9 12s9-4.78 9-12z" />
          </svg>
          วัคซีน
        </button>
        <button
          @click="formType = 'immunity'"
          class="flex-1 py-3 rounded-lg text-sm font-semibold transition-all duration-200 min-h-[48px] flex items-center justify-center gap-2"
          :class="formType === 'immunity' ? 'bg-surface text-foreground shadow-sm' : 'text-foreground/50 hover:text-foreground/70'"
        >
          <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
            <path stroke-linecap="round" stroke-linejoin="round" d="M9.75 3.104v5.714a2.25 2.25 0 01-.659 1.591L5 14.5M9.75 3.104c-.251.023-.501.05-.75.082m.75-.082a24.301 24.301 0 014.5 0m0 0v5.714c0 .597.237 1.17.659 1.591L19.8 15.3M14.25 3.104c.251.023.501.05.75.082M19.8 15.3l-1.57.393A9.065 9.065 0 0112 15a9.065 9.065 0 00-6.23.693L5 14.5" />
          </svg>
          ภูมิคุ้มกัน
        </button>
      </div>

      <div class="bg-surface rounded-2xl border border-border p-6">
        <!-- Vaccination Form -->
        <form v-if="formType === 'vaccination'" @submit.prevent="submitVaccination" class="space-y-5">
          <div>
            <label for="vacc-name" class="block text-sm font-semibold text-foreground mb-2">ชื่อวัคซีน *</label>
            <input id="vacc-name" v-model="vaccForm.vaccine_name" required class="w-full px-4 py-3 border-2 border-border rounded-xl text-foreground placeholder:text-foreground/30 focus:border-primary border-none outline-2 outline-border focus:outline-primary transition-colors min-h-[52px]" />
          </div>
          <div class="grid grid-cols-2 gap-4">
            <div>
              <label for="vacc-dose" class="block text-sm font-semibold text-foreground mb-2">เข็มที่</label>
              <input id="vacc-dose" v-model.number="vaccForm.dose_number" type="number" inputmode="numeric" min="1" class="w-full px-4 py-3 border-2 border-border rounded-xl text-foreground placeholder:text-foreground/30 focus:border-primary border-none outline-2 outline-border focus:outline-primary transition-colors min-h-[52px]" />
            </div>
            <div>
              <label for="vacc-date" class="block text-sm font-semibold text-foreground mb-2">วันที่ฉีด *</label>
              <input id="vacc-date" v-model="vaccForm.date_administered" type="date" required class="w-full px-4 py-3 border-2 border-border rounded-xl text-foreground focus:border-primary border-none outline-2 outline-border focus:outline-primary transition-colors min-h-[52px]" />
            </div>
          </div>
          <div>
            <label for="vacc-location" class="block text-sm font-semibold text-foreground mb-2">สถานที่ฉีด</label>
            <input id="vacc-location" v-model="vaccForm.location" class="w-full px-4 py-3 border-2 border-border rounded-xl text-foreground placeholder:text-foreground/30 focus:border-primary border-none outline-2 outline-border focus:outline-primary transition-colors min-h-[52px]" />
          </div>

          <!-- File Upload -->
          <div>
            <label class="block text-sm font-semibold text-foreground mb-2">หลักฐานการฉีด</label>
            <div class="grid grid-cols-2 gap-3">
              <label class="flex flex-col items-center justify-center gap-2 py-4 border-2 border-dashed border-border rounded-xl text-sm text-foreground/50 hover:border-primary hover:text-primary cursor-pointer transition-all duration-200 min-h-[80px]">
                <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M6.827 6.175A2.31 2.31 0 015.186 7.23c-.38.054-.757.112-1.134.175C2.999 7.58 2.25 8.507 2.25 9.574V18a2.25 2.25 0 002.25 2.25h15A2.25 2.25 0 0021.75 18V9.574c0-1.067-.75-1.994-1.802-2.169a47.865 47.865 0 00-1.134-.175 2.31 2.31 0 01-1.64-1.055l-.822-1.316a2.192 2.192 0 00-1.736-1.039 48.774 48.774 0 00-5.232 0 2.192 2.192 0 00-1.736 1.039l-.821 1.316z" />
                  <path stroke-linecap="round" stroke-linejoin="round" d="M16.5 12.75a4.5 4.5 0 11-9 0 4.5 4.5 0 019 0zM18.75 10.5h.008v.008h-.008V10.5z" />
                </svg>
                <span class="text-xs font-medium">ถ่ายรูป</span>
                <input type="file" accept="image/*" capture="environment" class="hidden" @change="e => evidenceFile = e.target.files[0]" />
              </label>
              <label class="flex flex-col items-center justify-center gap-2 py-4 border-2 border-dashed border-border rounded-xl text-sm text-foreground/50 hover:border-primary hover:text-primary cursor-pointer transition-all duration-200 min-h-[80px]">
                <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
                </svg>
                <span class="text-xs font-medium">เลือกไฟล์</span>
                <input type="file" accept="image/*" class="hidden" @change="e => evidenceFile = e.target.files[0]" />
              </label>
            </div>
            <p v-if="evidenceFile" class="text-xs text-success font-medium mt-2 flex items-center gap-1">
              <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M4.5 12.75l6 6 9-13.5" />
              </svg>
              {{ evidenceFile.name }}
            </p>
          </div>

          <button type="submit" :disabled="submitting" class="w-full py-3.5 bg-primary hover:bg-primary-dark disabled:bg-foreground/20 text-white rounded-xl font-semibold text-base transition-all duration-200 active:scale-[0.98] min-h-[56px] shadow-lg shadow-primary/20">
            <span v-if="submitting" class="flex items-center justify-center gap-2">
              <svg class="animate-spin w-5 h-5" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"></path></svg>
              กำลังบันทึก...
            </span>
            <span v-else>บันทึกข้อมูล</span>
          </button>
        </form>

        <!-- Immunity Form -->
        <form v-else @submit.prevent="submitImmunity" class="space-y-5">
          <div>
            <label for="imm-disease" class="block text-sm font-semibold text-foreground mb-2">ชื่อโรค *</label>
            <input id="imm-disease" v-model="immForm.disease_name" required class="w-full px-4 py-3 border-2 border-border rounded-xl text-foreground placeholder:text-foreground/30 focus:border-primary border-none outline-2 outline-border focus:outline-primary transition-colors min-h-[52px]" />
          </div>
          <div class="grid grid-cols-2 gap-4">
            <div>
              <label for="imm-date" class="block text-sm font-semibold text-foreground mb-2">วันที่ตรวจ *</label>
              <input id="imm-date" v-model="immForm.test_date" type="date" required class="w-full px-4 py-3 border-2 border-border rounded-xl text-foreground focus:border-primary border-none outline-2 outline-border focus:outline-primary transition-colors min-h-[52px]" />
            </div>
            <div>
              <label for="imm-status" class="block text-sm font-semibold text-foreground mb-2">ผลตรวจ *</label>
              <select id="imm-status" v-model="immForm.result_status" required class="w-full px-4 py-3 border-2 border-border rounded-xl text-foreground focus:border-primary border-none outline-2 outline-border focus:outline-primary transition-colors min-h-[52px] bg-surface">
                <option value="">เลือก</option>
                <option>Positive</option>
                <option>Negative</option>
                <option>Immune</option>
              </select>
            </div>
          </div>
          <div>
            <label for="imm-value" class="block text-sm font-semibold text-foreground mb-2">ค่าผลลัพธ์</label>
            <input id="imm-value" v-model="immForm.result_value" placeholder="เช่น 150 IU/mL" class="w-full px-4 py-3 border-2 border-border rounded-xl text-foreground placeholder:text-foreground/30 focus:border-primary border-none outline-2 outline-border focus:outline-primary transition-colors min-h-[52px]" />
          </div>

          <div>
            <label class="block text-sm font-semibold text-foreground mb-2">หลักฐานผลตรวจ</label>
            <div class="grid grid-cols-2 gap-3">
              <label class="flex flex-col items-center justify-center gap-2 py-4 border-2 border-dashed border-border rounded-xl text-sm text-foreground/50 hover:border-primary hover:text-primary cursor-pointer transition-all duration-200 min-h-[80px]">
                <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M6.827 6.175A2.31 2.31 0 015.186 7.23c-.38.054-.757.112-1.134.175C2.999 7.58 2.25 8.507 2.25 9.574V18a2.25 2.25 0 002.25 2.25h15A2.25 2.25 0 0021.75 18V9.574c0-1.067-.75-1.994-1.802-2.169a47.865 47.865 0 00-1.134-.175 2.31 2.31 0 01-1.64-1.055l-.822-1.316a2.192 2.192 0 00-1.736-1.039 48.774 48.774 0 00-5.232 0 2.192 2.192 0 00-1.736 1.039l-.821 1.316z" />
                  <path stroke-linecap="round" stroke-linejoin="round" d="M16.5 12.75a4.5 4.5 0 11-9 0 4.5 4.5 0 019 0zM18.75 10.5h.008v.008h-.008V10.5z" />
                </svg>
                <span class="text-xs font-medium">ถ่ายรูป</span>
                <input type="file" accept="image/*" capture="environment" class="hidden" @change="e => evidenceFile = e.target.files[0]" />
              </label>
              <label class="flex flex-col items-center justify-center gap-2 py-4 border-2 border-dashed border-border rounded-xl text-sm text-foreground/50 hover:border-primary hover:text-primary cursor-pointer transition-all duration-200 min-h-[80px]">
                <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
                </svg>
                <span class="text-xs font-medium">เลือกไฟล์</span>
                <input type="file" accept="image/*" class="hidden" @change="e => evidenceFile = e.target.files[0]" />
              </label>
            </div>
            <p v-if="evidenceFile" class="text-xs text-success font-medium mt-2 flex items-center gap-1">
              <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M4.5 12.75l6 6 9-13.5" />
              </svg>
              {{ evidenceFile.name }}
            </p>
          </div>

          <button type="submit" :disabled="submitting" class="w-full py-3.5 bg-primary hover:bg-primary-dark disabled:bg-foreground/20 text-white rounded-xl font-semibold text-base transition-all duration-200 active:scale-[0.98] min-h-[56px] shadow-lg shadow-primary/20">
            <span v-if="submitting" class="flex items-center justify-center gap-2">
              <svg class="animate-spin w-5 h-5" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"></path></svg>
              กำลังบันทึก...
            </span>
            <span v-else>บันทึกข้อมูล</span>
          </button>
        </form>

        <!-- Result Feedback -->
        <div v-if="result" role="alert" class="mt-5 p-4 rounded-xl text-sm font-medium flex items-center gap-2"
          :class="result.success ? 'bg-success-light text-success' : 'bg-danger-light text-danger'"
        >
          <svg v-if="result.success" class="w-5 h-5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M9 12.75L11.25 15 15 9.75M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <svg v-else class="w-5 h-5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 9v3.75m9-.75a9 9 0 11-18 0 9 9 0 0118 0zm-9 3.75h.008v.008H12v-.008z" />
          </svg>
          {{ result.message }}
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import api from '../api'

const formType = ref('vaccination')
const evidenceFile = ref(null)
const submitting = ref(false)
const result = ref(null)

const vaccForm = reactive({
  vaccine_name: '',
  dose_number: null,
  date_administered: '',
  location: '',
})

const immForm = reactive({
  disease_name: '',
  test_date: '',
  result_status: '',
  result_value: '',
})

async function uploadEvidence(recordType, recordId) {
  if (!evidenceFile.value) return
  const fd = new FormData()
  fd.append('file', evidenceFile.value)
  fd.append('record_type', recordType)
  fd.append('record_id', recordId)
  await api.post('/upload/evidence', fd, { headers: { 'Content-Type': 'multipart/form-data' } })
}

async function submitVaccination() {
  submitting.value = true
  result.value = null
  try {
    const employeeId = localStorage.getItem('employee_id')
    const res = await api.post(`/employee/${employeeId}/report/vaccination`, vaccForm)
    if (evidenceFile.value) await uploadEvidence('vaccination', res.data.id)
    result.value = { success: true, message: 'บันทึกข้อมูลวัคซีนสำเร็จ!' }
    evidenceFile.value = null
    Object.assign(vaccForm, { vaccine_name: '', dose_number: null, date_administered: '', location: '' })
  } catch (err) {
    result.value = { success: false, message: err.response?.data?.detail || 'เกิดข้อผิดพลาด กรุณาลองใหม่' }
  } finally {
    submitting.value = false
  }
}

async function submitImmunity() {
  submitting.value = true
  result.value = null
  try {
    const employeeId = localStorage.getItem('employee_id')
    const res = await api.post(`/employee/${employeeId}/report/immunity`, immForm)
    if (evidenceFile.value) await uploadEvidence('immunity', res.data.id)
    result.value = { success: true, message: 'บันทึกข้อมูลภูมิคุ้มกันสำเร็จ!' }
    evidenceFile.value = null
    Object.assign(immForm, { disease_name: '', test_date: '', result_status: '', result_value: '' })
  } catch (err) {
    result.value = { success: false, message: err.response?.data?.detail || 'เกิดข้อผิดพลาด กรุณาลองใหม่' }
  } finally {
    submitting.value = false
  }
}
</script>
