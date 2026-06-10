import hljs from 'highlight.js'
import 'highlight.js/styles/github-dark.css'
import 'highlight.js/styles/github.css'

/**
 * Composable: Code highlighting, splitting, and clipboard utilities
 */
export function useCodeHighlight() {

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

  function highlightCode(code, lang) {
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

  function extractCodeFromMessage(content) {
    const codeBlockRegex = /```(?:\w+)?\n([\s\S]*?)```/g
    const matches = [...content.matchAll(codeBlockRegex)]
    return matches.length > 0 ? matches[0][1].trim() : null
  }

  function hasCodeBlock(content) {
    return /```[\s\S]*?```/.test(content)
  }

  function copyCodeToClipboard(content, toast) {
    const code = extractCodeFromMessage(content)
    if (code) {
      navigator.clipboard.writeText(code)
      if (toast) toast.success('Code copied to clipboard')
    }
  }

  return {
    splitCode,
    highlightCode,
    extractCodeFromMessage,
    hasCodeBlock,
    copyCodeToClipboard
  }
}
