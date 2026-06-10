<template>
  <transition name="fade-slide">
    <div v-if="activeChat === null" class="flex flex-col items-center justify-center p-4 min-h-[calc(100vh-64px)]">
      <div class="text-center space-y-2">
        <h2 class="text-2xl font-semibold">{{ headline }}</h2>
        <p class="text-sm" :class="isDarkMode ? 'text-gray-400' : 'text-gray-600'">
          Just talk to me - and start your journey into efficient hardware programming today.
        </p>
      </div>

      <div class="relative w-full max-w-xl flex items-center mt-4 rounded-lg">
        <input
          ref="middleInput"
          v-model="inputMessageLocal"
          @keyup.enter="!isCreatingSession && $emit('create-session')"
          :disabled="isCreatingSession"
          type="text"
          placeholder="Ask anything..."
          class="flex-1 pl-4 pr-14 py-3 rounded-full focus:outline-none focus:ring-2 transition-all duration-300 disabled:opacity-60 disabled:cursor-not-allowed"
          :class="isDarkMode ? 'bg-gray-700 text-white border border-gray-600 focus:ring-blue-500' : 'bg-white text-gray-900 border border-gray-300 focus:ring-blue-500'"
        />

        <button
          @click="!isCreatingSession && $emit('create-session')"
          :disabled="isCreatingSession"
          class="absolute right-2 bg-blue-600 hover:bg-blue-700 text-white w-10 h-10 flex items-center justify-center rounded-full shadow-md transition disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="currentColor" viewBox="0 0 24 24">
            <path d="M3.4 20.6 20.5 13a1 1 0 0 0 0-1.8L3.4 4.4a1 1 0 0 0-1.4 1.1l-1.6 6a1 1 0 0 0 .9.7h8.5a.5.5 0 0 1 0 1h-8.5a1 1 0 0 0-.9.7l-1.6 6a1 1 0 0 0 1.4 1.1Z" />
          </svg>
        </button>
      </div>
    </div>
  </transition>
</template>

<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  isDarkMode: Boolean,
  activeChat: { type: Number, default: null },
  headline: String,
  isCreatingSession: Boolean,
  modelValue: { type: String, default: '' }
})

const emit = defineEmits([
  'update:modelValue',
  'create-session'
])

const middleInput = ref(null)

const inputMessageLocal = ref(props.modelValue)

watch(() => props.modelValue, val => { inputMessageLocal.value = val })
watch(inputMessageLocal, val => emit('update:modelValue', val))

defineExpose({ middleInput })
</script>