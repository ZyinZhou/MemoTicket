<template>
    <CommunityPage :active="isEdit ? 'shares' : 'feed'">
        <div class="page-head">
            <router-link :to="isEdit ? `/share/${editId}` : '/community/feed'" class="back-link">
                {{ isEdit ? '← 返回分享详情' : '← 返回社区动态' }}
            </router-link>
            <h1>{{ isEdit ? '编辑体验分享' : '发布体验分享' }}</h1>
            <p>{{ isEdit ? '修改后会立即更新到社区动态，点赞、评论和发布时间保持不变。' : '记录真实的感受：好在哪里、踩了什么坑、值不值得推荐。' }}</p>
        </div>

        <el-alert
            v-if="optionsError"
            class="inline-error"
            type="warning"
            show-icon
            :closable="false"
            :title="optionsError"
        >
            <el-button link type="primary" @click="loadOptions">重新加载选项</el-button>
        </el-alert>

        <div class="create-layout">
            <!-- 表单 -->
            <el-card class="form-card" shadow="never" v-loading="loadingShare || optionsLoading">
                <div v-if="editError" class="edit-error-box">
                    <el-empty :description="editError" :image-size="90">
                        <el-button type="primary" @click="loadExisting">重新加载</el-button>
                        <el-button @click="router.push('/my/shares')">返回我的分享</el-button>
                    </el-empty>
                </div>

                <el-form
                    v-else
                    ref="formRef"
                    :model="form"
                    :rules="rules"
                    label-position="top"
                    @submit.prevent
                >
                    <el-form-item label="分享标题" prop="title">
                        <el-input
                            v-model="form.title"
                            maxlength="40"
                            show-word-limit
                            placeholder="一句话说清楚这次体验，比如：IMAX 二刷《奥本海默》，声音先于画面击中我"
                        />
                    </el-form-item>

                    <div class="form-row">
                        <el-form-item label="所属兴趣" prop="interestId" class="form-col">
                            <el-select
                                v-model="form.interestId"
                                placeholder="选择兴趣分类"
                                style="width: 100%"
                                :loading="optionsLoading"
                            >
                                <el-option
                                    v-for="interest in interests"
                                    :key="interest.id"
                                    :label="interest.name"
                                    :value="interest.id"
                                >
                                    <span>{{ interest.icon || '🌟' }} {{ interest.name }}</span>
                                </el-option>
                            </el-select>
                            <p v-if="optionsLoaded && !optionsLoading && !interests.length && !optionsError" class="field-hint">
                                暂无可选兴趣分类，请稍后重试
                            </p>
                        </el-form-item>

                        <el-form-item label="关联我的票根（可选）" class="form-col">
                            <el-select
                                v-model="form.ticketId"
                                placeholder="从我的票夹中选择"
                                clearable
                                style="width: 100%"
                                :loading="optionsLoading"
                                @change="handleTicketChange"
                            >
                                <el-option
                                    v-for="ticket in tickets"
                                    :key="ticket.id"
                                    :label="ticketOptionLabel(ticket)"
                                    :value="ticket.id"
                                />
                            </el-select>
                            <div v-if="selectedTicket" class="selected-ticket">
                                <span class="selected-ticket-icon">🎫</span>
                                <div class="selected-ticket-info">
                                    <strong>{{ selectedTicket.title }}</strong>
                                    <span>
                                        {{ selectedTicket.type || '体验' }}
                                        <template v-if="selectedTicket.eventDate"> · {{ selectedTicket.eventDate }}</template>
                                        <template v-if="selectedTicket.venue"> · {{ selectedTicket.venue }}</template>
                                    </span>
                                </div>
                                <button type="button" class="selected-ticket-clear" @click="clearTicket">取消关联</button>
                            </div>
                            <p v-if="optionsLoaded && !optionsLoading && !tickets.length" class="field-hint">
                                我的票夹还是空的，<router-link to="/ticket/edit">先记录一张票根</router-link>
                            </p>
                        </el-form-item>
                    </div>

                    <el-form-item label="我的评分" prop="rating">
                        <el-rate
                            v-model="form.rating"
                            show-text
                            :texts="['避雷', '较差', '还行', '推荐', '神作']"
                        />
                    </el-form-item>

                    <el-form-item label="标签（最多 5 个，可直接输入新标签）">
                        <el-select
                            v-model="form.tags"
                            multiple
                            filterable
                            allow-create
                            default-first-option
                            :multiple-limit="5"
                            placeholder="如：IMAX、避雷、二刷"
                            style="width: 100%"
                        />
                    </el-form-item>

                    <el-form-item label="分享正文" prop="content">
                        <el-input
                            v-model="form.content"
                            type="textarea"
                            :rows="9"
                            maxlength="1000"
                            show-word-limit
                            placeholder="可以分段写：这次体验的背景、最打动你的细节、面向同好的建议……"
                        />
                    </el-form-item>

                    <el-form-item label="配图链接（可选，最多 3 张）">
                        <div class="image-input-row">
                            <el-input
                                v-model="imageInput"
                                placeholder="粘贴图片 URL，例如 https://example.com/poster.jpg"
                                @keyup.enter="addImage"
                            />
                            <el-button :disabled="form.images.length >= 3" @click="addImage">添加</el-button>
                        </div>

                        <div v-if="form.images.length" class="image-preview-list">
                            <div v-for="(image, index) in form.images" :key="`${image}-${index}`" class="image-preview-item">
                                <el-image :src="image" fit="cover" class="image-preview" />
                                <button type="button" class="image-remove" @click="removeImage(index)">×</button>
                            </div>
                        </div>
                    </el-form-item>

                    <el-alert
                        v-if="submitError"
                        class="submit-error"
                        type="error"
                        show-icon
                        :closable="false"
                        :title="submitError"
                    />

                    <div class="form-actions">
                        <el-button type="primary" size="large" :loading="submitting" @click="handleSubmit">
                            {{ submitting ? (isEdit ? '保存中…' : '发布中…') : (isEdit ? '保存修改' : '发布分享') }}
                        </el-button>
                        <el-button v-if="!isEdit" size="large" @click="resetForm">清空</el-button>
                        <el-button size="large" text @click="goBack">取消</el-button>
                    </div>
                </el-form>
            </el-card>

            <!-- 实时预览 -->
            <aside class="preview-column">
                <div class="preview-card">
                    <div class="preview-title">
                        <span>实时预览</span>
                        <span class="preview-hint">别人看到的样子</span>
                    </div>
                    <ShareCard :share="previewShare" :clickable="false" />
                </div>

                <div class="tips-card">
                    <h3>写作小提示</h3>
                    <ul>
                        <li>标题写清楚“看了/玩了/去了什么”，方便同好搜索。</li>
                        <li>关联票根后，评分、地点、日期会自动带入。</li>
                        <li>具体细节比空泛夸赞更有用，比如座位、路线、设备。</li>
                        <li>有避雷信息时，请在正文里明确写出来。</li>
                    </ul>
                </div>
            </aside>
        </div>
    </CommunityPage>
