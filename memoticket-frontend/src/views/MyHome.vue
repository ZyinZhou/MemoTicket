<template>
  <CommunityPage active="">
    <div class="my-home" v-loading="loading">
      <section class="profile-hero card">
        <div class="hero-left">
          <el-avatar :size="84" :src="avatarImage || undefined" class="avatar">{{ avatar }}</el-avatar>
          <div class="identity">
            <h1 class="name">{{ profile.nickname || profile.username || '我的主页' }}</h1>
            <p class="bio">{{ profile.bio || '这个人还没有填写个人简介。' }}</p>
            <div class="tags">
              <el-tag v-for="tag in profile.interests" :key="tag.id" size="small" effect="plain" class="tag">{{ tag.name }}</el-tag>
              <span v-if="!profile.interests.length" class="muted">暂无兴趣标签</span>
            </div>
          </div>
        </div>
        <div class="hero-actions">
          <el-button @click="$router.push('/messages')">消息</el-button>
          <el-button @click="$router.push('/profile')">编辑个人资料</el-button>
        </div>
      </section>

      <section class="stats card">
        <div class="stat"><div class="num">{{ stats.followers }}</div><div class="label">粉丝</div></div>
        <div class="stat"><div class="num">{{ stats.following }}</div><div class="label">关注</div></div>
        <div class="stat"><div class="num">{{ stats.posts }}</div><div class="label">动态/分享</div></div>
        <div class="stat"><div class="num">{{ achievements.length }}</div><div class="label">已解锁成就</div></div>
      </section>

      <section class="card">
        <div class="section-head">
          <h2>我的成就</h2>
          <router-link class="link" to="/achievements">查看全部</router-link>
        </div>
        <div class="achievements">
          <div v-for="a in achievements.slice(0, 8)" :key="a.id" class="ach-item" :class="{ unlocked: a.unlocked || a.isUnlocked }">
            <div class="ach-icon">{{ a.icon || '🏅' }}</div>
            <div class="ach-name">{{ a.name || a.achievementName }}</div>
            <div class="ach-state">{{ (a.unlocked || a.isUnlocked) ? '已解锁' : '未解锁' }}</div>
          </div>
          <el-empty v-if="!achievements.length" description="暂无成就数据" :image-size="80" />
        </div>
      </section>

      <section class="card">
        <el-tabs v-model="activeTab">
          <el-tab-pane label="发表的动态/推荐/避雷" name="shares">
            <div class="share-list">
              <div v-for="s in myShares" :key="s.id" class="share-row" @click="goShare(s)">
                <div class="share-main">
                  <div class="share-title">
                    <el-tag size="small" :type="shareTypeTag(s.shareType)" class="type-tag">{{ shareTypeText(s.shareType) }}</el-tag>
                    <span>{{ s.title }}</span>
                  </div>
                  <div class="share-meta">{{ s.interestName || '未分类' }} · {{ formatTime(s.createdAt) }}</div>
                </div>
                <div class="share-stats">赞 {{ s.likeCount || 0 }} · 评 {{ s.commentCount || 0 }}</div>
              </div>
              <el-empty v-if="!myShares.length" description="还没有发布内容" :image-size="80" />
            </div>
          </el-tab-pane>

          <el-tab-pane label="发起的组队活动" name="teams">
            <div class="team-list">
              <div v-for="t in myTeams" :key="t.id" class="team-row">
                <div>
                  <div class="team-title">{{ t.title }}</div>
                  <div class="share-meta">{{ t.interestName || '未分类' }} · {{ t.location || '地点待定' }} · {{ formatTime(t.eventStartTime) }}</div>
                </div>
                <el-tag size="small" :type="teamStatusType(t.status)">{{ teamStatusText(t.status) }}</el-tag>
              </div>
              <el-empty v-if="!myTeams.length" description="还没有发起组队活动" :image-size="80" />
            </div>
          </el-tab-pane>

          <el-tab-pane label="我的票夹" name="tickets">
            <div class="folder-toolbar">
              <span class="muted">票夹可设为公开或私密，私密票夹会显示小锁。</span>
              <el-button type="primary" plain size="small" @click="createFolder">新建票夹</el-button>
            </div>
            <div class="folder-cards">
              <div v-for="folder in allFolders" :key="folder.name" class="folder-card" @click="openFolder(folder.name)">
                <div class="folder-cover">
                  <div class="folder-cover-inner">
                    <div class="folder-cover-title">{{ folder.name }}</div>
                    <div class="folder-cover-count">{{ folder.ticketCount || 0 }} 张票根</div>
                  </div>
                  <span v-if="!folder.isPublic" class="folder-lock" title="私密票夹">🔒</span>
                </div>
                <div class="folder-foot">
                  <span class="folder-name">{{ folder.name }}</span>
                  <span class="folder-meta">{{ folder.isPublic ? '公开' : '私密' }}</span>
                </div>
              </div>
            </div>
            <el-empty v-if="!allFolders.length" description="还没有票夹，先创建一个吧" :image-size="90" />
          </el-tab-pane>

          <el-tab-pane label="我的收藏" name="favorites">
            <InteractionList :key="activeTab + '-favorites'" type="favorited" />
          </el-tab-pane>

          <el-tab-pane label="我点赞过的" name="likes">
            <InteractionList :key="activeTab + '-likes'" type="liked" />
          </el-tab-pane>
        </el-tabs>
      </section>
    </div>
  </CommunityPage>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import CommunityPage from '../components/CommunityPage.vue'
