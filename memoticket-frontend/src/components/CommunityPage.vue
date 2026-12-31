<template>
  <div class="community-page">
    <header class="c-nav">
      <router-link to="/" class="brand">
        <span class="brand-mark">🎫</span>
        <span class="brand-name">MemoTicket</span>
        <span class="brand-sub">社区</span>
      </router-link>

      <nav class="c-nav-links">
        <router-link to="/" class="nav-link" :class="{ active: active === 'home' }">首页</router-link>
        <router-link to="/community/feed" class="nav-link" :class="{ active: active === 'feed' }">社区动态</router-link>
        <router-link to="/interests" class="nav-link" :class="{ active: active === 'interests' }">兴趣广场</router-link>
        <router-link to="/teams" class="nav-link" :class="{ active: active === 'teams' }">组队活动</router-link>
        <router-link to="/recommendations" class="nav-link" :class="{ active: active === 'recommendation' }">推荐避雷</router-link>
        <router-link to="/ticket-show" class="nav-link" :class="{ active: active === 'ticket-show' }">票展</router-link>
      </nav>

      <div class="c-nav-actions">
        <div class="nav-search">
          <el-input
            v-model="searchKeyword"
            class="nav-search-input"
            placeholder="搜索动态/推荐/避雷"
            clearable
            @keyup.enter="handleSearch"
          />
          <el-button class="nav-search-btn" @click="handleSearch">搜索</el-button>
        </div>
        <el-button round @click="router.push('/ticket/edit')">记录票根</el-button>
        <el-button type="primary" round @click="router.push('/share/create')">发布分享</el-button>

        <template v-if="isLoggedIn">
          <el-dropdown trigger="hover" @command="handleCommand" popper-class="user-menu-popper">
            <span class="avatar-trigger">
              <el-avatar :size="34" :src="avatarUrl || undefined" class="nav-avatar">{{ avatarText }}</el-avatar>
            </span>
            <template #dropdown>
              <el-dropdown-menu class="user-menu">
                <el-dropdown-item command="my-home">我的主页</el-dropdown-item>
                <el-dropdown-item command="profile">个人资料</el-dropdown-item>
                <el-dropdown-item command="recent">最近浏览</el-dropdown-item>
                <el-dropdown-item command="messages">
                  <span class="menu-msg">消息<el-badge v-if="unreadCount > 0" :value="unreadCount" class="msg-badge" /></span>
                </el-dropdown-item>
                <el-dropdown-item command="settings">设置</el-dropdown-item>
                <el-dropdown-item command="logout" divided>退出</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </template>
        <template v-else>
          <router-link to="/login" class="nav-link login-link">登录</router-link>
          <router-link to="/register" class="nav-link register-link">注册</router-link>
        </template>
      </div>
    </header>

    <main class="c-main">
      <slot />
    </main>

    <footer class="c-footer">
      MemoTicket · 记录每一次值得回忆的体验
    </footer>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getUserInfoApi, logoutApi } from '../api/user'
import { getUnreadMessagesCountApi } from '../api/social'
import {
  PROFILE_UPDATED_EVENT,
  MESSAGES_UPDATED_EVENT,
  avatarText as getAvatarText,
  avatarUrl as getAvatarUrl,
  clearCachedProfile,
  getCachedProfile,
  setCachedProfile
} from '../utils/user'

defineProps({
  active: {
    type: String,
    default: ''
  }
})

const route = useRoute()
const router = useRouter()
const isLoggedIn = ref(Boolean(localStorage.getItem('token')))
const profileTick = ref(0)
const unreadCount = ref(0)
const searchKeyword = ref(String(route.query.q || ''))

const avatarText = computed(() => {
  profileTick.value
  return getAvatarText()
})
const avatarUrl = computed(() => {
  profileTick.value
  return getAvatarUrl()
})

const refreshUnreadCount = async () => {
  if (!isLoggedIn.value) { unreadCount.value = 0; return }
  try {
    const res = await getUnreadMessagesCountApi()
    unreadCount.value = Number(res?.data?.unreadCount || 0)
  } catch {
    unreadCount.value = 0
  }
}

const refreshProfile = async () => {
  if (!isLoggedIn.value) { unreadCount.value = 0; return }
  if (getCachedProfile()) { profileTick.value += 1 } else {
    try {
      const res = await getUserInfoApi()
      if (res?.data) {
        setCachedProfile(res.data)
        profileTick.value += 1
      }
    } catch {}
  }
  refreshUnreadCount()
}

watch(
  () => route.fullPath,
  () => {
    isLoggedIn.value = Boolean(localStorage.getItem('token'))
    profileTick.value += 1
    searchKeyword.value = String(route.query.q || '')
    refreshProfile()
  }
)

