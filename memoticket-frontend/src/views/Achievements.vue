<template>
  <CommunityPage active="achievements">
    <div class="ach-page">
      <div class="page-head">
        <div>
          <router-link to="/profile" class="back-link">← 返回个人主页</router-link>
          <h1>我的成就</h1>
          <p>记录你在 MemoTicket 社区中解锁的每一个里程碑，完成对应业务动作后会自动点亮。</p>
        </div>
        <div class="head-meta" v-if="!loading && !errorMessage">
          <span class="count-pill">已解锁 {{ unlockedCount }} / {{ list.length }}</span>
        </div>
      </div>

      <el-alert
        v-if="errorMessage"
        type="warning"
        :closable="false"
        show-icon
        :title="errorMessage"
        class="load-error"
      >
        <el-button link type="primary" @click="fetchList">重新加载</el-button>
      </el-alert>

      <div v-if="loading" class="ach-grid">
        <div v-for="i in 4" :key="i" class="ach-card skeleton"><el-skeleton :rows="3" animated /></div>
      </div>

      <div v-else-if="!errorMessage && list.length === 0" class="empty-box">
        <el-empty description="暂无成就数据" />
      </div>

      <div v-else class="ach-grid">
        <article
          v-for="item in list"
          :key="item.code"
          class="ach-card"
          :class="{ unlocked: item.unlocked, locked: !item.unlocked }"
        >
          <div class="ach-icon">{{ item.unlocked ? '🏆' : '🔒' }}</div>
          <div class="ach-main">
            <div class="ach-title-row">
              <h3>{{ item.name }}</h3>
              <span class="status" :class="item.unlocked ? 'ok' : 'no'">{{ item.unlocked ? '已解锁' : '未解锁' }}</span>
            </div>
            <p class="ach-desc">{{ item.description }}</p>
            <div class="ach-progress">
              <div class="progress-row">
                <span>进度</span>
                <span class="progress-num">{{ item.progress.current }} / {{ item.progress.target }}</span>
              </div>
              <el-progress :percentage="item.progress.percent" :stroke-width="8" :show-text="false" />
            </div>
            <p class="ach-time">{{ item.unlocked ? ('解锁时间：' + formatTime(item.unlockedAt)) : '完成对应动作后自动解锁' }}</p>
          </div>
        </article>
      </div>
    </div>
  </CommunityPage>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import CommunityPage from '../components/CommunityPage.vue'
import { getAchievementListApi } from '../api/achievement'

const list = ref([])
const loading = ref(false)
const errorMessage = ref('')

const unlockedCount = computed(() => list.value.filter((i) => i.unlocked).length)

const normalizeProgress = (it) => {
  const p = it.progress || {}
  const targetRaw = p.target ?? p.total ?? it.progressTarget ?? it.target ?? it.goal ?? 1
  const currentRaw = p.current ?? p.value ?? it.progressCurrent ?? it.current ?? 0
  const target = Math.max(1, Number(targetRaw) || 1)
  const current = Math.min(target, Math.max(0, Number(currentRaw) || 0))
  const percentRaw = p.percent ?? it.progressPercent
  const percent = Math.min(100, Math.max(0, Number.isFinite(Number(percentRaw)) ? Number(percentRaw) : Math.round((current / target) * 100)))
  return { current, target, percent }
}

const normalize = (raw) => {
  const arr = Array.isArray(raw) ? raw : (raw?.data ?? raw?.list ?? [])
  return (Array.isArray(arr) ? arr : []).map((it) => ({
    code: it.code || '',
    name: it.name || it.code || '未命名成就',
    description: it.description || '',
    unlocked: Boolean(it.unlocked),
    unlockedAt: it.unlockedAt ?? it.unlocked_at ?? null,
    progress: normalizeProgress(it),
  }))
}

const formatTime = (val) => {
  if (!val) return '-'
  const d = new Date(String(val).replace(' ', 'T'))
  if (Number.isNaN(d.getTime())) return String(val)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

const fetchList = async () => {
  loading.value = true
  errorMessage.value = ''
  try {
    const res = await getAchievementListApi()
    list.value = normalize(res?.data ?? res)
  } catch (error) {
    errorMessage.value = error?.response?.data?.msg || error?.message || '加载成就失败，请稍后重试'
    list.value = []
  } finally {
    loading.value = false
  }
}

onMounted(fetchList)
</script>

<style scoped>
.ach-page { max-width: 980px; margin: 0 auto; }
.page-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; margin-bottom: 18px; }
.back-link { display: inline-block; margin-bottom: 8px; color: #7b6a58; text-decoration: none; font-size: 14px; }
.page-head h1 { margin: 0; font-size: 30px; color: #3e2f22; }
.page-head p { margin: 8px 0 0; color: #7a6a5a; }
.count-pill { display: inline-block; padding: 8px 14px; border-radius: 999px; background: #f6efe7; color: #8a5a2b; font-weight: 600; }
.load-error { margin-bottom: 16px; }
.ach-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; }
.ach-card { display: flex; gap: 14px; padding: 18px; border-radius: 16px; border: 1px solid #eadfce; background: #fffaf4; min-height: 112px; }
.ach-card.unlocked { border-color: #e7c98f; background: linear-gradient(180deg, #fffaf0 0%, #fff6e3 100%); box-shadow: 0 6px 18px rgba(160, 110, 40, 0.08); }
.ach-card.locked { opacity: 0.88; }
.ach-icon { width: 46px; height: 46px; border-radius: 14px; display: flex; align-items: center; justify-content: center; font-size: 24px; background: #f3e8d8; flex-shrink: 0; }
.ach-card.unlocked .ach-icon { background: #f7e1a8; }
.ach-main { min-width: 0; flex: 1; }
.ach-title-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.ach-title-row h3 { margin: 0; font-size: 18px; color: #3d2f23; }
.status { padding: 2px 8px; border-radius: 999px; font-size: 12px; }
.status.ok { background: #e8f5e9; color: #2e7d32; }
.status.no { background: #f5f5f5; color: #999; }
.ach-desc { margin: 8px 0 4px; font-size: 14px; color: #6b5a4a; }
.ach-progress { margin: 10px 0 6px; }
.progress-row { display: flex; justify-content: space-between; font-size: 12px; color: #8a7a6a; margin-bottom: 6px; }
.progress-num { color: #6b5a4a; font-weight: 600; }
.ach-time { margin: 0; font-size: 12px; color: #9a8a7a; }
.empty-box { padding: 40px 0; }
.skeleton { pointer-events: none; }
</style>
