<template>
  <div class="flex-1 flex flex-col overflow-hidden relative" :class="isDarkMode ? 'bg-gray-800' : 'bg-gray-50'">

    <!-- Welcome Screen (No Chat Selected) -->
    <WelcomeScreen
      v-model="inputMessage"
      :isDarkMode="isDarkMode"
      :activeChat="activeChat"
      :headline="headline"
      :isCreatingSession="isCreatingSession"
      ref="welcomeScreenRef"
      @create-session="createSession"
    />

    <!-- Loading Indicator -->
    <transition name="fade">
      <div v-if="isLoadingMessages" class="flex-1 flex items-center justify-center">
        <div class="flex space-x-2">
          <span
            v-for="(color, i) in colors"
            :key="i"
            class="w-3.5 h-3.5 rounded-full animate-bounce-fade-fast"
            :style="{ backgroundColor: color, animationDelay: `${i * 0.08}s` }"
          ></span>
        </div>
      </div>
    </transition>

    <!-- Chat Messages -->
    <div ref="chatContainer" class="flex-1 overflow-y-auto p-4 relative" v-show="activeChat !== null && !isLoadingMessages">
      <transition-group name="msg" tag="div" class="w-full max-w-3xl mx-auto flex flex-col space-y-3" appear>
        <MessageBubble
          v-for="(displayMsg, index) in processedMessages"
          :key="displayMsg.id ?? `msg-${index}`"
          :msg="displayMsg"
          :notif="getNotif(displayMsg.originalId || displayMsg.id)"
          :isDarkMode="isDarkMode"
          :isCompiling="isCompiling"
          :downloadedFiles="downloadedFiles"
          @compile-click="handleCompileClick"
          @copy-code="copyCodeToClipboard"
          @download-file="downloadOrOpenFile"
          @remove-notification="removeNotification"
        />
      </transition-group>

      <!-- Creating Session Overlay -->
      <transition name="fade">
        <div v-if="showSetupOverlay" class="absolute inset-0 bg-black/20 backdrop-blur-sm flex items-center justify-center z-10">
          <div class="rounded-xl shadow-lg px-6 py-4 flex flex-col items-center gap-2" :class="isDarkMode ? 'bg-gray-800 text-gray-100' : 'bg-white text-gray-900'">
            <svg class="animate-spin h-6 w-6 text-blue-600" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
            </svg>
            <span class="text-sm text-center max-w-[240px]">Setting up your chat session, hang tight…</span>
          </div>
        </div>
      </transition>
    </div>

    <!-- Revisions Button -->
    <div v-if="activeChat !== null" class="absolute top-3 right-4 z-30">
      <button
        @click="showRevisionPanel = true; fetchRevisions()"
        class="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium shadow transition-colors"
        :class="isDarkMode ? 'bg-gray-700 text-gray-300 hover:bg-gray-600' : 'bg-white text-gray-600 hover:bg-gray-100 border border-gray-200'"
      >
        <svg class="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        Revisions
      </button>
    </div>

    <!-- Bottom Input Bar -->
    <MessageInputBar
      v-model="inputMessage"
      :isDarkMode="isDarkMode"
      :activeChat="activeChat"
      :isLoadingMessages="isLoadingMessages"
      :isCreatingSession="isCreatingSession"
      ref="inputBarRef"
      @send-message="sendMessage"
    />

    <!-- Revisions Panel -->
    <RevisionPanel
      :isDarkMode="isDarkMode"
      :showRevisionPanel="showRevisionPanel"
      :revisions="revisions"
      :filteredRevisions="filteredRevisions"
      :selectedRevision="selectedRevision"
      :artifacts="artifacts"
      :isLoadingRevisions="isLoadingRevisions"
      :compareMode="compareMode"
      :compareRevisions="compareRevisions"
      :diffResult="diffResult"
      :filterStatus="filterStatus"
      :downloadingArtifact="downloadingArtifact"
      :demoBinDownloading="demoBinDownloading"
      @close="showRevisionPanel = false"
      @fetch-revisions="fetchRevisions"
      @toggle-compare-mode="toggleCompareMode"
      @update:filterStatus="filterStatus = $event"
      @handle-compare-revisions="handleCompareRevisions"
      @select-revision="selectRevision"
      @handle-download="handleDownload"
      @handle-demo-download="handleDemoDownload"
    />

  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { useToast } from 'vue-toastification'
import { useRouter } from 'vue-router'

// Sub-components
import WelcomeScreen from './chat/WelcomeScreen.vue'
import MessageBubble from './chat/MessageBubble.vue'
import MessageInputBar from './chat/MessageInputBar.vue'
import RevisionPanel from './chat/RevisionPanel.vue'

// Composables
import { useMessageNotifications } from '../composables/useMessageNotifications'
import { useRevisions } from '../composables/useRevisions'
import { useFileUpload } from '../composables/useFileUpload'
import { useCodeHighlight } from '../composables/useCodeHighlight'
import { useChatSession } from '../composables/useChatSession'

// ── Props / Emits ────────────────────────────────────────────────────────────
const props = defineProps({
  isDarkMode: Boolean,
  activeChat: Number,
  currentSessionId: String,
  accessToken: String,
  chats: Array,
})

const emit = defineEmits([
  'chat-created',
  'update-chats',
  'update-active-chat',
  'focus-new-chat'
])

// ── Shared refs ──────────────────────────────────────────────────────────────
const toast = useToast()
const router = useRouter()
const chatContainer = ref(null)
const welcomeScreenRef = ref(null)
const inputBarRef = ref(null)

// ── Computed prop refs for composables ──────────────────────────────────────
const accessTokenRef = computed(() => props.accessToken)
const currentSessionIdRef = computed(() => props.currentSessionId)
const chatsRef = computed(() => props.chats)

