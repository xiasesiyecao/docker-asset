<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { authSession, clearAuthSession } from './auth'

const route = useRoute()
const router = useRouter()
const showSessionBar = computed(() => route.path !== '/login' && authSession.value)

async function logout() {
  clearAuthSession()
  await router.replace('/login')
}
</script>

<template>
  <div class="app-frame" :class="{ 'app-frame-auth': Boolean(showSessionBar) }">
    <div v-if="showSessionBar" class="session-pod-wrap">
      <div class="session-pod">
        <div class="session-user">
          <span class="session-label">当前登录</span>
          <strong>{{ authSession?.user.displayName }}</strong>
        </div>
        <button class="session-logout" type="button" @click="logout">退出</button>
      </div>
    </div>
    <router-view />
  </div>
</template>
