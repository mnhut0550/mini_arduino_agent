import { ref } from 'vue'
import api from '../api/axios'
import { useToast } from 'vue-toastification'
import { useRouter } from 'vue-router'
import { useCooldown } from './useCooldown'

export function useForgotPassword() {
  const toast = useToast()
  const router = useRouter()
  const { cooldown, startCooldown, stopCooldown } = useCooldown()

  // State
  const step = ref(1)
  const email = ref('')
  const otp = ref('')
  const newPassword = ref('')
  const loadingSend = ref(false)
  const loadingReset = ref(false)

  // Step 1: gửi OTP về email
  const sendOTP = async () => {
    if (!email.value.includes('@')) {
      toast.error('Invalid email address!', { timeout: 3000 })
      return
    }
    loadingSend.value = true
    startCooldown(30)
    try {
      const res = await api.post('/auth/forgot_password', { email: email.value })
      if (res.data.success) {
        toast.success('An OTP has been sent to your email!', { timeout: 3000 })
        step.value = 2
      } else {
        toast.error(res.data.message || 'Failed to send OTP.', { timeout: 3000 })
        stopCooldown()
      }
    } catch (e) {
      toast.error('Unable to connect to the server.', { timeout: 3000 })
      stopCooldown()
    } finally {
      loadingSend.value = false
    }
  }

  // Step 2: nhập OTP + mật khẩu mới
  const resetPassword = async () => {
    if (otp.value.length < 4) {
      toast.error('Invalid OTP!', { timeout: 3000 })
      return
    }
    if (newPassword.value.length < 6) {
      toast.error('Password must be at least 6 characters long.', { timeout: 3000 })
      return
    }
    loadingReset.value = true
    try {
      const res = await api.post('/auth/reset_password', {
        email: email.value,
        code: otp.value,
        new_password: newPassword.value,
      })
      if (res.data.success) {
        toast.success('Password has been reset successfully!', { timeout: 3000 })
        router.push('/')
      } else {
        toast.error(res.data.message || 'Failed to reset password.', { timeout: 3000 })
      }
    } catch (e) {
      toast.error('Unable to connect to the server.', { timeout: 3000 })
    } finally {
      loadingReset.value = false
    }
  }

  return {
    // state
    step,
    email,
    otp,
    newPassword,
    loadingSend,
    loadingReset,
    cooldown,
    // actions
    sendOTP,
    resetPassword,
  }
}
