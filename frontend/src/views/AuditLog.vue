<template>
  <section aria-labelledby="audit-title">
    <div class="mb-6 flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 id="audit-title" class="text-2xl font-bold text-foreground">Audit Log</h1>
        <p class="text-sm text-foreground/50 mt-1">ประวัติการเข้าถึงและการเปลี่ยนแปลงข้อมูลแบบอ่านอย่างเดียว</p>
      </div>
      <div class="text-sm text-foreground/50">
        ทั้งหมด <span class="font-semibold text-foreground">{{ total.toLocaleString() }}</span> รายการ
      </div>
    </div>

    <div class="bg-surface border border-border rounded-2xl p-4 sm:p-5 mb-5">
      <form class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-3" @submit.prevent="applyFilters">
        <div class="xl:col-span-2">
          <label for="audit-search" class="block text-xs font-semibold text-foreground/60 mb-1.5">ค้นหา</label>
          <input
            id="audit-search"
            v-model.trim="filters.q"
            type="search"
            placeholder="รหัสผู้กระทำ, ผู้ถูกดู, action, object..."
            class="w-full min-h-[44px] px-3 rounded-lg border border-border bg-surface text-sm text-foreground placeholder:text-foreground/30 focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary"
          />
        </div>
        <div>
          <label for="audit-action" class="block text-xs font-semibold text-foreground/60 mb-1.5">Action</label>
          <input
            id="audit-action"
            v-model.trim="filters.action"
            type="text"
            placeholder="เช่น auth.login"
            class="w-full min-h-[44px] px-3 rounded-lg border border-border bg-surface text-sm text-foreground placeholder:text-foreground/30 focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary"
          />
        </div>
        <div>
          <label for="audit-outcome" class="block text-xs font-semibold text-foreground/60 mb-1.5">ผลลัพธ์</label>
          <select id="audit-outcome" v-model="filters.outcome" class="w-full min-h-[44px] px-3 rounded-lg border border-border bg-surface text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary">
            <option value="">ทั้งหมด</option>
            <option value="success">Success</option>
            <option value="failure">Failure</option>
            <option value="denied">Denied</option>
            <option value="pending">Pending</option>
          </select>
        </div>
        <div class="flex items-end gap-2">
          <button type="submit" class="min-h-[44px] flex-1 px-4 rounded-lg bg-primary text-white text-sm font-semibold hover:bg-primary-dark focus:outline-none focus:ring-2 focus:ring-primary/30 disabled:opacity-50" :disabled="loading">
            ค้นหา
          </button>
          <button type="button" class="min-h-[44px] px-4 rounded-lg border border-border text-sm font-semibold text-foreground/60 hover:bg-muted focus:outline-none focus:ring-2 focus:ring-primary/20" @click="resetFilters">
            ล้าง
          </button>
        </div>
        <div>
          <label for="audit-from" class="block text-xs font-semibold text-foreground/60 mb-1.5">ตั้งแต่วันที่</label>
          <input id="audit-from" v-model="filters.date_from" type="datetime-local" class="w-full min-h-[44px] px-3 rounded-lg border border-border bg-surface text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary" />
        </div>
        <div>
          <label for="audit-to" class="block text-xs font-semibold text-foreground/60 mb-1.5">ถึงวันที่</label>
          <input id="audit-to" v-model="filters.date_to" type="datetime-local" class="w-full min-h-[44px] px-3 rounded-lg border border-border bg-surface text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary" />
        </div>
      </form>
    </div>

    <div v-if="error" class="mb-5 rounded-xl border border-danger/20 bg-danger-light px-4 py-3 text-sm text-danger" role="alert">
      {{ error }}
    </div>

    <div v-if="loading" class="space-y-3" aria-live="polite">
      <div v-for="i in 6" :key="i" class="h-20 rounded-xl border border-border bg-surface animate-pulse"></div>
    </div>

    <div v-else class="bg-surface border border-border rounded-2xl overflow-hidden">
      <div class="overflow-x-auto">
        <table class="w-full min-w-[1100px] text-sm">
          <thead class="bg-muted/40 border-b border-border">
            <tr>
              <th class="text-left px-4 py-3 text-xs font-semibold uppercase tracking-wider text-foreground/55">เวลา</th>
              <th class="text-left px-4 py-3 text-xs font-semibold uppercase tracking-wider text-foreground/55">ผู้กระทำ</th>
              <th class="text-left px-4 py-3 text-xs font-semibold uppercase tracking-wider text-foreground/55">Action</th>
              <th class="text-left px-4 py-3 text-xs font-semibold uppercase tracking-wider text-foreground/55">ผลลัพธ์</th>
              <th class="text-left px-4 py-3 text-xs font-semibold uppercase tracking-wider text-foreground/55">ผู้ถูกดู/แก้</th>
              <th class="text-left px-4 py-3 text-xs font-semibold uppercase tracking-wider text-foreground/55">Object</th>
              <th class="text-left px-4 py-3 text-xs font-semibold uppercase tracking-wider text-foreground/55">Metadata</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in items" :key="item.id" class="border-b border-border/60 last:border-b-0 align-top hover:bg-muted/20">
              <td class="px-4 py-4 text-xs text-foreground/55 font-mono whitespace-nowrap">{{ formatDate(item.occurred_at) }}</td>
              <td class="px-4 py-4">
                <div class="font-medium text-foreground">{{ item.actor_employee_id || 'anonymous' }}</div>
                <div class="text-xs text-foreground/45 mt-0.5">{{ item.actor_role || '-' }}</div>
              </td>
              <td class="px-4 py-4 font-mono text-xs text-foreground">{{ item.action }}</td>
              <td class="px-4 py-4">
                <span class="inline-flex items-center px-2.5 py-1 rounded-lg text-xs font-semibold" :class="outcomeClass(item.outcome)">{{ item.outcome }}</span>
              </td>
              <td class="px-4 py-4 font-mono text-xs text-foreground/70">{{ item.target_employee_id || '-' }}</td>
              <td class="px-4 py-4 text-xs text-foreground/65">
                <div>{{ item.object_type || '-' }}</div>
                <div class="font-mono text-foreground/40 mt-0.5 break-all">{{ item.object_id || '' }}</div>
              </td>
              <td class="px-4 py-4 max-w-md">
                <code class="block text-xs leading-5 text-foreground/60 whitespace-pre-wrap break-words">{{ formatMetadata(item.metadata) }}</code>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-if="items.length === 0" class="px-6 py-12 text-center">
        <svg class="w-10 h-10 mx-auto text-foreground/20 mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
          <path stroke-linecap="round" stroke-linejoin="round" d="M9 12h6m-6 4.5h6m2.25 4.5H6.75A2.25 2.25 0 0 1 4.5 18.75V5.25A2.25 2.25 0 0 1 6.75 3h4.757c.398 0 .779.158 1.06.44l6.243 6.242c.281.281.44.663.44 1.06v8.008A2.25 2.25 0 0 1 17.25 21Z" />
        </svg>
        <p class="text-sm font-medium text-foreground/60">ไม่พบ Audit Log ตามเงื่อนไขที่เลือก</p>
      </div>

      <div class="border-t border-border px-4 py-3 flex flex-col sm:flex-row items-center justify-between gap-3">
        <p class="text-xs text-foreground/45">หน้า {{ currentPage }} จาก {{ totalPages }}</p>
        <div class="flex gap-2">
          <button type="button" class="min-h-[44px] px-4 rounded-lg border border-border text-sm font-semibold text-foreground/60 hover:bg-muted disabled:opacity-40 disabled:cursor-not-allowed" :disabled="skip === 0 || loading" @click="previousPage">ก่อนหน้า</button>
          <button type="button" class="min-h-[44px] px-4 rounded-lg border border-border text-sm font-semibold text-foreground/60 hover:bg-muted disabled:opacity-40 disabled:cursor-not-allowed" :disabled="skip + limit >= total || loading" @click="nextPage">ถัดไป</button>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import api from '../api'

