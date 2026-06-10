import { ref, watch } from 'vue'

const isDarkMode = ref(localStorage.getItem('darkMode') === 'true')

watch(
  isDarkMode,
  (val) => {
    localStorage.setItem('darkMode', val)
    document.documentElement.classList.toggle('dark', val)
  },
  { immediate: true }
)

export function useDarkMode() {
  const toggleDarkMode = () => {
    isDarkMode.value = !isDarkMode.value
  }
  return { isDarkMode, toggleDarkMode }
}
