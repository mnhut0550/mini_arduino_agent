import { ref, computed, nextTick } from 'vue'
import { useAuthStore } from '../store/auth'
import router from '../router'

const API_BASE = import.meta.env.VITE_API_URL || '/api'

/**
 * Core chat session — messages, createSession, sendMessage.
 * Dùng fetch streaming thay vì axios POST + SSE riêng.
 */
export function useChatSession({
  accessToken,
  currentSessionId,
  activeChat,
  chats,
  emit,
  toast,
  clearAllNotifications,
  removeNotification,
  addNotification,
  fetchRevisions,
  chatContainer
}) {

  // ── State ──────────────────────────────────────────────────────────────────
  const messages = ref([])
  const isLoadingMessages = ref(false)
  const isCreatingSession = ref(false)
  const showSetupOverlay = ref(false)
  const justCreatedSessionId = ref(null)
  const inputMessage = ref('')
  const downloadedFiles = ref(new Map())

  // ── Headline ───────────────────────────────────────────────────────────────
  const headlines = [
    "Tell me what you're working on, and I'll help you make it real.",
    "What hardware project are you building today?",
    "Ready to turn your idea into working hardware?",
    "Show me your project - let's build it together.",
    "Let's start making your hardware vision a reality."
  ]
  const headline = ref('')
  function pickHeadline() {
    headline.value = headlines[Math.floor(Math.random() * headlines.length)]
  }

  // ── Utilities ──────────────────────────────────────────────────────────────
  function cryptoRandomId() {
    if (window.crypto?.getRandomValues) {
      const a = new Uint32Array(2)
      window.crypto.getRandomValues(a)
      return `m-${a[0].toString(16)}${a[1].toString(16)}`
    }
    return `m-${Math.random().toString(16).slice(2)}`
  }

  function sleep(ms) { return new Promise(r => setTimeout(r, ms)) }

  function scrollToBottom() {
    if (!chatContainer.value) return
    chatContainer.value.scrollTop = chatContainer.value.scrollHeight
  }

  // ── Message processing ─────────────────────────────────────────────────────
  function extractRevisionInfo(content) {
    if (!content) return { cleanContent: content, revisionNumber: null }
    const revisionMatch = content.match(/\[REVISION_INFO\]\s*Revision Version:\s*(\d+)/i)
    let cleanContent = content
    let revisionNumber = null
    if (revisionMatch) {
      revisionNumber = parseInt(revisionMatch[1])
      cleanContent = cleanContent.replace(/\n*\[REVISION_INFO\]\s*Revision Version:\s*\d+\n*/gi, '\n')
    }
    cleanContent = cleanContent.replace(/\n*\[AI_FIXER\]\s*Fixer:\s*ON\n*/gi, '\n')
    cleanContent = cleanContent.replace(/\n{3,}/g, '\n\n').replace(/^\s+|\s+$/g, '').trim()
    return { cleanContent, revisionNumber }
  }

  function hasAIFixerEnabled(content) {
    if (!content) return false
    return /\[AI_FIXER\]\s*Fixer:\s*ON/i.test(content)
  }

  const processedMessages = computed(() => {
    const processed = []
    messages.value.forEach((msg, index) => {
      const hasText = msg.content && msg.content.trim()
      const hasFiles = msg.files && msg.files.length > 0
      const { cleanContent, revisionNumber } = extractRevisionInfo(msg.content)
      const hasAIFixer = hasAIFixerEnabled(msg.content)
      if (msg.loading) {
        processed.push({ ...msg, id: msg.id || `loading-${index}`, originalId: msg.id, isTextMessage: false, isFileMessage: false, revisionNumber: null, hasAIFixer: false })
      } else if (hasText && hasFiles) {
        processed.push({ ...msg, id: `${msg.id || index}-text`, originalId: msg.id, files: [], content: cleanContent, displayContent: cleanContent, isTextMessage: true, isFileMessage: false, revisionNumber, hasAIFixer })
        processed.push({ ...msg, id: `${msg.id || index}-files`, originalId: msg.id, content: '', displayContent: '', isTextMessage: false, isFileMessage: true, revisionNumber: null, hasAIFixer: false })
      } else if (hasText) {
        processed.push({ ...msg, originalId: msg.id, id: msg.id || `text-${index}`, files: [], content: cleanContent, displayContent: cleanContent, isTextMessage: true, isFileMessage: false, revisionNumber, hasAIFixer })
      } else if (hasFiles) {
        processed.push({ originalId: msg.id, ...msg, id: msg.id || `files-${index}`, content: '', displayContent: '', isTextMessage: false, isFileMessage: true, revisionNumber: null, hasAIFixer: false })
      }
    })
    return processed
  })

  // ── Load messages ──────────────────────────────────────────────────────────
  async function loadMessages(sessionId) {
    if (sessionId === 'temp') return
    messages.value = []
    isLoadingMessages.value = true
    try {
      const res = await _apiFetch(`/sessions/${sessionId}/messages`)
      const data = await res.json()
      const fetched = (data.data?.messages || []).map((m, i) => ({
        ...m,
        id: `${m.id ?? m.message_id ?? i}-${sessionId}`,
        displayContent: m.content,
        loading: false,
        files: m.files || []
      }))
      messages.value = fetched
      await nextTick()
      setTimeout(() => scrollToBottom(), 100)
    } catch (err) {
      console.error('Load messages error:', err)
      toast.error('Failed to load messages')
    } finally {
      isLoadingMessages.value = false
    }
  }

  // ── Fetch helper with auth ─────────────────────────────────────────────────
  async function _apiFetch(path, options = {}) {
    const auth = useAuthStore()
    const headers = {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${auth.accessToken}`,
      ...options.headers,
    }
    let res = await fetch(`${API_BASE}${path}`, { ...options, headers })
    if (res.status === 401) {
      await auth.refreshAccessToken()
      if (auth.accessToken) {
        headers['Authorization'] = `Bearer ${auth.accessToken}`
        res = await fetch(`${API_BASE}${path}`, { ...options, headers })
      } else {
        auth.logout()
        router.replace({ name: 'Login' })
        throw new Error('Unauthorized')
      }
    }
    return res
  }

  // ── Stream reader ──────────────────────────────────────────────────────────
  async function _readStream(body, msgId, onSessionEvent) {
    const reader = body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    let fullContent = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() // giữ dòng chưa hoàn chỉnh

      for (const line of lines) {
        if (!line.startsWith('data: ')) continue
        let event
        try { event = JSON.parse(line.slice(6)) } catch { continue }

        if (event.event === 'step') {
          addNotification({ message_id: msgId, type: event.type, message: event.message })

        } else if (event.event === 'token') {
          fullContent += event.token
          const idx = messages.value.findIndex(m => m.id === msgId)
          if (idx !== -1) {
            messages.value[idx].content = fullContent
            messages.value[idx].displayContent = fullContent
          }
          scrollToBottom()

        } else if (event.event === 'done') {
          const finalId = event.message_id || msgId
          const idx = messages.value.findIndex(m => m.id === msgId)
          if (idx !== -1) {
            messages.value[idx].loading = false
            messages.value[idx].id = finalId
          }
          removeNotification(finalId)
          await nextTick()
          scrollToBottom()
          const lc = fullContent.toLowerCase()
          if (lc.includes('compile') || lc.includes('biên dịch') || lc.includes('[revision_info]')) {
            setTimeout(() => fetchRevisions(), 2500)
          }

        } else if (event.event === 'session') {
          if (onSessionEvent) onSessionEvent(event.session)

        } else if (event.event === 'error') {
          throw new Error(event.message || 'Agent error')
        }
      }
    }
  }

  // ── Create session ─────────────────────────────────────────────────────────
  async function createSession() {
    const text = inputMessage.value.trim()
    if (!text) return

    messages.value.push({ role: 'user', content: text, files: [], id: cryptoRandomId() })
    const msgId = cryptoRandomId()
    messages.value.push({ role: 'assistant', content: '', displayContent: '', loading: true, files: [], id: msgId })

    inputMessage.value = ''
    isCreatingSession.value = true
    showSetupOverlay.value = true

    const updatedChats = [...(chats.value || [])]
    updatedChats.unshift({ session_id: 'temp', title: text.slice(0, 50), unread: false, isDeleting: false, loading: true })
    emit('update-chats', updatedChats)
    emit('update-active-chat', 0)

    await nextTick()
    scrollToBottom()

    try {
      const res = await _apiFetch('/sessions', {
        method: 'POST',
        body: JSON.stringify({ message: text, message_id: msgId }),
      })

      if (!res.ok && !res.headers.get('content-type')?.includes('event-stream')) {
        const err = await res.json().catch(() => ({}))
        throw new Error(err.message || `HTTP ${res.status}`)
      }

      await _readStream(res.body, msgId, (newSession) => {
        // session event — cập nhật chat list
        justCreatedSessionId.value = newSession.session_id
        const tempIdx = updatedChats.findIndex(c => c.session_id === 'temp')
        const realSession = { ...newSession, unread: false, isDeleting: false, loading: false }
        if (tempIdx !== -1) {
          updatedChats.splice(tempIdx, 1, realSession)
          emit('update-chats', [...updatedChats])
          emit('update-active-chat', tempIdx)
        } else {
          updatedChats.unshift(realSession)
          emit('update-chats', [...updatedChats])
          emit('update-active-chat', 0)
        }
        emit('chat-created', newSession)
        showSetupOverlay.value = false
      })

    } catch (err) {
      console.error('Create session error:', err)
      toast.error('Failed to create session')

      const loadingIdx = messages.value.findIndex(m => m.id === msgId)
      if (loadingIdx !== -1) messages.value.splice(loadingIdx, 1)

      const tempIdx = updatedChats.findIndex(c => c.session_id === 'temp')
      if (tempIdx !== -1) {
        updatedChats.splice(tempIdx, 1)
        emit('update-chats', [...updatedChats])
        emit('update-active-chat', null)
      }

      const lastMsg = messages.value[messages.value.length - 1]
      if (text && lastMsg?.role === 'user' && lastMsg?.content === text) messages.value.pop()
    } finally {
      isCreatingSession.value = false
      showSetupOverlay.value = false
    }
  }

  // ── Send message ───────────────────────────────────────────────────────────
  async function sendMessage() {
    const text = inputMessage.value.trim()
    if (!text || !currentSessionId.value) return
    inputMessage.value = ''
    await _sendText(text)
  }

  // Gửi message với text tùy ý (dùng cho compile click, v.v.)
  async function sendMessageText(text) {
    if (!text || !currentSessionId.value) return
    await _sendText(text)
  }

  // Gửi request không hiện user bubble (dùng cho compile, rollback, v.v.)
  async function sendMessageSilent(actualText) {
    if (!actualText || !currentSessionId.value) return
    const msgId = cryptoRandomId()
    messages.value.push({ role: 'assistant', content: '', displayContent: '', loading: true, files: [], id: msgId })

    await nextTick()
    scrollToBottom()

    try {
      const res = await _apiFetch(`/sessions/${currentSessionId.value}/messages`, {
        method: 'POST',
        body: JSON.stringify({ message: actualText, message_id: msgId, silent: true }),
      })
      if (!res.ok && !res.headers.get('content-type')?.includes('event-stream')) {
        const err = await res.json().catch(() => ({}))
        throw new Error(err.message || `HTTP ${res.status}`)
      }
      await _readStream(res.body, msgId, null)
    } catch (err) {
      console.error('Send message error:', err)
      toast.error('Failed to send message')
      const idx = messages.value.findIndex(m => m.id === msgId)
      if (idx !== -1) messages.value.splice(idx, 1)
    }
  }

  // Gửi request thực với actualText, nhưng hiển thị displayLabel thay trong chat
  async function sendMessageLabeled(actualText, displayLabel) {
    if (!actualText || !currentSessionId.value) return
    messages.value.push({ role: 'user', content: displayLabel, files: [], id: cryptoRandomId() })
    const msgId = cryptoRandomId()
    messages.value.push({ role: 'assistant', content: '', displayContent: '', loading: true, files: [], id: msgId })

    await nextTick()
    scrollToBottom()

    try {
      const res = await _apiFetch(`/sessions/${currentSessionId.value}/messages`, {
        method: 'POST',
        body: JSON.stringify({ message: actualText, message_id: msgId }),
      })
      if (!res.ok && !res.headers.get('content-type')?.includes('event-stream')) {
        const err = await res.json().catch(() => ({}))
        throw new Error(err.message || `HTTP ${res.status}`)
      }
      await _readStream(res.body, msgId, null)
    } catch (err) {
      console.error('Send message error:', err)
      toast.error('Failed to send message')
      const idx = messages.value.findIndex(m => m.id === msgId)
      if (idx !== -1) messages.value.splice(idx, 1)
    }
  }

  async function _sendText(text) {
    messages.value.push({ role: 'user', content: text, files: [], id: cryptoRandomId() })
    const msgId = cryptoRandomId()
    messages.value.push({ role: 'assistant', content: '', displayContent: '', loading: true, files: [], id: msgId })

    await nextTick()
    scrollToBottom()

    try {
      const res = await _apiFetch(`/sessions/${currentSessionId.value}/messages`, {
        method: 'POST',
        body: JSON.stringify({ message: text, message_id: msgId }),
      })

      if (!res.ok && !res.headers.get('content-type')?.includes('event-stream')) {
        const err = await res.json().catch(() => ({}))
        throw new Error(err.message || `HTTP ${res.status}`)
      }

      await _readStream(res.body, msgId, null)

    } catch (err) {
      console.error('Send message error:', err)
      toast.error('Failed to send message')
      const idx = messages.value.findIndex(m => m.id === msgId)
      if (idx !== -1) messages.value.splice(idx, 1)
    }
  }

  // ── handleAssistantReply kept for compat ──────────────────────────────────
  function handleAssistantReply() {}

  return {
    messages,
    isLoadingMessages,
    isCreatingSession,
    showSetupOverlay,
    justCreatedSessionId,
    inputMessage,
    downloadedFiles,
    headline,
    processedMessages,
    pickHeadline,
    loadMessages,
    createSession,
    sendMessage,
    sendMessageText,
    sendMessageSilent,
    sendMessageLabeled,
    handleAssistantReply,
    scrollToBottom,
    extractRevisionInfo,
    hasAIFixerEnabled,
    cryptoRandomId,
    sleep
  }
}
