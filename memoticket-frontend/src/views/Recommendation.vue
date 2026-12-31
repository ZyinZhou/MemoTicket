<template>
    <CommunityPage active="recommendation">
        <div class="page-head">
            <div class="page-head-main">
                <router-link to="/community" class="back-link">← 返回社区</router-link>
                <h1>推荐与避雷</h1>
                <p>把值得推荐的好体验和需要避开的坑，分享给同好。</p>
            </div>
            <el-button type="primary" round size="large" @click="openPublish">＋ 发布内容</el-button>
        </div>

        <div class="tabs">
            <button :class="{ active: currentTab === 1 }" @click="switchTab(1)">👍 推荐</button>
            <button :class="{ active: currentTab === 2 }" @click="switchTab(2)">👎 避雷</button>

            <el-select
                v-model="selectedInterestId"
                clearable
                placeholder="按兴趣筛选"
                class="interest-filter"
                @change="handleFilterChange"
            >
                <el-option
                    v-for="interest in interests"
                    :key="interest.id"
                    :label="interest.name"
                    :value="interest.id"
                />
            </el-select>

            <span class="tab-count">共 <strong>{{ total }}</strong> 条</span>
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

        <div v-if="loading" class="list-container">
            <div v-for="index in 3" :key="index" class="list-card">
                <el-skeleton :rows="3" animated />
            </div>
        </div>

        <div v-else-if="listData.length" class="list-container">
            <article
                v-for="item in listData"
                :key="item.share_id"
                class="list-card"
                @click="openDetail(item)"
            >
                <div class="card-head">
                    <h3>{{ item.title }}</h3>
                    <el-tag :type="item.share_type === 1 ? 'success' : 'danger'" size="small" effect="light">
                        {{ item.share_type_label || (item.share_type === 1 ? '推荐' : '避雷') }}
                    </el-tag>
                </div>
                <p class="card-content">{{ item.content }}</p>
                <div class="card-meta">
                    <span v-if="item.rating" class="meta-target">
                        🎯 {{ item.rating.target_name }}
                        <template v-if="item.rating.score"> · {{ item.rating.score }}/5</template>
                    </span>
                    <span v-if="item.interest"># {{ item.interest.name }}</span>
                    <span>{{ item.author?.nickname || item.author?.username || '匿名用户' }}</span>
                    <span>{{ item.created_at }}</span>
                </div>
            </article>
        </div>

        <div v-else-if="!errorMessage" class="empty-box">
            <el-empty :description="currentTab === 1 ? '还没有推荐内容，来发布第一条吧' : '还没有避雷内容，来提醒大家吧'">
                <el-button type="primary" @click="openPublish">发布内容</el-button>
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

        <!-- 发布弹窗 -->
        <el-dialog
            v-model="showPublish"
            :title="currentTab === 1 ? '发布推荐' : '发布避雷'"
            width="520px"
            class="responsive-dialog"
            @closed="resetForm"
        >
            <el-form label-position="top">
                <el-form-item label="标题" required>
                    <el-input
                        v-model="form.title"
                        maxlength="100"
                        show-word-limit
                        placeholder="一句话说明推荐或避雷对象"
                    />
                </el-form-item>

                <el-form-item label="详细内容" required>
                    <el-input
                        v-model="form.content"
                        type="textarea"
                        :rows="4"
                        maxlength="4000"
                        show-word-limit
                        :placeholder="currentTab === 1 ? '说说它好在哪里，适合什么人' : '说说踩了什么坑，需要注意什么'"
                    />
                </el-form-item>

                <el-form-item :label="currentTab === 1 ? '推荐对象' : '避雷对象'" required>
                    <el-input
                        v-model="form.targetName"
                        maxlength="100"
                        show-word-limit
                        placeholder="如：电影《奥本海默》、某家餐厅"
                    />
                </el-form-item>

                <el-form-item label="评分（可选）">
                    <el-input-number v-model="form.score" :min="1" :max="5" />
                    <span class="score-hint">1 分最低，5 分最高</span>
                </el-form-item>

                <el-form-item label="关联兴趣（可选）">
                    <el-select v-model="form.interestId" clearable placeholder="不关联兴趣" style="width: 100%">
                        <el-option
                            v-for="interest in interests"
                            :key="interest.id"
                            :label="interest.name"
                            :value="interest.id"
                        />
                    </el-select>
                </el-form-item>
            </el-form>

            <template #footer>
                <el-button @click="showPublish = false">取消</el-button>
                <el-button type="primary" :loading="isSaving" @click="submitForm">提交</el-button>
            </template>
        </el-dialog>

        <!-- 详情弹窗 -->
        <el-dialog
            v-model="showDetail"
            :title="detail?.share_type_label || '详情'"
            width="560px"
            class="responsive-dialog"
        >
            <template v-if="detail">
                <div class="detail-head">
                    <h2>{{ detail.title }}</h2>
                    <el-tag :type="detail.share_type === 1 ? 'success' : 'danger'" size="small" effect="light">
                        {{ detail.share_type_label || (detail.share_type === 1 ? '推荐' : '避雷') }}
                    </el-tag>
                </div>

                <p class="detail-content">{{ detail.content }}</p>

                <dl class="detail-meta">
                    <div v-if="detail.rating">
                        <dt>{{ detail.share_type === 1 ? '推荐对象' : '避雷对象' }}</dt>
                        <dd>
                            {{ detail.rating.target_name }}
                            <template v-if="detail.rating.score">（{{ detail.rating.score }}/5）</template>
                        </dd>
                    </div>
                    <div v-if="detail.interest">
                        <dt>关联兴趣</dt>
                        <dd>{{ detail.interest.name }}</dd>
                    </div>
                    <div>
                        <dt>发布人</dt>
                        <dd>{{ detail.author?.nickname || detail.author?.username || '匿名用户' }}</dd>
                    </div>
                    <div v-if="detail.author?.bio">
                        <dt>个人简介</dt>
                        <dd>{{ detail.author.bio }}</dd>
                    </div>
                    <div>
                        <dt>发布时间</dt>
                        <dd>{{ detail.created_at }}</dd>
                    </div>
                </dl>
            </template>

            <template #footer>
                <el-button @click="showDetail = false">关闭</el-button>
                <el-button v-if="isOwner" type="danger" plain :loading="isDeleting" @click="removeDetail">
                    删除
                </el-button>
            </template>
        </el-dialog>
    </CommunityPage>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import CommunityPage from '../components/CommunityPage.vue'
