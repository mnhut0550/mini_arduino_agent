import { ref, onMounted, onBeforeUnmount, watch } from 'vue'

export function useMessageStream(accessToken, onMessageReceived) {
  let eventSource = null
  let retryTimeout = null
  let retryCount = 0
  let currentToken = null
  const MAX_RETRIES = 10
  const RETRY_DELAY = 1000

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
    eventSource = new EventSource(`/messages_stream?token=${token}`)

    eventSource.onopen = () => {
      retryCount = 0
      console.log('✅ Message stream connected')
    }

    eventSource.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data)
        if (data.event === "assistant_reply" && onMessageReceived) {
          onMessageReceived(data)
        }
      } catch (err) {
        console.error('SSE parse error:', err)
      }
    }

    eventSource.onerror = (err) => {
      console.error('Message stream SSE error')
      eventSource.close()
      eventSource = null

      if (retryCount >= MAX_RETRIES) {
        console.error('❌ Message stream: max retries reached')
        return
      }

      retryCount++
      console.log(`🔄 Reconnecting message stream (${retryCount}/${MAX_RETRIES})...`)

      retryTimeout = setTimeout(() => {
        if (currentToken) {
          connect(currentToken)
        }
      }, RETRY_DELAY)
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

  // Watch for token changes
  watch(
    () => (typeof accessToken === 'object' && 'value' in accessToken ? accessToken.value : accessToken),
    (newToken, oldToken) => {
      if (newToken && newToken !== oldToken) {
        retryCount = 0
        connect(newToken)
      } else if (!newToken) {
        disconnect()
      }
    },
    { immediate: false }
  )

  onBeforeUnmount(() => {
    disconnect()
  })

  return { connect, disconnect }
}