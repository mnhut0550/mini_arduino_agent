/**
 * Composable: Stateless utility functions used across the chat interface
 */
export function useChatUtils() {

  function extractCodeFromMessage(content) {
    const codeBlockRegex = /```(?:\w+)?\n([\s\S]*?)```/g
    const matches = [...content.matchAll(codeBlockRegex)]
    return matches.length > 0 ? matches[0][1].trim() : null
  }

  function hasCodeBlock(content) {
    return /```[\s\S]*?```/.test(content)
  }

  function formatDate(dateString) {
    const date = new Date(dateString)
    const now = new Date()
    const diff = now - date
    const hours = Math.floor(diff / (1000 * 60 * 60))

    if (hours < 1) return 'Just now'
    if (hours < 24) return `${hours}h ago`
    if (hours < 48) return 'Yesterday'
    return date.toLocaleDateString()
  }

  function formatSize(bytes) {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
  }

  function sleep(ms) {
    return new Promise(r => setTimeout(r, ms))
  }

  function cryptoRandomId() {
    if (window.crypto?.getRandomValues) {
      const a = new Uint32Array(2)
      window.crypto.getRandomValues(a)
      return `m-${a[0].toString(16)}${a[1].toString(16)}`
    }
    return `m-${Math.random().toString(16).slice(2)}`
  }

  function splitCode(content) {
    if (!content) return []

    const codeBlocks = []
    const lines = content.split('\n')
    let buffer = []
    let inCodeBlock = false
    let lang = ''

    lines.forEach(line => {
      const codeBlockMatch = line.match(/^```(\w*)/)

      if (codeBlockMatch) {
        if (inCodeBlock) {
          const nonEmpty = buffer.filter(l => l.trim() !== '')
          const minIndent = nonEmpty.length
            ? Math.min(...nonEmpty.map(l => l.match(/^ */)[0].length))
            : 0
          const codeContent = buffer.map(l => l.slice(minIndent)).join('\n').trim()
          codeBlocks.push({ isCode: true, content: codeContent, lang })
          buffer = []
          lang = ''
        } else {
          if (buffer.length) {
            codeBlocks.push({ isCode: false, content: buffer.join('\n').trim(), lang: '' })
            buffer = []
          }
          lang = codeBlockMatch[1] || ''
        }
        inCodeBlock = !inCodeBlock
      } else {
        buffer.push(line)
      }
    })

    if (buffer.length) {
      const nonEmpty = buffer.filter(l => l.trim() !== '')
      const minIndent = nonEmpty.length
        ? Math.min(...nonEmpty.map(l => l.match(/^ */)[0].length))
        : 0
      codeBlocks.push({
        isCode: inCodeBlock,
        content: buffer.map(l => l.slice(minIndent)).join('\n').trim(),
        lang: inCodeBlock ? lang : ''
      })
    }

    return codeBlocks
  }

  function highlightCode(code, lang, hljs) {
    if (!code) return ''

    const lines = code.split('\n')
    while (lines.length && lines[0].trim() === '') lines.shift()
    while (lines.length && lines[lines.length - 1].trim() === '') lines.pop()

    const nonEmpty = lines.filter(l => l.trim().length > 0)
    const minIndent = nonEmpty.length
      ? Math.min(...nonEmpty.map(l => l.match(/^(\s*)/)[1].length))
      : 0

    const cleanCode = lines.map(l => l.slice(minIndent)).join('\n')

    try {
      if (lang && hljs.getLanguage(lang)) {
        return hljs.highlight(cleanCode, { language: lang }).value
      }
      return hljs.highlightAuto(cleanCode).value
    } catch {
      return cleanCode
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
    }
  }

  function isImageFile(filename) {
    const ext = filename.toLowerCase().split('.').pop()
    return ['jpg', 'jpeg', 'png', 'gif', 'webp', 'svg'].includes(ext)
  }

  return {
    extractCodeFromMessage,
    hasCodeBlock,
    formatDate,
    formatSize,
    sleep,
    cryptoRandomId,
    splitCode,
    highlightCode,
    isImageFile
  }
}
