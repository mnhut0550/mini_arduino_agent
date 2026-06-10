import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import { useToast } from 'vue-toastification'

export function useNotifications(accessToken) {
  const notifications = ref([])
  const toast = useToast()
  let eventSource = null
  let retryTimeout = null
  let retryCount = 0
  let currentToken = null
  const MAX_RETRIES = 5
  const MAX_NOTIFICATIONS = 50 // Giới hạn số notification lưu

  function connect(token) {
    if (!token) return
    
    // Cancel pending retry
    if (retryTimeout) {
      clearTimeout(retryTimeout)
      retryTimeout = null
    }

    // Close existing connection
    if (eventSource) {
      eventSource.close()
      eventSource = null
    }

    currentToken = token
    eventSource = new EventSource(`/messageNoti?token=${token}`)

    eventSource.onopen = () => {
      retryCount = 0 // Reset retry count on successful connection
    }

    eventSource.onmessage = (e) => {
      // Parse payload — server gửi JSON, có thể là event hệ thống hoặc noti thật
      let parsed = null
      try {
        parsed = JSON.parse(e.data)
      } catch {
        parsed = null
      }

      // Bỏ qua các event hệ thống (connected, ping, heartbeat...) — không đẩy noti
      const systemEvents = ['connected', 'ping', 'heartbeat', 'keepalive']
      if (parsed && parsed.event && systemEvents.includes(parsed.event)) {
        if (parsed.event === 'connected') retryCount = 0
        return
      }

      // Nội dung hiển thị: ưu tiên field content/message nếu là JSON, ngược lại dùng raw
      const content = parsed
        ? (parsed.content ?? parsed.message ?? e.data)
        : e.data

      const messageId = parsed?.message_id ?? null

      toast.info(content, { timeout: 5000, position: 'top-center' })

      // Thêm notification mới
      notifications.value.push({
        id: crypto.randomUUID(),
        message_id: messageId,
        content,
        timestamp: Date.now()
      })

      // Giới hạn số lượng notifications (FIFO)
      if (notifications.value.length > MAX_NOTIFICATIONS) {
        notifications.value.shift()
      }
    }

    eventSource.onerror = () => {
      console.error('❌ SSE error, retrying...')
      eventSource.close()
      eventSource = null

      // Kiểm tra max retries
      if (retryCount >= MAX_RETRIES) {
        toast.error('Không thể kết nối sau nhiều lần thử!', { timeout: 8000 })
        return
      }

      retryCount++
      
      // Exponential backoff: 2s, 4s, 8s, 16s, 32s
      const delay = Math.min(2000 * Math.pow(2, retryCount - 1), 32000)
      
      // Chỉ hiển thị toast sau lần retry thứ 2
      if (retryCount > 1) {
        toast.warning(`Đang thử kết nối lại (${retryCount}/${MAX_RETRIES})...`, { timeout: 3000 })
      }

      retryTimeout = setTimeout(() => {
        // Reconnect với token hiện tại (có thể đã thay đổi qua watch)
        if (currentToken) {
          connect(currentToken)
        }
      }, delay)
    }
  }

  function disconnect() {
    if (retryTimeout) {
      clearTimeout(retryTimeout)
      retryTimeout = null
    }
    if (eventSource) {
      eventSource.close()
      eventSource = null
    }
    currentToken = null
    retryCount = 0
  }

  function clearNotifications() {
    notifications.value = []
  }

  // Watch for token changes - TỰ ĐỘNG KẾT NỐI LẠI
  watch(
    () => (typeof accessToken === 'object' && 'value' in accessToken ? accessToken.value : accessToken),
    (newToken, oldToken) => {
      if (newToken && newToken !== oldToken) {
        retryCount = 0 // Reset retry count on token change
        connect(newToken)
      } else if (!newToken) {
        disconnect()
      }
    },
    { immediate: false }
  )

  onMounted(() => {
    const token = typeof accessToken === 'object' && 'value' in accessToken 
      ? accessToken.value 
      : accessToken
    if (token) connect(token)
  })

  onBeforeUnmount(() => {
    disconnect()
  })

  return { 
    notifications, 
    connect, 
    disconnect,
    clearNotifications 
  }
}