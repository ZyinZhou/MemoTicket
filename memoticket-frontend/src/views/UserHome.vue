<template>
  <CommunityPage active="">
    <div class="my-home" v-loading="loading">
      <section class="profile-hero card">
        <div class="hero-left">
          <el-avatar :size="84" :src="profile.avatar || undefined" class="avatar">{{ avatar }}</el-avatar>
          <div class="identity">
            <h1 class="name">{{ profile.nickname || profile.username || '用户主页' }}</h1>
            <p class="bio">{{ profile.bio || '这个人还没有填写个人简介。' }}</p>
            <div class="tags">
              <el-tag v-for="tag in profile.interests" :key="tag.id" size="small" effect="plain" class="tag">{{ tag.name }}</el-tag>
              <span v-if="!profile.interests.length" class="muted">暂无兴趣标签</span>
            </div>
          </div>
        </div>
        <div class="hero-actions">
          <el-button v-if="isMe" @click="$router.push('/profile')">编辑个人资料</el-button>
          <template v-else>
            <el-button @click="goMessages">发消息</el-button>
            <el-button :type="followStats.isFollowing ? 'default' : 'primary'" :loading="followLoading" @click="toggleFollow">
              {{ followStats.isFollowing ? '已关注' : '+ 关注' }}
            </el-button>
          </template>
        </div>
      </section>

      <section class="stats card">
        <div class="stat"><div class="num">{{ followStats.followers }}</div><div class="label">粉丝</div></div>
        <div class="stat"><div class="num">{{ followStats.following }}</div><div class="label">关注</div></div>
        <div class="stat"><div class="num">{{ shares.length }}</div><div class="label">动态/分享</div></div>
        <div class="stat"><div class="num">{{ publicFolders.length }}</div><div class="label">公开票夹</div></div>
      </section>

      <section class="card">
        <el-tabs v-model="activeTab">
          <el-tab-pane label="公开票夹" name="publicTickets">
            <div class="folder-cards" v-if="publicFolders.length">
              <div v-for="folder in publicFolders" :key="folder.name" class="folder-card" @click="openFolder(folder)">
                <div class="folder-cover">
                  <div class="folder-cover-inner">
                    <div class="folder-cover-title">{{ folder.name }}</div>
                    <div class="folder-cover-count">{{ folder.tickets.length }} 张票根</div>
                  </div>
                </div>
                <div class="folder-foot">
                  <span class="folder-name">{{ folder.name }}</span>
                  <button class="like-btn" :class="{liked: folder.liked}" @click.stop="likeFolder(folder)">❤ {{ folder.likeCount || 0 }}</button>
                </div>
              </div>
            </div>
            <el-empty v-else description="该用户暂无公开票夹" :image-size="90" />
          </el-tab-pane>

          <el-tab-pane label="TA的分享" name="shares">
            <div class="share-list">
              <div v-for="s in shares" :key="s.id" class="share-row" @click="goShare(s)">
                <div class="share-main">
                  <div class="share-title">
                    <el-tag size="small" :type="shareTypeTag(s.shareType)" class="type-tag">{{ shareTypeText(s.shareType) }}</el-tag>
                    <span>{{ s.title }}</span>
                  </div>
                  <div class="share-meta">{{ s.interestName || '未分类' }} · {{ formatTime(s.createdAt) }}</div>
                </div>
                <div class="share-stats">赞 {{ s.likeCount || 0 }} · 评 {{ s.commentCount || 0 }}</div>
              </div>
              <el-empty v-if="!shares.length" description="暂无公开分享" :image-size="80" />
            </div>
          </el-tab-pane>
        </el-tabs>
      </section>
    </div>
  </CommunityPage>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import CommunityPage from '../components/CommunityPage.vue'
import { getPublicUserProfileApi } from '../api/user'
import { followUserApi, getFollowStatsApi, unfollowUserApi } from '../api/social'
import { getFeedListApi } from '../api/community'
import { getPublicTicketsApi, getTicketFoldersApi, toggleTicketFolderLikeApi } from '../api/ticket'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const activeTab = ref('publicTickets')
const profile = ref({ id: null, username: '', nickname: '', bio: '', avatar: '', interests: [] })
const shares = ref([])
const publicTickets = ref([])

