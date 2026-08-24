<template>
  <div class="min-h-dvh flex flex-col items-center justify-center px-6 py-12 bg-gradient-to-b from-primary-light/30 to-background">
    <div class="w-full max-w-sm">
      <div class="text-center mb-8">
        <div class="w-16 h-16 bg-warning-light rounded-2xl flex items-center justify-center mx-auto mb-4">
          <svg class="w-8 h-8 text-warning" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
            <path stroke-linecap="round" stroke-linejoin="round" d="M13.19 8.688a4.5 4.5 0 011.242 7.244l-4.5 4.5a4.5 4.5 0 01-6.364-6.364l1.757-1.757m13.35-.622l1.757-1.757a4.5 4.5 0 00-6.364-6.364l-4.5 4.5a4.5 4.5 0 001.242 7.244" />
          </svg>
        </div>
        <h1 class="text-2xl font-bold text-foreground">ยืนยันตัวตน</h1>
        <p class="text-base text-foreground/60 mt-2">กรอกข้อมูลเพื่อเชื่อมต่อบัญชีของคุณ</p>
      </div>

      <form @submit.prevent="bind" class="space-y-5">
        <div>
          <label for="employee-id" class="block text-sm font-semibold text-foreground mb-2">รหัสพนักงาน</label>
          <input
            id="employee-id"
            v-model.trim="form.employee_id"
            type="text"
            autocomplete="off"
            maxlength="20"
            required
            class="w-full px-4 py-3.5 border-2 border-border rounded-xl text-lg text-foreground placeholder:text-foreground/30 focus:border-primary border-none outline-2 outline-border focus:outline-primary transition-colors min-h-[56px]"
          />
        </div>

        <div>
          <label for="phone" class="block text-sm font-semibold text-foreground mb-2">เบอร์โทรศัพท์</label>
          <input
            id="phone"
            v-model="form.phone_number"
            type="tel"
            inputmode="tel"
            autocomplete="tel"
            placeholder="081-234-5678"
            required
            class="w-full px-4 py-3.5 border-2 border-border rounded-xl text-lg text-foreground placeholder:text-foreground/30 focus:border-primary focus:ring-0 border-none outline-2 outline-border focus:outline-primary transition-colors min-h-[56px]"
            aria-describedby="phone-help"
          />
          <p id="phone-help" class="text-xs text-foreground/50 mt-1.5">เบอร์โทรที่ใช้ลงทะเบียนในระบบ</p>
        </div>

        <div>
          <label for="idcard" class="block text-sm font-semibold text-foreground mb-2">เลขท้าย 4 หลัก บัตรประชาชน</label>
          <input
            id="idcard"
            v-model="form.id_card_last4"
            type="text"
            inputmode="numeric"
            pattern="[0-9]{4}"
            maxlength="4"
            placeholder="••••"
            required
            autocomplete="off"
            class="w-full px-4 py-3.5 border-2 border-border rounded-xl text-2xl text-center tracking-[0.5em] font-mono text-foreground placeholder:text-foreground/30 focus:border-primary border-none outline-2 outline-border focus:outline-primary transition-colors min-h-[56px]"
            aria-describedby="idcard-help"
          />
          <p id="idcard-help" class="text-xs text-foreground/50 mt-1.5">เลข 4 ตัวสุดท้ายของบัตรประชาชน</p>
        </div>

        <div v-if="error" role="alert" class="p-4 bg-danger-light text-danger rounded-xl text-sm font-medium flex items-center gap-2">
          <svg class="w-5 h-5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 9v3.75m9-.75a9 9 0 11-18 0 9 9 0 0118 0zm-9 3.75h.008v.008H12v-.008z" />
          </svg>
          {{ error }}
        </div>

        <div v-if="success" class="p-4 bg-success-light text-success rounded-xl text-sm font-medium flex items-center gap-2">
          <svg class="w-5 h-5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M9 12.75L11.25 15 15 9.75M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          ผูกบัญชีสำเร็จ!
        </div>

        <button
          type="submit"
          :disabled="loading"
          class="w-full py-3.5 bg-primary hover:bg-primary-dark disabled:bg-foreground/20 disabled:cursor-not-allowed text-white rounded-xl font-semibold text-lg transition-all duration-200 active:scale-[0.98] min-h-[56px] shadow-lg shadow-primary/20"
        >
          <span v-if="loading" class="flex items-center justify-center gap-2">
            <svg class="animate-spin w-5 h-5" fill="none" viewBox="0 0 24 24">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            กำลังตรวจสอบ...
          </span>
          <span v-else>ยืนยัน</span>
        </button>
      </form>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import api from '../../api'
import { useAuth } from '../../stores/auth'

const router = useRouter()
const auth = useAuth()
const form = reactive({
  employee_id: '',
  phone_number: '',
  id_card_last4: '',
})
const loading = ref(false)
const error = ref('')
const success = ref(false)

async function bind() {
  loading.value = true
  error.value = ''
  try {
    const res = await api.post('/auth/bind', form)
    auth.acceptSession(res.data)
    success.value = true
    const destination = res.data.role === 'admin' ? '/admin/dashboard' : res.data.role === 'auditor' ? '/audit' : '/me'
    setTimeout(() => router.push(destination), 1200)
  } catch (err) {
    error.value = err.response?.data?.detail || 'เกิดข้อผิดพลาด กรุณาลองใหม่'
  } finally {
    loading.value = false
  }
}
</script>