import { getInterestListApi } from '../api/interest'
import {
    createRecommendationApi,
    deleteRecommendationApi,
    getRecommendationDetailApi,
    getRecommendationListApi
} from '../api/recommendation'

const router = useRouter()
const route = useRoute()

const currentTab = ref(1)
const loading = ref(false)
const isSaving = ref(false)
const isDeleting = ref(false)
const errorMessage = ref('')
const listData = ref([])
const interests = ref([])
const selectedInterestId = ref('')
const total = ref(0)
const page = ref(1)
const pageSize = 10

const showPublish = ref(false)
const showDetail = ref(false)
const detail = ref(null)

const form = ref({
    title: '',
    content: '',
    targetName: '',
    score: null,
    interestId: ''
})

const isLoggedIn = computed(() => Boolean(localStorage.getItem('token')))
const currentUserId = computed(() => Number(localStorage.getItem('user_id') || 0))
const isOwner = computed(() => Boolean(detail.value) && detail.value.author?.user_id === currentUserId.value)

const resetForm = () => {
    form.value = { title: '', content: '', targetName: '', score: null, interestId: '' }
}

const fetchList = async () => {
    loading.value = true
    errorMessage.value = ''
    try {
        const res = await getRecommendationListApi({
            share_type: currentTab.value,
            interest_id: selectedInterestId.value || undefined,
            page: page.value,
            page_size: pageSize
        })
        const payload = res.data || {}
        listData.value = payload.list || []
        total.value = payload.pagination?.total || 0
    } catch (error) {
        console.error('推荐避雷列表加载失败', error)
        listData.value = []
        total.value = 0
        errorMessage.value = '推荐/避雷内容加载失败，请检查后端服务后重试。'
    } finally {
        loading.value = false
    }
}

const fetchInterests = async () => {
    try {
        const res = await getInterestListApi()
        interests.value = res.data || []
    } catch (error) {
        console.error('兴趣列表加载失败', error)
        interests.value = []
    }
}

const switchTab = (tab) => {
    if (currentTab.value === tab) return
    currentTab.value = tab
    page.value = 1
    fetchList()
}

const handleFilterChange = () => {
    page.value = 1
    fetchList()
}

const handlePageChange = (nextPage) => {
    page.value = nextPage
    fetchList()
}

const openPublish = () => {
    if (!isLoggedIn.value) {
        ElMessage.warning('请先登录后再发布内容')
        router.push({ path: '/login', query: { redirect: '/recommendation' } })
        return
    }
    showPublish.value = true
}

const submitForm = async () => {
    const title = form.value.title.trim()
    const content = form.value.content.trim()
    const targetName = form.value.targetName.trim()

    if (!title) return ElMessage.warning('请填写标题')
    if (!content) return ElMessage.warning('请填写详细内容')
    if (!targetName) return ElMessage.warning('请填写推荐或避雷对象')

    isSaving.value = true
    try {
        const rating = { target_name: targetName }
        if (form.value.score !== null && form.value.score !== undefined) {
            rating.score = form.value.score
        }
        await createRecommendationApi({
            title,
            content,
            share_type: currentTab.value,
            interest_id: form.value.interestId || null,
            rating
        })
        ElMessage.success(currentTab.value === 1 ? '推荐发布成功' : '避雷发布成功')
        showPublish.value = false
        resetForm()
        page.value = 1
        await fetchList()
    } catch (error) {
        console.error('发布推荐避雷失败', error)
    } finally {
        isSaving.value = false
    }
}

