<template>
    <CommunityPage active="tickets">
        <div class="ticket-edit-page">
            <el-card v-loading="detailLoading">
                <div v-if="detailError" class="state-box">
                    <el-empty :description="detailError" :image-size="100">
                        <el-button type="primary" @click="loadDetail">重新加载</el-button>
                        <el-button @click="router.push('/tickets')">返回票夹</el-button>
                    </el-empty>
                </div>

                <template v-else>
                    <h2>{{ isEdit ? '编辑票根' : '记录新票根' }}</h2>
                    <p class="sub-title">{{ isEdit ? '修改票根信息与兴趣标签，保存后可在分享中继续关联。' : '记录一次值得回忆的体验，并选择相关的兴趣标签。' }}</p>

                    <el-alert
                        v-if="interestsError"
                        class="form-warning"
                        type="warning"
                        show-icon
                        :closable="false"
                        title="兴趣分类加载失败，暂时无法选择或多选兴趣"
                    >
                        <el-button link type="primary" @click="loadInterests">重新加载兴趣</el-button>
                    </el-alert>

                    <el-alert
                        v-if="submitError"
                        class="form-error"
                        type="error"
                        show-icon
                        :closable="false"
                        :title="submitError"
                    />

                    <el-form :model="form" :rules="rules" ref="formRef" label-width="100px" style="max-width: 600px; margin-top: 24px;">
                        <el-form-item label="体验名称" prop="title">
                            <el-input v-model="form.title" placeholder="如：电影《奥本海默》、剧本杀《青川怪谈》" />
                        </el-form-item>

                        <el-form-item label="体验类型" prop="type">
                            <el-select v-model="form.type" placeholder="请选择类型" style="width: 100%">
                                <el-option label="电影" value="电影" />
                                <el-option label="书籍" value="书籍" />
                                <el-option label="剧本杀" value="剧本杀" />
                                <el-option label="密室" value="密室" />
                                <el-option label="旅游" value="旅游" />
                                <el-option label="游戏" value="游戏" />
                            </el-select>
                        </el-form-item>

                        <el-form-item label="兴趣标签">
                            <el-select
                                v-model="form.interests"
                                multiple
                                filterable
                                clearable
                                placeholder="选择兴趣分类（可多选）"
                                style="width: 100%"
                                :loading="interestsLoading"
                            >
                                <el-option
                                    v-for="item in interestOptions"
                                    :key="item.id"
                                    :label="item.name"
                                    :value="item.id"
                                />
                            </el-select>
                            <p v-if="!interestsLoading && !interestsError && !interestOptions.length" class="field-hint">
                                暂无可选兴趣分类
                            </p>
                        </el-form-item>

                        <el-form-item label="活动日期" prop="event_date">
                            <el-date-picker v-model="form.event_date" type="date" placeholder="选择日期" value-format="YYYY-MM-DD" style="width: 100%" />
                        </el-form-item>

                        <el-form-item label="活动地点" prop="venue">
                            <el-input v-model="form.venue" placeholder="如：万达影城" />
                        </el-form-item>

                        <el-form-item label="我的评分" prop="rating">
                            <el-rate v-model="form.rating" show-text :texts="['避雷', '较差', '还行', '推荐', '神作']" />
                        </el-form-item>

                        <el-form-item label="体验笔记" prop="content">
                            <el-input v-model="form.content" type="textarea" :rows="6" placeholder="写下你的推荐或避雷建议..." maxlength="500" show-word-limit />
                        </el-form-item>

                        <el-form-item>
                            <el-button type="primary" @click="handleSubmit" :loading="loading">
                                {{ isEdit ? '保存修改' : '确认记录' }}
                            </el-button>
                            <el-button @click="router.push('/tickets')">取消</el-button>
                        </el-form-item>
                    </el-form>
                </template>
            </el-card>
        </div>
    </CommunityPage>
</template>

