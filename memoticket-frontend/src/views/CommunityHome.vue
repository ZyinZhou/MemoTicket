<template>
  <CommunityPage active="home">
    <section class="hero">
      <div class="hero-copy">
        <span class="hero-badge">兴趣社区 · 体验分享</span>
        <h1>把每一次心动<br />写成一张票根</h1>
        <p class="hero-desc">
          看一场电影、走一段山路、打通一款游戏——把当时的感受留在这里，
          也看看和你口味相近的人，最近都在体验什么。
        </p>
        <div class="hero-actions">
          <el-button type="primary" size="large" round @click="goPublish">发布我的体验</el-button>
          <el-button size="large" round @click="goFeed">逛逛社区动态</el-button>
        </div>
        <p class="hero-hint">
          {{ formatNumber(stats.shareCount) }} 篇体验分享 · {{ formatNumber(stats.authorCount) }} 位分享者 ·
          {{ formatNumber(stats.commentCount) }} 条讨论
        </p>
      </div>

      <div class="hero-art" aria-hidden="true">
        <div class="ticket-stack">
          <div class="ticket-card back"></div>
          <div class="ticket-card mid"></div>
          <div class="ticket-card front">
            <div class="tc-top">
              <span>MEMOTICKET</span>
              <span>ADMIT ONE</span>
            </div>
            <div class="tc-title">《奥本海默》</div>
            <div class="tc-stars">★★★★★</div>
            <div class="tc-meta">2026.11.01 · 万达影城 IMAX</div>
            <div class="tc-rule"></div>
            <div class="tc-foot">
              <span>NO. 000128</span>
              <span>兴趣 · 科幻电影</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="block">
      <div class="block-head">
        <div>
          <h2>按兴趣逛一逛</h2>
          <p>先从你熟悉的领域开始，找到聊得来的同好</p>
        </div>
        <span class="block-link" @click="goFeed()">全部动态 →</span>
      </div>

      <div class="interest-grid">
        <button
          v-for="item in interests"
          :key="item.id"
          class="interest-card"
          :style="interestStyle(item)"
          @click="goFeed(item.id)"
        >
          <span class="ic-icon">{{ item.icon }}</span>
          <span class="ic-name">{{ item.name }}</span>
          <span class="ic-count">{{ formatNumber(item.postCount) }} 篇分享</span>
        </button>
      </div>
    </section>

    <section class="block">
      <div class="block-head">
        <div>
          <h2>大家正在分享</h2>
          <p>真实的体验记录，比评分更有参考价值</p>
        </div>
        <span class="block-link" @click="goFeed()">查看更多 →</span>
      </div>

      <div class="feed-layout">
        <div class="feed-main">
          <div class="sub-block">
            <div class="sub-head">
              <h3>最新动态</h3>
              <span class="sub-link" @click="goFeed()">更多</span>
            </div>
            <div class="share-list">
              <ShareCard v-for="item in shares" :key="'s-'+item.id" :share="item" @click="goDetail" />
              <el-empty v-if="!loading && !shares.length" description="还没有分享，来发布第一条吧" :image-size="90" />
            </div>
          </div>

          <div class="sub-block">
            <div class="sub-head">
              <h3>推荐</h3>
              <span class="sub-link" @click="router.push('/recommendations')">更多</span>
            </div>
            <div class="rec-list">
              <div v-for="item in recommendations" :key="'r-'+item.id" class="rec-card" @click="goDetail(item.id)">
                <div class="rec-top">
                  <el-tag size="small" type="success">推荐</el-tag>
                  <span class="rec-title">{{ item.title }}</span>
                </div>
                <p class="rec-content">{{ excerpt(item.content) }}</p>
                <div class="rec-meta">{{ item.author?.nickname || item.author?.username || '匿名用户' }} · 赞 {{ item.likeCount || 0 }}</div>
              </div>
              <el-empty v-if="!loading && !recommendations.length" description="暂无推荐内容" :image-size="70" />
            </div>
          </div>

          <div class="sub-block">
            <div class="sub-head">
              <h3>避雷</h3>
              <span class="sub-link" @click="router.push('/recommendations')">更多</span>
            </div>
            <div class="rec-list">
              <div v-for="item in avoids" :key="'a-'+item.id" class="rec-card" @click="goDetail(item.id)">
                <div class="rec-top">
                  <el-tag size="small" type="warning">避雷</el-tag>
                  <span class="rec-title">{{ item.title }}</span>
                </div>
                <p class="rec-content">{{ excerpt(item.content) }}</p>
                <div class="rec-meta">{{ item.author?.nickname || item.author?.username || '匿名用户' }} · 赞 {{ item.likeCount || 0 }}</div>
              </div>
              <el-empty v-if="!loading && !avoids.length" description="暂无避雷内容" :image-size="70" />
            </div>
          </div>
        </div>

        <aside class="side">
          <div class="side-card">
            <h3 class="side-title">本周热门话题</h3>
            <ul class="topic-list">
              <li v-for="(topic, index) in hotTopics" :key="topic.id" class="topic-item" @click="goFeed(topic.id)">
                <span class="topic-rank" :class="{ top: index < 3 }">{{ index + 1 }}</span>
                <span class="topic-name"># {{ topic.name }}</span>
                <span class="topic-heat">{{ formatNumber(topic.postCount) }}</span>
              </li>
            </ul>
          </div>

          <div class="side-card invite">
            <div class="invite-icon">🎟️</div>
            <h3>记录你的体验</h3>
            <p>一张票根、一段感受，就是一次值得被记住的经历。</p>
            <el-button type="primary" round @click="goPublish">去发布</el-button>
          </div>
        </aside>
      </div>
    </section>
  </CommunityPage>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import CommunityPage from '../components/CommunityPage.vue'
