<template>
  <CommunityPage active="ticket-show">
    <div class="show-page" v-loading="loading">
      <section class="hero card">
        <div>
          <span class="badge">公开票根展</span>
          <h1>大家的票根与票夹</h1>
          <p>看看别人公开的体验票根，也给喜欢的票根和票夹点个赞。</p>
        </div>
      </section>

      <div class="layout">
        <main class="main">
          <div class="section-head">
            <h2>公开票根</h2>
            <span class="sub">共 {{ tickets.length }} 张</span>
          </div>
          <div class="ticket-grid">
            <div v-for="t in tickets" :key="t.id" class="ticket-grid-item">
              <TicketCard :ticket="t" :model-value="ticketElements(t)" @click="goTicket(t)" />
              <div class="ticket-bottom-bar">
                <span class="folder-name">📁 {{ t.folderName || '默认票夹' }} · {{ t.authorName || '用户' }}</span>
                <button class="like-btn" :class="{ liked: t.liked }" @click.stop="likeTicket(t)">❤ {{ t.likeCount || 0 }}</button>
              </div>
            </div>
          </div>
          <el-empty v-if="!loading && !tickets.length" description="还没有公开票根" />
        </main>

        <aside class="side">
          <div class="card side-card">
            <div class="side-head">
              <h3>票根点赞榜</h3>
              <div class="tabs">
                <span :class="{on: ticketRankTab==='total'}" @click="ticketRankTab='total'">总榜</span>
                <span :class="{on: ticketRankTab==='week'}" @click="ticketRankTab='week'">近一周</span>
              </div>
            </div>
            <div v-for="(t, i) in shownTicketRank" :key="t.id" class="rank-row" @click="goTicket(t)">
              <span class="rank-num" :class="{top:i<3}">{{ i+1 }}</span>
              <div class="rank-main">
                <div class="rank-title">{{ t.title }}</div>
                <div class="rank-meta">{{ t.authorName || '用户' }}</div>
              </div>
              <span class="rank-like">❤ {{ ticketRankTab==='week' ? (t.weekLikeCount||0) : (t.likeCount||0) }}</span>
            </div>
            <div v-if="!shownTicketRank.length" class="muted">暂无数据</div>
          </div>

          <div class="card side-card">
            <div class="side-head">
              <h3>票夹点赞榜</h3>
              <div class="tabs">
                <span :class="{on: folderRankTab==='total'}" @click="folderRankTab='total'">总榜</span>
                <span :class="{on: folderRankTab==='week'}" @click="folderRankTab='week'">近一周</span>
              </div>
            </div>
            <div v-for="(f, i) in shownFolderRank" :key="f.ownerId+'-'+f.name" class="rank-row">
              <span class="rank-num" :class="{top:i<3}">{{ i+1 }}</span>
              <div class="rank-main">
                <div class="rank-title">📁 {{ f.name }}</div>
                <div class="rank-meta">{{ f.ownerName || '用户' }}</div>
              </div>
              <button class="like-btn small" :class="{liked:f.liked}" @click="likeFolder(f)">❤ {{ folderRankTab==='week' ? (f.weekLikeCount||0) : (f.likeCount||0) }}</button>
            </div>
            <div v-if="!shownFolderRank.length" class="muted">暂无数据</div>
          </div>
        </aside>
      </div>
    </div>
  </CommunityPage>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import CommunityPage from '../components/CommunityPage.vue'
import TicketCard from '../components/TicketCard.vue'
import { getTicketShowFeedApi, toggleTicketLikeApi, toggleTicketFolderLikeApi } from '../api/ticket'

const router = useRouter()
const loading = ref(false)
const tickets = ref([])
const topTicketsTotal = ref([])
const topTicketsWeek = ref([])
const topFoldersTotal = ref([])
const topFoldersWeek = ref([])
const ticketRankTab = ref('total')
const folderRankTab = ref('total')

const shownTicketRank = computed(() => (ticketRankTab.value === 'week' ? topTicketsWeek.value : topTicketsTotal.value).slice(0, 10))
const shownFolderRank = computed(() => (folderRankTab.value === 'week' ? topFoldersWeek.value : topFoldersTotal.value).slice(0, 10))

const load = async () => {
  loading.value = true
  try {
    const res = await getTicketShowFeedApi()
    const d = res?.data || {}
    tickets.value = d.tickets || []
    topTicketsTotal.value = d.topTicketsTotal || []
    topTicketsWeek.value = d.topTicketsWeek || []
    topFoldersTotal.value = d.topFoldersTotal || []
    topFoldersWeek.value = d.topFoldersWeek || []
  } catch (e) {
    ElMessage.warning('票展加载失败')
  } finally {
    loading.value = false
  }
}

