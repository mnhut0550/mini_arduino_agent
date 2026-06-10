import { ref, computed, onMounted, nextTick } from 'vue'
import api from '../api/axios'
import { useToast } from 'vue-toastification'
import { useRoute, useRouter } from 'vue-router'

// Nhận chatWindowRef để newChat() gọi được focusInput()/pickNewHeadline()
export function useChatList(chatWindowRef) {
  const toast = useToast()
  const router = useRouter()
  const route = useRoute()

  // State
  const activeChat = ref(null)
  const chats = ref([])
  const accessToken = ref(sessionStorage.getItem('access_token') || '')

  // username giải mã từ JWT (đổi key cho khớp token của bạn nếu cần)
  const username = computed(() => {
    try {
      const payload = JSON.parse(atob(accessToken.value.split('.')[1]))
      return payload.username || payload.sub || payload.name || ''
    } catch {
      return ''
    }
  })

  const authHeader = () => ({
    headers: { Authorization: `Bearer ${accessToken.value}` },
  })

  async function loadChats() {
    try {
      const res = await api.get('/sessions', authHeader())
      const fetched = res.data.data.sessions?.map((s) => ({
        ...s,
        unread: false,
        isDeleting: false,
        loading: false,
      })) || []
      chats.value = fetched

      const chatId = route.params.id
      if (chatId) {
        const foundIndex = chats.value.findIndex((c) => c.session_id === chatId)
        if (foundIndex !== -1) {
          selectChat(foundIndex)
        } else {
          activeChat.value = null
          router.replace({ name: 'ChatPage' })
        }
      }
    } catch (err) {
      console.error('Load chats error:', err)
      if (err.response?.status === 401 || !err.response) {
        sessionStorage.removeItem('access_token')
        sessionStorage.removeItem('refresh_token')
        router.replace({ name: 'Login' })
      } else {
        toast.error('Failed to load chats')
      }
    }
  }

  async function selectChat(index) {
    const chat = chats.value[index]
    if (!chat) return
    activeChat.value = index
    router
      .push({ name: 'ChatPage', params: { id: chat.session_id } })
      .catch(() => {})
  }

  function newChat() {
    activeChat.value = null
    router.push({ name: 'ChatPage' })
    nextTick(() => {
      chatWindowRef.value?.focusInput()
      chatWindowRef.value?.pickNewHeadline()
    })
  }

  function handleChatCreated(newSession) {
    const newIndex = chats.value.findIndex((c) => c.session_id === newSession.session_id)
    if (newIndex !== -1) {
      activeChat.value = newIndex
      router
        .push({ name: 'ChatPage', params: { id: newSession.session_id } })
        .catch(() => {})
    }
  }

  function triggerDelete(index) {
    const chatToDelete = chats.value[index]
    if (!chatToDelete) return
    if (activeChat.value === index) {
      activeChat.value = null
    } else if (activeChat.value > index) {
      activeChat.value--
    }
    chatToDelete.isDeleting = true
    nextTick(() => chats.value.splice(index, 1))
  }

  // Gọi xóa thật sau khi animation rời danh sách kết thúc
  async function afterLeave(el) {
    const sessionId = el?.dataset?.sessionId
    if (!sessionId || sessionId === 'temp') return
    try {
      await api.delete(`/sessions/${sessionId}`, authHeader())
    } catch (err) {
      console.error('Delete chat error:', err)
      toast.error('Failed to delete chat')
    }
  }

  onMounted(loadChats)

  return {
    // state
    activeChat,
    chats,
    accessToken,
    username,
    // actions
    loadChats,
    selectChat,
    newChat,
    handleChatCreated,
    triggerDelete,
    afterLeave,
  }
}
