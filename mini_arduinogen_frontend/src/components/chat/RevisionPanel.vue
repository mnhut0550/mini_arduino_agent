<template>
  <transition name="slide-left">
    <div v-if="showRevisionPanel" class="fixed top-0 right-0 w-96 h-screen bg-white dark:bg-gray-800 border-l dark:border-gray-700 shadow-2xl flex flex-col z-50">

      <!-- Panel Header -->
      <div class="p-4 border-b dark:border-gray-700 flex justify-between items-center">
        <div>
          <h2 class="text-lg font-semibold" :class="isDarkMode ? 'text-white' : 'text-gray-900'">Revisions</h2>
          <p class="text-xs text-gray-500">{{ revisions.length }} versions</p>
        </div>
        <div class="flex gap-2">
          <button
            @click="$emit('fetch-revisions')"
            class="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded transition-colors"
            :disabled="isLoadingRevisions"
          >
            <svg class="w-4 h-4" :class="[isLoadingRevisions ? 'animate-spin' : '', isDarkMode ? 'text-gray-400' : 'text-gray-600']" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
          </button>
          <button
            @click="$emit('close')"
            class="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded transition-colors"
          >
            <svg class="w-4 h-4" :class="isDarkMode ? 'text-gray-400' : 'text-gray-600'" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
      </div>

      <!-- Toolbar -->
      <div class="p-4 border-b dark:border-gray-700 space-y-2">
        <!-- Compare Mode Banner -->
        <div
          v-if="compareMode"
          class="mb-3 p-3 rounded-lg border-2 border-purple-500 bg-purple-50 dark:bg-purple-900/20"
        >
          <div class="flex items-center gap-2 text-sm">
            <svg class="w-4 h-4 text-purple-600 dark:text-purple-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <div class="flex-1">
              <p class="font-semibold text-purple-700 dark:text-purple-300">Compare Mode Active</p>
              <p class="text-xs text-purple-600 dark:text-purple-400 mt-0.5">
                {{ compareRevisions.from ?
                   (compareRevisions.to ?
                     `Comparing v${getRevisionNumber(compareRevisions.from)} ↔ v${getRevisionNumber(compareRevisions.to)}`
                     : `Selected v${getRevisionNumber(compareRevisions.from)}. Pick another version.`)
                   : 'Select 2 revisions to compare'
                }}
              </p>
            </div>
          </div>
        </div>

        <div class="flex gap-2">
          <button
            @click="$emit('toggle-compare-mode')"
            class="flex-1 flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-sm transition-colors"
            :class="compareMode ? 'bg-purple-600 text-white' : 'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600'"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4" />
            </svg>
            <span>{{ compareMode ? 'Exit Compare' : 'Compare' }}</span>
          </button>

          <select
            :value="filterStatus"
            @change="$emit('update:filterStatus', $event.target.value)"
            class="px-3 py-2 border rounded-lg text-sm"
            :class="isDarkMode ? 'bg-gray-700 border-gray-600 text-gray-300' : 'bg-white border-gray-300 text-gray-700'"
          >
            <option value="">All Status</option>
            <option value="success">Success</option>
            <option value="failed">Failed</option>
            <option value="pending">Pending</option>
          </select>
        </div>

        <button
          v-if="compareMode && compareRevisions.from && compareRevisions.to"
          @click="$emit('handle-compare-revisions')"
          class="w-full px-3 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 text-sm transition-colors"
        >
          Show Diff
        </button>
      </div>

      <!-- Diff Result -->
      <div v-if="diffResult" class="p-4 border-b dark:border-gray-700 bg-gray-50 dark:bg-gray-900 max-h-64 overflow-y-auto">
        <div class="flex items-center justify-between mb-2">
          <div class="flex items-center gap-2 text-sm" :class="isDarkMode ? 'text-gray-300' : 'text-gray-700'">
            <span class="font-medium">v{{ diffResult.from_revision.revision_number }}</span>
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M14 5l7 7m0 0l-7 7m7-7H3" />
            </svg>
            <span class="font-medium">v{{ diffResult.to_revision.revision_number }}</span>
          </div>
          <div class="flex gap-2 text-xs">
            <span class="text-green-600">+{{ diffResult.stats.lines_added }}</span>
            <span class="text-red-600">-{{ diffResult.stats.lines_removed }}</span>
          </div>
        </div>
        <pre class="p-3 border rounded text-xs overflow-x-auto" :class="isDarkMode ? 'bg-gray-800 border-gray-700 text-gray-300' : 'bg-white border-gray-300 text-gray-900'"><code>{{ diffResult.diff }}</code></pre>
      </div>

      <!-- Revisions List -->
      <div class="flex-1 overflow-y-auto p-4 space-y-2">
        <div v-if="filteredRevisions.length === 0" class="text-center py-12">
          <svg class="w-12 h-12 mx-auto mb-4" :class="isDarkMode ? 'text-gray-600' : 'text-gray-300'" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <p class="text-sm" :class="isDarkMode ? 'text-gray-400' : 'text-gray-500'">No revisions yet</p>
          <p class="text-xs mt-1" :class="isDarkMode ? 'text-gray-500' : 'text-gray-400'">Compile code to create revisions</p>
        </div>

        <div
          v-for="rev in filteredRevisions"
          :key="rev.id"
          @click="$emit('select-revision', rev)"
          class="p-3 rounded-lg border cursor-pointer transition-all"
          :class="[
            compareMode
              ? (compareRevisions.from === rev.id || compareRevisions.to === rev.id)
                ? 'border-purple-500 bg-purple-50 dark:bg-purple-900/20 ring-2 ring-purple-300 dark:ring-purple-700'
                : isDarkMode
                  ? 'border-gray-700 hover:border-purple-400 hover:bg-purple-900/10'
                  : 'border-gray-200 hover:border-purple-300 hover:bg-purple-50'
              : selectedRevision?.id === rev.id
                ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20'
                : isDarkMode
                  ? 'border-gray-700 hover:border-gray-600'
                  : 'border-gray-200 hover:border-gray-300'
          ]"
        >
          <div class="flex items-start justify-between mb-2">
            <div class="flex items-center gap-2 flex-wrap">
              <span class="font-medium text-sm" :class="isDarkMode ? 'text-gray-200' : 'text-gray-900'">v{{ rev.revision_number }}</span>

              <!-- Selection Order Badges -->
              <span
                v-if="compareMode && compareRevisions.from === rev.id"
                class="px-2 py-0.5 rounded text-xs font-semibold flex items-center gap-1"
                :class="compareRevisions.to ? 'bg-purple-100 text-purple-700 dark:bg-purple-900/40 dark:text-purple-300' : 'bg-indigo-100 text-indigo-700 dark:bg-indigo-900/40 dark:text-indigo-300'"
                :title="compareRevisions.to ? 'First selected version' : 'This is the version from your message'"
              >
                <svg v-if="!compareRevisions.to" class="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
                </svg>
                <span v-if="compareRevisions.to" class="w-4 h-4 flex items-center justify-center bg-purple-600 dark:bg-purple-500 text-white rounded-full text-xs font-bold">1</span>
                {{ compareRevisions.to ? '1st' : 'Current' }}
              </span>

              <span
                v-if="compareMode && compareRevisions.to === rev.id"
                class="px-2 py-0.5 rounded text-xs font-semibold bg-purple-100 text-purple-700 dark:bg-purple-900/40 dark:text-purple-300 flex items-center gap-1"
                title="Second selected version"
              >
                <span class="w-4 h-4 flex items-center justify-center bg-purple-600 dark:bg-purple-500 text-white rounded-full text-xs font-bold">2</span>
                2nd
              </span>

              <span
                class="px-2 py-0.5 rounded text-xs"
                :class="[
                  rev.build_status === 'success' ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400' :
                  rev.build_status === 'failed' ? 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400' :
                  'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400'
                ]"
              >
                {{ rev.build_status }}
              </span>
            </div>

          </div>

          <p class="text-xs mb-2 line-clamp-2" :class="isDarkMode ? 'text-gray-400' : 'text-gray-600'">
            {{ rev.prompt || 'No description' }}
          </p>

          <div class="flex flex-wrap gap-2 text-xs" :class="isDarkMode ? 'text-gray-500' : 'text-gray-500'">
            <span class="flex items-center gap-1">
              <svg class="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              {{ formatDate(rev.created_at) }}
            </span>
            <span v-if="rev.binary_size" class="flex items-center gap-1">
              <svg class="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              {{ formatSize(rev.binary_size) }}
            </span>
          </div>

          <!-- Artifacts -->
          <div v-if="selectedRevision?.id === rev.id && artifacts.length > 0" class="mt-3 pt-3 border-t" :class="isDarkMode ? 'border-gray-700' : 'border-gray-300'">
            <p class="text-xs font-medium mb-2" :class="isDarkMode ? 'text-gray-300' : 'text-gray-700'">
              Artifacts ({{ artifacts.length }})
            </p>
            <div
              v-for="art in artifacts"
              :key="art.id"
              class="flex items-center justify-between p-2 rounded hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
            >
              <div class="flex items-center gap-2 text-xs">
                <span
                  class="px-1.5 py-0.5 rounded font-mono text-xs"
                  :class="[
                    art.artifact_type === 'hex' ? 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400' :
                    art.artifact_type === 'bin' ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400' :
                    'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-400'
                  ]"
                >
                  {{ art.artifact_type.toUpperCase() }}
                </span>
                <span :class="isDarkMode ? 'text-gray-300' : 'text-gray-700'">{{ art.filename }}</span>
                <span :class="isDarkMode ? 'text-gray-500' : 'text-gray-400'">({{ art.file_size_mb.toFixed(2) }} MB)</span>
              </div>
              <button
                @click.stop="$emit('handle-download', art)"
                :disabled="downloadingArtifact === art.id"
                class="p-1 hover:bg-gray-200 dark:hover:bg-gray-600 rounded transition-colors"
              >
                <svg v-if="downloadingArtifact !== art.id" class="w-3 h-3" :class="isDarkMode ? 'text-gray-400' : 'text-gray-600'" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                </svg>
                <svg v-else class="w-3 h-3 animate-spin" :class="isDarkMode ? 'text-gray-400' : 'text-gray-600'" fill="none" viewBox="0 0 24 24">
                  <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                  <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
              </button>
            </div>
          </div>

          <!-- Demo firmware download -->
          <div v-if="rev.build_status === 'success'" class="mt-3 pt-3 border-t" :class="isDarkMode ? 'border-gray-700' : 'border-gray-200'">
            <div class="flex items-center justify-between">
              <div class="flex items-center gap-2 text-xs" :class="isDarkMode ? 'text-gray-300' : 'text-gray-600'">
                <span class="px-1.5 py-0.5 rounded font-mono text-xs bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400">BIN</span>
                <span>firmware_v{{ rev.revision_number }}.bin</span>
                <span :class="isDarkMode ? 'text-gray-500' : 'text-gray-400'">
                  {{ rev.binary_size ? formatSize(rev.binary_size) : '~' }}
                </span>
              </div>
              <button
                @click.stop="$emit('handle-demo-download', rev)"
                :disabled="demoBinDownloading === rev.id"
                class="flex items-center gap-1 px-2 py-1 text-xs rounded transition-colors"
                :class="isDarkMode ? 'bg-green-900/30 text-green-400 hover:bg-green-900/50' : 'bg-green-50 text-green-700 hover:bg-green-100'"
              >
                <svg v-if="demoBinDownloading !== rev.id" class="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                </svg>
                <svg v-else class="w-3 h-3 animate-spin" fill="none" viewBox="0 0 24 24">
                  <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                  <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                {{ demoBinDownloading === rev.id ? 'Downloading...' : 'Download' }}
              </button>
            </div>
          </div>
        </div>
      </div>

    </div>
  </transition>