<script setup>
    import { computed, onMounted, reactive, ref } from 'vue'
    import { useRoute, useRouter } from 'vue-router'
    import { ElMessage } from 'element-plus'
    import CommunityPage from '../components/CommunityPage.vue'
    import {
        createTicketApi,
        getTicketDetailApi,
        updateTicketApi
    } from '../api/ticket'
    import { getInterestListApi } from '../api/interest'
    import {
        mergeInterestOptions,
        normalizeInterestList,
        normalizeTicket
    } from '../utils/ticket'

    const route = useRoute()
    const router = useRouter()
    const formRef = ref(null)
    const loading = ref(false)
    const detailLoading = ref(false)
    const interestsLoading = ref(false)
    const detailError = ref('')
    const interestsError = ref('')
    const submitError = ref('')
    const interests = ref([])
    const extraInterests = ref([])

    const isEdit = computed(() => !!route.params.id)

    // 表单字段（对应后端要求）
    const form = reactive({
        title: '',
        type: '',
        rating: 5,
        content: '',
        event_date: '', // 后端入参要求带下划线
        venue: '',
        interests: []
    })

    const interestOptions = computed(() =>
        mergeInterestOptions([...interests.value, ...extraInterests.value])
    )

    const rules = {
        title: [
            { required: true, message: '请输入体验名称', trigger: 'blur' },
            { max: 100, message: '不能超过 100 个字符', trigger: 'blur' }
        ],
        type: [{ required: true, message: '请选择类型', trigger: 'change' }]
    }

    const loadInterests = async () => {
        interestsLoading.value = true
        interestsError.value = ''
        try {
            const res = await getInterestListApi()
            interests.value = normalizeInterestList(res.data || [])
        } catch (error) {
            console.error('兴趣分类加载失败', error)
            interests.value = []
            interestsError.value = '兴趣分类加载失败'
        } finally {
            interestsLoading.value = false
        }
    }

    const loadDetail = async () => {
        if (!isEdit.value) return
        detailLoading.value = true
        detailError.value = ''
        try {
            const res = await getTicketDetailApi(route.params.id)
            if (!res.data) {
                detailError.value = '未找到该票根，可能已被删除'
                return
            }
            const ticket = normalizeTicket(res.data)

            // 票根上的兴趣可能不在兴趣列表中（旧数据），补充为可回显选项
            if (ticket.interests?.length) {
                extraInterests.value = ticket.interests.map((interest) => ({
                    id: interest.id,
                    name: interest.name || ''
                }))
            }

            Object.assign(form, {
                title: ticket.title || '',
                type: ticket.type || '',
                rating: ticket.rating || 5,
                content: ticket.content || '',
                event_date: ticket.eventDate || '',
                venue: ticket.venue || '',
                interests: (ticket.interests || []).map((interest) => interest.id).filter((id) => id !== undefined && id !== null)
            })
        } catch (error) {
            console.error('获取票根失败', error)
            detailError.value = error?.response?.status === 404
                ? '未找到该票根，可能已被删除'
                : '票根加载失败，请检查网络后重试'
        } finally {
            detailLoading.value = false
        }
    }

    onMounted(async () => {
        await Promise.all([loadInterests(), isEdit.value ? loadDetail() : Promise.resolve()])
    })

    const handleSubmit = () => {
        formRef.value.validate(async (valid) => {
            if (!valid) return
            submitError.value = ''
            loading.value = true
            try {
                const payload = {
                    ...form,
                    interests: Array.isArray(form.interests) ? form.interests : []
                }
                if (isEdit.value) {
                    await updateTicketApi(route.params.id, payload)
                    ElMessage.success('更新成功')
                } else {
                    await createTicketApi(payload)
                    ElMessage.success('记录成功')
                }
                router.push('/tickets')
            } catch (error) {
                console.error(error)
                submitError.value = isEdit.value ? '保存失败，请稍后重试' : '记录失败，请稍后重试'
            } finally {
                loading.value = false
            }
        })
    }
</script>

<style scoped>
    .ticket-edit-page {
        display: flex;
        justify-content: center;
    }

    .el-card {
        width: 100%;
        max-width: 800px;
    }

    .sub-title {
        margin: 6px 0 0;
        font-size: 13px;
        color: #909399;
    }

    .form-error,
    .form-warning {
        margin-top: 16px;
    }

    .field-hint {
        margin: 6px 0 0;
        font-size: 12px;
        color: #909399;
    }

    .state-box {
        padding: 20px 0;
    }
</style>
