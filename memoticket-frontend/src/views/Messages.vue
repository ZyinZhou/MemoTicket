<template>
  <CommunityPage active="">
    <div class="page-wrap">
      <div class="page-head">
        <div>
          <h2>消息</h2>
          <p>查看私信和组队群聊，未读消息会实时显示在导航栏。</p>
        </div>
        <el-tag v-if="unreadCount > 0" type="danger" effect="dark" round>{{ unreadCount }} 条未读</el-tag>
      </div>

      <el-alert
        v-if="errorMessage"
        :title="errorMessage"
        type="warning"
        show-icon
        :closable="false"
        class="mb12"
      >
        <el-button link type="primary" @click="fetchConversations">重新加载</el-button>
      </el-alert>

      <div class="msg-layout" v-loading="loading">
        <div class="conv-panel">
          <div class="panel-title">会话列表</div>
          <div v-if="!conversations.length && !loading" class="conv-empty">暂无消息会话</div>
          <div
            v-for="c in conversations"
            :key="c.kind === 'group' ? 'g-' + c.groupId : 'd-' + c.partnerId"
            class="conv-item"
            :class="{ active: isActive(c) }"
            @click="openConversationItem(c)"
          >
            <div v-if="c.kind === 'group'" class="group-icon">👥</div>
            <el-avatar v-else :size="38" :src="c.avatar || undefined">{{ (c.nickname || c.username || '用').slice(0, 1) }}</el-avatar>
            <div class="conv-body">
              <div class="conv-top">
                <span class="conv-name">{{ c.kind === 'group' ? c.name : (c.nickname || c.username) }}</span>
                <span class="conv-time">{{ shortTime(c.lastMessageAt) }}</span>
              </div>
              <div class="conv-bottom">
                <span class="conv-last">{{ c.lastMessage }}</span>
                <el-badge v-if="c.unreadCount > 0" :value="c.unreadCount" class="conv-badge" />
              </div>
            </div>
          </div>
        </div>

        <div class="chat-panel">
          <template v-if="activeConversation">
            <div class="chat-head">
              <div class="chat-user">
                <div v-if="activeConversation.kind === 'group'" class="group-icon small">👥</div>
                <el-avatar v-else :size="34" :src="activeConversation.avatar || undefined">
                  {{ (activeConversation.nickname || activeConversation.username || '用').slice(0, 1) }}
                </el-avatar>
                <span class="chat-name">{{ activeConversation.kind === 'group' ? activeConversation.name : (activeConversation.nickname || activeConversation.username) }}</span>
                <span v-if="activeConversation.kind === 'group'" class="member-count">{{ activeConversation.memberCount || groupMembers.length }} 位成员</span>
              </div>
              <el-button v-if="activeConversation.kind === 'direct'" link type="primary" @click="openUserHome">查看主页</el-button>
              <el-button v-else-if="activeConversation.activityId" link type="primary" @click="$router.push('/teams')">查看活动</el-button>
            </div>
            <div ref="threadRef" class="chat-thread" v-loading="threadLoading">
              <el-empty v-if="!messages.length && !threadLoading" description="还没有消息，打个招呼吧" :image-size="70" />
              <div v-for="m in messages" :key="m.id" class="msg-row" :class="{ mine: m.senderId === myId }">
                <div v-if="activeConversation.kind === 'group' && m.senderId !== myId" class="sender-name">
                  {{ m.senderName || ('用户' + m.senderId) }}
                </div>
                <div class="bubble">{{ m.content }}</div>
                <div class="msg-time">{{ shortTime(m.createdAt) }}</div>
              </div>
            </div>
            <div class="chat-input">
              <el-input
                v-model="draft"
                type="textarea"
                :rows="2"
                maxlength="1000"
                show-word-limit
                placeholder="输入消息，Enter 发送"
                @keyup.enter.exact.prevent="send"
              />
              <el-button type="primary" :loading="sending" :disabled="!draft.trim()" @click="send">发送</el-button>
            </div>
          </template>
          <el-empty v-else description="选择左侧会话，或进入用户主页点击「发消息」" />
        </div>
      </div>
    </div>
  </CommunityPage>
</template>

<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import CommunityPage from '../components/CommunityPage.vue'
import { getPublicUserProfileApi } from '../api/user'
import {
  getConversationMessagesApi,
  getConversationsApi,
  getGroupConversationMessagesApi,
  getUnreadMessagesCountApi,
  sendMessageApi
} from '../api/social'
import { MESSAGES_UPDATED_EVENT } from '../utils/user'

const route = useRoute()
const router = useRouter()
const myId = computed(() => Number(localStorage.getItem('user_id') || 0))
const conversations = ref([])
const activeConversation = ref(null)
const groupMembers = ref([])
const messages = ref([])
const draft = ref('')
const loading = ref(false)
const threadLoading = ref(false)
const sending = ref(false)
const errorMessage = ref('')
const unreadCount = ref(0)
const threadRef = ref(null)

