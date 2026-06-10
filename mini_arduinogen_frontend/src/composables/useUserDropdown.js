import { ref, onMounted, onUnmounted } from 'vue'
import api from '../api/axios'
import { useToast } from 'vue-toastification'
import { useRouter } from 'vue-router'

// Nhận props + emit từ component vì cần props.accessToken và emit('close-menu')
export function useUserDropdown(props, emit) {
  const toast = useToast()
  const router = useRouter()

  // State
  const isUserMenuOpen = ref(false)
  const userMenu = ref(null)       // template ref
  const userButton = ref(null)     // template ref
  const overlay = ref(null)
  const oldPassword = ref('')
  const newPassword = ref('')
  const confirmPassword = ref('')
  const userInfo = ref(null)

  // Header Authorization dùng chung cho các request
  const authHeader = () => ({
    headers: { Authorization: `Bearer ${props.accessToken}` },
  })

  function toggleUserMenu() {
    isUserMenuOpen.value = !isUserMenuOpen.value
  }

  function closeUserMenu(e) {
    if (
      isUserMenuOpen.value &&
      userMenu.value && !userMenu.value.contains(e.target) &&
      userButton.value && !userButton.value.contains(e.target)
    ) {
      isUserMenuOpen.value = false
      emit('close-menu')
    }
  }

  function openOverlay(type) {
    overlay.value = type
    if (type === 'userInfo') fetchUserInfo()
  }

  function closeOverlay() {
    overlay.value = null
    oldPassword.value = ''
    newPassword.value = ''
    confirmPassword.value = ''
  }

  async function fetchUserInfo() {
    userInfo.value = null
    try {
      const response = await api.get('/users/me', authHeader())
      if (response.data.success) {
        userInfo.value = response.data.data
      } else {
        toast.error('Failed to fetch user info')
      }
    } catch (error) {
      toast.error('Error fetching user info')
    }
  }

  async function confirmChangePassword() {
    if (!oldPassword.value || !newPassword.value || !confirmPassword.value) {
      toast.error('Please fill in all fields!')
      return
    }
    if (oldPassword.value === newPassword.value) {
      toast.error('New password must be different from old password!')
      return
    }
    if (newPassword.value !== confirmPassword.value) {
      toast.error('New password and confirm password do not match!')
      return
    }
    try {
      const response = await api.put(
        '/users/me/password',
        { old_password: oldPassword.value, new_password: newPassword.value },
        authHeader()
      )
      if (response.data.success) {
        toast.success('Password was changed successfully!')
        router.push('/')
      } else {
        toast.error('Failed to change your password')
      }
    } catch (error) {
      toast.error(error.response?.data?.message || 'Cannot connect to Server!')
    }
    closeOverlay()
  }

  async function confirmLogout() {
    try {
      const response = await api.post('/auth/logout', {}, authHeader())
      if (response.data.success) {
        toast.success('Logout successful!')
        sessionStorage.clear()
        router.push('/')
      } else {
        toast.error('Failed to log out!')
      }
    } catch (error) {
      toast.error(error.response?.data?.message || 'Cannot connect to Server!')
    }
    closeOverlay()
  }

  async function confirmDelete() {
    try {
      const response = await api.delete('/users/me', authHeader())
      if (response.data.success) {
        toast.success('Account deleted successfully!')
        sessionStorage.clear()
        router.push('/')
      } else {
        toast.error('Failed to delete your account!')
      }
    } catch (error) {
      toast.error(error.response?.data?.message || 'Cannot connect to Server!')
    }
    closeOverlay()
  }

  async function goToUpgradePage() {
    if (!userInfo.value) {
      await fetchUserInfo()
      if (!userInfo.value) return
    }
    if (userInfo.value.plan_type === 'FREE') {
      router.push({ name: 'Subscription', query: { curent_plan: userInfo.value.plan_type } })
    } else {
      toast.info('You already have a Pro plan!')
    }
  }

  onMounted(() => {
    document.addEventListener('click', closeUserMenu)
    if (props.accessToken) fetchUserInfo()
  })

  onUnmounted(() => {
    document.removeEventListener('click', closeUserMenu)
  })

  return {
    // state
    isUserMenuOpen,
    userMenu,
    userButton,
    overlay,
    oldPassword,
    newPassword,
    confirmPassword,
    userInfo,
    // actions
    toggleUserMenu,
    openOverlay,
    closeOverlay,
    fetchUserInfo,
    confirmChangePassword,
    confirmLogout,
    confirmDelete,
    goToUpgradePage,
  }
}