</template>

<script setup>
    import { computed, onMounted, reactive, ref, watch } from 'vue'
    import { useRoute, useRouter } from 'vue-router'
    import { ElMessage } from 'element-plus'
    import CommunityPage from '../components/CommunityPage.vue'
    import ShareCard from '../components/ShareCard.vue'
    import {
        createShareApi,
        getCommunityInterestsApi,
        getShareDetailApi,
        getShareableTicketsApi,
        updateShareApi
    } from '../api/community'

    const route = useRoute()
    const router = useRouter()

    const formRef = ref(null)
    const submitting = ref(false)
    const loadingShare = ref(false)
    const optionsLoading = ref(false)
    const optionsError = ref('')
    const submitError = ref('')
    const editError = ref('')
    const optionsLoaded = ref(false)
    const interests = ref([])
    const tickets = ref([])
    const imageInput = ref('')
    const editingCreateTime = ref('')

    const isEdit = computed(() => Boolean(route.params.id))
    const editId = computed(() => route.params.id)

    const form = reactive({
    title: '',
    interestId: '',
    ticketId: '',
    rating: 5,
    tags: [],
    images: [],
    content: ''
    })

    const rules = {
    title: [
    { required: true, message: '请输入分享标题', trigger: 'blur' },
    { min: 2, max: 40, message: '标题长度在 2 到 40 个字符', trigger: 'blur' }
    ],
    interestId: [{ required: true, message: '请选择所属兴趣', trigger: 'change' }],
    rating: [{ required: true, message: '请给出评分', trigger: 'change' }],
    content: [
    { required: true, message: '请填写分享正文', trigger: 'blur' },
    { min: 20, message: '正文至少 20 个字，多写点细节吧', trigger: 'blur' },
    { max: 1000, message: '正文不能超过 1000 个字', trigger: 'blur' }
    ]
    }

    const selectedTicket = computed(() =>
    tickets.value.find((ticket) => ticket.id === Number(form.ticketId)) || null
    )

    const selectedInterest = computed(() =>
    interests.value.find((interest) => interest.id === Number(form.interestId)) || null
    )

    // 预览用的分享对象，字段与动态卡片保持一致
    const previewShare = computed(() => ({
    id: 0,
    title: form.title || '你的体验标题会显示在这里',
    content: form.content || '正文预览：写清楚这次体验的背景、最打动你的细节，以及给同好的建议。',
    author: {
    nickname: localStorage.getItem('nickname') || '我'
    },
    interestId: form.interestId || null,
    interestName: selectedInterest.value ? selectedInterest.value.name : '',
    rating: form.rating,
    tags: form.tags,
    images: form.images,
    ticket: selectedTicket.value
    ? {
    id: selectedTicket.value.id,
    title: selectedTicket.value.title,
    type: selectedTicket.value.type
    }
    : null,
    likeCount: 0,
    favoriteCount: 0,
    commentCount: 0,
    liked: false,
    favorited: false,
    createTime: editingCreateTime.value || new Date().toISOString()
    }))

    // 选项分开加载：一个失败不影响另一个可用
    const loadOptions = async () => {
    optionsLoading.value = true
    optionsError.value = ''
    const previousTicket = tickets.value.find(
    (item) => Number(item.id) === Number(form.ticketId)
    )
    try {
    const [interestResult, ticketResult] = await Promise.allSettled([
    getCommunityInterestsApi(),
    getShareableTicketsApi()
    ])
    const failed = []

    if (interestResult.status === 'fulfilled') {
    interests.value = interestResult.value.data || []
    } else {
    interests.value = []
    failed.push('兴趣分类')
    console.error('兴趣分类加载失败', interestResult.reason)
    }

    if (ticketResult.status === 'fulfilled') {
    tickets.value = ticketResult.value.data || []
    } else {
    tickets.value = []
    failed.push('我的票根')
    console.error('票根加载失败', ticketResult.reason)
    }

    // 重新加载选项时保留当前已选中票根的回显（可能已不在票夹里）
    if (previousTicket && !tickets.value.some((item) => Number(item.id) === Number(previousTicket.id))) {
    tickets.value.unshift(previousTicket)
    }

    if (failed.length) {
    optionsError.value = `${failed.join('、')}加载失败，可点击重试；其余内容仍可正常填写`
    }
    } finally {
    optionsLoading.value = false
    optionsLoaded.value = true
    }
    }

    // 编辑模式：校验作者身份并回填表单
    const loadExisting = async () => {
    loadingShare.value = true
    editError.value = ''
    try {
    const res = await getShareDetailApi(editId.value)
    const data = res.data
    if (!data) {
    editError.value = '该分享不存在或已被删除'
    return
    }
    if (Number(data.author?.id) !== Number(localStorage.getItem('user_id'))) {
    ElMessage.warning('只能编辑自己发布的分享')
    router.replace(`/share/${editId.value}`)
    return
    }

    // 关联票根可能不在当前票夹里（票根被删或演示数据），补一个只读选项用于回显
    if (data.ticket?.id && !tickets.value.some((item) => Number(item.id) === Number(data.ticket.id))) {
    tickets.value.unshift({ ...data.ticket, isSnapshot: true })
    }

    Object.assign(form, {
    title: data.title || '',
    interestId: data.interestId ?? '',
    ticketId: data.ticket?.id ?? '',
    rating: data.rating || 5,
    tags: [...(data.tags || [])],
    images: [...(data.images || [])],
    content: data.content || ''
    })
    editingCreateTime.value = data.createTime || ''
    } catch (error) {
    console.error('分享加载失败', error)
    editError.value = '分享加载失败，请稍后重试'
    } finally {
    loadingShare.value = false
    }
    }

    // 从「我的票夹」点击「分享」进入时，自动选中对应票根并带入标题、评分与标签
    const applyTicketFromQuery = () => {
    const raw = route.query.ticketId
    if (!raw || isEdit.value) return

    const ticketId = Number(raw)
    if (!Number.isFinite(ticketId)) return

    if (!tickets.value.some((item) => Number(item.id) === ticketId)) {
    ElMessage.warning('未找到该票根，请重新选择')
    return
    }

    form.ticketId = ticketId
    handleTicketChange(ticketId, { silent: true })
    ElMessage.success('已带入票根信息，补充内容即可发布')
    }

    const initialize = async () => {
    await loadOptions()
    if (isEdit.value) {
    await loadExisting()
    return
    }
    applyTicketFromQuery()
    }

    const ticketOptionLabel = (ticket) => {
    const base = `${ticket.title}（${ticket.type || '体验'}）`
    return ticket.isSnapshot ? `${base} · 票夹中已删除` : base
    }

    const handleTicketChange = (ticketId, options = {}) => {
    if (!ticketId) {
    if (!options.silent) {
    ElMessage.info('已取消关联票根')
    }
    return
    }

    const ticket = tickets.value.find((item) => Number(item.id) === Number(ticketId))
    if (!ticket) return

    if (!form.title.trim()) {
    form.title = `${ticket.title} · 体验分享`
    }
    if (ticket.rating) {
    form.rating = ticket.rating
    }
    if (ticket.type && !form.tags.includes(ticket.type) && form.tags.length < 5) {
    form.tags.push(ticket.type)
    }

    if (!options.silent) {
    ElMessage.info(
    ticket.isSnapshot
    ? `已关联历史票根「${ticket.title}」`
    : `已关联票根「${ticket.title}」，评分和类型标签已自动带入`
    )
    }
    }

    const clearTicket = () => {
    form.ticketId = ''
    ElMessage.info('已取消关联票根')
    }

    const addImage = () => {
    const url = imageInput.value.trim()
    if (!url) {
    ElMessage.warning('请先粘贴图片链接')
    return
    }
    if (!/^https?:\/\//i.test(url)) {
    ElMessage.warning('图片链接需要以 http:// 或 https:// 开头')
    return
    }
    if (form.images.length >= 3) {
    ElMessage.warning('最多添加 3 张配图')
    return
    }
    if (form.images.includes(url)) {
    ElMessage.warning('这张图已经添加过了')
    return
    }
    form.images.push(url)
    imageInput.value = ''
    }

    const removeImage = (index) => {
    form.images.splice(index, 1)
    }

    const handleSubmit = () => {
    formRef.value.validate(async (valid) => {
    if (!valid) return
    submitError.value = ''
    if (!localStorage.getItem('token')) {
    ElMessage.warning('登录后才能发布分享')
    router.push({ path: '/login', query: { redirect: route.fullPath } })
    return
    }

    const payload = {
    title: form.title.trim(),
    content: form.content.trim(),
    interestId: form.interestId,
    ticketId: form.ticketId || null,
    rating: form.rating,
    tags: form.tags,
    images: form.images
    }

    submitting.value = true
    try {
    if (isEdit.value) {
    const res = await updateShareApi(editId.value, payload)
    if (res.data === null) {
    submitError.value = '保存失败，可能没有编辑权限或分享已被删除'
    ElMessage.error(submitError.value)
    return
    }
    ElMessage.success('修改已保存')
    router.push(`/share/${editId.value}`)
    return
    }

    const res = await createShareApi(payload)
    if (res.data === null) {
    submitError.value = '发布失败，请稍后重试'
    ElMessage.error(submitError.value)
    return
    }
    ElMessage.success('分享发布成功')
    const newId = res.data?.id
    router.push(newId ? `/share/${newId}` : '/community/feed')
    } catch (error) {
    console.error(isEdit.value ? '保存失败' : '发布失败', error)
    submitError.value = isEdit.value
    ? '保存失败，请检查网络后重试'
    : '发布失败，请检查网络后重试'
    } finally {
    submitting.value = false
    }
    })
    }

    const resetForm = () => {
    formRef.value?.resetFields()
    form.tags = []
    form.images = []
    form.rating = 5
    form.ticketId = ''
    imageInput.value = ''
    editingCreateTime.value = ''
    editError.value = ''
    submitError.value = ''
    }

    const goBack = () => {
    if (isEdit.value) {
    router.push(`/share/${editId.value}`)
    } else {
    router.push('/community/feed')
    }
    }

    // 从票夹/其他入口带 ticketId 跳转时，参数变化也能重新带入
    watch(
    () => route.query.ticketId,
    (value) => {
    if (value && !isEdit.value) {
    applyTicketFromQuery()
    }
    }
    )

    // 同一组件在「发布」与「编辑」路由间切换时重新初始化
    watch(
    () => route.name,
    (name) => {
    if (name === 'ShareEdit') {
    initialize()
    } else if (name === 'ShareCreate') {
    resetForm()
    }
    }
    )

    onMounted(initialize)