const ticketElements = (t) => {
  const els = t?.style?.elements
  return Array.isArray(els) && els.length ? els : null
}

const goTicket = (t) => router.push({ path: `/ticket/${t.id}`, query: { from: 'show' } })
const needLogin = () => {
  if (!localStorage.getItem('token')) { ElMessage.warning('请先登录后再点赞'); router.push('/login'); return true }
  return false
}
const likeTicket = async (t) => {
  if (needLogin()) return
  try {
    const res = await toggleTicketLikeApi(t.id)
    t.liked = !!res?.data?.liked
    t.likeCount = Number(res?.data?.likeCount || 0)
    const sync = (arr) => { const x = arr.find(i => i.id === t.id); if (x) { x.liked = t.liked; x.likeCount = t.likeCount } }
    sync(topTicketsTotal.value); sync(topTicketsWeek.value)
  } catch (e) { ElMessage.error(e?.msg || e?.response?.data?.msg || '点赞失败') }
}
const likeFolder = async (f) => {
  if (needLogin()) return
  try {
    const res = await toggleTicketFolderLikeApi({ ownerId: f.ownerId, folderName: f.name })
    f.liked = !!res?.data?.liked
    f.likeCount = Number(res?.data?.likeCount || 0)
  } catch (e) { ElMessage.error(e?.msg || e?.response?.data?.msg || '点赞失败') }
}

onMounted(load)
</script>

<style scoped>
.show-page { display: flex; flex-direction: column; gap: 18px; }
.card { background: #fff; border: 1px solid #ebeef5; border-radius: 14px; padding: 20px; }
.hero h1 { margin: 8px 0 6px; font-size: 28px; color: #303133; }
.hero p { margin: 0; color: #606266; }
.badge { display: inline-block; padding: 4px 10px; background: #ecf5ff; color: #409eff; border-radius: 999px; font-size: 12px; }
.layout { display: grid; grid-template-columns: minmax(0,1fr) 320px; gap: 20px; align-items: start; }
.section-head { display:flex; align-items:baseline; gap:10px; margin-bottom: 14px; }
.section-head h2 { margin:0; font-size:20px; color:#303133; }
.sub { color:#909399; font-size:13px; }
.ticket-grid { display:grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap: 18px; }
.ticket-grid-item { display:flex; flex-direction:column; gap:8px; }
.ticket-grid-item :deep(.ticket-card) { cursor:pointer; }
.ticket-bottom-bar { display:flex; justify-content:space-between; align-items:center; gap:10px; padding:0 4px; }
.folder-name { font-size:12px; color:#8a7a68; }
.like-btn { border:1px solid #f0d6d6; background:#fff; color:#e56a6a; border-radius:999px; padding:4px 10px; font-size:12px; cursor:pointer; }
.like-btn.liked { background:#fff1f1; border-color:#f3bcbc; }
.like-btn.small { padding:3px 8px; }
.side { display:flex; flex-direction:column; gap:16px; }
.side-head { display:flex; justify-content:space-between; align-items:center; gap:10px; margin-bottom:12px; }
.side-head h3 { margin:0; font-size:16px; color:#303133; }
.tabs { display:flex; gap:10px; font-size:13px; color:#909399; }
.tabs span { cursor:pointer; padding-bottom:2px; border-bottom:2px solid transparent; }
.tabs span.on { color:#409eff; border-bottom-color:#409eff; font-weight:600; }
.rank-row { display:flex; align-items:center; gap:10px; padding:10px 0; border-bottom:1px solid #f2f3f5; cursor:pointer; }
.rank-row:last-child { border-bottom:none; }
.rank-num { width:22px; height:22px; border-radius:6px; background:#f4f4f5; color:#909399; display:flex; align-items:center; justify-content:center; font-size:12px; font-weight:700; flex-shrink:0; }
.rank-num.top { background:#ecf5ff; color:#409eff; }
.rank-main { min-width:0; flex:1; }
.rank-title { font-size:14px; color:#303133; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.rank-meta { font-size:12px; color:#909399; margin-top:2px; }
.rank-like { font-size:12px; color:#e56a6a; white-space:nowrap; }
.muted { color:#909399; font-size:13px; padding:8px 0; }
.tpl-film { background:#fffaf5; }
.tpl-stub { border-style:dashed; background:#fff; }
.tpl-postcard { background:#f8fbff; border-color:#dbe9f7; }
@media (max-width: 960px) { .layout { grid-template-columns: 1fr; } }
@media (max-width: 700px) { .ticket-grid { grid-template-columns: 1fr; } }
</style>
