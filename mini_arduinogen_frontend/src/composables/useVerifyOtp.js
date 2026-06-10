import { ref } from 'vue'
import api from '../api/axios'
import { useRoute, useRouter } from 'vue-router'
import { useToast } from 'vue-toastification'
import { useCooldown } from './useCooldown'

export function useVerifyOtp() {
  const route = useRoute()
  const router = useRouter()
  const toast = useToast()
  const { cooldown, startCooldown, stopCooldown } = useCooldown()

  const email = route.query.email || ''
  const otp = ref(route.query.otp || '')
  const loadingVerify = ref(false)

const verifyOtp = async () => {
    if (!otp.value) return
    loadingVerify.value = true
    try {
      const res = await api.post('/auth/verify', { email, code: otp.value })
      if (res.data.success) {
        toast.success('Verification successful ✅', { timeout: 3000 })
        router.push('/')
      } else {
        toast.error(res.data.message || 'Invalid OTP.', { timeout: 3000 })
      }
    } catch (err) {
      toast.error('Unable to connect to the server.', { timeout: 3000 })
    } finally {
      loadingVerify.value = false
    }
  }

  const resendOtp = async () => {
    startCooldown(30)
    try {
      const res = await api.post('/auth/resend_otp', { email, purpose: 'register' })
      if (res.data.success) {
        toast.success('A new OTP has been sent!', { timeout: 3000 })
      } else {
        toast.error(res.data.message || 'Failed to resend OTP.', { timeout: 3000 })
        stopCooldown()
      }
    } catch (err) {
      toast.error('Unable to connect to the server.', { timeout: 3000 })
      stopCooldown()
    }
  }

  return {
    // state
    email,
    otp,
    loadingVerify,
    cooldown,
    // actions
    verifyOtp,
    resendOtp,
  }
}