const onProfileUpdated = () => { profileTick.value += 1 }
const onMessagesUpdated = () => refreshUnreadCount()

onMounted(() => {
  refreshProfile()
  window.addEventListener(PROFILE_UPDATED_EVENT, onProfileUpdated)
  window.addEventListener(MESSAGES_UPDATED_EVENT, onMessagesUpdated)
})
onUnmounted(() => {
  window.removeEventListener(PROFILE_UPDATED_EVENT, onProfileUpdated)
  window.removeEventListener(MESSAGES_UPDATED_EVENT, onMessagesUpdated)
})

const handleSearch = () => {
  const q = searchKeyword.value.trim()
  router.push({ path: '/search', query: q ? { q } : {} })
}

const handleCommand = async (command) => {
  const map = {
    'my-home': '/my-home',
    profile: '/profile',
    recent: '/recent',
    messages: '/messages',
    settings: '/settings'
  }
  if (command === 'logout') {
    try { await logoutApi() } catch {}
    localStorage.removeItem('token')
    localStorage.removeItem('user_id')
    clearCachedProfile()
    isLoggedIn.value = false
    unreadCount.value = 0
    ElMessage.success('已退出登录')
    router.push('/login')
    return
  }
  const target = map[command]
  if (target) router.push(target)
}
</script>

<style scoped>
:global(#app) {
  width: 100%;
  max-width: none;
  border-left: none;
  border-right: none;
  text-align: left;
  display: block;
}

.community-page {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  background: #f5f7fb;
  color: #303133;
  font-size: 15px;
  line-height: 1.6;
}

.c-nav {
  position: sticky;
  top: 0;
  z-index: 20;
  display: flex;
  align-items: center;
  gap: 34px;
  padding: 14px 36px;
  background: rgba(255, 255, 255, 0.94);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid #ebeef5;
}

.brand {
  display: flex;
  align-items: baseline;
  gap: 6px;
  text-decoration: none;
  color: #303133;
  margin-right: 10px;
}

.brand-mark { font-size: 20px; }
.brand-name { font-size: 18px; font-weight: 700; letter-spacing: 0.2px; }
.brand-sub { padding: 1px 7px; font-size: 12px; color: #409eff; background: #ecf5ff; border-radius: 9px; }

.c-nav-links { display: flex; flex: 1; gap: 44px; min-width: 0; align-items: center; }

.nav-link {
  flex-shrink: 0;
  white-space: nowrap;
  color: #606266;
  font-size: 16px;
  text-decoration: none;
  padding: 6px 2px;
  border-bottom: 2px solid transparent;
  transition: color 0.2s;
}
.nav-link:hover { color: #409eff; }
.nav-link.active { color: #409eff; font-weight: 600; border-bottom-color: #409eff; }

.c-nav-actions { display: flex; align-items: center; gap: 14px; }
.nav-search { display: flex; align-items: center; gap: 8px; }
.nav-search-input { width: 220px; }
.nav-search-btn { padding: 8px 14px; }
.avatar-trigger { display: inline-flex; align-items: center; cursor: pointer; outline: none; }
.nav-avatar { background: linear-gradient(135deg, #409eff, #7c4dff); color: #fff; font-size: 14px; font-weight: 600; }
.menu-msg { display: inline-flex; align-items: center; gap: 8px; }
.msg-badge { margin-left: 4px; }

.login-link { font-weight: 600; }
.register-link { padding: 4px 12px; border-radius: 14px; background: #f0f2f5; }

.c-main {
  flex: 1;
  width: 100%;
  max-width: 1120px;
  margin: 0 auto;
  padding: 28px 24px 60px;
  box-sizing: border-box;
}

.c-footer {
  padding: 22px;
  text-align: center;
  font-size: 13px;
  color: #a8abb2;
  background: #fff;
  border-top: 1px solid #ebeef5;
}

@media (max-width: 900px) {
  .c-nav { flex-wrap: wrap; gap: 12px; padding: 10px 16px; }
  .c-nav-links { order: 3; flex: 1 0 100%; width: 100%; flex-wrap: wrap; gap: 10px 18px; padding-bottom: 2px; }
  .c-nav-actions { gap: 10px; flex-wrap: wrap; }
  .nav-search-input { width: 160px; }
  .c-nav-actions :deep(.el-button) { padding: 8px 13px; font-size: 13px; }
  .c-main { padding: 20px 14px 44px; }
}
    @media (max-width: 560px) {
        .register-link {
            display: none;
        }

        .c-nav {
            padding: 10px 12px;
            gap: 8px;
        }

        .c-nav-links {
            gap: 8px 12px;
        }

        .nav-link {
            font-size: 13px;
        }

        .c-nav-actions {
            margin-left: auto;
        }
    }
</style>