</template>

<script setup>
import { useFileIcons } from '../../composables/useFileIcons'

const props = defineProps({
  isDarkMode: Boolean,
  showRevisionPanel: Boolean,
  revisions: { type: Array, default: () => [] },
  filteredRevisions: { type: Array, default: () => [] },
  selectedRevision: { type: Object, default: null },
  artifacts: { type: Array, default: () => [] },
  isLoadingRevisions: Boolean,
  compareMode: Boolean,
  compareRevisions: { type: Object, default: () => ({ from: null, to: null }) },
  diffResult: { type: Object, default: null },
  filterStatus: { type: String, default: '' },
  downloadingArtifact: { type: [String, Number], default: null },
  demoBinDownloading: { type: [String, Number], default: null }
})

defineEmits([
  'close',
  'fetch-revisions',
  'toggle-compare-mode',
  'update:filterStatus',
  'handle-compare-revisions',
  'select-revision',
  'handle-download',
  'handle-demo-download'
])

const { formatSize } = useFileIcons()

function getRevisionNumber(revisionId) {
  const rev = props.revisions.find(r => r.id === revisionId)
  return rev ? rev.revision_number : '?'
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
</script>

<style scoped>
.slide-left-enter-active, .slide-left-leave-active {
  transition: transform 0.3s ease;
}
.slide-left-enter-from, .slide-left-leave-to {
  transform: translateX(100%);
}
</style>
