<template>
    <CommunityPage active="teams">
        <div class="page-head">
            <div class="page-head-main">
                <router-link to="/" class="back-link">← 返回首页</router-link>
                <h1>组队活动</h1>
                <p>按兴趣找到同好，一起参加线下活动。</p>
            </div>
            <el-button type="primary" round size="large" @click="openPublish">＋ 发起组队</el-button>
        </div>

        <div class="filter-bar">
            <el-select
                v-model="selectedInterestId"
                class="filter-interest"
                placeholder="全部兴趣"
                clearable
                @change="handleFilterChange"
            >
                <el-option
                    v-for="interest in interests"
                    :key="interest.id"
                    :label="interest.name"
                    :value="interest.id"
                />
            </el-select>

            <el-button v-if="selectedInterestId" link type="primary" @click="resetFilter">重置</el-button>

            <span class="filter-result">
                共 <strong>{{ total }}</strong> 个活动
                <template v-if="activeInterestName"> · 兴趣「{{ activeInterestName }}」</template>
            </span>
        </div>

        <el-alert
            v-if="errorMessage"
            type="warning"
            :closable="false"
            show-icon
            :title="errorMessage"
            class="load-error"
        >
            <el-button link type="primary" @click="fetchActivities">重新加载</el-button>
        </el-alert>

        <div v-if="loading" class="activity-grid">
            <div v-for="index in 3" :key="index" class="skeleton-card">
                <el-skeleton :rows="4" animated />
            </div>
        </div>

        <div v-else-if="activities.length" class="activity-grid">
            <article
                v-for="activity in activities"
                :key="activity.id"
                class="activity-card"
                @click="openDetail(activity)"
            >
                <div class="card-tags">
                    <span class="interest-tag" :style="interestStyle(activity)">
                        {{ activity.interestName ? `# ${activity.interestName}` : '未关联兴趣' }}
                    </span>
                    <el-tag :type="statusType(activity.status)" size="small" effect="light">
                        {{ activity.status || '招募中' }}
                    </el-tag>
                </div>

                <h3 class="card-title">{{ activity.title }}</h3>
                <p class="card-desc">{{ excerpt(activity.description) || '发起人还没有填写活动描述。' }}</p>

                <dl class="card-meta">
                    <div>
                        <dt>时间</dt>
                        <dd>{{ formatDate(activity.eventDate) || '待定' }}</dd>
                    </div>
                    <div>
                        <dt>地点</dt>
                        <dd>{{ activity.venue || '待定' }}</dd>
                    </div>
                    <div>
                        <dt>人数</dt>
                        <dd>{{ activity.signupCount || 0 }} / {{ activity.capacity }} 人</dd>
                    </div>
                </dl>

                <div class="card-footer">
                    <span class="detail-hint">点击查看详情 →</span>
                </div>
            </article>
        </div>

        <div v-else-if="!errorMessage" class="empty-box">
            <el-empty :description="selectedInterestId ? '该兴趣下还没有组队活动，换个兴趣看看？' : '还没有组队活动，来发起第一个吧'">
                <el-button v-if="selectedInterestId" @click="resetFilter">查看全部活动</el-button>
                <el-button v-else type="primary" @click="openPublish">发起组队</el-button>
            </el-empty>
        </div>

        <!-- 活动详情 -->
        <el-dialog v-model="showDetail" title="活动详情" width="520px">
            <template v-if="currentDetail">
                <div class="detail-tags">
                    <span class="interest-tag" :style="interestStyle(currentDetail)">
                        {{ currentDetail.interestName ? `# ${currentDetail.interestName}` : '未关联兴趣' }}
                    </span>
                    <el-tag :type="statusType(currentDetail.status)" size="small" effect="light">
                        {{ currentDetail.status || '招募中' }}
                    </el-tag>
                </div>

                <h2 class="detail-title">{{ currentDetail.title }}</h2>
                <p class="detail-desc">{{ currentDetail.description || '发起人还没有填写活动描述。' }}</p>

                <dl class="detail-meta">
                    <div>
                        <dt>活动时间</dt>
                        <dd>{{ formatDate(currentDetail.eventDate) || '待定' }}</dd>
                    </div>
                    <div>
                        <dt>集合地点</dt>
                        <dd>{{ currentDetail.venue || '待定' }}</dd>
                    </div>
                    <div>
                        <dt>报名人数</dt>
                        <dd>{{ currentDetail.signupCount || 0 }} / {{ currentDetail.capacity }} 人</dd>
                    </div>
                    <div>
                        <dt>发布时间</dt>
                        <dd>{{ formatDateTime(currentDetail.createTime) }}</dd>
                    </div>
                </dl>
            </template>

            <template #footer>
                <div class="detail-footer">
                    <el-tag
                        v-if="myApplicationStatus"
                        :type="applicationTagType(myApplicationStatus)"
                        size="small"
                        effect="light"
                    >
                        我的申请：{{ myApplicationStatus }}
                    </el-tag>
                    <div class="detail-footer-actions">
                        <el-button @click="showDetail = false">关闭</el-button>
                        <template v-if="isDetailOwner">
                            <el-button type="primary" plain @click="openApplications">
                                管理申请
                            </el-button>
                            <el-button
                                v-if="currentDetail.status !== '已关闭'"
                                type="warning"
                                plain
                                :loading="isUpdating"
                                @click="closeCurrent"
                            >
                                取消活动
                            </el-button>
                            <el-button type="danger" plain :loading="isDeleting" @click="deleteCurrent">
                                删除活动
                            </el-button>
                        </template>
                        <el-button v-else-if="!isLoggedIn" type="primary" @click="goLogin">
                            登录后报名
                        </el-button>
                        <el-button v-else-if="currentDetail.status === '已关闭'" disabled>
                            活动已关闭
                        </el-button>
                        <el-button
                            v-else-if="!myApplicationStatus || myApplicationStatus === '已拒绝'"
                            type="primary"
                            :loading="isApplying"
                            @click="applyCurrent"
                        >
                            {{ myApplicationStatus === '已拒绝' ? '重新申请' : '申请加入' }}
                        </el-button>
                        <el-button
                            v-else-if="myApplicationStatus === '待处理'"
                            :loading="isApplying"
                            @click="withdrawCurrent"
                        >
                            撤回申请
                        </el-button>
                        <el-button
                            v-else-if="myApplicationStatus === '已通过'"
                            type="danger"
                            plain
                            :loading="isApplying"
                            @click="withdrawCurrent"
                        >
                            退出组队
                        </el-button>
                    </div>
                </div>
            </template>
        </el-dialog>

        <!-- 发起组队 -->
        <el-dialog v-model="showPublish" title="发起组队" width="520px" :close-on-click-modal="false">
            <el-form label-position="top">
                <el-form-item label="活动主题" required>
                    <el-input
                        v-model="form.title"
                        placeholder="例如：周末剧本杀组队"
                        maxlength="100"
                        show-word-limit
                    />
                </el-form-item>

                <el-form-item label="所属兴趣" required>
                    <el-select v-model="form.interestId" placeholder="请选择兴趣" class="full-width">
                        <el-option
                            v-for="interest in interests"
                            :key="interest.id"
                            :label="interest.name"
                            :value="interest.id"
                        />
                    </el-select>
                </el-form-item>

                <el-form-item label="活动时间">
                    <el-date-picker
                        v-model="form.eventDate"
                        type="date"
                        value-format="YYYY-MM-DD"
                        placeholder="选择活动日期"
                        class="full-width"
                    />
                </el-form-item>

                <el-form-item label="集合地点">
                    <el-input v-model="form.venue" placeholder="例如：迷之屋体验馆" maxlength="100" />
                </el-form-item>

                <el-form-item label="人数上限" required>
                    <el-input-number v-model="form.capacity" :min="1" :max="999" class="full-width" />
                </el-form-item>

                <el-form-item label="活动说明">
                    <el-input
                        v-model="form.description"
                        type="textarea"
                        :rows="3"
                        placeholder="介绍一下活动安排、集合方式或对队友的期待"
                        maxlength="500"
                        show-word-limit
                    />
                </el-form-item>
            </el-form>

            <template #footer>
                <el-button @click="showPublish = false">取消</el-button>
                <el-button type="primary" :loading="isSaving" @click="submitForm">发布</el-button>
            </template>
        </el-dialog>

        <!-- 管理申请 -->
        <el-dialog v-model="showApplications" title="管理申请" width="560px">
            <div v-if="applicationsLoading" class="applications-loading">
                <el-skeleton :rows="4" animated />
            </div>
            <el-empty v-else-if="!applications.length" description="还没有人申请加入" />
            <div v-else class="application-list">
                <div v-for="application in applications" :key="application.id" class="application-item">
                    <div class="application-main">
                        <span class="application-name">
                            {{ application.applicantName || `用户 #${application.userId}` }}
                        </span>
                        <el-tag :type="applicationTagType(application.status)" size="small" effect="light">
                            {{ application.status }}
                        </el-tag>
                    </div>
                    <div class="application-actions">
                        <span class="application-time">{{ formatDateTime(application.createTime) }}</span>
                        <template v-if="application.status === '待处理'">
                            <el-button
                                size="small"
                                type="primary"
                                :loading="reviewingId === application.id"
                                @click="reviewApplication(application, '已通过')"
                            >
                                通过
                            </el-button>
                            <el-button
                                size="small"
                                :disabled="reviewingId === application.id"
                                @click="reviewApplication(application, '已拒绝')"
                            >
                                拒绝
                            </el-button>
                        </template>
                    </div>
                </div>
            </div>
            <template #footer>
                <el-button @click="showApplications = false">关闭</el-button>
            </template>
        </el-dialog>
    </CommunityPage>
