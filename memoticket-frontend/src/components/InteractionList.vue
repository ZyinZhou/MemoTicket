<template>
  <div class="interaction-list">
    <el-alert
      v-if="errorMessage"
      :title="errorMessage"
      type="warning"
      show-icon
      :closable="false"
      class="mb12"
    >
      <el-button link type="primary" @click="fetchList">重新加载</el-button>
    </el-alert>

    <div v-loading="loading" class="share-list">
      <div
        v-for="item in list"
        :key="type + '-' + item.id"
        class="share-row"
        @click="openShare(item)"
      >
        <div class="share-main">
          <div class="share-title">
            <el-tag size="small" :type="shareTypeTag(item.shareType)" class="type-tag">{{ shareTypeText(item.shareType) }}</el-tag>
            <span>{{ item.title || '未命名内容' }}</span>
          </div>
          <div class="meta">{{ item.interestName || '未分类' }} · {{ item.author?.nickname || item.authorName || '用户' }} · {{ formatTime(item.interactedAt || item.createdAt) }}</div>
        </div>
        <div class="share-stats">赞 {{ item.likeCount || 0 }} · 收藏 {{ item.favoriteCount || 0 }}</div>
      </div>
      <el-empty
        v-if="!loading && !errorMessage && !list.length"
        :description="type === 'favorited' ? '还没有收藏内容' : '还没有点赞过的分享'"
        :image-size="80"
      />
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { getMyFavoritedSharesApi, getMyLikedSharesApi } from '../api/social'

const props = defineProps({
  type: {
    type: String,
    required: true,
    validator: (v) => ['favorited', 'liked'].includes(v)
  }
})

const router = useRouter()
const list = ref([])
const loading = ref(false)
const errorMessage = ref('')

const normalize = (raw = {}) => ({
  id: raw.id ?? raw.shareId,
  shareType: Number(raw.shareType ?? raw.share_type ?? 0),
  title: raw.title || '',
  content: raw.content || '',
  interestName: raw.interestName ?? raw.interest_name ?? raw.interest?.name ?? '',
  author: raw.author || null,
  authorName: raw.authorName || '',
  likeCount: Number(raw.likeCount ?? raw.like_count ?? 0),
  favoriteCount: Number(raw.favoriteCount ?? raw.favorite_count ?? 0),
  createdAt: raw.createdAt || raw.created_at || '',
  interactedAt: raw.interactedAt || '',
  isDeleted: Boolean(raw.isDeleted ?? raw.is_deleted)
})

const fetchList = async () => {
  loading.value = true
  errorMessage.value = ''
  try {
    const api = props.type === 'favorited' ? getMyFavoritedSharesApi : getMyLikedSharesApi
    const res = await api({ page: 1, pageSize: 50 })
    const rows = res?.data?.list || res?.data || []
    list.value = (Array.isArray(rows) ? rows : [])
      .map(normalize)
      .filter((item) => item.id && !item.isDeleted)
  } catch (e) {
    errorMessage.value = e?.response?.data?.msg || e?.msg || '加载失败，请稍后重试'
    list.value = []
  } finally {
    loading.value = false
  }
}

const shareTypeText = (t) => ({ 1: '推荐', 2: '避雷' }[Number(t)] || '动态')
const shareTypeTag = (t) => ({ 1: 'success', 2: 'warning' }[Number(t)] || 'info')
const formatTime = (v) => (v ? String(v).replace('T', ' ').slice(0, 16) : '')

const openShare = (item) => {
  if (item.shareType === 1 || item.shareType === 2) {
    router.push({ path: '/recommendations', query: { highlight: item.id } })
  } else {
    router.push(`/share/${item.id}`)
  }
}

watch(() => props.type, fetchList)
onMounted(fetchList)
</script>

<style scoped>
.mb12 { margin-bottom: 12px; }
.share-list { display: flex; flex-direction: column; }
.share-row { display: flex; justify-content: space-between; gap: 16px; padding: 14px 4px; border-bottom: 1px solid #f0f2f5; align-items: flex-start; cursor: pointer; }
.share-row:hover .share-title span { color: #409eff; }
.share-title { display: flex; align-items: center; gap: 8px; font-size: 15px; color: #303133; font-weight: 500; }
.meta { margin-top: 6px; color: #909399; font-size: 13px; }
.share-stats { color: #909399; font-size: 13px; white-space: nowrap; }
</style>
