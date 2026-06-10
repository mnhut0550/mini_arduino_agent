import { h } from 'vue'

/**
 * Composable: File icon components and file type utilities
 */
export function useFileIcons() {

  const FileIconComponents = {
    PDFIcon: () => h('svg', {
      fill: '#dc2626',
      viewBox: '0 0 24 24',
      class: 'w-full h-full'
    }, [
      h('path', {
        d: 'M14,2H6A2,2 0 0,0 4,4V20A2,2 0 0,0 6,22H18A2,2 0 0,0 20,20V8L14,2M18,20H6V4H13V9H18V20Z'
      })
    ]),

    WordIcon: () => h('svg', {
      fill: '#2563eb',
      viewBox: '0 0 24 24',
      class: 'w-full h-full'
    }, [
      h('path', {
        d: 'M14,2H6A2,2 0 0,0 4,4V20A2,2 0 0,0 6,22H18A2,2 0 0,0 20,20V8L14,2M18,20H6V4H13V9H18V20Z'
      })
    ]),

    TxtIcon: () => h('svg', {
      fill: '#6b7280',
      viewBox: '0 0 24 24',
      class: 'w-full h-full'
    }, [
      h('path', {
        d: 'M14,2H6A2,2 0 0,0 4,4V20A2,2 0 0,0 6,22H18A2,2 0 0,0 20,20V8L14,2M18,20H6V4H13V9H18V20Z'
      })
    ]),

    ImageIcon: () => h('svg', {
      fill: '#059669',
      viewBox: '0 0 24 24',
      class: 'w-full h-full'
    }, [
      h('path', {
        d: 'M8.5,13.5L11,16.5L14.5,12L19,18H5M21,19V5C21,3.89 20.1,3 19,3H5A2,2 0 0,0 3,5V19A2,2 0 0,0 5,21H19A2,2 0 0,0 21,19Z'
      })
    ]),

    DefaultIcon: () => h('svg', {
      fill: '#9ca3af',
      viewBox: '0 0 24 24',
      class: 'w-full h-full'
    }, [
      h('path', {
        d: 'M14,2H6A2,2 0 0,0 4,4V20A2,2 0 0,0 6,22H18A2,2 0 0,0 20,20V8L14,2M18,20H6V4H13V9H18V20Z'
      })
    ])
  }

  function getFileIconComponent(filename) {
    if (!filename) return FileIconComponents.DefaultIcon

    const ext = filename.toLowerCase().split('.').pop()

    switch (ext) {
      case 'pdf':
        return FileIconComponents.PDFIcon
      case 'docx':
      case 'doc':
        return FileIconComponents.WordIcon
      case 'txt':
        return FileIconComponents.TxtIcon
      case 'jpg':
      case 'jpeg':
      case 'png':
        return FileIconComponents.ImageIcon
      default:
        return FileIconComponents.DefaultIcon
    }
  }

  function isImageFile(filename) {
    const ext = filename.toLowerCase().split('.').pop()
    return ['jpg', 'jpeg', 'png', 'gif', 'webp', 'svg'].includes(ext)
  }

  function formatSize(bytes) {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
  }

  return {
    FileIconComponents,
    getFileIconComponent,
    isImageFile,
    formatSize
  }
}
