import { ref, computed } from 'vue'
import api from '../api/axios'

export function useRevisions({ accessToken, currentSessionId, toast }) {
  const showRevisionPanel = ref(false)
  const revisions = ref([])
  const selectedRevision = ref(null)
  const artifacts = ref([])
  const isLoadingRevisions = ref(false)
  const compareRevisions = ref({ from: null, to: null })
  const diffResult = ref(null)
  const filterStatus = ref('')
  const compareMode = ref(false)
  const downloadingArtifact = ref(null)
  const demoBinDownloading = ref(null)

  const filteredRevisions = computed(() => {
    if (!filterStatus.value) return revisions.value
    return revisions.value.filter(r => r.build_status === filterStatus.value)
  })

  async function fetchRevisions() {
    isLoadingRevisions.value = true
    try {
      const response = await api.get(
        `/revisions?session_id=${currentSessionId.value}&limit=50`,
        { headers: { Authorization: `Bearer ${accessToken.value}` } }
      )
      if (response.data.success) {
        revisions.value = response.data.data.revisions || []

        if (!selectedRevision.value && revisions.value.length > 0) {
          selectedRevision.value = revisions.value[0]
          fetchArtifacts(revisions.value[0].id)
        }
      }
    } catch (error) {
      console.error('Failed to fetch revisions:', error)
      toast.error('Failed to load revisions')
    } finally {
      isLoadingRevisions.value = false
    }
  }

  async function fetchArtifacts(revisionId) {
    // Artifacts endpoint chưa được implement trên backend → skip
    artifacts.value = []
  }

  async function handleCompareRevisions() {
    if (!compareRevisions.value.from || !compareRevisions.value.to) return
    try {
      const response = await api.get(
        `/revisions/${compareRevisions.value.from}/diff/${compareRevisions.value.to}`,
        { headers: { Authorization: `Bearer ${accessToken.value}` } }
      )
      if (response.data.success) {
        diffResult.value = response.data.data
      }
    } catch (error) {
      console.error('Compare failed:', error)
      toast.error('Failed to compare revisions')
    }
  }

  async function handleDownload(artifact) {
    downloadingArtifact.value = artifact.id
    try {
      const response = await api.post(
        `/artifacts/${artifact.id}/download`,
        {},
        {
          headers: { Authorization: `Bearer ${accessToken.value}` },
          responseType: 'blob'
        }
      )
      const blob = response.data
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = artifact.filename
      a.click()
      window.URL.revokeObjectURL(url)
      toast.success(`Downloaded: ${artifact.filename}`)
    } catch (error) {
      console.error('Download failed:', error)
      toast.error('Failed to download artifact')
    } finally {
      downloadingArtifact.value = null
    }
  }

  async function handleDemoDownload(revision) {
    demoBinDownloading.value = revision.id
    try {
      const response = await api.get(
        `/revisions/${revision.id}/download?session_id=${currentSessionId.value}&artifact_type=bin`,
        {
          headers: { Authorization: `Bearer ${accessToken.value}` },
          responseType: 'blob'
        }
      )
      const url = window.URL.createObjectURL(response.data)
      const a = document.createElement('a')
      a.href = url
      a.download = `firmware_v${revision.revision_number}.bin`
      a.click()
      window.URL.revokeObjectURL(url)
      toast.success(`Downloaded firmware_v${revision.revision_number}.bin`)
    } catch (error) {
      console.error('Download failed:', error)
      toast.error('Failed to download firmware. Make sure it has been compiled successfully.')
    } finally {
      demoBinDownloading.value = null
    }
  }

  function selectRevision(revision) {
    if (compareMode.value) {
      if (!compareRevisions.value.from) {
        compareRevisions.value.from = revision.id
        toast.info(`Selected v${revision.revision_number} as first version. Select another to compare.`, { duration: 3000 })
      } else if (!compareRevisions.value.to && revision.id !== compareRevisions.value.from) {
        compareRevisions.value.to = revision.id
        toast.success(`Comparing v${getRevisionNumber(compareRevisions.value.from)} ↔ v${revision.revision_number}`, { duration: 2000 })
        handleCompareRevisions()
      } else {
        if (compareRevisions.value.from === revision.id) {
          compareRevisions.value.from = null
          toast.info('Deselected first version. Select 2 versions to compare.', { duration: 2000 })
        } else if (compareRevisions.value.to === revision.id) {
          compareRevisions.value.to = null
          toast.info('Deselected second version. Select another to compare.', { duration: 2000 })
        }
        diffResult.value = null
      }
    } else {
      selectedRevision.value = revision
      fetchArtifacts(revision.id)
    }
  }

  function getRevisionNumber(revisionId) {
    const rev = revisions.value.find(r => r.id === revisionId)
    return rev ? rev.revision_number : '?'
  }

  function toggleCompareMode() {
    compareMode.value = !compareMode.value
    compareRevisions.value = { from: null, to: null }
    diffResult.value = null
    if (compareMode.value) {
      toast.info('Compare mode activated. Select 2 revisions to compare.', { duration: 3000 })
    } else {
      toast.success('Exited compare mode', { duration: 2000 })
    }
  }

  async function openComparePanel(messageRevisionNumber, { nextTick }) {
    showRevisionPanel.value = true
    if (messageRevisionNumber) {
      await nextTick()
      if (revisions.value.length === 0) {
        await fetchRevisions()
      }
      const targetRevision = revisions.value.find(r => r.revision_number === messageRevisionNumber)
      if (targetRevision) {
        compareMode.value = true
        compareRevisions.value = { from: targetRevision.id, to: null }
        toast.info(`Comparing from v${targetRevision.revision_number}. Select another version to compare with.`)
      } else {
        toast.warning(`Revision v${messageRevisionNumber} not found in history`)
      }
    }
  }

  return {
    showRevisionPanel,
    revisions,
    selectedRevision,
    artifacts,
    isLoadingRevisions,
    compareRevisions,
    diffResult,
    filterStatus,
    compareMode,
    downloadingArtifact,
    demoBinDownloading,
    filteredRevisions,
    fetchRevisions,
    fetchArtifacts,
    handleCompareRevisions,
    handleDownload,
    handleDemoDownload,
    selectRevision,
    getRevisionNumber,
    toggleCompareMode,
    openComparePanel
  }
}