const scrollToBottom = async () => {
  await nextTick()
  if (threadRef.value) threadRef.value.scrollTop = threadRef.value.scrollHeight
}

const isActive = (c) => {
  const a = activeConversation.value
  if (!a) return false
  return c.kind === 'group' ? a.kind === 'group' && Number(a.groupId) === Number(c.groupId)
    : a.kind === 'direct' && Number(a.partnerId) === Number(c.partnerId)
}

const syncUnread = async () => {
  try {
    const res = await getUnreadMessagesCountApi()
    unreadCount.value = Number(res?.data?.unreadCount || 0)
  } catch {}
  window.dispatchEvent(new Event(MESSAGES_UPDATED_EVENT))
}

const fetchConversations = async () => {
  loading.value = true
  errorMessage.value = ''
  try {
    const res = await getConversationsApi()
    conversations.value = Array.isArray(res?.data) ? res.data : []
    unreadCount.value = conversations.value.reduce((sum, c) => sum + Number(c.unreadCount || 0), 0)
    const groupTarget = Number(route.query.group || 0)
    const directTarget = Number(route.query.to || 0)

    if (groupTarget) {
      const cached = conversations.value.find((c) => c.kind === 'group' && Number(c.groupId) === groupTarget)
      await openGroupConversation(groupTarget, cached)
    } else if (directTarget && directTarget !== myId.value) {
      const cached = conversations.value.find((c) => c.kind === 'direct' && Number(c.partnerId) === directTarget)
      await openDirectConversation(directTarget, cached)
    } else if (!activeConversation.value && conversations.value.length) {
      await openConversationItem(conversations.value[0])
    }
    await syncUnread()
  } catch (e) {
    errorMessage.value = e?.response?.data?.msg || e?.msg || '加载消息失败，请稍后重试'
    conversations.value = []
  } finally {
    loading.value = false
  }
}

const openConversationItem = (c) => {
  if (c.kind === 'group') return openGroupConversation(c.groupId, c)
  return openDirectConversation(c.partnerId, c)
}

const openDirectConversation = async (partnerId, cached = null) => {
  const id = Number(partnerId)
  if (!id || id === myId.value) return
  threadLoading.value = true
  activeConversation.value = cached || { kind: 'direct', partnerId: id, nickname: `用户${id}` }
  errorMessage.value = ''
  try {
    const res = await getConversationMessagesApi(id)
    const data = res?.data || {}
    messages.value = Array.isArray(data.list) ? data.list : []
    activeConversation.value = { kind: 'direct', ...(data.partner || {}), partnerId: id }
    const item = conversations.value.find((c) => c.kind === 'direct' && Number(c.partnerId) === id)
    if (item) item.unreadCount = 0
    unreadCount.value = Number(data.unreadCount || 0)
    if (Number(route.query.to) !== id || route.query.group) {
      router.replace({ path: '/messages', query: { to: String(id) } })
    }
    await syncUnread()
    await scrollToBottom()
  } catch (e) {
    if (!cached) {
      try {
        const p = await getPublicUserProfileApi(id)
        activeConversation.value = { kind: 'direct', ...(p?.data || {}), partnerId: id, nickname: p?.data?.nickname || `用户${id}` }
        messages.value = []
      } catch {
        activeConversation.value = { kind: 'direct', partnerId: id, nickname: `用户${id}` }
        messages.value = []
      }
    }
    errorMessage.value = e?.response?.data?.msg || e?.msg || '加载聊天记录失败'
  } finally {
    threadLoading.value = false
  }
}

const openGroupConversation = async (groupId, cached = null) => {
  const id = Number(groupId)
  if (!id) return
  threadLoading.value = true
  activeConversation.value = cached || { kind: 'group', groupId: id, name: '组队群聊' }
  errorMessage.value = ''
  try {
    const res = await getGroupConversationMessagesApi(id)
    const data = res?.data || {}
    messages.value = Array.isArray(data.list) ? data.list : []
    groupMembers.value = Array.isArray(data.members) ? data.members : []
    activeConversation.value = { kind: 'group', ...(data.group || {}), groupId: id }
    const item = conversations.value.find((c) => c.kind === 'group' && Number(c.groupId) === id)
    if (item) item.unreadCount = 0
    unreadCount.value = Number(data.unreadCount || 0)
    if (Number(route.query.group) !== id || route.query.to) {
      router.replace({ path: '/messages', query: { group: String(id) } })
    }
    await syncUnread()
    await scrollToBottom()
  } catch (e) {
    errorMessage.value = e?.response?.data?.msg || e?.msg || '加载群聊消息失败'
  } finally {
    threadLoading.value = false
  }
}