import InteractionList from '../components/InteractionList.vue'
import { getUserInfoApi } from '../api/user'
import { getFollowStatsApi } from '../api/social'
import { getMySharesApi } from '../api/community'
import { getTeamActivitiesApi } from '../api/team'
import { getAchievementListApi } from '../api/achievement'
import { getTicketListApi, getTicketFoldersApi, createTicketFolderApi } from '../api/ticket'
import { getInterestListApi } from '../api/interest'
import { avatarText as getAvatarText, avatarUrl as getAvatarUrl, setCachedProfile } from '../utils/user'

const router = useRouter()
const loading = ref(false)
const interests = ref([])
const activeTab = ref('shares')
const profile = ref({ username: '', nickname: '', bio: '', interests: [] })
const myShares = ref([])
const myTeams = ref([])
const myTickets = ref([])
const ticketFolders = ref([])
const achievements = ref([])
const stats = ref({ followers: 0, following: 0, posts: 0 })

const allFolders = computed(() => {
  const map = new Map()
  for (const f of ticketFolders.value) {
    map.set(f.name, { name: f.name, isPublic: !!f.isPublic, ticketCount: Number(f.ticketCount || 0) })
  }
  for (const t of myTickets.value) {
    const name = t.folderName || '默认票夹'
    if (!map.has(name)) map.set(name, { name, isPublic: !!t.isPublic, ticketCount: 0 })
  }
  return Array.from(map.values()).sort((a,b) => (a.name==='默认票夹'?-1:0) - (b.name==='默认票夹'?-1:0) || a.name.localeCompare(b.name,'zh-Hans-CN'))
})

const avatar = computed(() => {
  const n = profile.value.nickname || profile.value.username || ''
  return n ? n.slice(0, 1) : getAvatarText()
})
const avatarImage = computed(() => profile.value.avatar || getAvatarUrl())

const normalizeShare = (r) => ({
  id: r.id ?? r.shareId,
  title: r.title ?? '',
  content: r.content ?? '',
  shareType: r.shareType ?? r.share_type ?? 0,
  interestName: r.interestName ?? r.interest_name ?? '',
  createdAt: r.createdAt ?? r.createTime ?? r.create_time ?? '',
  likeCount: r.likeCount ?? 0,
  commentCount: r.commentCount ?? 0
})

const load = async () => {
  loading.value = true
  const uid = Number(localStorage.getItem('user_id') || 0)
  try {
    const p = await getUserInfoApi()
    const d = p?.data || {}
    profile.value = {
      username: d.username || '',
      nickname: d.nickname || '',
      bio: d.bio || '',
      avatar: d.avatar || d.avatar_url || '',
      interests: Array.isArray(d.interests) ? d.interests : []
    }
    setCachedProfile(profile.value)
  } catch {}

  try {
    const res = await getMySharesApi({ page: 1, pageSize: 20 })
    const rows = res?.data?.list || res?.data || []
    myShares.value = rows.map(normalizeShare)
  } catch { myShares.value = [] }

  try {
    const res = await getTeamActivitiesApi()
    const rows = res?.data?.list || res?.data || []
    myTeams.value = (Array.isArray(rows) ? rows : []).filter((t) => Number(t.creatorId ?? t.creator_id) === uid).slice(0, 20)
  } catch { myTeams.value = [] }

  try {
    const res = await getAchievementListApi()
    const rows = res?.data?.data || res?.data || []
    achievements.value = Array.isArray(rows) ? rows : []
  } catch { achievements.value = [] }

  try {
    const [t, f] = await Promise.all([getTicketListApi(), getTicketFoldersApi()])
    const rows = t?.data || []
    myTickets.value = Array.isArray(rows) ? rows : []
    ticketFolders.value = f?.data || []
  } catch { myTickets.value = []; ticketFolders.value = [] }

  stats.value.posts = myShares.value.length
  try {
    const fs = await getFollowStatsApi(uid)
    stats.value.followers = Number(fs?.data?.followers || 0)
    stats.value.following = Number(fs?.data?.following || 0)
  } catch {
    stats.value.followers = 0
    stats.value.following = 0
  }
  loading.value = false
}