</script>

<style scoped>
    .page-head {
        margin-bottom: 22px;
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
        margin: 8px 0 4px;
        font-size: 30px;
        font-weight: 700;
        color: #1f2d3d;
    }

    .page-head p {
        margin: 0;
        font-size: 14px;
        color: #909399;
    }

    .create-layout {
        display: flex;
        align-items: flex-start;
        gap: 22px;
    }

    .form-card {
        flex: 1;
        min-width: 0;
        border-radius: 14px;
    }

    .inline-error {
        margin-bottom: 16px;
    }

    .edit-error-box {
        padding: 24px 0;
    }

    .form-card :deep(.el-card__body) {
        padding: 26px 28px;
    }

    .form-card :deep(.el-form-item__label) {
        font-weight: 600;
        color: #303133;
    }

    .form-row {
        display: flex;
        gap: 16px;
    }

    .form-col {
        flex: 1;
        min-width: 0;
    }

    .field-hint {
        margin: 6px 0 0;
        font-size: 12px;
        line-height: 1.5;
        color: #909399;
    }

    .field-hint a {
        color: #409eff;
        text-decoration: none;
    }

    .image-input-row {
        display: flex;
        gap: 10px;
        width: 100%;
    }

    .image-preview-list {
        display: flex;
        gap: 10px;
        margin-top: 12px;
    }

    .image-preview-item {
        position: relative;
        width: 96px;
        height: 96px;
    }

    .image-preview {
        width: 96px;
        height: 96px;
        border-radius: 8px;
        border: 1px solid #ebeef5;
    }

    .image-remove {
        position: absolute;
        top: -6px;
        right: -6px;
        width: 22px;
        height: 22px;
        font-size: 14px;
        line-height: 1;
        color: #fff;
        background: #f56c6c;
        border: none;
        border-radius: 50%;
        cursor: pointer;
    }

    .form-actions {
        display: flex;
        align-items: center;
        gap: 10px;
        margin-top: 8px;
    }

    .submit-error {
        margin-top: 12px;
    }

    .selected-ticket {
        display: flex;
        align-items: flex-start;
        gap: 8px;
        width: 100%;
        margin-top: 8px;
        padding: 8px 10px;
        text-align: left;
        background: #f2f8ff;
        border: 1px solid #d9ecff;
        border-radius: 8px;
    }

    .selected-ticket-icon {
        margin-top: 1px;
        font-size: 16px;
    }

    .selected-ticket-info {
        flex: 1;
        min-width: 0;
        display: flex;
        flex-direction: column;
        align-items: flex-start;
        gap: 1px;
    }

    .selected-ticket-info strong {
        display: block;
        max-width: 100%;
        font-size: 13px;
        font-weight: 600;
        line-height: 1.5;
        color: #1f2d3d;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }

    .selected-ticket-info span {
        display: block;
        font-size: 12px;
        line-height: 1.5;
        color: #909399;
        word-break: break-all;
    }

    .selected-ticket-clear {
        flex-shrink: 0;
        padding: 2px 6px;
        font-family: inherit;
        font-size: 12px;
        color: #409eff;
        background: none;
        border: none;
        cursor: pointer;
    }

    .selected-ticket-clear:hover {
        text-decoration: underline;
    }

    .preview-column {
        position: sticky;
        top: 84px;
        display: flex;
        flex-direction: column;
        gap: 16px;
        width: 340px;
        flex-shrink: 0;
    }

    .preview-card {
        padding: 18px;
        background: linear-gradient(160deg, #f2f7ff, #ffffff);
        border: 1px solid #e6ecf9;
        border-radius: 16px;
    }

    .preview-title {
        display: flex;
        align-items: baseline;
        justify-content: space-between;
        margin-bottom: 12px;
        font-size: 14px;
        font-weight: 600;
        color: #303133;
    }

    .preview-hint {
        font-size: 12px;
        font-weight: 400;
        color: #a8abb2;
    }

    .tips-card {
        padding: 20px;
        background: #fff;
        border: 1px solid #ebeef5;
        border-radius: 16px;
    }

    .tips-card h3 {
        margin: 0 0 10px;
        font-size: 15px;
        font-weight: 600;
        color: #1f2d3d;
    }

    .tips-card ul {
        margin: 0;
        padding-left: 16px;
        font-size: 13px;
        line-height: 1.9;
        color: #606266;
    }

    @media (max-width: 980px) {
        .create-layout {
            flex-direction: column-reverse;
        }

        .preview-column {
            position: static;
            width: 100%;
        }

        .form-card :deep(.el-card__body) {
            padding: 20px 16px;
        }

        .form-row {
            flex-direction: column;
            gap: 0;
        }

        .page-head h1 {
            font-size: 24px;
        }
    }
</style>
