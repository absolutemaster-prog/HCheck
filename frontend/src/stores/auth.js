import { reactive, readonly } from 'vue'
import api, { onAuthFailure, setCsrfToken } from '../api'


const state = reactive({
  user: null,
  loaded: false,
  loading: false,
})

let pendingLoad = null

function clear() {
  state.user = null
  state.loaded = true
  setCsrfToken('')
}

function acceptSession(data) {
  state.user = {
    id: data.id,
    employee_id: data.employee_id,
    full_name: data.full_name,
    role: data.role,
    password_must_change: Boolean(data.password_must_change),
  }
  state.loaded = true
  setCsrfToken(data.csrf_token)
}

async function load(force = false) {
  if (state.loaded && !force) return state.user
  if (pendingLoad) return pendingLoad

  state.loading = true
  pendingLoad = api.get('/auth/me')
    .then((response) => {
      acceptSession(response.data)
      return state.user
    })
    .catch((error) => {
      if (error.response?.status === 401) {
        clear()
        return null
      }
      throw error
    })
    .finally(() => {
      state.loading = false
      pendingLoad = null
    })
  return pendingLoad
}

async function logout() {
  try {
    await api.post('/auth/logout')
  } finally {
    clear()
  }
}

onAuthFailure(clear)

export function useAuth() {
  return {
    state: readonly(state),
    load,
    logout,
    acceptSession,
    clear,
  }
}
