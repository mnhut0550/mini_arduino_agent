<template>
  <div :class="['flex h-screen font-sans text-[90%]', isDarkMode ? 'bg-gray-950 text-gray-100' : 'bg-gray-50 text-gray-900']">

    <!-- Sidebar - Fixed width 256px -->
    <aside
      :class="[
        'fixed left-0 top-0 h-full w-64 transition-all duration-300 z-40 flex flex-col',
        isDarkMode ? 'bg-gray-900 border-r border-gray-800' : 'bg-white border-r border-gray-200'
      ]"
    >
      <!-- Header with Logo -->
      <div class="h-16 flex items-center px-4 border-b justify-center" :class="isDarkMode ? 'border-gray-800' : 'border-gray-200'">
        <div class="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-500 to-cyan-600 flex items-center justify-center animate-pulse-slow">
          <svg class="w-5 h-5 text-white" fill="currentColor" viewBox="0 0 20 20">
            <path d="M2 5a2 2 0 012-2h12a2 2 0 012 2v10a2 2 0 01-2 2H4a2 2 0 01-2-2V5z"/>
          </svg>
        </div>
      </div>

      <!-- Action Buttons -->
      <div class="p-3 space-y-2">
        <!-- New Chat -->
        <button
          @click="newChat"
          :class="[
            'w-full flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all font-medium duration-200 hover:scale-105 active:scale-95',
            isDarkMode
              ? 'bg-blue-600 text-white shadow-lg shadow-blue-500/20 hover:bg-blue-700'
              : 'bg-blue-500 text-white shadow-lg shadow-blue-500/30 hover:bg-blue-600'
          ]"
        >
          <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5 flex-shrink-0 transition-transform duration-300 hover:rotate-90" fill="currentColor" viewBox="0 0 24 24">
            <path d="M20.71 7.04a1 1 0 0 0 0-1.41l-2.34-2.34a1 1 0 0 0-1.41 0L9 11.25V14h2.75ZM17 20H7a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h5V3H7a4 4 0 0 0-4 4v11a4 4 0 0 0 4 4h10a4 4 0 0 0 4-4v-5h-2Z"/>
          </svg>
          <span>New Chat</span>
        </button>
      </div>

      <!-- Chats List -->
      <div class="flex-1 overflow-y-auto px-3 py-2">
        <div v-if="chats.length > 0" class="px-2 py-1 text-xs font-medium mb-2" :class="isDarkMode ? 'text-gray-400' : 'text-gray-600'">
          Chats
        </div>

        <transition-group name="fade-slide" tag="div" class="space-y-1" @after-leave="afterLeave">
          <div
            v-for="(chat, index) in chats"
            :key="chat.session_id"
            :data-session-id="chat.session_id"
            :class="[
              'w-full text-left px-3 py-2.5 rounded-lg transition-all relative flex justify-between items-center group',
              'duration-200 hover:scale-105 active:scale-95',
              activeChat === index
                ? (isDarkMode ? 'bg-blue-600 text-white shadow-lg shadow-blue-500/20' : 'bg-blue-500 text-white shadow-lg shadow-blue-500/30')
                : (isDarkMode ? 'text-gray-400 hover:bg-gray-800 hover:text-white' : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900')
            ]"
          >
            <span @click="selectChat(index)" class="flex-1 cursor-pointer flex items-center gap-2 min-w-0">
              <svg v-if="chat.loading" class="animate-spin h-4 w-4 opacity-70 flex-shrink-0" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" :stroke="isDarkMode ? '#9ca3af' : '#6b7280'" stroke-width="4"/>
                <path class="opacity-75" :fill="isDarkMode ? '#d1d5db' : '#9ca3af'" d="M4 12a8 8 0 018-8v8z"/>
              </svg>
              <span class="truncate text-sm">{{ chat.title }}</span>
            </span>

            <button
              @click.stop="triggerDelete(index)"
              :class="[
                'ml-2 p-2 flex-shrink-0 rounded-md opacity-0 group-hover:opacity-100 transition-opacity duration-200 hover:scale-110 active:scale-95',
                activeChat === index
                  ? 'text-white hover:text-red-300 hover:bg-white/10'
                  : (isDarkMode ? 'text-gray-500 hover:text-red-400 hover:bg-gray-700' : 'text-gray-400 hover:text-red-500 hover:bg-gray-200')
              ]"
            >
              <svg class="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/>
              </svg>
            </button>

            <span v-if="chat.unread" class="absolute right-3 top-3 w-2 h-2 bg-red-500 rounded-full animate-pulse"></span>
          </div>
        </transition-group>
      </div>

      <!-- User section (đáy sidebar, kiểu ChatGPT — bấm avatar bung menu lên trên) -->
      <div class="p-3 border-t" :class="isDarkMode ? 'border-gray-800' : 'border-gray-200'">
        <UserDropdown
          :is-dark-mode="isDarkMode"
          :is-sidebar-collapsed="false"
          :access-token="accessToken"
          :username="username"
        />
      </div>
    </aside>

    <!-- Main Content Area -->
    <div class="flex-1 flex flex-col transition-all duration-300 ml-64">

      <!-- Header -->
      <header
        :class="['flex items-center justify-between px-6 py-3 border-b h-16 backdrop-blur-sm bg-opacity-90 transition-all duration-300', isDarkMode ? 'bg-gray-900/90 border-gray-800' : 'bg-white/90 border-gray-200']"
      >
        <div></div>
        <h1 class="text-lg font-semibold">Mini Arduino Agent</h1>
        <!-- Nút toggle nằm trong header (style riêng) → dùng composable, giữ nút -->
        <button
          @click="toggleDarkMode"
          :class="['px-6 py-2 rounded-lg transition-all duration-200 hover:scale-110 active:scale-95', isDarkMode ? 'bg-gray-800 hover:bg-gray-700 text-yellow-400' : 'bg-gray-100 hover:bg-gray-200 text-gray-700']"
          title="Toggle dark mode"
        >
          <svg v-if="isDarkMode" xmlns="http://www.w3.org/2000/svg" class="h-5 w-5 transition-transform duration-300" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 3v1m0 16v1m8.66-12.34l-.71.7M4.05 19.95l.7-.71M21 12h-1M4 12H3m16.95 7.95l-.7-.71M4.05 4.05l.7.71M12 7a5 5 0 000 10 5 5 0 000-10z" />
          </svg>
          <svg v-else xmlns="http://www.w3.org/2000/svg" class="h-5 w-5 transition-transform duration-300" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z" />
          </svg>
        </button>
      </header>

      <!-- Chat Window -->
      <ChatWindow
        ref="chatWindowRef"
        :is-dark-mode="isDarkMode"
        :active-chat="activeChat"
        :current-session-id="activeChat !== null ? chats[activeChat]?.session_id : null"
        :access-token="accessToken"
        :chats="chats"
        @chat-created="handleChatCreated"
        @update-chats="chats = $event"
        @update-active-chat="activeChat = $event"
        @focus-new-chat="newChat"
      />

    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import ChatWindow from './ChatWindow.vue'
import UserDropdown from './UserDropdown.vue'
import { useDarkMode } from '../composables/useDarkMode'
import { useChatList } from '../composables/useChatList'

const chatWindowRef = ref(null)

const { isDarkMode, toggleDarkMode } = useDarkMode()

const {
  activeChat,
  chats,
  accessToken,
  username,
  selectChat,
  newChat,
  handleChatCreated,
  triggerDelete,
  afterLeave,
} = useChatList(chatWindowRef)

// Notifications (đã là composable sẵn)
</script>

<style scoped>
* {
  transition-property: background-color, border-color, color;
  transition-duration: 200ms;
  transition-timing-function: cubic-bezier(0.4, 0, 0.2, 1);
}

::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(156, 163, 175, 0.3); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: rgba(156, 163, 175, 0.5); }

@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
@keyframes pulseSlow { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
.animate-fade-in { animation: fadeIn 0.3s ease-out; }
.animate-pulse-slow { animation: pulseSlow 3s ease-in-out infinite; }

.fade-slide-enter-active, .fade-slide-leave-active { transition: all 0.2s ease; }
.fade-slide-enter-from { opacity: 0; transform: translateX(-20px); }
.fade-slide-leave-to { opacity: 0; transform: translateX(20px); }
</style>
