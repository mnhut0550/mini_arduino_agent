<template>
  <div
    class="flex"
    :class="msg.role === 'user' ? 'justify-end' : 'justify-start'"
  >
    <!-- Assistant Messages -->
    <div
      v-if="msg.role === 'assistant'"
      class="relative px-4 py-2 rounded-2xl shadow break-words max-w-[65%]"
      :class="isDarkMode ? 'bg-gray-700 text-gray-100' : 'bg-gray-200 text-gray-900'"
    >
      <!-- Status Badge -->
      <template v-if="msg.loading || notif">
        <div
          class="absolute -top-7 left-0 transition-all duration-300"
          v-bind="{ key: notif?.message }"
        >
          <div
            class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full shadow-sm backdrop-blur-sm border"
            :class="[
              getStatusBadgeConfig(notif?.type ?? (msg.loading ? 'info' : null), isDarkMode).bg,
              getStatusBadgeConfig(notif?.type ?? (msg.loading ? 'info' : null), isDarkMode).border
            ]"
          >
            <component
              :is="getStatusIcon(notif?.type ?? (msg.loading ? 'info' : null))"
              class="w-3 h-3 flex-shrink-0"
              :class="getStatusBadgeConfig(notif?.type ?? (msg.loading ? 'info' : null), isDarkMode).icon"
            />
            <span
              class="text-xs font-medium whitespace-nowrap"
              :class="getStatusBadgeConfig(notif?.type ?? (msg.loading ? 'info' : null), isDarkMode).text"
            >
              {{ notif?.message ?? (msg.loading ? 'Đang xử lý...' : '') }}
            </span>
            <button
              v-if="!msg.loading"
              @click="$emit('remove-notification', msg.originalId || msg.id)"
              class="ml-0.5 hover:opacity-70 transition-opacity"
              :class="getStatusBadgeConfig(notif?.type, isDarkMode).text"
            >
              <svg class="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </div>
      </template>

      <!-- Loading state -->
      <template v-if="msg.loading">
        <span class="inline-flex items-center gap-1">
          <span class="typing-dot"></span>
          <span class="typing-dot"></span>
          <span class="typing-dot"></span>
        </span>
      </template>

      <!-- Text content -->
      <template v-else-if="msg.isTextMessage">
        <div v-for="(part, i) in splitCode(msg.displayContent)" :key="i">
          <div v-if="part.isCode" class="relative">
            <!-- Revision Badge -->
            <div
              v-if="msg.revisionNumber"
              class="absolute -top-2 -right-2 z-10 px-2 py-0.5 rounded-md shadow-sm text-xs font-semibold flex items-center gap-1 backdrop-blur-sm border"
              :class="isDarkMode ? 'bg-indigo-500/90 text-white border-indigo-400' : 'bg-indigo-500 text-white border-indigo-600'"
              :title="`Revision Version ${msg.revisionNumber}`"
            >
              <svg class="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
              </svg>
              <span>v{{ msg.revisionNumber }}</span>
            </div>

            <pre
              class="my-3 rounded-md overflow-x-auto border font-mono text-sm leading-[1.25rem] px-3 py-1"
              :class="isDarkMode ? 'bg-gray-800 text-white border-gray-700' : 'bg-gray-100 text-black border-gray-300'"
            ><code class="m-0 p-0 block"><div
                  v-for="(line, j) in part.content.split('\n').filter((l, idx, arr) => !(idx === arr.length - 1 && l === ''))"
                  :key="j"
                  class="grid grid-cols-[2.5rem_1fr]"
                >
                  <span class="text-right pr-3 text-gray-500 select-none" :class="isDarkMode ? 'bg-gray-800' : 'bg-gray-100'">{{ j + 1 }}</span>
                  <span class="whitespace-pre" v-html="highlightCode(line, part.lang)"></span>
                </div></code></pre>
          </div>
          <div v-else>
            <p class="m-0 whitespace-pre-wrap">{{ part.content }}</p>
          </div>
        </div>

        <!-- Action buttons for code blocks -->
        <div v-if="hasCodeBlock(msg.displayContent)" class="mt-4 pt-4 border-t border-gray-300 flex flex-wrap gap-2">
          <button
            @click="$emit('compile-click', msg.revisionNumber)"
            :disabled="isCompiling"
            class="flex items-center gap-2 px-3 py-2 bg-green-600 text-white rounded hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed text-sm transition-colors"
          >
            <svg v-if="!isCompiling" class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
            <svg v-else class="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            <span>{{ isCompiling ? 'Compiling...' : 'Compile' }}</span>
          </button>

          <button
            @click="$emit('copy-code', msg.displayContent)"
            class="flex items-center gap-2 px-3 py-2 bg-gray-600 text-white rounded hover:bg-gray-700 text-sm transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
            </svg>
            <span>Copy</span>
          </button>
        </div>
      </template>

      <!-- Files content (assistant) -->
      <template v-else-if="msg.isFileMessage">
        <div class="flex flex-wrap gap-3 py-1">
          <div
            v-for="file in msg.files"
            :key="file.file_id"
            class="flex flex-col items-center gap-2 p-3 rounded-lg border transition-all hover:shadow-sm cursor-pointer min-w-[80px]"
            :class="isDarkMode ? 'bg-gray-600 border-gray-500 hover:bg-gray-550' : 'bg-gray-100 border-gray-200 hover:bg-gray-50'"
            @click="$emit('download-file', file)"
          >
            <div class="relative">
              <div class="w-8 h-8 flex items-center justify-center">
                <component :is="getFileIconComponent(file.original_filename)" class="w-full h-full" />
              </div>
              <div class="absolute -top-1 -right-1 w-4 h-4 flex items-center justify-center">
                <svg v-if="!downloadedFiles.has(file.file_id)" class="w-3 h-3" :class="isDarkMode ? 'text-gray-400' : 'text-gray-500'" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-4-4m4 4l4-4m5-2V6a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002-2v-4" />
                </svg>
                <svg v-else class="w-3 h-3" :class="isDarkMode ? 'text-gray-400' : 'text-gray-500'" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                </svg>
              </div>
            </div>
            <span class="text-xs text-center truncate max-w-[80px]" :class="isDarkMode ? 'text-gray-200' : 'text-gray-700'">{{ file.original_filename }}</span>
          </div>
        </div>
      </template>
    </div>

    <!-- User Messages -->
    <div v-else-if="msg.role === 'user'" class="px-4 py-2 rounded-2xl shadow break-words max-w-[65%] bg-blue-600 text-white">
      <!-- Text content -->
      <div v-if="msg.isTextMessage">{{ msg.content }}</div>

      <!-- Files content -->
      <div v-else-if="msg.isFileMessage" class="flex flex-wrap gap-3 p-1">
        <div
          v-for="file in msg.files"
          :key="file.file_id"
          class="flex flex-col items-center gap-2 p-3 bg-white/10 rounded-lg backdrop-blur-sm border border-white/20 hover:bg-white/20 transition-all cursor-pointer min-w-[80px]"
          @click="$emit('download-file', file)"
        >
          <div class="relative">
            <div class="w-8 h-8 flex items-center justify-center">
              <component :is="getFileIconComponent(file.original_filename)" class="w-full h-full text-white" />
            </div>
            <div class="absolute -top-1 -right-1 w-4 h-4 flex items-center justify-center">
              <svg v-if="!downloadedFiles.has(file.file_id)" class="w-3 h-3 text-white/70" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-4-4m4 4l4-4m5-2V6a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002-2v-4" />
              </svg>
              <svg v-else class="w-3 h-3 text-white/70" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
              </svg>
            </div>
          </div>
          <span class="text-xs text-white/90 text-center truncate max-w-[80px]">{{ file.original_filename }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useCodeHighlight } from '../../composables/useCodeHighlight'
import { useStatusBadge } from '../../composables/useStatusBadge'
import { useFileIcons } from '../../composables/useFileIcons'

const props = defineProps({
  msg: { type: Object, required: true },
  notif: { type: Object, default: null },
  isDarkMode: Boolean,
  isCompiling: Boolean,
  downloadedFiles: { type: Object, default: () => new Map() }
})

defineEmits([
  'compile-click',
  'copy-code',
  'download-file',
  'remove-notification'
])

const { splitCode, highlightCode, hasCodeBlock } = useCodeHighlight()
const { getStatusBadgeConfig, getStatusIcon } = useStatusBadge()
const { getFileIconComponent } = useFileIcons()
</script>

<style scoped>
.typing-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background-color: currentColor;
  display: inline-block;
  animation: typing 1.4s infinite both;
  opacity: 0.4;
}
.typing-dot:nth-child(1) { animation-delay: 0s; }
.typing-dot:nth-child(2) { animation-delay: 0.2s; }
.typing-dot:nth-child(3) { animation-delay: 0.4s; }

@keyframes typing {
  0%, 60%, 100% { opacity: 0.4; transform: scale(1); }
  30% { opacity: 1; transform: scale(1.2); }
}
</style>
