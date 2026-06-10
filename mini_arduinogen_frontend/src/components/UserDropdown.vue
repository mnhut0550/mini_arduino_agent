<template>
  <!-- User Button & Menu -->
  <div class="relative">
    <div
      v-if="isUserMenuOpen"
      class="fixed inset-0 backdrop-blur-sm bg-white/10 z-40"
      @click="isUserMenuOpen = false"
    ></div>

    <button
      ref="userButton"
      @click="toggleUserMenu"
      :class="[
        'flex items-center gap-3 w-full px-3 py-2 rounded-lg transition-all',
        isDarkMode ? 'hover:bg-gray-700/50' : 'hover:bg-gray-200/50'
      ]"
      aria-label="User"
    >
      <div class="w-8 h-8 rounded-full bg-gradient-to-br from-purple-500 to-pink-600 flex items-center justify-center text-white font-semibold text-sm flex-shrink-0">
        {{ (username || 'U').charAt(0).toUpperCase() }}
      </div>
      <div v-if="!isSidebarCollapsed" class="flex-1 min-w-0 text-left">
        <div class="text-sm font-medium truncate">{{ username || 'User' }}</div>
      </div>
    </button>

    <!-- Dropdown menu -->
    <transition name="fade-slide">
      <div
        v-if="isUserMenuOpen"
        ref="userMenu"
        class="absolute bottom-14 left-4 w-48 rounded-lg shadow-lg z-50"
        :class="isDarkMode ? 'bg-gray-900 border border-gray-700' : 'bg-gray-50 border border-gray-300'"
      >
        <ul class="py-2 text-sm space-y-1">
          <li>
            <button @click="goToUpgradePage" class="flex items-center w-full px-4 py-2 rounded-md hover:bg-gray-700/30 hover:text-white">
              <img src="../assets/sparkles.svg" class="h-4 w-4 mr-2" /> Upgrade plan
            </button>
          </li>
          <li>
            <button @click="openOverlay('changePassword')" class="flex items-center w-full px-4 py-2 rounded-md hover:bg-gray-700/30 hover:text-white">
              <img src="../assets/key.svg" class="h-4 w-4 mr-2" :class="isDarkMode ? 'filter invert' : ''" /> Change Password
            </button>
          </li>
          <li>
            <button @click="openOverlay('userInfo')" class="flex items-center w-full px-4 py-2 rounded-md hover:bg-gray-700/30 hover:text-white">
              <img src="../assets/info.svg" class="h-4 w-4 mr-2" :class="isDarkMode ? 'filter invert' : ''" /> Get User Info
            </button>
          </li>
          <li>
            <button @click="openOverlay('logout')" class="flex items-center w-full px-4 py-2 rounded-md hover:bg-gray-700/30 hover:text-white">
              <img src="../assets/logout.svg" class="h-4 w-4 mr-2" :class="isDarkMode ? 'filter invert' : ''" /> Logout
            </button>
          </li>
          <li>
            <button @click="openOverlay('delete')" class="flex items-center w-full px-4 py-2 rounded-md text-red-500 hover:bg-red-500/20 hover:text-red-600">
              <img src="../assets/delete_user.svg" class="h-4 w-4 mr-2" :class="isDarkMode ? 'filter invert' : ''" /> Delete Account
            </button>
          </li>
        </ul>
      </div>
    </transition>

    <!-- All Overlay Modals -->
    <div
      v-if="overlay"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/50"
      @click.self="closeOverlay"
    >
      <transition name="fade-scale">
        <div
          v-if="overlay"
          :class="['rounded-xl shadow-xl w-[400px] p-6 relative', isDarkMode ? 'bg-gray-800 text-gray-100' : 'bg-white text-gray-900']"
        >
          <!-- Close button -->
          <button
            @click="closeOverlay"
            :class="['absolute top-3 right-3', isDarkMode ? 'text-gray-400 hover:text-gray-200' : 'text-gray-500 hover:text-gray-700']"
          >
            ✕
          </button>

          <!-- Change Password -->
          <template v-if="overlay === 'changePassword'">
            <h2 class="text-lg font-semibold mb-4">Change Password</h2>
            <div class="space-y-3">
              <input
                type="password"
                v-model="oldPassword"
                placeholder="Old Password"
                :class="['w-full px-3 py-2 rounded-md border focus:outline-none focus:ring-2', isDarkMode ? 'border-gray-600 bg-gray-700 text-white focus:ring-blue-500' : 'border-gray-300 bg-white text-gray-900 focus:ring-blue-500']"
              />
              <input
                type="password"
                v-model="newPassword"
                placeholder="New Password"
                :class="['w-full px-3 py-2 rounded-md border focus:outline-none focus:ring-2', isDarkMode ? 'border-gray-600 bg-gray-700 text-white focus:ring-blue-500' : 'border-gray-300 bg-white text-gray-900 focus:ring-blue-500']"
              />
              <input
                type="password"
                v-model="confirmPassword"
                placeholder="Confirm New Password"
                :class="['w-full px-3 py-2 rounded-md border focus:outline-none focus:ring-2', isDarkMode ? 'border-gray-600 bg-gray-700 text-white focus:ring-blue-500' : 'border-gray-300 bg-white text-gray-900 focus:ring-blue-500']"
              />
            </div>
            <div class="mt-5 flex justify-end gap-2">
              <button
                @click="closeOverlay"
                :class="['px-4 py-2 rounded-md border', isDarkMode ? 'border-gray-600 bg-gray-700 text-white hover:bg-gray-600' : 'border-gray-300 bg-white text-gray-900 hover:bg-gray-100']"
              >
                Cancel
              </button>
              <button
                @click="confirmChangePassword"
                :class="['px-4 py-2 rounded-md', isDarkMode ? 'bg-blue-600 hover:bg-blue-700 text-white' : 'bg-blue-600 hover:bg-blue-700 text-white']"
              >
                Confirm
              </button>
            </div>
          </template>

          <!-- User Info -->
          <template v-else-if="overlay === 'userInfo'">
            <h2 class="text-lg font-semibold mb-4">User Info</h2>
            <div v-if="userInfo" class="space-y-3">
              <div class="flex justify-between">
                <span class="font-medium">Email:</span>
                <span>{{ userInfo.email }}</span>
              </div>
              <div class="flex justify-between items-center">
                <span class="font-medium">Plan:</span>
                <div class="flex items-center gap-2">
                  <span>{{ userInfo.plan_type }}</span>
                  <button
                    v-if="userInfo.plan_type === 'FREE'"
                    @click="goToUpgradePage"
                    class="px-2 py-1 rounded-md bg-blue-500 text-white text-sm hover:bg-blue-600 transition shadow-md"
                  >
                    Upgrade to Pro?
                  </button>
                </div>
              </div>
              <!-- More user info fields... -->
            </div>
            <div v-else class="text-gray-500 text-center py-4">Loading...</div>
          </template>

          <!-- Logout Confirmation -->
          <template v-else-if="overlay === 'logout'">
            <h2 class="text-lg font-semibold mb-4">Confirm Logout</h2>
            <p>Are you sure you want to log out?</p>
            <div class="mt-6 flex justify-end gap-2">
              <button @click="closeOverlay" class="px-4 py-2 rounded-md border">Cancel</button>
              <button @click="confirmLogout" class="px-4 py-2 rounded-md bg-blue-600 text-white">Logout</button>
            </div>
          </template>

          <!-- Delete Account -->
          <template v-else-if="overlay === 'delete'">
            <h2 class="text-lg font-semibold mb-4">Delete Account</h2>
            <p>If you delete, <strong>your conversations cannot be restored</strong>, and <strong>your current subscription will be canceled</strong>.<br><br>Still want to delete?</p>
            <div class="mt-6 flex justify-end gap-2">
              <button @click="closeOverlay" class="px-4 py-2 rounded-md border">Cancel</button>
              <button @click="confirmDelete" class="px-4 py-2 rounded-md bg-red-500 text-white">Delete</button>
            </div>
          </template>
        </div>
      </transition>
    </div>
  </div>
</template>

<script setup>
import { useUserDropdown } from '../composables/useUserDropdown'

const props = defineProps({
  isDarkMode: Boolean,
  isSidebarCollapsed: Boolean,
  accessToken: String,
  username: String,
})

const emit = defineEmits(['close-menu'])

const {
  isUserMenuOpen,
  userMenu,
  userButton,
  overlay,
  oldPassword,
  newPassword,
  confirmPassword,
  userInfo,
  toggleUserMenu,
  openOverlay,
  closeOverlay,
  confirmChangePassword,
  confirmLogout,
  confirmDelete,
  goToUpgradePage,
} = useUserDropdown(props, emit)
</script>