const openDetail = async (item) => {
    detail.value = item
    showDetail.value = true
    try {
        const res = await getRecommendationDetailApi(item.share_id)
        if (res.data) {
            detail.value = res.data
        }
    } catch (error) {
        console.error('推荐避雷详情加载失败', error)
    }
}

const removeDetail = async () => {
    if (!detail.value) return
    isDeleting.value = true
    try {
        await deleteRecommendationApi(detail.value.share_id)
        ElMessage.success('删除成功')
        showDetail.value = false
        detail.value = null
        await fetchList()
    } catch (error) {
        console.error('删除推荐避雷失败', error)
    } finally {
        isDeleting.value = false
    }
}

const openHighlighted = async () => {
    const id = Number(route.query.highlight || 0)
    if (!id) return
    try {
        const res = await getRecommendationDetailApi(id)
        if (!res.data) return
        if (res.data.share_type === 1 || res.data.share_type === 2) {
            currentTab.value = res.data.share_type
            await fetchList()
            detail.value = res.data
            showDetail.value = true
        } else {
            router.replace({ path: `/share/${id}` })
        }
    } catch (error) {
        console.error('定位分享详情失败', error)
    }
}

onMounted(() => {
    fetchInterests()
    fetchList()
    openHighlighted()
})
</script>

<style scoped>
.page-head {
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 18px;
    margin-bottom: 22px;
}

.page-head-main h1 {
    margin: 8px 0 4px;
    font-size: 26px;
}

.page-head-main p {
    margin: 0;
    color: #909399;
    font-size: 14px;
}

.back-link {
    color: #909399;
    font-size: 13px;
    text-decoration: none;
}

.back-link:hover {
    color: #409eff;
}

.tabs {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 20px;
}

.tabs button {
    padding: 7px 18px;
    border: 1px solid #dcdfe6;
    background: #fff;
    border-radius: 20px;
    cursor: pointer;
    color: #606266;
    transition: all 0.2s;
}

.tabs button:hover {
    border-color: #409eff;
    color: #409eff;
}

.tabs button.active {
    background: #409eff;
    border-color: #409eff;
    color: #fff;
}

.interest-filter {
    width: 180px;
    margin-left: auto;
}

.tab-count {
    color: #909399;
    font-size: 13px;
    white-space: nowrap;
}

.tab-count strong {
    color: #409eff;
}

.list-container {
    display: flex;
    flex-direction: column;
    gap: 14px;
}

.list-card {
    background: #fff;
    padding: 18px 20px;
    border-radius: 10px;
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
    cursor: pointer;
    transition: box-shadow 0.2s, transform 0.2s;
}

.list-card:hover {
    box-shadow: 0 6px 18px rgba(64, 158, 255, 0.16);
    transform: translateY(-1px);
}

.card-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
}

.card-head h3 {
    margin: 0;
    font-size: 17px;
    color: #303133;
}

.card-content {
    margin: 10px 0 12px;
    color: #606266;
    font-size: 14px;
    line-height: 1.7;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
}

.card-meta {
    display: flex;
    flex-wrap: wrap;
    gap: 8px 16px;
    color: #909399;
    font-size: 12.5px;
}

.meta-target {
    color: #e6a23c;
    font-weight: 600;
}

.load-error {
    margin-bottom: 16px;
}

.empty-box {
    padding: 40px 0;
}

.pager {
    display: flex;
    justify-content: center;
    margin-top: 26px;
}

.score-hint {
    margin-left: 10px;
    color: #909399;
    font-size: 12px;
}

.detail-head {
    display: flex;
    align-items: center;
    gap: 10px;
}

.detail-head h2 {
    margin: 0;
    font-size: 20px;
}

.detail-content {
    margin: 14px 0 18px;
    color: #606266;
    white-space: pre-wrap;
    line-height: 1.8;
}

.detail-meta {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin: 0;
    font-size: 13.5px;
}

.detail-meta div {
    display: flex;
    gap: 10px;
}

.detail-meta dt {
    flex: 0 0 70px;
    color: #909399;
}

.detail-meta dd {
    margin: 0;
    color: #303133;
}

:deep(.responsive-dialog) {
    max-width: 92vw;
}

@media (max-width: 640px) {
    .page-head {
        align-items: flex-start;
        flex-direction: column;
    }

    .tabs {
        gap: 8px;
    }

    .interest-filter {
        width: 100%;
        order: 3;
        margin-left: 0;
    }

    .tab-count {
        margin-left: auto;
    }
}
</style>