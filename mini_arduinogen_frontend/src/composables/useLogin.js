import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../store/auth'
import { useToast } from 'vue-toastification'
import api from '../api/axios'

export function useLogin() {
    const router = useRouter()
    const auth = useAuthStore()
    const toast = useToast()

    // State
    const username = ref('')
    const password = ref('')
    const showPassword = ref(false)
    const loading = ref(false)

    // UI helpers
    const togglePassword = () => (showPassword.value = !showPassword.value)
    const goRegister = () => router.push('/register')

    // Main action
    const handleLogin = async () => {
      if (!username.value || !password.value) {
        toast.error('Please fill in all fields')
        return
      }

      loading.value = true
      try {
        const response = await api.post('/auth/login', {
          username: username.value,
          password: password.value,
        })

        if (response.data.status_code === 200) {
          const data = response.data.data
          auth.setTokens({
            access: data.access_token,
            refresh: data.refresh_token,
          })
          toast.success('Login successful!')
          router.push('/chat')
        } else {
          if (response.data.data.verify === 0) {
            const email = response.data.data.email
            toast.warning(response.data.message || 'You are not verified! Please verify your account!')
            router.push({ name: 'VerifyOTP', query: { email } })
          } else {
            toast.error(response.data.message || 'Login failed')
          }
        }
      } catch (error) {
        console.error('Login error:', error)
        if (error.response?.status === 401) {
          toast.error('User or Password is incorrect!')
        } else if (error.response?.status === 403) {
          const email = error.response?.data?.data?.email || ''
          toast.warning('Account not verified. Please check your email.')
          router.push({ name: 'VerifyOTP', query: { email } })
        } else {
          toast.error(error.response?.data?.message || 'An error occurred. Please try again!')
        }
      } finally {
        loading.value = false
      }
    }

    return {
      // state
      username,
      password,
      showPassword,
      loading,
      // actions
      togglePassword,
      handleLogin,
      goRegister,
    }
}