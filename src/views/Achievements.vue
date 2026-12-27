<template>
    <CommunityPage active="achievements">
        <div class="page-head">
            <div class="page-head-main">
                <router-link to="/profile" class="back-link">← 返回个人主页</router-link>
                <h1>我的成就</h1>
                <p>每一次记录和分享，都会在这里留下一枚徽章。</p>
            </div>
            <el-button :loading="loading || refreshing" @click="refreshAchievements">
                {{ refreshing ? '刷新中…' : '刷新' }}
            </el-button>
        </div>

        <!-- 加载状态 -->
        <template v-if="loading && !loaded">
            <div class="skeleton-summary">
                <el-skeleton :rows="3" animated />
            </div>
            <div class="achievement-grid">
                <div v-for="index in 6" :key="index" class="skeleton-card">
                    <el-skeleton :rows="4" animated />
                </div>
            </div>
        </template>

        <!-- 错误状态（首次加载失败） -->
        <div v-else-if="errorMessage && !achievements.length" class="state-box">
            <el-empty :description="errorMessage" :image-size="110">
                <el-button type="primary" :loading="loading || refreshing" @click="refreshAchievements">
                    重新加载
                </el-button>
            </el-empty>
        </div>

        <!-- 空数据 -->
        <div v-else-if="!achievements.length" class="state-box">
            <el-empty description="还没有成就数据，去记录一次体验开启你的第一枚徽章吧" :image-size="110">
                <el-button type="primary" @click="router.push('/share/create')">去发布分享</el-button>
                <el-button @click="router.push('/tickets')">看看我的票夹</el-button>
            </el-empty>
        </div>

        <template v-else>
            <!-- 刷新失败时保留旧数据，并给出可重试的提示 -->
            <el-alert
                v-if="errorMessage"
                class="refresh-error"
                type="warning"
                show-icon
                :closable="false"
                :title="errorMessage"
            >
                <el-button link type="primary" :loading="refreshing" @click="refreshAchievements">
                    重试
                </el-button>
            </el-alert>

            <!-- 进度概览 -->
            <section class="summary-card">
                <div class="summary-left">
                    <div class="summary-eyebrow">ACHIEVEMENTS</div>
                    <h2>成就进度</h2>
                    <div class="summary-count">
                        <strong>{{ stats.unlocked }}</strong>
                        <span>/ {{ stats.total }}</span>
                    </div>
                    <div class="summary-sub">
                        已解锁成就 · 完成度 {{ stats.completionRate }}% · 已获得 {{ stats.points }} 积分
                    </div>
                    <el-progress
                        :percentage="stats.completionRate"
                        :stroke-width="10"
                        :show-text="false"
                        color="#7fd3ff"
                    />
                </div>
                <div class="summary-right">
                    <div class="summary-metric">
                        <strong>{{ stats.unlocked }}</strong>
                        <span>已解锁</span>
                    </div>
                    <div class="summary-metric">
                        <strong>{{ stats.locked }}</strong>
                        <span>待解锁</span>
                    </div>
                    <div class="summary-metric">
                        <strong>{{ stats.points }}</strong>
                        <span>已获积分</span>
                    </div>
                </div>
            </section>

            <!-- 筛选 -->
            <div class="filter-bar">
                <div class="filter-tabs">
                    <button
                        v-for="tab in tabs"
                        :key="tab.value"
                        type="button"
                        class="filter-tab"
                        :class="{ active: filter === tab.value }"
                        :aria-pressed="filter === tab.value"
                        @click="filter = tab.value"
                    >
                        {{ tab.label }}
                        <span class="tab-count">{{ tab.count }}</span>
                    </button>
                </div>
                <span class="filter-hint">共 {{ achievements.length }} 项成就</span>
            </div>

            <!-- 成就卡片 -->
            <div v-if="filteredList.length" class="achievement-grid">
                <article
                    v-for="item in filteredList"
                    :key="item.id ?? item.code"
                    class="ach-card"
                    :class="{ locked: !item.unlocked }"
                >
                    <div class="ach-head">
                        <div class="ach-icon" :class="tierClass(item.tier)">
                            {{ item.icon || '🏅' }}
                        </div>
                        <div class="ach-meta">
                            <h3 class="ach-name">{{ item.name }}</h3>
                            <div class="ach-tags">
                                <span class="ach-tag">{{ item.category }}</span>
                                <span class="ach-tier" :class="tierClass(item.tier)">{{ tierLabel(item.tier) }}</span>
                            </div>
                        </div>
                        <span class="ach-status" :class="{ unlocked: item.unlocked }">
                            {{ item.unlocked ? '已解锁' : '待解锁' }}
                        </span>
                    </div>

                    <p class="ach-desc">{{ item.description || '完成指定条件即可解锁' }}</p>

                    <div class="ach-foot">
                        <div class="progress-row">
                            <span :class="{ done: item.unlocked }">
                                {{ item.unlocked ? '已达成' : '当前进度' }}
                            </span>
                            <strong :class="{ done: item.unlocked }">{{ progressText(item) }}</strong>
                        </div>
                        <el-progress
                            :percentage="progressPercent(item)"
                            :stroke-width="6"
                            :show-text="false"
                            :color="item.unlocked ? '#2e9e6b' : '#0b6fb8'"
                        />
                        <div v-if="item.unlocked" class="unlocked-foot">
                            <span class="unlock-time">
                                🔓 {{ item.unlockedAt ? formatDateTime(item.unlockedAt) : '已解锁' }}
                            </span>
                            <span v-if="item.points" class="ach-points">+{{ item.points }} 积分</span>
                        </div>
                    </div>
                </article>
            </div>

            <!-- 筛选后为空 -->
            <div v-else class="state-box">
                <el-empty :description="filterEmptyText" :image-size="110">
                    <el-button @click="filter = 'all'">查看全部成就</el-button>
                </el-empty>
            </div>
        </template>
    </CommunityPage>
