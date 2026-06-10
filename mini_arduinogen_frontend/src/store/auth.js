import { defineStore } from 'pinia'
import api from '../api/axios'
import router from '../router'
import mitt from 'mitt'

export const eventBus = mitt() // 👈 emit sự kiện khi token đổi

export const useAuthStore = defineStore('auth', {
  state: () => ({
    accessToken: sessionStorage.getItem('access_token') || '',
    refreshToken: sessionStorage.getItem('refresh_token') || '',
    userInfo: null,
    refreshTimer: null,
  }),

  actions: {
    setTokens({ access, refresh }) {
      this.accessToken = access
      this.refreshToken = refresh
      sessionStorage.setItem('access_token', access)
      sessionStorage.setItem('refresh_token', refresh)
      this.scheduleRefresh(access) // 👈 lên lịch refresh luôn
      eventBus.emit('token-refreshed', access)
    },

    logout() {
      this.accessToken = ''
      this.refreshToken = ''
      this.userInfo = null
      if (this.refreshTimer) clearTimeout(this.refreshTimer)
      sessionStorage.removeItem('access_token')
      sessionStorage.removeItem('refresh_token')
      router.push('/')
    },

    scheduleRefresh(token) {
      try {
        const payload = JSON.parse(atob(token.split('.')[1]))
        const expTime = payload.exp * 1000
        const refreshBefore = 30 * 1000 // refresh trước 30s
        const delay = expTime - Date.now() - refreshBefore
        if (this.refreshTimer) clearTimeout(this.refreshTimer)
        this.refreshTimer = setTimeout(() => this.refreshAccessToken(), Math.max(delay, 0))
      } catch (e) {
        console.warn('Cannot parse token for refresh scheduling', e)
      }
    },

    async refreshAccessToken() {
      if (!this.refreshToken) {
        this.logout()
        return
      }
      try {
        const res = await api.post(
          `/auth/refresh_token`,
          { refresh_token: this.refreshToken }
        )

        if (res.data.success) {
          const { access_token, refresh_token } = res.data.data
          this.accessToken = access_token
          sessionStorage.setItem('access_token', access_token)
          if (refresh_token) {
            this.refreshToken = refresh_token
            sessionStorage.setItem('refresh_token', refresh_token)
          }
          this.scheduleRefresh(access_token)
          eventBus.emit('token-refreshed', access_token) // 👈 báo cho useNotifications reconnect
        } else {
          this.logout()
        }
      } catch (e) {
        this.logout()
      }
    }
  }
})
