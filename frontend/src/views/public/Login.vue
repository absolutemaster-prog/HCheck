<template>
  <div class="min-h-dvh flex flex-col items-center justify-center px-6 py-12 bg-gradient-to-b from-primary-light/30 to-background">
    <div class="w-full max-w-sm text-center">
      <div class="mb-8">
        <div class="w-20 h-20 bg-primary rounded-2xl flex items-center justify-center mx-auto mb-5 shadow-lg shadow-primary/20">
          <svg class="w-10 h-10 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
            <path stroke-linecap="round" stroke-linejoin="round" d="M9 12.75L11.25 15 15 9.75m-3-7.036A11.959 11.959 0 013.598 6 11.99 11.99 0 003 9.749c0 5.592 3.824 10.29 9 11.623 5.176-1.332 9-6.03 9-11.622 0-1.31-.21-2.571-.598-3.751h-.152c-3.196 0-6.1-1.248-8.25-3.285z" />
          </svg>
        </div>
        <h1 class="text-3xl font-bold text-foreground tracking-tight">HCheck</h1>
        <p class="text-base text-foreground/60 mt-2">ระบบตรวจสอบสถานะวัคซีน</p>
      </div>

      <div class="bg-surface border border-border rounded-2xl p-5 shadow-sm text-left">
        <form class="space-y-4" @submit.prevent="loginWithPassword">
          <div>
            <label class="block text-sm font-semibold text-foreground/70 mb-1.5">รหัสพนักงาน</label>
            <input v-model.trim="form.employee_id" type="text" autocomplete="username" maxlength="20" required placeholder="เช่น EMP00123" class="w-full px-4 py-3 bg-background border border-border rounded-xl text-foreground placeholder:text-foreground/30 focus:border-primary outline-none min-h-[48px]" />
          </div>
          <div>
            <label class="block text-sm font-semibold text-foreground/70 mb-1.5">รหัสผ่าน</label>
            <input v-model="form.password" type="password" autocomplete="current-password" maxlength="128" required class="w-full px-4 py-3 bg-background border border-border rounded-xl text-foreground focus:border-primary outline-none min-h-[48px]" />
          </div>

          <p v-if="error" class="text-sm text-danger bg-danger-light rounded-xl px-4 py-3" role="alert">{{ error }}</p>

          <button type="submit" :disabled="loading" class="w-full py-3.5 bg-primary hover:bg-primary-dark disabled:bg-foreground/15 text-white rounded-xl font-semibold transition-colors min-h-[52px]">
            {{ loading ? 'กำลังเข้าสู่ระบบ...' : 'เข้าสู่ระบบ' }}
          </button>
        </form>

        <div class="flex items-center gap-3 my-5" aria-hidden="true">
          <div class="h-px bg-border flex-1"></div>
          <span class="text-xs text-foreground/40">หรือ</span>
          <div class="h-px bg-border flex-1"></div>
        </div>

        <button @click="loginWithLine" class="group w-full flex items-center justify-center gap-3 px-6 py-3.5 bg-[#06C755] hover:bg-[#05b34c] active:scale-[0.98] text-white rounded-xl font-semibold transition-all duration-200 min-h-[52px]" aria-label="เข้าสู่ระบบด้วย LINE">
          <svg class="w-6 h-6" viewBox="0 0 24 24" fill="currentColor">
            <path d="M19.365 9.863c.349 0 .63.285.63.631 0 .345-.281.63-.63.63H17.61v1.125h1.755c.349 0 .63.283.63.63 0 .344-.281.629-.63.629h-2.386c-.345 0-.627-.285-.627-.629V8.108c0-.345.282-.63.627-.63h2.386c.349 0 .63.285.63.63 0 .349-.281.63-.63.63H17.61v1.125h1.755zm-3.855 3.016c0 .27-.174.51-.432.596-.064.021-.133.031-.199.031-.211 0-.391-.09-.51-.25l-2.443-3.317v2.94c0 .344-.279.629-.631.629-.346 0-.626-.285-.626-.629V8.108c0-.27.173-.51.43-.595.06-.023.136-.033.194-.033.195 0 .375.104.495.254l2.462 3.33V8.108c0-.345.282-.63.63-.63.345 0 .63.285.63.63v4.771zm-5.741 0c0 .344-.282.629-.631.629-.345 0-.627-.285-.627-.629V8.108c0-.345.282-.63.627-.63.349 0 .631.285.631.63v4.771zm-2.466.629H4.917c-.345 0-.63-.285-.63-.629V8.108c0-.345.285-.63.63-.63.348 0 .63.285.63.63v4.141h1.756c.348 0 .629.283.629.63 0 .344-.281.629-.629.629M24 10.314C24 4.943 18.615.572 12 .572S0 4.943 0 10.314c0 4.811 4.27 8.842 10.035 9.608.391.082.923.258 1.058.59.12.301.079.766.038 1.08l-.164 1.02c-.045.301-.24 1.186 1.049.645 1.291-.539 6.916-4.078 9.436-6.975C23.176 14.393 24 12.458 24 10.314"/>
          </svg>
          เข้าสู่ระบบด้วย LINE
        </button>
      </div>

      <p class="text-xs text-foreground/40 mt-8">HCheck v1.0</p>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '../../api'
import { useAuth } from '../../stores/auth'

const router = useRouter()
const auth = useAuth()
const loading = ref(false)
const error = ref('')
const form = reactive({ employee_id: '', password: '' })

function destination(user) {
  if (user.password_must_change) return '/change-password'
  return user.role === 'admin' ? '/admin/dashboard' : user.role === 'auditor' ? '/audit' : '/me'
}

async function loginWithPassword() {
  loading.value = true
  error.value = ''
  try {
    const res = await api.post('/auth/password/login', form)
    auth.acceptSession(res.data)
    await router.replace(destination(auth.state.user))
  } catch (err) {
    error.value = err.response?.status === 429
      ? 'มีการลองเข้าสู่ระบบถี่เกินไป กรุณารอสักครู่แล้วลองใหม่'
      : err.response?.data?.detail || 'รหัสพนักงานหรือรหัสผ่านไม่ถูกต้อง'
  } finally {
    loading.value = false
  }
}

function loginWithLine() {
  window.location.href = '/api/v1/auth/line'
}
</script>
