<template>
  <button
    @click="toggleDarkMode"
    class="absolute top-4 right-4 p-2 rounded-full transition duration-300"
    :class="isDarkMode
      ? 'bg-gray-700 hover:bg-gray-600 text-yellow-400'
      : 'bg-gray-200 hover:bg-gray-300 text-gray-700'"
    aria-label="Toggle dark mode"
  >
    <!-- Sun -->
    <svg v-if="isDarkMode" xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none"
         viewBox="0 0 24 24" stroke="currentColor">
      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
            d="M12 3v1m0 16v1m8.66-12.34l-.71.7M4.05 19.95l.7-.71M21 12h-1M4 12H3m16.95 7.95l-.7-.71M4.05 4.05l.7.71M12 7a5 5 0 000 10 5 5 0 000-10z" />
    </svg>
    <!-- Moon -->
    <svg v-else xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none"
         viewBox="0 0 24 24" stroke="currentColor">
      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
            d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z" />
    </svg>
  </button>
</template>

<script setup>
import { useDarkMode } from '../composables/useDarkMode'

const { isDarkMode, toggleDarkMode } = useDarkMode()
</script>
