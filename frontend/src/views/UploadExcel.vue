<template>
  <div>
    <div class="mb-8">
      <h1 class="text-2xl font-bold text-foreground">นำเข้าข้อมูล</h1>
      <p class="text-sm text-foreground/50 mt-1">อัปโหลดไฟล์ Excel เพื่อนำข้อมูลเข้าระบบ</p>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-3 gap-5">
      <div
        v-for="item in uploadTypes"
        :key="item.key"
        class="bg-surface rounded-xl border border-border p-6 transition-all duration-200"
        :class="files[item.key] ? 'border-primary/30 shadow-sm' : ''"
      >
        <div class="w-12 h-12 rounded-xl flex items-center justify-center mb-4" :class="item.bgColor">
          <span v-html="item.icon" class="w-6 h-6" :class="item.iconColor"></span>
        </div>
        <h2 class="text-base font-bold text-foreground mb-1">{{ item.label }}</h2>
        <p class="text-sm text-foreground/50 mb-5">{{ item.description }}</p>

        <input
          type="file"
          :ref="el => fileInputs[item.key] = el"
          accept=".xlsx,.xls"
          class="hidden"
          @change="e => handleFile(item.key, e)"
        />

        <label
          class="flex flex-col items-center justify-center gap-2 py-6 border-2 border-dashed rounded-xl cursor-pointer transition-all duration-200 mb-4"
          :class="files[item.key] ? 'border-primary/30 bg-primary-light/30' : 'border-border hover:border-primary/30'"
        >
          <svg class="w-8 h-8 text-foreground/30" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
            <path stroke-linecap="round" stroke-linejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
          </svg>
          <span class="text-sm font-medium text-foreground/50">
            {{ files[item.key] ? files[item.key].name : 'ลากไฟล์มาที่นี่ หรือคลิกเลือก' }}
          </span>
          <span class="text-xs text-foreground/30">.xlsx, .xls</span>
          <input type="file" accept=".xlsx,.xls" class="hidden" @change="e => handleFile(item.key, e)" />
        </label>

        <button
          @click="doImport(item.key)"
          :disabled="!files[item.key] || loading[item.key]"
          class="w-full py-3 bg-primary hover:bg-primary-dark disabled:bg-foreground/10 disabled:text-foreground/30 text-white rounded-xl font-semibold text-sm transition-all duration-200 min-h-[48px] flex items-center justify-center gap-2"
        >
          <svg v-if="loading[item.key]" class="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
            <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"></path>
          </svg>
          {{ loading[item.key] ? 'กำลังนำเข้า...' : 'นำเข้าข้อมูล' }}
        </button>

        <div v-if="results[item.key]" role="alert" class="mt-3 p-3 rounded-lg text-sm font-medium flex items-center gap-2"
          :class="results[item.key].success ? 'bg-success-light text-success' : 'bg-danger-light text-danger'"
        >
          <svg v-if="results[item.key].success" class="w-4 h-4 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M4.5 12.75l6 6 9-13.5" />
          </svg>
          <svg v-else class="w-4 h-4 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 9v3.75m9-.75a9 9 0 11-18 0 9 9 0 0118 0zm-9 3.75h.008v.008H12v-.008z" />
          </svg>
          {{ results[item.key].message }}
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import api from '../api'

const uploadTypes = [
  {
    key: 'personnel',
    label: 'ข้อมูลพนักงาน',
    description: 'รายชื่อ รหัส ตำแหน่ง เบอร์โทร เลขบัตร',
    icon: '<svg fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5"><path stroke-linecap="round" stroke-linejoin="round" d="M15 19.128a9.38 9.38 0 002.625.372 9.337 9.337 0 004.121-.952 4.125 4.125 0 00-7.533-2.493M15 19.128v-.003c0-1.113-.285-2.16-.786-3.07M15 19.128v.106A12.318 12.318 0 018.624 21c-2.331 0-4.512-.645-6.374-1.766l-.001-.109a6.375 6.375 0 0111.964-3.07M12 6.375a3.375 3.375 0 11-6.75 0 3.375 3.375 0 016.75 0zm8.25 2.25a2.625 2.625 0 11-5.25 0 2.625 2.625 0 015.25 0z" /></svg>',
    bgColor: 'bg-primary-light',
    iconColor: 'text-primary',
  },
  {
    key: 'vaccination',
    label: 'ประวัติวัคซีน',
    description: 'ชื่อวัคซีน เข็ม วันที่ฉีด สถานที่',
    icon: '<svg fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5"><path stroke-linecap="round" stroke-linejoin="round" d="M21 8.25c0-2.485-2.099-4.5-4.688-4.5-1.935 0-3.597 1.126-4.312 2.733-.715-1.607-2.377-2.733-4.313-2.733C5.1 3.75 3 5.765 3 8.25c0 7.22 9 12 9 12s9-4.78 9-12z" /></svg>',
    bgColor: 'bg-success-light',
    iconColor: 'text-success',
  },
  {
    key: 'immunity',
    label: 'ประวัติภูมิคุ้มกัน',
    description: 'ชื่อโรค วันที่ตรวจ ผลตรวจ ค่าผลลัพธ์',
    icon: '<svg fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5"><path stroke-linecap="round" stroke-linejoin="round" d="M9.75 3.104v5.714a2.25 2.25 0 01-.659 1.591L5 14.5M9.75 3.104c-.251.023-.501.05-.75.082m.75-.082a24.301 24.301 0 014.5 0m0 0v5.714c0 .597.237 1.17.659 1.591L19.8 15.3M14.25 3.104c.251.023.501.05.75.082M19.8 15.3l-1.57.393A9.065 9.065 0 0112 15a9.065 9.065 0 00-6.23.693L5 14.5" /></svg>',
    bgColor: 'bg-warning-light',
    iconColor: 'text-warning',
  },
]

const fileInputs = ref({})
const files = reactive({ personnel: null, vaccination: null, immunity: null })
const loading = reactive({ personnel: false, vaccination: false, immunity: false })
const results = reactive({ personnel: null, vaccination: null, immunity: null })

const endpoints = {
  personnel: '/admin/imports/personnel',
  vaccination: '/admin/imports/vaccination-records',
  immunity: '/admin/imports/immunity-records',
}

function handleFile(key, e) {
  files[key] = e.target.files[0]
  results[key] = null
}

async function doImport(key) {
  if (!files[key]) return
  loading[key] = true
  results[key] = null
  try {
    const formData = new FormData()
    formData.append('file', files[key])
    const res = await api.post(endpoints[key], formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    results[key] = { success: true, message: res.data.message }
  } catch (err) {
    results[key] = {
      success: false,
      message: err.response?.data?.detail || 'เกิดข้อผิดพลาด กรุณาลองใหม่',
    }
  } finally {
    loading[key] = false
  }
}
</script>