const items = ref([])
const total = ref(0)
const loading = ref(false)
const error = ref('')
const skip = ref(0)
const limit = 50
const filters = reactive({ q: '', action: '', outcome: '', date_from: '', date_to: '' })

const currentPage = computed(() => Math.floor(skip.value / limit) + 1)
const totalPages = computed(() => Math.max(1, Math.ceil(total.value / limit)))

function params() {
  const value = { skip: skip.value, limit }
  if (filters.q) value.q = filters.q
  if (filters.action) value.action = filters.action
  if (filters.outcome) value.outcome = filters.outcome
  if (filters.date_from) value.date_from = new Date(filters.date_from).toISOString()
  if (filters.date_to) value.date_to = new Date(filters.date_to).toISOString()
  return value
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    const response = await api.get('/audit/events', { params: params() })
    items.value = response.data.items
    total.value = response.data.total
  } catch (err) {
    error.value = err.response?.data?.detail || 'ไม่สามารถโหลด Audit Log ได้'
  } finally {
    loading.value = false
  }
}

function applyFilters() {
  skip.value = 0
  load()
}

function resetFilters() {
  Object.assign(filters, { q: '', action: '', outcome: '', date_from: '', date_to: '' })
  skip.value = 0
  load()
}

function previousPage() {
  skip.value = Math.max(0, skip.value - limit)
  load()
}

function nextPage() {
  if (skip.value + limit < total.value) {
    skip.value += limit
    load()
  }
}

function formatDate(value) {
  if (!value) return '-'
  return new Intl.DateTimeFormat('th-TH', {
    dateStyle: 'short',
    timeStyle: 'medium',
  }).format(new Date(value))
}

function formatMetadata(value) {
  if (!value || Object.keys(value).length === 0) return '-'
  return JSON.stringify(value, null, 2)
}

function outcomeClass(outcome) {
  if (outcome === 'success') return 'bg-success-light text-success'
  if (outcome === 'denied') return 'bg-danger-light text-danger'
  if (outcome === 'failure') return 'bg-danger-light text-danger'
  return 'bg-warning-light text-warning'
}

onMounted(load)
</script>
