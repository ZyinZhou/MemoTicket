<template>
  <CommunityPage active="">
    <div class="search-page">
      <div class="page-head">
        <div>
          <h1>搜索</h1>
          <p>搜索动态、推荐和避雷内容。</p>
        </div>
      </div>

      <div class="search-bar">
        <el-input v-model="keywordInput" placeholder="输入关键词搜索动态/推荐/避雷" clearable @keyup.enter="doSearch" />
        <el-button type="primary" @click="doSearch">搜索</el-button>
      </div>

      <el-tabs v-model="tab" @tab-change="handleTab">
        <el-tab-pane label="全部" name="all" />
        <el-tab-pane label="动态" name="feed" />
        <el-tab-pane label="推荐" name="recommend" />
        <el-tab-pane label="避雷" name="avoid" />
      </el-tabs>

      <el-alert v-if="error" :title="error" type="warning" show-icon :closable="false" class="mb16" />

      <div v-loading="loading" class="result-list">
        <div v-for="item in visibleList" :key="item._key" class="result-card" @click="openItem(item)">
          <div class="row1">
            <el-tag size="small" :type="typeTag(item)">{{ typeText(item) }}</el-tag>
            <h3 class="title">{{ item.title || '未命名内容' }}</h3>
          </div>
          <p class="content">{{ item.content || '暂无内容' }}</p>
          <div class="meta">
            <span v-if="item.interestName"># {{ item.interestName }}</span>
            <span>{{ item.author?.nickname || item.author?.username || '匿名用户' }}</span>
            <span>{{ formatTime(item.createTime || item.createdAt) }}</span>
            <span>赞 {{ item.likeCount || 0 }}</span>
            <span>评论 {{ item.commentCount || 0 }}</span>
          </div>
        </div>
        <el-empty v-if="!loading && !visibleList.length" :description="keyword ? '没有找到相关内容' : '输入关键词后开始搜索'" />
      </div>
    </div>
  </CommunityPage>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import CommunityPage from '../components/CommunityPage.vue'
import { getFeedListApi } from '../api/community'

const route = useRoute()
const router = useRouter()
const keywordInput = ref(String(route.query.q || ''))
const keyword = ref(String(route.query.q || ''))
const tab = ref(String(route.query.type || 'all'))
const loading = ref(false)
const error = ref('')
const list = ref([])

const normalize = (r) => ({
  id: r.id ?? r.shareId,
  shareType: Number(r.shareType ?? r.share_type ?? 0),
  title: r.title ?? '',
  content: r.content ?? '',
  interestName: r.interestName ?? r.interest?.name ?? '',
  author: r.author || { nickname: r.authorName },
  createTime: r.createTime || r.create_time || r.createdAt || '',
  likeCount: r.likeCount ?? 0,
  commentCount: r.commentCount ?? 0,
})

const fetchList = async () => {
  if (!keyword.value.trim()) { list.value = []; return }
  loading.value = true
  error.value = ''
  try {
    const shareType = tab.value === 'feed' ? 0 : tab.value === 'recommend' ? 1 : tab.value === 'avoid' ? 2 : undefined
    const res = await getFeedListApi({ keyword: keyword.value.trim(), shareType, page: 1, pageSize: 50, sort: 'latest' })
    const rows = res?.data?.list || []
    list.value = rows.map(normalize).map((x) => ({ ...x, _key: `${x.shareType}-${x.id}` }))
  } catch (e) {
    error.value = e?.response?.data?.msg || e?.message || '搜索失败，请稍后重试'
    list.value = []
  } finally {
    loading.value = false
  }
}

const visibleList = computed(() => {
  if (tab.value === 'all') return list.value
  if (tab.value === 'feed') return list.value.filter((x) => x.shareType === 0)
  if (tab.value === 'recommend') return list.value.filter((x) => x.shareType === 1)
  if (tab.value === 'avoid') return list.value.filter((x) => x.shareType === 2)
  return list.value
})

const typeText = (item) => ({ 1: '推荐', 2: '避雷' }[item.shareType] || '动态')
const typeTag = (item) => ({ 1: 'success', 2: 'warning' }[item.shareType] || 'info')
const formatTime = (v) => (v ? String(v).replace('T', ' ').slice(0, 16) : '')

const doSearch = () => {
  keyword.value = keywordInput.value.trim()
  router.replace({ path: '/search', query: { q: keyword.value || undefined, type: tab.value !== 'all' ? tab.value : undefined } })
}

const handleTab = () => {
  router.replace({ path: '/search', query: { q: keyword.value || undefined, type: tab.value !== 'all' ? tab.value : undefined } })
}

const openItem = (item) => {
  if (item.shareType === 1 || item.shareType === 2) {
    router.push({ path: '/recommendations', query: { highlight: item.id } })
  } else {
    router.push(`/share/${item.id}`)
  }
}

watch(() => route.query, () => {
  keyword.value = String(route.query.q || '')
  keywordInput.value = keyword.value
  tab.value = String(route.query.type || 'all')
  fetchList()
})

onMounted(fetchList)
</script>

<style scoped>
.search-page { max-width: 980px; margin: 0 auto; }
.page-head h1 { margin: 0; color: #303133; font-size: 28px; }
.page-head p { margin: 8px 0 0; color: #909399; }
.search-bar { display: flex; gap: 12px; margin: 20px 0 10px; }
.mb16 { margin-bottom: 16px; }
.result-list { display: flex; flex-direction: column; gap: 14px; min-height: 120px; }
.result-card { background: #fff; border: 1px solid #ebeef5; border-radius: 12px; padding: 18px; cursor: pointer; }
.result-card:hover { border-color: #c6e2ff; box-shadow: 0 4px 14px rgba(64,158,255,0.08); }
.row1 { display: flex; align-items: center; gap: 10px; }
.title { margin: 0; font-size: 18px; color: #303133; }
.content { margin: 10px 0 0; color: #606266; line-height: 1.75; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.meta { margin-top: 12px; display: flex; flex-wrap: wrap; gap: 14px; color: #909399; font-size: 13px; }
</style>
