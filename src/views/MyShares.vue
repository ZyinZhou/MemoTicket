<template>
    <CommunityPage active="shares">
        <div class="page-head">
            <div class="page-head-main">
                <router-link to="/profile" class="back-link">← 返回个人主页</router-link>
                <h1>我的分享</h1>
                <p>这里只显示你发布的体验分享，支持查看、编辑和删除。</p>
            </div>
            <el-button type="primary" round size="large" @click="router.push('/share/create')">✏️ 发布新分享</el-button>
        </div>

        <div class="list-meta">
            <span v-if="!loading">共 <strong>{{ total }}</strong> 篇分享</span>
            <span v-else>正在加载我的分享…</span>
            <span class="meta-hint">按发布时间倒序</span>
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

        <div v-if="loading" class="share-list">
            <div v-for="index in 3" :key="index" class="skeleton-card">
                <el-skeleton :rows="3" animated />
            </div>
        </div>

        <div v-else-if="list.length" class="share-list">
            <article v-for="share in list" :key="share.id" class="share-item">
                <div class="si-main">
                    <div class="si-meta">
                        <span v-if="share.interestName" class="si-interest" :style="interestStyle(share)">
                            # {{ share.interestName }}
                        </span>
                        <span class="si-time">{{ formatRelativeTime(share.createTime) }}</span>
                        <span v-if="share.ticket" class="si-ticket">🎫 {{ share.ticket.title }}</span>
                    </div>

                    <h3 class="si-title" @click="openShare(share)">{{ share.title }}</h3>
                    <p class="si-excerpt">{{ excerpt(share.content) }}</p>

                    <div class="si-stats">
                        <span>♥ {{ share.likeCount || 0 }} 赞</span>
                        <span>💬 {{ share.commentCount || 0 }} 评论</span>
                        <span>🔖 {{ share.favoriteCount || 0 }} 收藏</span>
                    </div>
                </div>

                <div class="si-actions">
                    <el-button size="small" @click="openShare(share)">查看</el-button>
                    <el-button size="small" type="primary" @click="editShare(share)">编辑</el-button>
                    <el-popconfirm
                        title="删除后不可恢复，确定删除这篇分享吗？"
                        confirm-button-text="删除"
                        cancel-button-text="取消"
                        @confirm="removeShare(share)"
                    >
                        <template #reference>
                            <el-button size="small" type="danger" plain :loading="removingId === share.id">
                                删除
                            </el-button>
                        </template>
                    </el-popconfirm>
                </div>
            </article>
        </div>

        <div v-else-if="!errorMessage" class="empty-box">
            <el-empty description="你还没有发布过体验分享" :image-size="90">
                <el-button type="primary" @click="router.push('/share/create')">去发布第一条</el-button>
            </el-empty>
        </div>

        <div v-if="total > pageSize" class="pager">
            <el-pagination
                background
                layout="prev, pager, next"
                :total="total"
                :page-size="pageSize"
                :current-page="page"
                @current-change="handlePageChange"
            />
        </div>
    </CommunityPage>
</template>

