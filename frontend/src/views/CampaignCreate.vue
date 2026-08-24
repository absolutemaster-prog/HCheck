<template>
  <div class="max-w-xl">
    <h1 class="text-2xl font-bold text-gray-900 mb-6">สร้างแคมเปญวัคซีน</h1>

    <form @submit.prevent="submit" class="bg-white rounded-xl border border-gray-200 p-6 space-y-5">
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-1">ชื่อแคมเปญ *</label>
        <input v-model="form.campaign_name" required class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm" />
      </div>

      <div>
        <label class="block text-sm font-medium text-gray-700 mb-1">ประเภทวัคซีน</label>
        <input v-model="form.vaccine_type" class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm" />
      </div>

      <div class="grid grid-cols-2 gap-4">
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-1">วันที่เริ่มต้น</label>
          <input v-model="form.start_date" type="date" class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm" />
        </div>
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-1">วันที่สิ้นสุด</label>
          <input v-model="form.end_date" type="date" class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm" />
        </div>
      </div>

      <div>
        <label class="block text-sm font-medium text-gray-700 mb-1">สถานะ</label>
        <select v-model="form.status" class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm">
          <option>Active</option>
          <option>Completed</option>
          <option>Cancelled</option>
        </select>
      </div>

      <div v-if="error" class="p-3 bg-red-50 text-red-700 rounded-lg text-sm">{{ error }}</div>
      <div v-if="success" class="p-3 bg-green-50 text-green-700 rounded-lg text-sm">สร้างแคมเปญสำเร็จ!</div>

      <button
        type="submit"
        :disabled="submitting"
        class="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed text-white rounded-lg text-sm font-medium transition-colors"
      >
        {{ submitting ? 'กำลังบันทึก...' : 'สร้างแคมเปญ' }}
      </button>
    </form>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'

const router = useRouter()
const form = reactive({
  campaign_name: '',
  vaccine_type: '',
  start_date: '',
  end_date: '',
  status: 'Active',
})
const submitting = ref(false)
const error = ref('')
const success = ref(false)

async function submit() {
  submitting.value = true
  error.value = ''
  success.value = false
  try {
    await api.post('/admin/campaigns', form)
    success.value = true
    setTimeout(() => router.push('/campaigns'), 1500)
  } catch (err) {
    error.value = err.response?.data?.detail || 'เกิดข้อผิดพลาด'
  } finally {
    submitting.value = false
  }
}
</script>