const userId = computed(() => Number(route.params.id || 0))
const isMe = computed(() => userId.value && userId.value === Number(localStorage.getItem('user_id') || 0))
const avatar = computed(() => (profile.value.nickname || profile.value.username || '用').slice(0, 1))

const publicFolders = ref([])
const followStats = ref({ followers: 0, following: 0, isFollowing: false })
const followLoading = ref(false)

const normalizeShare = (r) => ({
  id: r.id ?? r.shareId,
  title: r.title ?? '',
  shareType: r.shareType ?? r.share_type ?? 0,
  interestName: r.interestName ?? r.interest_name ?? '',
  createdAt: r.createdAt ?? r.createTime ?? r.create_time ?? '',
  likeCount: r.likeCount ?? 0,
  commentCount: r.commentCount ?? 0,
  authorId: r.author?.id ?? r.author?.userId ?? r.userId
})

const load = async () => {
  if (!userId.value) return
  loading.value = true
  try {
    const p = await getPublicUserProfileApi(userId.value)
    const d = p?.data || {}
    profile.value = {
      id: d.id || userId.value,
      username: d.username || '',
      nickname: d.nickname || '',
      bio: d.bio || '',
      avatar: d.avatar || d.avatar_url || '',
      interests: Array.isArray(d.interests) ? d.interests : []
    }
  } catch {
    profile.value = { id: userId.value, username: '', nickname: '用户', bio: '', avatar: '', interests: [] }
  }

  try {
    const res = await getPublicTicketsApi(userId.value)
    publicTickets.value = Array.isArray(res?.data) ? res.data : []
  } catch { publicTickets.value = [] }
  try {
    const f = await getTicketFoldersApi(userId.value)
    const folders = Array.isArray(f?.data) ? f.data : []
    const byName = new Map()
    for (const t of publicTickets.value) {
      const name = t.folderName || '默认票夹'
      if (!byName.has(name)) byName.set(name, [])
      byName.get(name).push(t)
    }
    publicFolders.value = folders.filter(x=>x.isPublic).map(x => ({ ...x, tickets: byName.get(x.name) || [] }))
    // include folders that exist from tickets but not returned
    for (const [name, tickets] of byName.entries()) {
      if (!publicFolders.value.find(x=>x.name===name)) publicFolders.value.push({ name, isPublic:true, ticketCount:tickets.length, likeCount:0, liked:false, ownerId:userId.value, tickets })
    }
  } catch {
    const byName = new Map()
    for (const t of publicTickets.value) { const name=t.folderName||'默认票夹'; if(!byName.has(name)) byName.set(name,[]); byName.get(name).push(t) }
    publicFolders.value = Array.from(byName, ([name, tickets]) => ({ name, isPublic:true, ticketCount:tickets.length, likeCount:0, liked:false, ownerId:userId.value, tickets }))
  }

  try {
    const res = await getFeedListApi({ page: 1, pageSize: 50, sort: 'latest' })
    const rows = res?.data?.list || []
    shares.value = rows.map(normalizeShare).filter((s) => Number(s.authorId) === userId.value)
  } catch { shares.value = [] }

  try {
    const fs = await getFollowStatsApi(userId.value)
    followStats.value = {
      followers: Number(fs?.data?.followers || 0),
      following: Number(fs?.data?.following || 0),
      isFollowing: Boolean(fs?.data?.isFollowing)
    }
  } catch { followStats.value = { followers: 0, following: 0, isFollowing: false } }

  loading.value = false
}

const shareTypeText = (t) => ({ 1: '推荐', 2: '避雷' }[Number(t)] || '动态')
const shareTypeTag = (t) => ({ 1: 'success', 2: 'warning' }[Number(t)] || 'info')
const formatTime = (v) => (v ? String(v).replace('T', ' ').slice(0, 16) : '')
const goShare = (s) => {
  if (Number(s.shareType) === 1 || Number(s.shareType) === 2) router.push({ path: '/recommendations', query: { highlight: s.id } })
  else router.push(`/share/${s.id}`)
}
const openFolder = (folder) => {
  const first = (folder.tickets || [])[0]
  if (first) router.push(`/ticket/${first.id}`)
}
const likeFolder = async (folder) => {
  if (!localStorage.getItem('token')) { router.push('/login'); return }
  try {
    const res = await toggleTicketFolderLikeApi({ ownerId: folder.ownerId || userId.value, folderName: folder.name })
    folder.liked = !!res?.data?.liked
    folder.likeCount = Number(res?.data?.likeCount || 0)
  } catch {}
}

