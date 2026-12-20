<template>
  <CommunityPage active="achievements">
    <div class="ach-page">
      <div class="page-head">
        <div>
          <router-link to="/profile" class="back-link">? ??????</router-link>
          <h1>????</h1>
          <p>???????????????????????</p>
        </div>
        <div class="head-meta" v-if="!loading && !errorMessage">
          <span class="count-pill">??? {{ unlockedCount }} / {{ list.length }}</span>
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
        <el-button link type="primary" @click="fetchList">????</el-button>
      </el-alert>

      <div v-if="loading" class="ach-grid">
        <div v-for="i in 4" :key="i" class="ach-card skeleton"><el-skeleton :rows="3" animated /></div>
      </div>

      <div v-else-if="!errorMessage && list.length === 0" class="empty-box">
        <el-empty description="??????" />
      </div>

      <div v-else class="ach-grid">
        <article
          v-for="item in list"
          :key="item.code"
          class="ach-card"
          :class="{ unlocked: item.unlocked, locked: !item.unlocked }"
        >
          <div class="ach-icon">{{ item.unlocked ? '??' : '??' }}</div>
          <div class="ach-main">
            <div class="ach-title-row">
              <h3>{{ item.name }}</h3>
              <span class="status" :class="item.unlocked ? 'ok' : 'no'">{{ item.unlocked ? '???' : '???' }}</span>
            </div>
            <p class="ach-desc">{{ item.description }}</p>
            <p class="ach-time">{{ item.unlocked ? ('?????' + formatTime(item.unlockedAt)) : '???????????' }}</p>
          </div>
        </article>
      </div>
    </div>
  </CommunityPage>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import CommunityPage from '../components/CommunityPage.vue'
import { getAchievementListApi } from '../api/achievement'

const list = ref([])
const loading = ref(false)
const errorMessage = ref('')

const unlockedCount = computed(() => list.value.filter((i) => i.unlocked).length)

const normalize = (raw) => {
  const arr = Array.isArray(raw) ? raw : (raw?.data ?? raw?.list ?? [])
  return (Array.isArray(arr) ? arr : []).map((it) => ({
    code: it.code || '',
    name: it.name || it.code || '??',
    description: it.description || '',
    unlocked: Boolean(it.unlocked),
    unlockedAt: it.unlockedAt ?? it.unlocked_at ?? null,
  }))
}

const formatTime = (val) => {
  if (!val) return '?'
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
    errorMessage.value = error?.response?.data?.msg || error?.message || '??????????????'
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
.status { padding: 3px 10px; border-radius: 999px; font-size: 12px; white-space: nowrap; }
.status.ok { color: #8a5a00; background: #f8e7b8; }
.status.no { color: #7a7268; background: #efe9e1; }
.ach-desc { margin: 10px 0 8px; color: #5f5348; line-height: 1.6; }
.ach-time { margin: 0; color: #8a7b6a; font-size: 13px; }
.empty-box { padding: 30px 0; background: #fffaf4; border: 1px dashed #eadfce; border-radius: 16px; }
@media (max-width: 640px) { .page-head { flex-direction: column; } .ach-title-row { flex-direction: column; align-items: flex-start; } }
</style>
