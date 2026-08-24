<template>
  <div>
    <h1 class="text-2xl font-bold text-gray-900 mb-2">สรุปผลสำรวจ</h1>
    <p class="text-sm text-gray-500 mb-6">Campaign: {{ campaign?.campaign_name || '...' }}</p>

    <div v-if="loading" class="text-center py-12 text-gray-500">กำลังโหลด...</div>

    <template v-else>
      <div class="grid grid-cols-3 gap-4 mb-6">
        <div class="bg-white rounded-xl border border-gray-200 p-6 text-center">
          <div class="text-3xl font-bold text-blue-600">{{ summary.total }}</div>
          <div class="text-sm text-gray-500 mt-1">คำตอบทั้งหมด</div>
        </div>
        <div class="bg-white rounded-xl border border-gray-200 p-6 text-center">
          <div class="text-3xl font-bold text-green-600">{{ summary.wants }}</div>
          <div class="text-sm text-gray-500 mt-1">ต้องการฉีด</div>
        </div>
        <div class="bg-white rounded-xl border border-gray-200 p-6 text-center">
          <div class="text-3xl font-bold text-red-500">{{ summary.noWants }}</div>
          <div class="text-sm text-gray-500 mt-1">ไม่ต้องการฉีด</div>
        </div>
      </div>

      <div class="flex justify-end mb-4">
        <button
          @click="exportExcel"
          class="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg text-sm font-medium transition-colors"
        >
          Export Excel
        </button>
      </div>

      <div class="bg-white rounded-xl border border-gray-200 overflow-hidden">
        <table class="w-full text-sm">
          <thead class="bg-gray-50 border-b border-gray-200">
            <tr>
              <th class="text-left px-4 py-3 font-medium text-gray-600">รหัสพนักงาน</th>
              <th class="text-left px-4 py-3 font-medium text-gray-600">ชื่อ</th>
              <th class="text-center px-4 py-3 font-medium text-gray-600">ต้องการฉีด</th>
              <th class="text-left px-4 py-3 font-medium text-gray-600">เหตุผล</th>
              <th class="text-left px-4 py-3 font-medium text-gray-600">วันที่ตอบ</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in responses" :key="r.id" class="border-b border-gray-100">
              <td class="px-4 py-3">{{ r.employee_id_str }}</td>
              <td class="px-4 py-3">{{ r.employee_name }}</td>
              <td class="px-4 py-3 text-center">
                <span v-if="r.wants_vaccine" class="text-green-600 font-medium">✓ ต้องการ</span>
                <span v-else class="text-red-500 font-medium">✗ ไม่ต้องการ</span>
              </td>
              <td class="px-4 py-3 text-gray-500">{{ r.reason || '-' }}</td>
              <td class="px-4 py-3 text-gray-500">{{ r.submitted_at?.split('T')[0] }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import api from '../api'

const route = useRoute()
const campaign = ref(null)
const responses = ref([])
const loading = ref(true)

const summary = computed(() => ({
  total: responses.value.length,
  wants: responses.value.filter(r => r.wants_vaccine).length,
  noWants: responses.value.filter(r => !r.wants_vaccine).length,
}))

function exportExcel() {
  const headers = ['รหัสพนักงาน', 'ชื่อ', 'ต้องการฉีด', 'เหตุผล', 'วันที่ตอบ']
  const rows = responses.value.map(r => [
    r.employee_id_str,
    r.employee_name,
    r.wants_vaccine ? 'ต้องการ' : 'ไม่ต้องการ',
    r.reason || '',
    r.submitted_at?.split('T')[0] || '',
  ])
  const csv = [headers, ...rows].map(r => r.join(',')).join('\n')
  const blob = new Blob(['\uFEFF' + csv], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `survey_summary_${route.params.id}.csv`
  a.click()
  URL.revokeObjectURL(url)
}

onMounted(async () => {
  try {
    const [campRes, surveyRes] = await Promise.all([
      api.get(`/admin/campaigns/${route.params.id}`),
      api.get(`/admin/campaigns/${route.params.id}/surveys`, { params: { limit: 100 } }),
    ])
    campaign.value = campRes.data
    responses.value = surveyRes.data.items
  } finally {
    loading.value = false
  }
})
</script>
