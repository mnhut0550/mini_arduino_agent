import { h } from 'vue'

/**
 * Composable: Status badge config + icon render functions for notifications
 */
export function useStatusBadge() {

  // Status icon components
  const LoaderIcon = () => h('svg', {
    class: 'animate-spin',
    fill: 'none',
    viewBox: '0 0 24 24',
    stroke: 'currentColor'
  }, [
    h('circle', { class: 'opacity-25', cx: '12', cy: '12', r: '10', 'stroke-width': '4' }),
    h('path', { class: 'opacity-75', fill: 'currentColor', d: 'M4 12a8 8 0 018-8v8z' })
  ])

  const CheckIcon = () => h('svg', {
    fill: 'none',
    viewBox: '0 0 24 24',
    stroke: 'currentColor'
  }, [
    h('path', { 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'stroke-width': '2', d: 'M5 13l4 4L19 7' })
  ])

  const AlertIcon = () => h('svg', {
    fill: 'none',
    viewBox: '0 0 24 24',
    stroke: 'currentColor'
  }, [
    h('path', {
      'stroke-linecap': 'round',
      'stroke-linejoin': 'round',
      'stroke-width': '2',
      d: 'M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z'
    })
  ])

  const XCircleIcon = () => h('svg', {
    fill: 'none',
    viewBox: '0 0 24 24',
    stroke: 'currentColor'
  }, [
    h('path', {
      'stroke-linecap': 'round',
      'stroke-linejoin': 'round',
      'stroke-width': '2',
      d: 'M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z'
    })
  ])

  const RetryIcon = () => h('svg', {
    class: 'animate-spin',
    fill: 'none',
    viewBox: '0 0 24 24',
    stroke: 'currentColor'
  }, [
    h('path', {
      'stroke-linecap': 'round',
      'stroke-linejoin': 'round',
      'stroke-width': '2',
      d: 'M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15'
    })
  ])

  function getStatusBadgeConfig(type, isDarkMode) {
    const configs = {
      info: {
        bg: isDarkMode ? 'bg-blue-500/20' : 'bg-blue-100',
        border: isDarkMode ? 'border-blue-400/40' : 'border-blue-300',
        text: isDarkMode ? 'text-blue-300' : 'text-blue-700',
        icon: isDarkMode ? 'text-blue-400' : 'text-blue-600'
      },
      success: {
        bg: isDarkMode ? 'bg-green-500/20' : 'bg-green-100',
        border: isDarkMode ? 'border-green-400/40' : 'border-green-300',
        text: isDarkMode ? 'text-green-300' : 'text-green-700',
        icon: isDarkMode ? 'text-green-400' : 'text-green-600'
      },
      warning: {
        bg: isDarkMode ? 'bg-yellow-500/20' : 'bg-yellow-100',
        border: isDarkMode ? 'border-yellow-400/40' : 'border-yellow-300',
        text: isDarkMode ? 'text-yellow-300' : 'text-yellow-700',
        icon: isDarkMode ? 'text-yellow-400' : 'text-yellow-600'
      },
      retry: {
        bg: isDarkMode ? 'bg-orange-500/20' : 'bg-orange-100',
        border: isDarkMode ? 'border-orange-400/40' : 'border-orange-300',
        text: isDarkMode ? 'text-orange-300' : 'text-orange-700',
        icon: isDarkMode ? 'text-orange-400' : 'text-orange-600'
      },
      error: {
        bg: isDarkMode ? 'bg-red-500/20' : 'bg-red-100',
        border: isDarkMode ? 'border-red-400/40' : 'border-red-300',
        text: isDarkMode ? 'text-red-300' : 'text-red-700',
        icon: isDarkMode ? 'text-red-400' : 'text-red-600'
      }
    }
    return configs[type] || configs.info
  }

  function getStatusIcon(type) {
    const icons = {
      info:    LoaderIcon,
      success: CheckIcon,
      warning: AlertIcon,
      retry:   RetryIcon,
      error:   XCircleIcon
    }
    return icons[type] || LoaderIcon
  }

  return {
    getStatusBadgeConfig,
    getStatusIcon,
    LoaderIcon,
    CheckIcon,
    AlertIcon,
    XCircleIcon,
    RetryIcon
  }
}