const send = async () => {
  if (!activeConversation.value) return
  if (!localStorage.getItem('token')) {
    router.push({ path: '/login', query: { redirect: route.fullPath } })
    return
  }
  const content = draft.value.trim()
  if (!content) return
  const payload = activeConversation.value.kind === 'group'
    ? { groupId: activeConversation.value.groupId, content }
    : { receiverId: activeConversation.value.partnerId, content }
  sending.value = true
  try {
    const res = await sendMessageApi(payload)
    messages.value.push(res?.data || {
      id: Date.now(),
      senderId: myId.value,
      content,
      createdAt: new Date().toISOString()
    })
    draft.value = ''
    await syncUnread()
    const listRes = await getConversationsApi()
    conversations.value = Array.isArray(listRes?.data) ? listRes.data : []
    await scrollToBottom()
  } catch (e) {
    ElMessage.error(e?.response?.data?.msg || e?.msg || '发送失败')
  } finally {
    sending.value = false
  }
}

const openUserHome = () => {
  if (activeConversation.value?.partnerId) router.push(`/user/${activeConversation.value.partnerId}`)
}

const shortTime = (v) => {
  if (!v) return ''
  const s = String(v).replace('T', ' ')
  return s.length > 16 ? s.slice(5, 16) : s
}

watch(() => [route.query.to, route.query.group], ([to, group]) => {
  const groupId = Number(group || 0)
  const directId = Number(to || 0)
  if (groupId && activeConversation.value?.kind !== 'group') {
    openGroupConversation(groupId, conversations.value.find((c) => c.kind === 'group' && Number(c.groupId) === groupId))
  } else if (directId && directId !== myId.value && activeConversation.value?.kind !== 'direct') {
    openDirectConversation(directId, conversations.value.find((c) => c.kind === 'direct' && Number(c.partnerId) === directId))
  }
})

onMounted(async () => {
  if (!localStorage.getItem('token')) {
    router.push({ path: '/login', query: { redirect: route.fullPath } })
    return
  }
  await fetchConversations()
})
</script>

<style scoped>
.page-wrap { max-width: 1080px; margin: 0 auto; }
.page-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.page-head h2 { margin: 0; color: #303133; }
.page-head p { margin: 6px 0 0; color: #909399; font-size: 13px; }
.mb12 { margin-bottom: 12px; }
.msg-layout { display: grid; grid-template-columns: 300px 1fr; min-height: 520px; background: #fff; border: 1px solid #ebeef5; border-radius: 14px; overflow: hidden; }
.conv-panel { border-right: 1px solid #ebeef5; display: flex; flex-direction: column; }
.panel-title { padding: 14px 16px; font-weight: 600; color: #303133; border-bottom: 1px solid #ebeef5; }
.conv-empty { padding: 40px 16px; text-align: center; color: #909399; font-size: 13px; }
.conv-item { display: flex; gap: 10px; padding: 12px 14px; cursor: pointer; border-bottom: 1px solid #f5f7fa; align-items: center; }
.conv-item:hover { background: #f5f9ff; }
.conv-item.active { background: #ecf5ff; }
.group-icon { width: 38px; height: 38px; border-radius: 50%; display: flex; align-items: center; justify-content: center; background: #e8f3ff; font-size: 20px; flex-shrink: 0; }
.group-icon.small { width: 34px; height: 34px; font-size: 18px; }
.conv-body { flex: 1; min-width: 0; }
.conv-top { display: flex; justify-content: space-between; gap: 8px; align-items: center; }
.conv-name { font-weight: 600; color: #303133; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.conv-time { color: #909399; font-size: 12px; flex-shrink: 0; }
.conv-bottom { display: flex; justify-content: space-between; gap: 8px; align-items: center; margin-top: 4px; }
.conv-last { color: #909399; font-size: 12px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.conv-badge { flex-shrink: 0; }
.chat-panel { display: flex; flex-direction: column; min-width: 0; }
.chat-head { display: flex; justify-content: space-between; align-items: center; padding: 12px 18px; border-bottom: 1px solid #ebeef5; }
.chat-user { display: flex; gap: 10px; align-items: center; }
.chat-name { font-weight: 600; color: #303133; }
.member-count { color: #909399; font-size: 12px; }
.chat-thread { flex: 1; padding: 18px; overflow-y: auto; background: #fafbfd; display: flex; flex-direction: column; gap: 12px; }
.msg-row { display: flex; flex-direction: column; align-items: flex-start; max-width: 70%; }
.msg-row.mine { align-self: flex-end; align-items: flex-end; }
.sender-name { color: #909399; font-size: 12px; margin-bottom: 4px; }
.bubble { padding: 10px 14px; border-radius: 12px; background: #fff; border: 1px solid #ebeef5; color: #303133; white-space: pre-wrap; word-break: break-word; }
.msg-row.mine .bubble { background: #409eff; border-color: #409eff; color: #fff; }
.msg-time { margin-top: 4px; color: #909399; font-size: 11px; }
.chat-input { display: flex; gap: 12px; align-items: flex-end; padding: 14px 18px; border-top: 1px solid #ebeef5; }
.chat-input .el-textarea { flex: 1; }
@media (max-width: 800px) {
  .msg-layout { grid-template-columns: 1fr; }
  .conv-panel { border-right: none; border-bottom: 1px solid #ebeef5; max-height: 220px; overflow-y: auto; }
  .chat-panel { min-height: 420px; }
}
</style>
