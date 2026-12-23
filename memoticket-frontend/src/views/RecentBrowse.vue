<template>
  <CommunityPage active="">
    <div class="page-wrap">
      <div class="page-head">
        <div>
          <h2>最近浏览</h2>
          <p>展示你最近在本设备浏览过的动态、推荐和避雷内容。</p>
        </div>
        <el-button v-if="list.length" @click="clearAll">清空记录</el-button>
      </div>

      <el-card>
        <div v-if="list.length" class="list">
          <div v-for="item in list" :key="item.type + '-' + item.id" class="row" @click="openItem(item)">
            <div class="main">
              <div class="title">
                <el-tag size="small" :type="typeTag(item)" class="tag">{{ typeText(item) }}</el-tag>
                <span>{{ item.title || '未命名内容' }}</span>
              </div>
              <div class="meta">{{ item.interestName || '未分类' }} · {{ formatTime(item.viewedAt) }}</div>
              <div v-if="item.summary" class="summary">{{ item.summary }}</div>
            </div>
            <span class="arrow">查看</span>
          </div>
        </div>
        <el-empty v-else description="暂无浏览记录" />
      </el-card>
    </div>
  </CommunityPage>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import CommunityPage from '../components/CommunityPage.vue'
import { clearBrowseHistory, getBrowseHistory } from '../utils/history'

const router = useRouter()
const list = ref(getBrowseHistory())

const typeText = (item) => {
  if (item.type === 'recommendation') return Number(item.shareType) === 2 ? '避雷' : '推荐'
  return '动态'
}
const typeTag = (item) => {
  if (item.type === 'recommendation') return Number(item.shareType) === 2 ? 'warning' : 'success'
  return 'info'
}
const formatTime = (v) => (v ? String(v).replace('T', ' ').slice(0, 16) : '')

const openItem = (item) => {
  if (item.type === 'recommendation') {
    router.push({ path: '/recommendations', query: { highlight: item.id } })
    return
  }
  router.push(`/share/${item.id}`)
}

const clearAll = async () => {
  try {
    await ElMessageBox.confirm('确定清空最近浏览记录吗？', '提示', { type: 'warning', confirmButtonText: '清空', cancelButtonText: '取消' })
    clearBrowseHistory()
    list.value = []
  } catch {}
}
</script>

<style scoped>
.page-wrap { max-width: 980px; margin: 0 auto; }
.page-head { display: flex; justify-content: space-between; gap: 16px; align-items: flex-start; margin-bottom: 16px; }
.page-head h2 { margin: 0; color: #303133; }
.page-head p { margin: 6px 0 0; color: #909399; font-size: 13px; }
.list { display: flex; flex-direction: column; }
.row { display: flex; justify-content: space-between; gap: 16px; padding: 14px 4px; border-bottom: 1px solid #f0f2f5; cursor: pointer; }
.row:last-child { border-bottom: none; }
.row:hover .title span { color: #409eff; }
.title { display: flex; align-items: center; gap: 8px; font-size: 15px; color: #303133; font-weight: 500; }
.meta { margin-top: 6px; color: #909399; font-size: 13px; }
.summary { margin-top: 8px; color: #606266; font-size: 13px; line-height: 1.7; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.arrow { color: #409eff; font-size: 13px; white-space: nowrap; }
</style>