<script setup>
    import { onMounted, ref } from 'vue'
    import { useRouter } from 'vue-router'
    import { ElMessage } from 'element-plus'
    import CommunityPage from '../components/CommunityPage.vue'
    import { deleteShareApi, getMySharesApi } from '../api/community'
    import { formatRelativeTime, toExcerpt } from '../utils/format'

    const router = useRouter()

    const list = ref([])
    const total = ref(0)
    const page = ref(1)
    const pageSize = 6
    const loading = ref(false)
    const errorMessage = ref('')
    const removingId = ref(null)

    const excerpt = (content) => toExcerpt(content, 90)

    const interestStyle = (share) => {
    const hue = ((Number(share.interestId) || 1) * 47) % 360
    return {
    color: `hsl(${hue}, 55%, 38%)`,
    background: `hsl(${hue}, 85%, 95%)`
    }
    }

    const fetchList = async () => {
    loading.value = true
    errorMessage.value = ''
    try {
    const res = await getMySharesApi({ page: page.value, pageSize })
    const data = res.data || {}
    list.value = data.list || []
    total.value = data.total || 0
    } catch (error) {
    console.error('我的分享加载失败', error)
    errorMessage.value = '我的分享加载失败，请稍后重试。'
    list.value = []
    total.value = 0
    } finally {
    loading.value = false
    }
    }

    const handlePageChange = (nextPage) => {
    page.value = nextPage
    fetchList()
    window.scrollTo({ top: 0, behavior: 'smooth' })
    }

    const openShare = (share) => router.push(`/share/${share.id}`)

    const editShare = (share) => router.push(`/share/${share.id}/edit`)

    const removeShare = async (share) => {
    if (removingId.value !== null) return
    removingId.value = share.id
    try {
    const res = await deleteShareApi(share.id)
    if (res.data === false) {
    ElMessage.error('删除失败，可能没有权限')
    return
    }
    ElMessage.success('分享已删除')
    if (list.value.length === 1 && page.value > 1) {
    page.value -= 1
    }
    await fetchList()
    } catch (error) {
    console.error('删除分享失败', error)
    ElMessage.error('删除失败，请检查网络后重试')
    } finally {
    removingId.value = null
    }
    }

    onMounted(fetchList)
</script>

<style scoped>
    .page-head {
        display: flex;
        align-items: flex-end;
        justify-content: space-between;
        gap: 16px;
        margin-bottom: 18px;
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

    .list-meta {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin: 0 2px 12px;
        font-size: 13px;
        color: #909399;
    }

    .list-meta strong {
        color: #409eff;
    }

    .meta-hint {
        color: #b1b3b8;
    }

    .load-error {
        margin-bottom: 14px;
    }

    .share-list {
        display: flex;
        flex-direction: column;
        gap: 12px;
    }

    .share-item {
        display: flex;
        align-items: center;
        gap: 20px;
        padding: 18px 20px;
        background: #fff;
        border: 1px solid #ebeef5;
        border-radius: 14px;
        transition: box-shadow 0.2s, border-color 0.2s;
    }

    .share-item:hover {
        border-color: #d9ecff;
        box-shadow: 0 8px 22px rgba(64, 158, 255, 0.1);
    }

    .si-main {
        flex: 1;
        min-width: 0;
    }

    .si-meta {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 10px;
        font-size: 12px;
        color: #a8abb2;
    }

    .si-interest {
        padding: 2px 9px;
        font-size: 12px;
        border-radius: 10px;
    }

    .si-ticket {
        padding: 1px 8px;
        color: #409eff;
        background: #f2f7fd;
        border-radius: 9px;
    }

    .si-title {
        margin: 8px 0 4px;
        font-size: 17px;
        font-weight: 600;
        line-height: 1.5;
        color: #1f2d3d;
        cursor: pointer;
    }

    .si-title:hover {
        color: #409eff;
    }

    .si-excerpt {
        margin: 0;
        font-size: 13px;
        line-height: 1.7;
        color: #606266;
        display: -webkit-box;
        overflow: hidden;
        -webkit-line-clamp: 1;
        -webkit-box-orient: vertical;
    }

    .si-stats {
        display: flex;
        flex-wrap: wrap;
        gap: 14px;
        margin-top: 8px;
        font-size: 12px;
        color: #909399;
    }

    .si-actions {
        display: flex;
        align-items: center;
        gap: 8px;
        flex-shrink: 0;
    }

    .skeleton-card {
        padding: 20px;
        background: #fff;
        border: 1px solid #ebeef5;
        border-radius: 14px;
    }

    .empty-box {
        padding: 26px 0;
        background: #fff;
        border: 1px solid #ebeef5;
        border-radius: 14px;
    }

    .pager {
        display: flex;
        justify-content: center;
        margin-top: 20px;
    }

    @media (max-width: 860px) {
        .page-head {
            flex-direction: column;
            align-items: flex-start;
        }

        .page-head h1 {
            font-size: 24px;
        }

        .share-item {
            flex-direction: column;
            align-items: stretch;
            gap: 12px;
        }

        .si-actions {
            justify-content: flex-end;
        }
    }
</style>