import ShareCard from '../components/ShareCard.vue'
import { getCommunityOverviewApi } from '../api/community'

const router = useRouter()
const loading = ref(false)

const stats = ref({ shareCount: 0, authorCount: 0, commentCount: 0 })
const interests = ref([])
const shares = ref([])
const recommendations = ref([])
const avoids = ref([])
const hotTopics = ref([])

const loadOverview = async () => {
  loading.value = true
  try {
    const res = await getCommunityOverviewApi()
    const data = res.data || {}
    stats.value = data.stats || stats.value
    interests.value = data.interests || []
    shares.value = (data.latestShares || []).slice(0, 6)
    recommendations.value = (data.recommendations || []).slice(0, 4)
    avoids.value = (data.avoids || []).slice(0, 4)
    hotTopics.value = (data.hotTopics || data.interests || []).slice(0, 6)
  } catch (e) {
    ElMessage.warning('社区内容加载失败，请稍后再试')
  } finally {
    loading.value = false
  }
}

const formatNumber = (value) => {
  const num = Number(value || 0)
  if (num >= 10000) return `${(num / 10000).toFixed(1)}w`
  return String(num)
}

const interestStyle = (item) => ({
  '--ic': item.color || '#409eff',
  '--ic-soft': item.softColor || '#ecf5ff'
})

const goFeed = (interestId) => {
  if (interestId) {
    router.push({ path: '/community/feed', query: { interestId: String(interestId) } })
    return
  }
  router.push('/community/feed')
}

const goPublish = () => router.push('/share/create')
const goDetail = (id) => router.push(`/share/${id}`)
const excerpt = (text) => {
  const t = String(text || '').trim()
  return t.length > 48 ? t.slice(0, 48) + '...' : t || '暂无内容'
}

onMounted(loadOverview)
</script>

<style scoped>
.hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 32px;
  padding: 38px 42px;
  background: #ffffff;
  border: 1px solid #ebeef5;
  border-radius: 16px;
  overflow: hidden;
}

.hero-copy { flex: 1; max-width: 560px; }

.hero-badge {
  display: inline-block;
  padding: 5px 12px;
  font-size: 13px;
  color: #409eff;
  background: #ecf5ff;
  border-radius: 14px;
}

.hero-copy h1 {
  margin: 16px 0 14px;
  font-size: 36px;
  line-height: 1.3;
  font-weight: 700;
  color: #1f2d3d;
  letter-spacing: 1px;
}