const shareTypeText = (t) => ({ 1: '推荐', 2: '避雷' }[Number(t)] || '动态')
const shareTypeTag = (t) => ({ 1: 'success', 2: 'warning' }[Number(t)] || 'info')
const teamStatusText = (s) => ({ 1: '招募中', 2: '已结束', 3: '已取消' }[Number(s)] || '未知')
const teamStatusType = (s) => ({ 1: 'success', 2: 'info', 3: 'danger' }[Number(s)] || 'info')
const formatTime = (v) => (v ? String(v).replace('T', ' ').slice(0, 16) : '')
const openFolder = (name) => router.push({ path: '/tickets', query: { folder: name } })
const createFolder = async () => {
  try {
    const { value: nameVal } = await ElMessageBox.prompt('请输入新票夹名称', '新建票夹', { confirmButtonText: '下一步', cancelButtonText: '取消', inputPattern: /\S+/, inputErrorMessage: '票夹名称不能为空' })
    const name = String(nameVal || '').trim()
    const isPublic = await ElMessageBox.confirm('请选择票夹可见性（创建时可设置）', '票夹可见性', {
      confirmButtonText: '公开', cancelButtonText: '私密', type: 'info'
    })
    let interestId = null
    if (interests.value.length) {
      const options = interests.value.map(i => `${i.id}:${i.name}`).join('\n')
      const { value: iv } = await ElMessageBox.prompt('可选：输入关联兴趣ID（留空则不关联）\n' + options, '关联兴趣', {
        confirmButtonText: '创建', cancelButtonText: '跳过并创建', inputPlaceholder: '例如 1', distinguishCancelAndClose: true
      }).catch((e) => { if (e === 'cancel' || e === 'close') return { value: '' }; throw e })
      const raw = String(iv || '').trim()
      if (raw) interestId = Number(raw)
    }
    await createTicketFolderApi({ folderName: name, isPublic, interestId })
    ElMessage.success('票夹已创建')
    const f = await getTicketFoldersApi(); ticketFolders.value = f?.data || []
  } catch (e) { if (e !== 'cancel' && e !== 'close') ElMessage.error(e?.msg || e?.response?.data?.msg || '创建失败') }
}

const goShare = (s) => {
  if (Number(s.shareType) === 1 || Number(s.shareType) === 2) {
    router.push({ path: '/recommendations', query: { highlight: s.id } })
  } else {
    router.push(`/share/${s.id}`)
  }
}

onMounted(async () => {
  try { const ir = await getInterestListApi(); interests.value = Array.isArray(ir?.data) ? ir.data : (Array.isArray(ir) ? ir : []) } catch { interests.value = [] }
  await load()
})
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
.section-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; }
.section-head h2 { margin: 0; font-size: 18px; color: #303133; }
.link { color: #409eff; text-decoration: none; font-size: 14px; }
.achievements { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
.ach-item { border: 1px solid #ebeef5; border-radius: 10px; padding: 14px; text-align: center; background: #fafafa; opacity: 0.75; }
.ach-item.unlocked { background: #f0f9eb; border-color: #d1edc4; opacity: 1; }
.ach-icon { font-size: 24px; }
.ach-name { margin-top: 8px; font-size: 14px; color: #303133; font-weight: 600; }
.ach-state { margin-top: 4px; font-size: 12px; color: #909399; }
.share-list, .team-list { display: flex; flex-direction: column; }
.share-row, .team-row { display: flex; justify-content: space-between; gap: 16px; padding: 14px 4px; border-bottom: 1px solid #f0f2f5; align-items: flex-start; }
.share-row { cursor: pointer; }
.share-row:hover .share-title span { color: #409eff; }
.team-row.clickable { cursor: pointer; }
.share-title { display: flex; align-items: center; gap: 8px; font-size: 15px; color: #303133; font-weight: 500; }
.share-meta { margin-top: 6px; color: #909399; font-size: 13px; }
.share-stats { color: #909399; font-size: 13px; white-space: nowrap; }
.team-title { font-size: 15px; color: #303133; font-weight: 500; }
.folder-toolbar { display:flex; justify-content:space-between; align-items:center; gap:12px; margin-bottom:14px; }
.folder-cards { display:grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 18px; }
.folder-card { cursor:pointer; }
.folder-cover { position:relative; height: 150px; border-radius: 14px; background: linear-gradient(160deg, #fff7ea 0%, #f3e2c7 100%); border: 1px solid #eadcc8; box-shadow: 0 8px 18px rgba(120,90,50,.10); overflow:hidden; }
.folder-cover::before { content:''; position:absolute; left:14px; top:14px; right:14px; bottom:14px; border:1px dashed rgba(160,120,70,.35); border-radius:10px; }
.folder-cover-inner { position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; padding:20px; text-align:center; }
.folder-cover-title { font-size:20px; font-weight:700; color:#6d4c2f; line-height:1.4; }
.folder-cover-count { margin-top:10px; font-size:13px; color:#8a6a4a; }
.folder-lock { position:absolute; right:12px; bottom:10px; font-size:18px; filter: grayscale(1); opacity:.85; }
.folder-foot { display:flex; justify-content:space-between; align-items:center; gap:8px; padding:10px 4px 0; }
.folder-name { font-size:14px; color:#303133; font-weight:600; }
.folder-meta { font-size:12px; color:#909399; }
@media (max-width: 800px) {
  .profile-hero { flex-direction: column; }
  .stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .achievements { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
</style>