</template>

<script setup>
    import { computed, onMounted, ref } from 'vue'
    import { useRouter } from 'vue-router'
    import { ElMessage } from 'element-plus'
    import CommunityPage from '../components/CommunityPage.vue'
    import { getAchievementsApi } from '../api/achievement'
    import { formatDateTime } from '../utils/format'

    const router = useRouter()

    const loading = ref(false)
    const refreshing = ref(false)
    const loaded = ref(false)
    const errorMessage = ref('')
    const achievements = ref([])
    const filter = ref('all')

    const TIER_LABELS = {
        bronze: '青铜',
        silver: '白银',
        gold: '黄金',
        platinum: '铂金',
        diamond: '钻石'
    }

    const stats = computed(() => {
        const list = achievements.value
        const total = list.length
        const unlocked = list.filter((item) => item.unlocked).length
        const points = list
            .filter((item) => item.unlocked)
            .reduce((sum, item) => sum + (Number(item.points) || 0), 0)
        return {
            total,
            unlocked,
            locked: total - unlocked,
            points,
            completionRate: total ? Math.round((unlocked / total) * 100) : 0
        }
    })

    const tabs = computed(() => [
        { value: 'all', label: '全部', count: stats.value.total },
        { value: 'unlocked', label: '已解锁', count: stats.value.unlocked },
        { value: 'locked', label: '待解锁', count: stats.value.locked }
    ])

    const filteredList = computed(() => {
        if (filter.value === 'unlocked') return achievements.value.filter((item) => item.unlocked)
        if (filter.value === 'locked') return achievements.value.filter((item) => !item.unlocked)
        return achievements.value
    })

    const filterEmptyText = computed(() => {
        if (filter.value === 'unlocked') return '还没有解锁任何成就，继续记录和分享吧'
        if (filter.value === 'locked') return '所有成就都已解锁，太厉害了'
        return '暂无成就数据'
    })

    const tierLabel = (tier) => TIER_LABELS[String(tier || '').toLowerCase()] || '青铜'

    const tierClass = (tier) => `tier-${String(tier || 'bronze').toLowerCase()}`

    const progressCurrent = (item) => {
        const value = Number(item.progressCurrent)
        return Number.isFinite(value) && value > 0 ? value : 0
    }

    const progressTarget = (item) => {
        const value = Number(item.progressTarget)
        return Number.isFinite(value) && value > 0 ? value : 1
    }

    const progressText = (item) => {
        const current = progressCurrent(item)
        const target = progressTarget(item)
        const displayCurrent = item.unlocked ? Math.max(current, target) : Math.min(current, target)
        return `${displayCurrent} / ${target}`
    }

    const progressPercent = (item) => {
        if (item.unlocked) return 100
        const target = progressTarget(item)
        const current = progressCurrent(item)
        return Math.min(100, Math.max(0, Math.round((current / target) * 100)))
    }

    let requestSeq = 0

    const describeError = (error) => {
        const status = error?.response?.status
        if (status === 404) return '成就服务暂未开放，请稍后再试'
        if (!error?.response) return '无法连接成就服务，请检查网络后重试'
        return '成就加载失败，请稍后重试'
    }

    const loadAchievements = async ({ refresh = false } = {}) => {
        if (refresh && (loading.value || refreshing.value)) return
        const seq = ++requestSeq
        if (refresh) {
            refreshing.value = true
        } else {
            loading.value = true
        }
        errorMessage.value = ''
        try {
            const res = await getAchievementsApi()
            if (seq !== requestSeq) return
            const data = res.data || {}
            achievements.value = Array.isArray(data.list) ? data.list : []
            loaded.value = true
            if (refresh) {
                ElMessage.success('成就已刷新')
            }
        } catch (error) {
            if (seq !== requestSeq) return
            console.error('成就加载失败', error)
            errorMessage.value = describeError(error)
            if (!refresh) {
                achievements.value = []
            }
        } finally {
            if (seq === requestSeq) {
                loading.value = false
                refreshing.value = false
            }
        }
    }

    const refreshAchievements = () => loadAchievements({ refresh: true })

    onMounted(() => loadAchievements())
