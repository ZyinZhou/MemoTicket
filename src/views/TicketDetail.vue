<template>
    <CommunityPage active="tickets">
        <div class="ticket-detail-page">
            <el-card>
                <template #header>
                    <div class="card-header">
                        <el-button link @click="$router.push('/tickets')">← 返回我的票夹</el-button>
                        <span>票根详情</span>
                    </div>
                </template>

                <div v-if="loading" class="skeleton-box">
                    <el-skeleton :rows="6" animated />
                </div>

                <div v-else-if="errorMessage" class="state-box">
                    <el-empty :description="errorMessage" :image-size="100">
                        <el-button type="primary" @click="loadDetail">重新加载</el-button>
                        <el-button @click="$router.push('/tickets')">返回票夹</el-button>
                    </el-empty>
                </div>

                <div v-else-if="ticketInfo.id" class="detail-content">
                    <div class="title-row">
                        <h1>{{ ticketInfo.title }}</h1>
                        <el-button size="small" @click="$router.push(`/ticket/edit/${ticketInfo.id}`)">编辑票根</el-button>
                    </div>
                    <div class="meta-info">
                        <el-tag type="success" size="large">{{ ticketInfo.type || '未分类' }}</el-tag>
                        <span class="meta-text">活动日期: {{ ticketInfo.eventDate || '未记录' }}</span>
                        <span class="meta-text">地点: {{ ticketInfo.venue || '未记录' }}</span>
                    </div>

                    <div v-if="interestNames.length" class="interest-row">
                        <span class="interest-label">兴趣标签：</span>
                        <el-tag v-for="name in interestNames" :key="name" type="info" size="small">{{ name }}</el-tag>
                    </div>

                    <div class="rating-box">
                        <span>我的评分：</span>
                        <el-rate :model-value="Number(ticketInfo.rating) || 0" disabled show-score text-color="#ff9900" />
                    </div>

                    <el-divider />

                    <div class="content-box">
                        <h3>体验笔记</h3>
                        <p style="white-space: pre-wrap;">{{ ticketInfo.content || '暂无评价内容' }}</p>
                    </div>

                    <div class="detail-actions">
                        <el-button
                            type="primary"
                            plain
                            @click="$router.push({ path: '/share/create', query: { ticketId: ticketInfo.id } })"
                        >
                            用这张票根发布分享
                        </el-button>
                    </div>
                </div>

                <div v-else class="state-box">
                    <el-empty description="未找到该票根信息，可能已被删除" :image-size="100">
                        <el-button @click="$router.push('/tickets')">返回我的票夹</el-button>
                    </el-empty>
                </div>
            </el-card>
        </div>
    </CommunityPage>
</template>

<script setup>
    import { computed, onMounted, ref } from 'vue'
    import { useRoute } from 'vue-router'
    import CommunityPage from '../components/CommunityPage.vue'
    import { getTicketDetailApi } from '../api/ticket'
    import { getInterestListApi } from '../api/interest'
    import { getTicketInterestNames, normalizeInterestList, normalizeTicket } from '../utils/ticket'

    const route = useRoute()
    const loading = ref(false)
    const errorMessage = ref('')
    const ticketInfo = ref({})
    const interests = ref([])

    const interestNames = computed(() => getTicketInterestNames(ticketInfo.value, interests.value))

    const loadInterests = async () => {
        try {
            const res = await getInterestListApi()
            interests.value = normalizeInterestList(res.data || [])
        } catch (error) {
            console.warn('兴趣分类加载失败', error)
        }
    }

    const loadDetail = async () => {
        const id = route.params.id
        if (!id) return
        loading.value = true
        errorMessage.value = ''
        try {
            const res = await getTicketDetailApi(id)
            ticketInfo.value = normalizeTicket(res.data || {})
        } catch (error) {
            console.error('获取详情失败', error)
            ticketInfo.value = {}
            errorMessage.value = error?.response?.status === 404
                ? '未找到该票根信息，可能已被删除'
                : '票根详情加载失败，请检查网络后重试'
        } finally {
            loading.value = false
        }
    }

    onMounted(async () => {
        await Promise.all([loadDetail(), loadInterests()])
    })
</script>

<style scoped>
    .ticket-detail-page {
        max-width: 900px;
        margin: 0 auto;
    }

    .card-header {
        display: flex;
        align-items: center;
        gap: 20px;
        font-weight: bold;
    }

    .skeleton-box,
    .state-box {
        padding: 18px 0;
    }

    .detail-content h1 {
        margin: 0;
        font-size: 28px;
        line-height: 1.4;
        letter-spacing: 0;
    }

    .title-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
    }

    .meta-info {
        margin: 15px 0;
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 10px 16px;
    }

    .meta-text {
        color: #909399;
        font-size: 13px;
    }

    .interest-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 6px;
        margin-top: 4px;
    }

    .interest-label {
        font-size: 13px;
        color: #909399;
    }

    .rating-box {
        margin-top: 20px;
        display: flex;
        align-items: center;
    }

    .content-box {
        margin-top: 20px;
        line-height: 1.8;
        color: #4a4f57;
    }

    .detail-actions {
        margin-top: 22px;
        padding-top: 16px;
        border-top: 1px solid #f2f3f5;
    }

    @media (max-width: 640px) {
        .title-row {
            flex-direction: column;
            align-items: flex-start;
        }

        .detail-content h1 {
            font-size: 22px;
        }
    }
</style>
