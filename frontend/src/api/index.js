import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  withCredentials: true,
})

let csrfToken = ''
let authFailureHandler = null

export function setCsrfToken(token = '') {
  csrfToken = token
}

export function onAuthFailure(handler) {
  authFailureHandler = handler
}

api.interceptors.request.use((config) => {
  const method = (config.method || 'get').toLowerCase()
  if (['post', 'put', 'patch', 'delete'].includes(method)) {
    config.headers['X-HCheck-Request'] = 'XMLHttpRequest'
    if (csrfToken) config.headers['X-CSRF-Token'] = csrfToken
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && authFailureHandler) {
      authFailureHandler()
    }
    return Promise.reject(error)
  },
)

export default api