.hero-desc { margin: 0; font-size: 15px; line-height: 1.9; color: #606266; }

.hero-actions { display: flex; gap: 14px; margin-top: 28px; }

.hero-hint { margin: 18px 0 0; font-size: 13px; color: #909399; }

.hero-art {
  flex: 0 0 340px;
  display: flex;
  justify-content: center;
  padding: 10px 10px 0;
}

.ticket-stack { position: relative; width: 280px; height: 220px; }

.ticket-card {
  position: absolute;
  width: 250px;
  height: 168px;
  border-radius: 10px;
  border: 1px solid #d9ecff;
  background: #fff;
}

.ticket-card.back { top: 0; left: 30px; background: #f0f7ff; transform: rotate(6deg); }
.ticket-card.mid { top: 18px; left: 12px; background: #f7fbff; transform: rotate(-2deg); }

.ticket-card.front {
  top: 36px;
  left: 0;
  padding: 16px 18px;
  box-sizing: border-box;
  background: linear-gradient(160deg, #ffffff 0%, #f2f8ff 100%);
  box-shadow: 0 10px 28px rgba(64, 158, 255, 0.13);
}

.tc-top {
  display: flex;
  justify-content: space-between;
  font-size: 10px;
  font-weight: 700;
  color: #79bbff;
  letter-spacing: 1px;
}

.tc-title { margin-top: 16px; font-size: 19px; font-weight: 700; color: #303133; }
.tc-stars { margin-top: 6px; font-size: 14px; color: #f5b041; letter-spacing: 2px; }
.tc-meta { margin-top: 8px; font-size: 12px; color: #909399; }
.tc-rule { margin-top: 14px; border-top: 1px dashed #c6e2ff; }

.tc-foot {
  display: flex;
  justify-content: space-between;
  margin-top: 10px;
  font-size: 11px;
  color: #a0cfff;
}

.block { margin-top: 38px; }

.block-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 18px;
}

.block-head h2 { margin: 0; font-size: 22px; font-weight: 700; color: #303133; }
.block-head p { margin: 6px 0 0; font-size: 14px; color: #909399; }

.block-link { font-size: 14px; color: #409eff; cursor: pointer; white-space: nowrap; }
.block-link:hover { color: #66b1ff; }

.interest-grid { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 16px; }

.interest-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 22px 10px;
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 12px;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s, border-color 0.2s;
  font: inherit;
}

.interest-card:hover {
  transform: translateY(-3px);
  border-color: var(--ic);
  box-shadow: 0 6px 18px rgba(64, 158, 255, 0.1);
}

.ic-icon {
  width: 50px;
  height: 50px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  background: var(--ic-soft);
  border-radius: 14px;
}

.ic-name { margin-top: 6px; font-size: 15px; font-weight: 600; color: #303133; }
.ic-count { font-size: 12px; color: #a8abb2; }

.feed-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 24px;
  align-items: start;
}

.feed-main { display: flex; flex-direction: column; gap: 22px; min-width: 0; }
.sub-block { background: transparent; }
.sub-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 14px; }
.sub-head h3 { margin: 0; font-size: 18px; color: #303133; }
.sub-link { color: #409eff; font-size: 14px; cursor: pointer; }
.share-list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; min-width: 0; }
.rec-list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.rec-card { background: #fff; border: 1px solid #ebeef5; border-radius: 12px; padding: 16px; cursor: pointer; transition: box-shadow .2s, border-color .2s; }
.rec-card:hover { border-color: #d9ecff; box-shadow: 0 6px 16px rgba(64,158,255,.1); }
.rec-top { display: flex; align-items: center; gap: 8px; }
.rec-title { font-size: 15px; font-weight: 600; color: #303133; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.rec-content { margin: 10px 0 0; font-size: 13px; color: #606266; line-height: 1.7; min-height: 44px; }
.rec-meta { margin-top: 10px; font-size: 12px; color: #909399; }
.side { display: flex; flex-direction: column; gap: 18px; min-width: 0; }

.side-card { background: #fff; border: 1px solid #ebeef5; border-radius: 12px; padding: 20px; }
.side-title { margin: 0 0 14px; font-size: 16px; font-weight: 700; color: #303133; }

.topic-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 14px; }

.topic-item {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 14px;
  cursor: pointer;
}

.topic-rank {
  width: 20px;
  font-size: 14px;
  font-weight: 700;
  color: #c0c4cc;
  font-style: italic;
  flex-shrink: 0;
}
.topic-rank.top { color: #409eff; }

.topic-name { flex: 1; color: #303133; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.topic-item:hover .topic-name { color: #409eff; }
.topic-heat { font-size: 12px; color: #c0c4cc; flex-shrink: 0; }

.side-card.invite { text-align: center; padding: 28px 20px; background: linear-gradient(180deg, #f5faff 0%, #ffffff 100%); }
.invite-icon { font-size: 34px; line-height: 1; }
.side-card.invite h3 { margin: 12px 0 8px; font-size: 16px; color: #303133; }
.side-card.invite p { margin: 0 0 18px; font-size: 13px; line-height: 1.8; color: #909399; }

@media (max-width: 1100px) {
  .feed-layout { grid-template-columns: 1fr; }
  .side { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 900px) {
  .hero { flex-direction: column; align-items: flex-start; padding: 28px 22px; }
  .hero-art { align-self: center; flex: none; }
  .interest-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
@media (max-width: 700px) {
  .share-list, .rec-list { grid-template-columns: 1fr; }
  .side { grid-template-columns: 1fr; }
  .hero-copy h1 { font-size: 30px; }
}
@media (max-width: 520px) {
  .interest-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .hero-art { display: none; }
  .hero-actions { flex-direction: column; align-items: stretch; }
}
</style>