</script>

<style scoped>
    .page-head {
        display: flex;
        align-items: flex-end;
        justify-content: space-between;
        gap: 16px;
        margin-bottom: 20px;
    }

    .back-link {
        font-size: 13px;
        color: #909399;
        text-decoration: none;
    }

    .back-link:hover {
        color: #409eff;
    }

    .page-head h1 {
        margin: 6px 0 4px;
        font-size: 30px;
        font-weight: 700;
        color: #1f2d3d;
    }

    .page-head p {
        margin: 0;
        font-size: 14px;
        color: #909399;
    }

    .skeleton-summary {
        padding: 26px;
        margin-bottom: 18px;
        background: #fff;
        border: 1px solid #ebeef5;
        border-radius: 18px;
    }

    .skeleton-card {
        padding: 20px;
        background: #fff;
        border: 1px solid #ebeef5;
        border-radius: 16px;
    }

    .state-box {
        padding: 30px 0;
        background: #fff;
        border: 1px solid #ebeef5;
        border-radius: 16px;
    }

    .summary-card {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 28px;
        padding: 28px 32px;
        margin-bottom: 18px;
        color: #fff;
        background: linear-gradient(135deg, #0b5fa5 0%, #0b6fb8 45%, #3b8fe6 100%);
        border-radius: 18px;
        box-shadow: 0 12px 28px rgba(11, 111, 184, 0.22);
    }

    .summary-left {
        flex: 1;
        min-width: 0;
        max-width: 520px;
    }

    .summary-eyebrow {
        font-size: 11px;
        letter-spacing: 2px;
        color: rgba(255, 255, 255, 0.62);
    }

    .summary-left h2 {
        margin: 6px 0 8px;
        font-size: 18px;
        font-weight: 600;
        color: #fff;
    }

    .summary-count {
        display: flex;
        align-items: baseline;
        gap: 6px;
    }

    .summary-count strong {
        font-size: 40px;
        line-height: 1;
        font-weight: 700;
    }

    .summary-count span {
        font-size: 16px;
        color: rgba(255, 255, 255, 0.7);
    }

    .summary-sub {
        margin: 8px 0 12px;
        font-size: 12px;
        color: rgba(255, 255, 255, 0.78);
    }

    .summary-left :deep(.el-progress-bar__outer) {
        background: rgba(255, 255, 255, 0.22);
    }

    .summary-right {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 10px;
        flex-shrink: 0;
    }

    .summary-metric {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        min-width: 88px;
        padding: 14px 12px;
        background: rgba(255, 255, 255, 0.12);
        border: 1px solid rgba(255, 255, 255, 0.16);
        border-radius: 12px;
    }

    .summary-metric strong {
        font-size: 22px;
        font-weight: 700;
    }

    .summary-metric span {
        margin-top: 2px;
        font-size: 12px;
        color: rgba(255, 255, 255, 0.75);
    }

    .filter-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        margin-bottom: 14px;
    }

    .filter-tabs {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
    }

    .filter-tab {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 7px 14px;
        font-family: inherit;
        font-size: 13px;
        color: #606266;
        background: #fff;
        border: 1px solid #e4e7ed;
        border-radius: 18px;
        cursor: pointer;
        transition: all 0.2s;
    }

    .filter-tab:hover {
        color: #409eff;
        border-color: #c6e2ff;
    }

    .filter-tab.active {
        color: #fff;
        background: #0b6fb8;
        border-color: #0b6fb8;
    }

    .tab-count {
        padding: 0 6px;
        font-size: 11px;
        line-height: 18px;
        background: rgba(0, 0, 0, 0.06);
        border-radius: 9px;
    }

    .filter-tab.active .tab-count {
        background: rgba(255, 255, 255, 0.22);
    }

    .filter-hint {
        flex-shrink: 0;
        font-size: 12px;
        color: #a8abb2;
    }

    .achievement-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 16px;
    }

    .ach-card {
        display: flex;
        flex-direction: column;
        padding: 20px;
        background: #fff;
        border: 1px solid #ebeef5;
        border-radius: 16px;
        transition: transform 0.2s, box-shadow 0.2s, border-color 0.2s;
    }

    .ach-card:hover {
        transform: translateY(-2px);
        border-color: #d9ecff;
        box-shadow: 0 10px 24px rgba(11, 111, 184, 0.1);
    }

    .ach-card.locked {
        background: #fbfcfe;
    }

    .ach-head {
        display: flex;
        align-items: flex-start;
        gap: 12px;
    }

    .ach-icon {
        flex-shrink: 0;
        width: 52px;
        height: 52px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 24px;
        border-radius: 14px;
        background: #eef5fc;
    }

    .ach-icon.tier-bronze {
        background: linear-gradient(135deg, #f8ebe0, #f1d3b8);
    }

    .ach-icon.tier-silver {
        background: linear-gradient(135deg, #f1f4f8, #d6e0eb);
    }

    .ach-icon.tier-gold {
        background: linear-gradient(135deg, #fff6d9, #ffe3a3);
    }

    .ach-icon.tier-platinum,
    .ach-icon.tier-diamond {
        background: linear-gradient(135deg, #eef0ff, #d9dcff);
    }

    .ach-card.locked .ach-icon {
        filter: grayscale(0.7);
        opacity: 0.8;
    }

    .ach-meta {
        flex: 1;
        min-width: 0;
    }

    .ach-name {
        margin: 2px 0 6px;
        font-size: 16px;
        font-weight: 600;
        line-height: 1.4;
        color: #1f2d3d;
    }

    .ach-tags {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
    }

    .ach-tag,
    .ach-tier {
        padding: 1px 8px;
        font-size: 11px;
        line-height: 18px;
        border-radius: 9px;
    }

    .ach-tag {
        color: #606266;
        background: #f4f6f9;
    }

    .ach-tier.tier-bronze {
        color: #9a5b2a;
        background: #fbeee2;
    }

    .ach-tier.tier-silver {
        color: #5f7184;
        background: #eef2f6;
    }

    .ach-tier.tier-gold {
        color: #9a6b00;
        background: #fff6d9;
    }

    .ach-tier.tier-platinum,
    .ach-tier.tier-diamond {
        color: #5b5db8;
        background: #eef0ff;
    }

    .ach-status {
        flex-shrink: 0;
        padding: 2px 8px;
        font-size: 11px;
        color: #909399;
        background: #f4f4f5;
        border-radius: 9px;
    }

    .ach-status.unlocked {
        color: #2e9e6b;
        background: #e8f7f0;
    }

    .ach-desc {
        flex: 1;
        margin: 14px 0 16px;
        font-size: 13px;
        line-height: 1.7;
        color: #606266;
    }

    .ach-foot {
        padding-top: 12px;
        border-top: 1px solid #f2f3f5;
    }

    .progress-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 6px;
        font-size: 12px;
        color: #909399;
    }

    .progress-row strong {
        color: #0b6fb8;
    }

    .progress-row span.done {
        color: #2e9e6b;
    }

    .progress-row strong.done {
        color: #2e9e6b;
    }

    .refresh-error {
        margin-bottom: 16px;
    }

    .unlocked-foot {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
        margin-top: 10px;
        font-size: 12px;
        color: #909399;
    }

    .ach-points {
        flex-shrink: 0;
        font-weight: 600;
        color: #d08a00;
    }

    @media (max-width: 1000px) {
        .achievement-grid {
            grid-template-columns: repeat(2, 1fr);
        }

        .summary-card {
            flex-direction: column;
            align-items: stretch;
        }

        .summary-right {
            grid-template-columns: repeat(3, 1fr);
        }
    }

    @media (max-width: 680px) {
        .page-head {
            flex-direction: column;
            align-items: flex-start;
        }

        .page-head h1 {
            font-size: 24px;
        }

        .summary-card {
            padding: 22px 18px;
        }

        .achievement-grid {
            grid-template-columns: 1fr;
        }

        .filter-bar {
            flex-direction: column;
            align-items: flex-start;
        }
    }
</style>
