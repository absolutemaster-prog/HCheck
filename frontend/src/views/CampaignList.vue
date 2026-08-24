<template>
  <div>
    <div class="flex items-center justify-between mb-6">
      <h1 class="text-2xl font-bold text-gray-900">จัดการแคมเปญ</h1>
      <router-link
        to="/campaigns/create"
        class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition-colors"
      >
        + สร้างแคมเปญใหม่
      </router-link>
    </div>

    <div v-if="loading" class="text-center py-12 text-gray-500">กำลังโหลด...</div>

    <div v-else-if="campaigns.length === 0" class="bg-white rounded-xl border border-gray-200 p-12 text-center text-gray-500">
      ยังไม่มีแคมเปญ
    </div>

    <div v-else class="space-y-4">
      <div
        v-for="c in campaigns"
        :key="c.id"
        class="bg-white rounded-xl border border-gray-200 p-6 flex items-center justify-between"
      >
        <div>
          <h3 class="font-semibold text-gray-900">{{ c.campaign_name }}</h3>
          <p class="text-sm text-gray-500 mt-1">
            {{ c.vaccine_type || '-' }} · {{ c.start_date || 'ไม่กำหนด' }} → {{ c.end_date || 'ไม่กำหนด' }}
          </p>
        </div>
        <div class="flex items-center gap-3">
          <span
            class="px-3 py-1 rounded-full text-xs font-medium"
            :class="{
              'bg-green-100 text-green-700': c.status === 'Active',
              'bg-gray-100 text-gray-600': c.status === 'Completed',
              'bg-red-100 text-red-600': c.status === 'Cancelled',
            }"
          >
            {{ c.status }}
          </span>
          <router-link
            :to="`/surveys/${c.id}`"
            class="px-3 py-1 bg-gray-100 hover:bg-gray-200 rounded-lg text-xs font-medium text-gray-700 transition-colors"
          >
            ดูผลสำรวจ
          </router-link>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '../api'

const campaigns = ref([])
const loading = ref(true)

onMounted(async () => {
  try {
    const res = await api.get('/admin/campaigns', { params: { limit: 100 } })
    campaigns.value = res.data.items
  } finally {
    loading.value = false
  }
})
</script>
