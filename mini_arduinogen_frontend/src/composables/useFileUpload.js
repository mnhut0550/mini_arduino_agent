import { ref } from 'vue'

/**
 * Composable: file download/open for files attached to messages.
 * Upload functionality has been removed.
 */
export function useFileUpload({ toast }) {
  const downloadedFiles = ref(new Map())

  function isImageFile(filename) {
    const ext = filename.toLowerCase().split('.').pop()
    return ['jpg', 'jpeg', 'png', 'gif', 'webp', 'svg'].includes(ext)
  }

  async function downloadOrOpenFile(file) {
    const fileId = file.file_id
    const filename = file.original_filename

    if (downloadedFiles.value.has(fileId)) {
      const cachedBlob = downloadedFiles.value.get(fileId)
      const url = URL.createObjectURL(cachedBlob)
      if (isImageFile(filename)) {
        window.open(url, '_blank')
      } else {
        const a = document.createElement('a')
        a.href = url
        a.download = filename
        a.click()
        URL.revokeObjectURL(url)
      }
      return
    }

    toast.warning(`File download not available: ${filename}`)
  }

  return {
    downloadedFiles,
    isImageFile,
    downloadOrOpenFile
  }
}