// ── Notifications ────────────────────────────────────────────────────────────
const { messageNotifications, addNotification, removeNotification, clearAllNotifications, getNotif } =
  useMessageNotifications()

// ── Revisions ────────────────────────────────────────────────────────────────
const {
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
  filteredRevisions,
  fetchRevisions,
  handleCompareRevisions,
  handleDownload,
  selectRevision,
  toggleCompareMode,
} = useRevisions({
  accessToken: accessTokenRef,
  currentSessionId: currentSessionIdRef,
  toast
})

const demoBinDownloading = ref(null)

async function handleDemoDownload(rev) {
  demoBinDownloading.value = rev.id
  try {
    const api = (await import('../api/axios')).default
    const response = await api.get(
      `/revisions/${rev.id}/download?session_id=${props.currentSessionId}&artifact_type=bin`,
      { headers: { Authorization: `Bearer ${props.accessToken}` }, responseType: 'blob' }
    )
    const url = window.URL.createObjectURL(response.data)
    const a = document.createElement('a')
    a.href = url
    a.download = `firmware_v${rev.revision_number}.bin`
    a.click()
    window.URL.revokeObjectURL(url)
    toast.success(`Downloaded firmware_v${rev.revision_number}.bin`)
  } catch (error) {
    console.error('Download failed:', error)
    toast.error('Download failed. Make sure this revision has been compiled successfully.')
  } finally {
    demoBinDownloading.value = null
  }
}

// ── File download (open files attached to messages) ──────────────────────────
const {
  downloadedFiles,
  downloadOrOpenFile,
} = useFileUpload({ toast })

// ── Code highlight ────────────────────────────────────────────────────────────
const { copyCodeToClipboard: _copyCode } = useCodeHighlight()
function copyCodeToClipboard(content) { _copyCode(content, toast) }

// ── Chat session ──────────────────────────────────────────────────────────────
const {
  messages,
  isLoadingMessages,
  isCreatingSession,
  showSetupOverlay,
  justCreatedSessionId,
  inputMessage,
  headline,
  processedMessages,
  pickHeadline,
  loadMessages,
  createSession,
  sendMessage,
  sendMessageSilent,
  scrollToBottom,
} = useChatSession({
  accessToken: accessTokenRef,
  currentSessionId: currentSessionIdRef,
  activeChat: computed(() => props.activeChat),
  chats: chatsRef,
  emit,
  toast,
  clearAllNotifications,
  removeNotification,
  addNotification,
  fetchRevisions,
  chatContainer
})

// ── Compile ───────────────────────────────────────────────────────────────────
const isCompiling = ref(false)

async function handleCompileClick(revisionNumber) {
  isCompiling.value = true
  try {
    const msg = revisionNumber ? `Biên dịch v${revisionNumber}` : `Biên dịch revision mới nhất`
    await sendMessageSilent(msg)
    await fetchRevisions()
  } finally {
    isCompiling.value = false
  }
}

// ── Static data ───────────────────────────────────────────────────────────────
const colors = ['#FF3B30', '#FF9500', '#FFCC00', '#34C759', '#5AC8FA', '#AF52DE']

// ── Watchers ──────────────────────────────────────────────────────────────────
watch(() => props.currentSessionId, async (newSessionId) => {
  if (newSessionId && props.activeChat !== null) {
    clearAllNotifications()
    if (newSessionId !== justCreatedSessionId.value) {
      await loadMessages(newSessionId)
    } else {
      justCreatedSessionId.value = null
    }
  } else {
    messages.value = []
    clearAllNotifications()
    if (props.activeChat === null) pickHeadline()
  }
})

watch(() => props.activeChat, (newActiveChat) => {
  if (newActiveChat === null) {
    pickHeadline()
    clearAllNotifications()
  }
})

watch(showRevisionPanel, (isOpen) => {
  if (isOpen) fetchRevisions()
})

// ── Lifecycle ─────────────────────────────────────────────────────────────────
onMounted(() => {
  pickHeadline()
  if (props.currentSessionId && props.activeChat !== null) {
    loadMessages(props.currentSessionId)
  }
})

onBeforeUnmount(() => {})

// ── Expose ────────────────────────────────────────────────────────────────────
function focusInput() {
  if (props.activeChat === null) {
    nextTick(() => welcomeScreenRef.value?.middleInput?.focus())
  } else {
    nextTick(() => inputBarRef.value?.bottomInput?.focus())
  }
}

function pickNewHeadline() { pickHeadline() }

defineExpose({
  focusInput,
  pickNewHeadline,
  chatContainer,
  get middleInput() { return welcomeScreenRef.value?.middleInput },
  get bottomInput() { return inputBarRef.value?.bottomInput }
})
</script>

<style scoped>
.fade-slide-enter-active, .fade-slide-leave-active {
  transition: all 0.3s ease;
}
.fade-slide-enter-from, .fade-slide-leave-to {
  opacity: 0;
  transform: translateY(10px);
}

.fade-enter-active, .fade-leave-active {
  transition: opacity 0.3s ease;
}
.fade-enter-from, .fade-leave-to {
  opacity: 0;
}

.msg-enter-active, .msg-leave-active {
  transition: all 0.3s ease;
}
.msg-enter-from, .msg-leave-to {
  opacity: 0;
  transform: translateY(10px);
}

@keyframes bounce-fade {
  0%, 80%, 100% { transform: scale(0.8); opacity: 0.5; }
  40% { transform: scale(1); opacity: 1; }
}

.animate-bounce-fade-fast {
  animation: bounce-fade 0.6s infinite;
}
</style>                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             