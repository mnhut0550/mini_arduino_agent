import { ref } from 'vue'
import api from '../api/axios'

export function useCompile({ accessToken, currentSessionId, toast }) {
  const isCompiling = ref(false)
  const isFixing = ref(false)

  function extractCodeFromMessage(content) {
    const codeBlockRegex = /```(?:\w+)?\n([\s\S]*?)```/g
    const matches = [...content.matchAll(codeBlockRegex)]
    return matches.length > 0 ? matches[0][1].trim() : null
  }

  async function handleCompileClick(messageContent, { messages, cryptoRandomId, scrollToBottom, nextTick }) {
    const code = extractCodeFromMessage(messageContent)
    if (!code) {
      toast.error('No code found in message')
      return
    }

    isCompiling.value = true

    const loadingMsg = {
      role: 'user',
      content: `Please compile this code:\n\`\`\`cpp\n${code}\n\`\`\``,
      id: cryptoRandomId(),
      loading: false,
      files: []
    }
    messages.value.push(loadingMsg)

    const assistantLoading = {
      role: 'assistant',
      content: '',
      displayContent: '',
      loading: true,
      files: [],
      id: cryptoRandomId()
    }
    messages.value.push(assistantLoading)

    await nextTick()
    scrollToBottom()

    try {
      await api.post(
        `/sessions/${currentSessionId.value}/messages`,
        {
          message: `Please compile this code:\n\`\`\`cpp\n${code}\n\`\`\``
        },
        { headers: { Authorization: `Bearer ${accessToken.value}` } }
      )
    } catch (err) {
      console.error('Compile failed:', err)
      toast.error('Failed to compile')
    } finally {
      isCompiling.value = false
    }
  }

  async function handleSimulationClick(messageContent, { messages, cryptoRandomId, scrollToBottom, nextTick }) {
    const code = extractCodeFromMessage(messageContent)
    if (!code) {
      toast.error('No code found in message')
      return
    }

    const simMsg = {
      role: 'user',
      content: `Simulate this code:\n\`\`\`cpp\n${code}\n\`\`\``,
      id: cryptoRandomId(),
      loading: false,
      files: []
    }
    messages.value.push(simMsg)

    const assistantLoading = {
      role: 'assistant',
      content: '',
      displayContent: '',
      loading: true,
      files: [],
      id: cryptoRandomId()
    }
    messages.value.push(assistantLoading)

    await nextTick()
    scrollToBottom()

    try {
      await api.post(
        `/sessions/${currentSessionId.value}/messages`,
        { message: `Simulate this code:\n\`\`\`cpp\n${code}\n\`\`\`` },
        { headers: { Authorization: `Bearer ${accessToken.value}` } }
      )
    } catch (err) {
      console.error('Simulation failed:', err)
      toast.error('Failed to simulate')
    }
  }

  async function handleAIFixerClick() {
    if (!currentSessionId.value) {
      toast.error('No active session')
      return
    }

    isFixing.value = true

    try {
      await api.post(
        `/sessions/${currentSessionId.value}/messages`,
        {
          message: 'Hãy sửa lỗi code lúc nãy một cách hoàn hảo, đảm bảo compile thành công và chạy tốt.'
        },
        { headers: { Authorization: `Bearer ${accessToken.value}` } }
      )
      toast.info('AI Fixer is analyzing and fixing the code...')
    } catch (error) {
      console.error('AI Fixer failed:', error)
      toast.error('Failed to trigger AI Fixer')
    } finally {
      setTimeout(() => { isFixing.value = false }, 2000)
    }
  }

  return {
    isCompiling,
    isFixing,
    handleCompileClick,
    handleSimulationClick,
    handleAIFixerClick
  }
}
