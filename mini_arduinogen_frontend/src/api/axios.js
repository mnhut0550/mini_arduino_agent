import axios from 'axios'
import { useAuthStore } from '../store/auth'
import router from '../router'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
  withCredentials: true,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  }
})

let refreshPromise = null

// Request interceptor
api.interceptors.request.use(config => {
  const auth = useAuthStore()
  if (auth.accessToken) {
    config.headers['Authorization'] = `Bearer ${auth.accessToken}`
  }
  return config
})

// Response interceptor
api.interceptors.response.use(
  res => res,
  async err => {
    const auth = useAuthStore()
    const originalRequest = err.config

    if (err.response?.status === 401 && !originalRequest._retry) {
      if (!refreshPromise) {
        refreshPromise = auth.refreshAccessToken().finally(() => {
          refreshPromise = null
        })
      }
      await refreshPromise

      if (auth.accessToken) {
        originalRequest._retry = true
        originalRequest.headers['Authorization'] = `Bearer ${auth.accessToken}`
        return api(originalRequest)
      } else {
        // Refresh thất bại → clear và về login
        auth.logout()
        router.replace({ name: 'Login' })
      }
    }
    return Promise.reject(err)
  }
)

export default api