const goMessages = () => router.push({ path: '/messages', query: { to: String(userId.value) } })

const toggleFollow = async () => {
  if (!localStorage.getItem('token')) {
    router.push({ path: '/login', query: { redirect: route.fullPath } })
    return
  }
  followLoading.value = true
  try {
    const res = followStats.value.isFollowing
      ? await unfollowUserApi(userId.value)
      : await followUserApi(userId.value)
    followStats.value = {
      isFollowing: Boolean(res?.data?.isFollowing),
      followers: Number(res?.data?.followers ?? followStats.value.followers),
      following: Number(res?.data?.following ?? followStats.value.following)
    }
    ElMessage.success(followStats.value.isFollowing ? '已关注' : '已取消关注')
  } catch (e) {
    ElMessage.error(e?.response?.data?.msg || e?.msg || '操作失败')
  } finally {
    followLoading.value = false
  }
}

watch(userId, load)
onMounted(load)
</script>

<style scoped>
.my-home { display: flex; flex-direction: column; gap: 16px; }
.card { background: #fff; border: 1px solid #ebeef5; border-radius: 14px; padding: 20px; }
.profile-hero { display: flex; justify-content: space-between; gap: 20px; align-items: flex-start; }
.hero-left { display: flex; gap: 18px; align-items: flex-start; }
.avatar { background: linear-gradient(135deg, #409eff, #7c4dff); color: #fff; font-size: 30px; font-weight: 700; flex-shrink: 0; }
.name { margin: 0; font-size: 26px; color: #303133; }
.bio { margin: 8px 0 10px; color: #606266; line-height: 1.7; }
.tags { display: flex; flex-wrap: wrap; gap: 8px; min-height: 24px; }
.muted { color: #909399; font-size: 13px; }
.stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; padding: 16px 20px; }
.stat { text-align: center; }
.num { font-size: 24px; font-weight: 700; color: #303133; }
.label { margin-top: 4px; color: #909399; font-size: 13px; }
.share-list { display: flex; flex-direction: column; }
.share-row, .team-row { display: flex; justify-content: space-between; gap: 16px; padding: 14px 4px; border-bottom: 1px solid #f0f2f5; align-items: flex-start; }
.share-row { cursor: pointer; }
.share-row:hover .share-title span { color: #409eff; }
.share-title { display: flex; align-items: center; gap: 8px; font-size: 15px; color: #303133; font-weight: 500; }
.share-meta { margin-top: 6px; color: #909399; font-size: 13px; }
.share-stats { color: #909399; font-size: 13px; white-space: nowrap; }
.team-title { font-size: 15px; color: #303133; font-weight: 500; }
.folder-cards { display:grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 18px; }
.folder-card { cursor:pointer; }
.folder-cover { position:relative; height: 150px; border-radius: 14px; background: linear-gradient(160deg, #fff7ea 0%, #f3e2c7 100%); border: 1px solid #eadcc8; box-shadow: 0 8px 18px rgba(120,90,50,.10); overflow:hidden; }
.folder-cover::before { content:''; position:absolute; left:14px; top:14px; right:14px; bottom:14px; border:1px dashed rgba(160,120,70,.35); border-radius:10px; }
.folder-cover-inner { position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; padding:20px; text-align:center; }
.folder-cover-title { font-size:20px; font-weight:700; color:#6d4c2f; line-height:1.4; }
.folder-cover-count { margin-top:10px; font-size:13px; color:#8a6a4a; }
.folder-foot { display:flex; justify-content:space-between; align-items:center; gap:8px; padding:10px 4px 0; }
.folder-name { font-size:14px; color:#303133; font-weight:600; }
.like-btn { border:1px solid #f0d6d6; background:#fff; color:#e56a6a; border-radius:999px; padding:3px 10px; font-size:12px; cursor:pointer; }
.like-btn.liked { background:#fff1f1; border-color:#f3bcbc; }
@media (max-width: 800px) { .profile-hero { flex-direction: column; } .stats { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
</style>
