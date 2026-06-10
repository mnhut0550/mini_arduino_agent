import { ref } from 'vue'

/**
 * Quản lý step notifications cho loading bubbles.
 * Không còn SSE — notifications đến qua fetch stream trong useChatSession.
 */
export function useMessageNotifications() {
  const messageNotifications = ref([])
  // Không dùng auto-delete timer nữa — notification tồn tại cho đến khi
  // stream kết thúc (event 'done') và _readStream gọi removeNotification.
  const MAX_NOTIFICATIONS = 100

  function addNotification({ message_id, type, message }) {
    message_id = String(message_id)
    const existingIndex = messageNotifications.value.findIndex(n => n.message_id === message_id)
    const entry = { message_id, type: type || 'info', message, timestamp: Date.now() }

    if (existingIndex !== -1) {
      messageNotifications.value[existingIndex] = entry
    } else {
      if (messageNotifications.value.length >= MAX_NOTIFICATIONS) {
        removeNotification(messageNotifications.value[0].message_id)
      }
      messageNotifications.value.push(entry)
    }
  }

  function removeNotification(messageId) {
    messageId = String(messageId)
    const idx = messageNotifications.value.findIndex(n => n.message_id === messageId)
    if (idx !== -1) messageNotifications.value.splice(idx, 1)
  }

  function clearAllNotifications() {
    messageNotifications.value = []
  }

  function getNotif(msgId) {
    return messageNotifications.value.find(n => n.message_id === String(msgId))
  }

  return { messageNotifications, addNotification, removeNotification, clearAllNotifications, getNotif }
}