</template>

<script setup>
    import { computed, onMounted, ref } from 'vue'
    import { useRoute, useRouter } from 'vue-router'
    import { ElMessage, ElMessageBox } from 'element-plus'
    import CommunityPage from '../components/CommunityPage.vue'
    import { getInterestListApi } from '../api/interest'
    import { createTeamActivityApi, updateTeamActivityApi, deleteTeamActivityApi, getTeamActivitiesApi, getTeamActivityDetailApi, applyTeamActivityApi, withdrawTeamActivityApi, getTeamApplicationsApi, reviewTeamApplicationApi } from '../api/team'

    const route = useRoute()
    const router = useRouter()

    const interests = ref([])
    const activities = ref([])
    const selectedInterestId = ref('')
    const loading = ref(false)
    const errorMessage = ref('')

    const showDetail = ref(false)
    const showPublish = ref(false)
    const isSaving = ref(false)
    const isUpdating = ref(false)
    const isDeleting = ref(false)
    const currentDetail = ref(null)

    const isApplying = ref(false)
    const myApplicationStatus = ref(null)
    const showApplications = ref(false)
    const applications = ref([])
    const applicationsLoading = ref(false)
    const reviewingId = ref(null)

    const emptyForm = () => ({
    title: '',
    interestId: null,
    eventDate: '',
    venue: '',
    capacity: 4,
    description: ''
    })

    const form = ref(emptyForm())

    const total = computed(() => activities.value.length)

    const activeInterestName = computed(() => {
    const target = interests.value.find((item) => item.id === Number(selectedInterestId.value))
    return target ? target.name : ''
    })

    const isLoggedIn = computed(() => Boolean(localStorage.getItem('token')))

    const isDetailOwner = computed(() => {
    if (!currentDetail.value) return false
    return String(localStorage.getItem('user_id') || '') === String(currentDetail.value.userId)
    })

    const fetchActivities = async () => {
    loading.value = true
    errorMessage.value = ''
    try {
    const res = await getTeamActivitiesApi(selectedInterestId.value || undefined)
    activities.value = res.data || []
    } catch (error) {
    console.error('组队活动加载失败', error)
    errorMessage.value = '组队活动加载失败，请检查后端服务后重试。'
    activities.value = []
    } finally {
    loading.value = false
    }
    }

    const loadInterests = async () => {
    try {
    const res = await getInterestListApi()
    interests.value = res.data || []
    } catch (error) {
    console.error('兴趣列表加载失败', error)
    }
    }

    const syncQuery = () => {
    router.replace({
    path: '/teams',
    query: selectedInterestId.value ? { interest: String(selectedInterestId.value) } : {}
    })
    }

    const handleFilterChange = () => {
    syncQuery()
    fetchActivities()
    }

    const resetFilter = () => {
    selectedInterestId.value = ''
    handleFilterChange()
    }

    const openDetail = async (activity) => {
    currentDetail.value = activity
    myApplicationStatus.value = activity.myApplicationStatus || null
    showDetail.value = true
    try {
    const res = await getTeamActivityDetailApi(activity.id)
    if (res.data) {
    currentDetail.value = res.data
    myApplicationStatus.value = res.data.myApplicationStatus || null
    }
    } catch (error) {
    console.error('活动详情加载失败', error)
    }
    }

    const refreshDetail = async () => {
    if (!currentDetail.value) return
    try {
    const res = await getTeamActivityDetailApi(currentDetail.value.id)
    if (res.data) {
    currentDetail.value = res.data
    myApplicationStatus.value = res.data.myApplicationStatus || null
    }
    } catch (error) {
    console.error('活动详情加载失败', error)
    }
    await fetchActivities()
    }

    const goLogin = () => {
    ElMessage.warning('登录后才能报名')
    router.push({ path: '/login', query: { redirect: route.fullPath } })
    }

    const applyCurrent = async () => {
    if (!isLoggedIn.value) {
    goLogin()
    return
    }
    isApplying.value = true
    try {
    await applyTeamActivityApi(currentDetail.value.id)
    ElMessage.success('申请已提交，等待发布者处理')
    await refreshDetail()
    } catch (error) {
    console.error('申请加入失败', error)
    } finally {
    isApplying.value = false
    }
    }

    const withdrawCurrent = async () => {
    isApplying.value = true
    try {
    const wasJoined = myApplicationStatus.value === '已通过'
    await withdrawTeamActivityApi(currentDetail.value.id)
    ElMessage.success(wasJoined ? '已退出组队' : '已撤回申请')
    await refreshDetail()
    } catch (error) {
    console.error('撤回申请失败', error)
    } finally {
    isApplying.value = false
    }
    }

    const fetchApplications = async () => {
    if (!currentDetail.value) return
    applicationsLoading.value = true
    try {
    const res = await getTeamApplicationsApi(currentDetail.value.id)
    applications.value = res.data || []
    } catch (error) {
    console.error('申请列表加载失败', error)
    applications.value = []
    } finally {
    applicationsLoading.value = false
    }
    }

    const openApplications = async () => {
    showApplications.value = true
    await fetchApplications()
    }

    const closeCurrent = async () => {
    if (!currentDetail.value) return
    try {
    await ElMessageBox.confirm('确定取消该组队活动吗？取消后状态为「已关闭」，其他人不能再报名，且不可再修改。', '取消活动', {
    type: 'warning', confirmButtonText: '确定取消', cancelButtonText: '返回'
    })
    } catch (e) {
    if (e === 'cancel' || e === 'close') return
    }
    isUpdating.value = true
    try {
    await updateTeamActivityApi(currentDetail.value.id, { status: '已关闭' })
    ElMessage.success('活动已取消')
    showDetail.value = false
    await fetchActivities()
    } catch (error) {
    ElMessage.error(error?.response?.data?.msg || error?.msg || '取消活动失败')
    } finally {
    isUpdating.value = false
    }
    }

    const deleteCurrent = async () => {
    if (!currentDetail.value) return
    try {
    await ElMessageBox.confirm('确定删除该组队活动吗？该活动的报名记录也会一并删除，且不可恢复。', '删除活动', {
    type: 'warning', confirmButtonText: '删除', cancelButtonText: '返回'
    })
    } catch (e) {
    if (e === 'cancel' || e === 'close') return
    }
    isDeleting.value = true
    try {
    await deleteTeamActivityApi(currentDetail.value.id)
    ElMessage.success('活动已删除')
    showDetail.value = false
    await fetchActivities()
    } catch (error) {
    ElMessage.error(error?.response?.data?.msg || error?.msg || '删除活动失败')
    } finally {
    isDeleting.value = false
    }
    }

    const reviewApplication = async (application, status) => {
    reviewingId.value = application.id
    try {
    await reviewTeamApplicationApi(currentDetail.value.id, application.id, status)
    ElMessage.success(status === '已通过' ? '已通过该申请' : '已拒绝该申请')
    await fetchApplications()
    await refreshDetail()
    } catch (error) {
    console.error('审批申请失败', error)
    } finally {
    reviewingId.value = null
    }
    }

    const openPublish = () => {
    if (!localStorage.getItem('token')) {
    ElMessage.warning('登录后才能发起组队')
    router.push({ path: '/login', query: { redirect: route.fullPath } })
    return
    }
    form.value = emptyForm()
    if (selectedInterestId.value) {
    form.value.interestId = selectedInterestId.value
    }
    showPublish.value = true
    }

    const submitForm = async () => {
    const title = String(form.value.title || '').trim()
    if (!title) {
    ElMessage.warning('请填写活动主题')
    return
    }
    if (!form.value.interestId) {
    ElMessage.warning('请选择活动所属兴趣')
    return
    }
    const capacity = Number(form.value.capacity)
    if (!Number.isInteger(capacity) || capacity < 1) {
    ElMessage.warning('人数上限必须为正整数')
    return
    }

    const payload = {
    title,
    interestId: form.value.interestId,
    capacity,
    eventDate: form.value.eventDate || undefined,
    venue: String(form.value.venue || '').trim() || undefined,
    description: String(form.value.description || '').trim() || undefined
    }

    isSaving.value = true
    try {
    await createTeamActivityApi(payload)
    ElMessage.success('组队活动发布成功')
    showPublish.value = false
    selectedInterestId.value = payload.interestId
    syncQuery()
    await fetchActivities()
    } catch (error) {
    console.error('发布组队活动失败', error)
    } finally {
    isSaving.value = false
    }
    }

    const excerpt = (text) => {
    const value = String(text || '').trim()
    if (!value) return ''
    return value.length > 70 ? `${value.slice(0, 70)}…` : value
    }

    const formatDate = (value) => {
    if (!value) return ''
    return String(value).slice(0, 10)
    }

    const formatDateTime = (value) => {
    if (!value) return '未知'
    return String(value).replace('T', ' ').slice(0, 16)
    }

    const statusType = (status) => (status === '已关闭' ? 'info' : 'success')

    const applicationTagType = (status) => {
    if (status === '已通过') return 'success'
    if (status === '已拒绝') return 'danger'
    return 'warning'
    }

    const interestStyle = (activity) => {
    const hue = ((Number(activity.interestId) || 1) * 47) % 360
    return {
    color: `hsl(${hue}, 55%, 38%)`,
    background: `hsl(${hue}, 85%, 95%)`
    }
    }

    onMounted(async () => {
    const queryInterest = Number(route.query.interest)
    selectedInterestId.value = Number.isInteger(queryInterest) && queryInterest > 0 ? queryInterest : ''
    await loadInterests()
    await fetchActivities()
    })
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

    .filter-bar {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 12px;
        padding: 14px 16px;
        margin-bottom: 18px;
        background: #fff;
        border: 1px solid #ebeef5;
        border-radius: 14px;
    }

    .filter-interest {
        width: 180px;
    }

    .filter-result {
        margin-left: auto;
        font-size: 13px;
        color: #909399;
    }

    .filter-result strong {
        color: #409eff;
    }

    .load-error {
        margin-bottom: 14px;
    }

    .activity-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
        gap: 16px;
    }

    .skeleton-card {
        padding: 22px;
        background: #fff;
        border: 1px solid #ebeef5;
        border-radius: 14px;
    }

    .activity-card {
        display: flex;
        flex-direction: column;
        padding: 20px;
        background: #fff;
        border: 1px solid #ebeef5;
        border-radius: 14px;
        cursor: pointer;
        transition: transform 0.18s ease, box-shadow 0.18s ease;
    }

    .activity-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 20px rgba(64, 158, 255, 0.12);
    }

    .card-tags,
    .detail-tags {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 10px;
    }

    .interest-tag {
        padding: 2px 10px;
        font-size: 12px;
        border-radius: 10px;
        white-space: nowrap;
    }

    .card-title {
        margin: 12px 0 6px;
        font-size: 18px;
        color: #1f2d3d;
    }

    .card-desc {
        flex: 1;
        margin: 0 0 14px;
        font-size: 13px;
        line-height: 1.7;
        color: #606266;
        word-break: break-word;
    }

    .card-meta {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 8px 12px;
        margin: 0;
        padding: 12px 0 0;
        border-top: 1px dashed #ebeef5;
    }

    .card-meta div:last-child {
        grid-column: span 2;
    }

    .card-meta dt {
        font-size: 12px;
        color: #a8abb2;
    }

    .card-meta dd {
        margin: 2px 0 0;
        font-size: 13px;
        color: #303133;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }

    .card-footer {
        margin-top: 12px;
        text-align: right;
    }

    .detail-hint {
        font-size: 12px;
        color: #409eff;
    }

    .empty-box {
        padding: 26px 0;
        background: #fff;
        border: 1px solid #ebeef5;
        border-radius: 14px;
    }

    .detail-title {
        margin: 12px 0 8px;
        font-size: 22px;
        color: #1f2d3d;
    }

    .detail-desc {
        margin: 0 0 16px;
        font-size: 14px;
        line-height: 1.8;
        color: #606266;
        word-break: break-word;
    }

    .detail-meta {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 12px 20px;
        margin: 0;
        padding: 14px 16px;
        background: #f7f9fc;
        border-radius: 12px;
    }

    .detail-meta dt {
        font-size: 12px;
        color: #a8abb2;
    }

    .detail-meta dd {
        margin: 3px 0 0;
        font-size: 14px;
        color: #303133;
    }

    .full-width {
        width: 100%;
    }

    .detail-footer {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 10px;
    }

    .detail-footer-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-left: auto;
    }

    .detail-footer-actions :deep(.el-button + .el-button) {
        margin-left: 0;
    }

    .applications-loading {
        padding: 8px 0;
    }

    .application-list {
        display: flex;
        flex-direction: column;
        gap: 10px;
    }

    .application-item {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 8px 12px;
        padding: 10px 12px;
        border: 1px solid #ebeef5;
        border-radius: 10px;
    }

    .application-main {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 14px;
        color: #303133;
    }

    .application-actions {
        display: flex;
        align-items: center;
        gap: 8px;
        margin-left: auto;
    }

    .application-actions :deep(.el-button + .el-button) {
        margin-left: 0;
    }

    .application-time {
        font-size: 12px;
        color: #a8abb2;
    }

    @media (max-width: 720px) {
        .page-head {
            flex-direction: column;
            align-items: flex-start;
        }

        .page-head h1 {
            font-size: 24px;
        }

        .filter-interest {
            flex: 1;
            width: auto;
        }

        .filter-result {
            width: 100%;
            margin-left: 0;
        }

        .activity-grid {
            grid-template-columns: 1fr;
        }
    }
</style>
