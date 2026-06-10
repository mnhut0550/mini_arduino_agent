<template>
  <div class="route-stage">
    <router-view v-slot="{ Component, route }">
      <transition :name="transitionName">
        <component :is="Component" :key="route.name" />
      </transition>
    </router-view>
  </div>
</template>

<script setup>
import { transition } from './store/transition'

const { transitionName } = transition()
</script>

<!-- Style KHÔNG scoped: transition cho các trang router phải là CSS global -->
<style>
.route-stage {
  position: relative;
  overflow-x: hidden;
  min-height: 100vh;
}

/* Khi đang chuyển, 2 trang chồng lên nhau (absolute) để trượt cạnh nhau */
.slide-forward-enter-active,
.slide-forward-leave-active,
.slide-back-enter-active,
.slide-back-leave-active {
  transition: transform 0.4s cubic-bezier(0.4, 0, 0.2, 1);
  position: absolute;
  inset: 0;
  width: 100%;
}

/* Tiến tới: chuyển động TRÁI → PHẢI
   (trang mới vào từ trái, trang cũ trôi ra phải) */
.slide-forward-enter-from { transform: translateX(-100%); }
.slide-forward-leave-to   { transform: translateX(100%); }

/* Lùi lại: chuyển động PHẢI → TRÁI
   (trang mới vào từ phải, trang cũ trôi ra trái) */
.slide-back-enter-from { transform: translateX(100%); }
.slide-back-leave-to   { transform: translateX(-100%); }
</style>