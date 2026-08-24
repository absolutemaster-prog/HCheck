<template>
  <div class="min-h-dvh flex items-center justify-center px-6 py-12 bg-gradient-to-b from-primary-light/30 to-background">
    <div class="w-full max-w-md bg-surface border border-border rounded-2xl shadow-xl p-6 sm:p-8">
      <div class="mb-6">
        <div class="w-12 h-12 rounded-xl bg-primary-light text-primary flex items-center justify-center mb-4">
          <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.7">
            <path stroke-linecap="round" stroke-linejoin="round" d="M16.5 10.5V6.75a4.5 4.5 0 00-9 0v3.75m-.75 0h10.5A2.25 2.25 0 0119.5 12.75v6A2.25 2.25 0 0117.25 21H6.75a2.25 2.25 0 01-2.25-2.25v-6A2.25 2.25 0 016.75 10.5z" />
          </svg>
        </div>
        <h1 class="text-2xl font-bold text-foreground">ตั้งรหัสผ่านใหม่</h1>
        <p class="text-sm text-foreground/60 mt-2">เพื่อความปลอดภัย กรุณาเปลี่ยนรหัสผ่านชั่วคราวก่อนใช้งานระบบต่อ</p>
      </div>

      <form class="space-y-4" @submit.prevent="submit">
        <div>
          <label class="block text-sm font-semibold text-foreground/70 mb-1.5">รหัสผ่านปัจจุบัน</label>
          <input v-model="form.current_password" type="password" autocomplete="current-password" required class="w-full px-4 py-3 border border-border rounded-xl bg-background text-foreground focus:border-primary outline-none min-h-[48px]" />
        </div>
        <div>
          <label class="block text-sm font-semibold text-foreground/70 mb-1.5">รหัสผ่านใหม่</label>
          <input v-model="form.new_password" type="password" autocomplete="new-password" required minlength="12" class="w-full px-4 py-3 border border-border rounded-xl bg-background text-foreground focus:border-primary outline-none min-h-[48px]" />
          <p class="text-xs text-foreground/45 mt-1.5">อย่างน้อย 12 ตัวอักษร และมีตัวพิมพ์ใหญ่ ตัวพิมพ์เล็ก และตัวเลข</p>
        </div>
        <div>
          <label class="block text-sm font-semibold text-foreground/70 mb-1.5">ยืนยันรหัสผ่านใหม่</label>
          <input v-model="confirmPassword" type="password" autocomplete="new-password" required minlength="12" class="w-full px-4 py-3 border border-border rounded-xl bg-background text-foreground focus:border-primary outline-none min-h-[48px]" />
        </div>

        <p v-if="error" class="text-sm text-danger bg-danger-light rounded-xl px-4 py-3" role="alert">{{ error }}</p>

        <button type="submit" :disabled="saving" class="w-full py-3.5 bg-primary hover:bg-primary-dark disabled:bg-foreground/15 text-white rounded-xl font-semibold transition-colors min-h-[52px]">
          {{ saving ? 'กำลังบันทึก...' : 'เปลี่ยนรหัสผ่าน' }}
        </button>
      </form>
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
const saving = ref(false)
const error = ref('')
const confirmPassword = ref('')
const form = reactive({ current_password: '', new_password: '' })

function destination(user) {
  return user.role === 'admin' ? '/admin/dashboard' : user.role === 'auditor' ? '/audit' : '/me'
}

async function submit() {
  error.value = ''
  if (form.new_password !== confirmPassword.value) {
    error.value = 'รหัสผ่านใหม่ทั้งสองช่องไม่ตรงกัน'
    return
  }
  saving.value = true
  try {
    const res = await api.post('/auth/password/change', form)
    auth.acceptSession(res.data)
    await router.replace(destination(auth.state.user))
  } catch (err) {
    error.value = err.response?.data?.detail || 'ไม่สามารถเปลี่ยนรหัสผ่านได้'
  } finally {
    saving.value = false
  }
}
</script>
