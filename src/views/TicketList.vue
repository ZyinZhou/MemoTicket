<template>
    <CommunityPage active="tickets">
        <div class="ticket-list-page">
            <el-card>
                <div class="header">
                    <div class="folder-title">
                        <h2>{{ folderName }}</h2>
                        <el-button link type="primary" size="small" @click="handleRenameFolder">重命名</el-button>
                    </div>
                    <div>
                        <el-button @click="$router.push('/profile')" style="margin-right: 15px;">返回个人中心</el-button>
                        <el-button type="primary" @click="$router.push('/ticket/edit')">记录新票根</el-button>
                    </div>
                </div>

                <el-alert
                    v-if="interestsError"
                    class="inline-error"
                    type="warning"
                    show-icon
                    :closable="false"
                    title="兴趣分类加载失败，筛选项可能不完整"
                >
                    <el-button link type="primary" @click="loadInterests">重试</el-button>
                </el-alert>

                <div class="filter-bar">
                    <span class="filter-label">按兴趣筛选</span>
                    <el-select
                        v-model="filterInterestId"
                        placeholder="全部兴趣"
                        clearable
                        class="interest-filter"
                        @change="handleFilterChange"
                    >
                        <el-option
                            v-for="item in interestOptions"
                            :key="item.id"
                            :label="item.name"
                            :value="item.id"
                        />
                    </el-select>
                    <span class="filter-count">
                        共 {{ filteredTickets.length }} 张
                        <template v-if="filterInterestId"> · 已按兴趣筛选</template>
                    </span>
                    <el-button v-if="filterInterestId" link type="primary" @click="clearFilter">清除筛选</el-button>
                </div>

                <div v-if="errorMessage" class="state-box">
                    <el-empty :description="errorMessage" :image-size="100">
                        <el-button type="primary" :loading="loading" @click="fetchList">重新加载</el-button>
                    </el-empty>
                </div>

                <template v-else>
                    <el-alert
                        v-if="deleteFailed"
                        class="inline-error"
                        type="warning"
                        show-icon
                        :closable="false"
                        title="删除票根失败，请稍后重试"
                    >
                        <el-button link type="primary" @click="fetchList">刷新列表</el-button>
                    </el-alert>

                    <el-table :data="filteredTickets" style="width: 100%" v-loading="loading" border>
                        <el-table-column prop="title" label="体验名称" min-width="130" />
                        <el-table-column prop="type" label="类型" width="90">
                            <template #default="scope">
                                <el-tag>{{ scope.row.type || '未分类' }}</el-tag>
                            </template>
                        </el-table-column>
                        <el-table-column label="兴趣" min-width="140">
                            <template #default="scope">
                                <div v-if="getTicketInterestNames(scope.row, interests).length" class="interest-tags">
                                    <el-tag
                                        v-for="name in getTicketInterestNames(scope.row, interests)"
                                        :key="name"
                                        size="small"
                                        type="info"
                                    >
                                        {{ name }}
                                    </el-tag>
                                </div>
                                <span v-else class="muted-text">未分类</span>
                            </template>
                        </el-table-column>
                        <el-table-column prop="rating" label="评分" width="110">
                            <template #default="scope">
                                <el-rate :model-value="Number(scope.row.rating) || 0" disabled />
                            </template>
                        </el-table-column>
                        <el-table-column prop="eventDate" label="活动日期" width="110" />
                        <el-table-column prop="venue" label="地点" width="110" />
                        <el-table-column label="操作" width="270" fixed="right">
                            <template #default="scope">
                                <el-button
                                    size="small"
                                    type="primary"
                                    plain
                                    @click="$router.push({ path: '/share/create', query: { ticketId: scope.row.id } })"
                                >
                                    分享
                                </el-button>
                                <el-button size="small" type="info" @click="$router.push(`/ticket/${scope.row.id}`)">详情</el-button>
                                <el-button size="small" type="primary" @click="$router.push(`/ticket/edit/${scope.row.id}`)">编辑</el-button>

                                <el-popconfirm
                                    title="确定要删除这张票根吗？"
                                    confirm-button-text="删除"
                                    cancel-button-text="取消"
                                    @confirm="handleDelete(scope.row.id)"
                                >
                                    <template #reference>
                                        <el-button
                                            size="small"
                                            type="danger"
                                            :loading="deletingId === scope.row.id"
                                            :disabled="deletingId !== null && deletingId !== scope.row.id"
                                        >
                                            删除
                                        </el-button>
                                    </template>
                                </el-popconfirm>
                            </template>
                        </el-table-column>
                        <template #empty>
                            <el-empty
                                :description="filterInterestId ? '该兴趣分类下还没有票根' : '还没有记录过票根哦~'"
                                :image-size="90"
                            >
                                <el-button v-if="filterInterestId" @click="clearFilter">清除筛选</el-button>
                                <el-button v-else type="primary" @click="$router.push('/ticket/edit')">
                                    记录第一张票根
                                </el-button>
                            </el-empty>
                        </template>
                    </el-table>
                </template>
            </el-card>
        </div>
    </CommunityPage>
</template>

<script setup>
    import { computed, onMounted, ref } from 'vue'
    import { ElMessage, ElMessageBox } from 'element-plus'
    import CommunityPage from '../components/CommunityPage.vue'
    import {
        deleteTicketApi,
        getTicketDetailApi,
        getTicketListApi
    } from '../api/ticket'
    import { getInterestListApi } from '../api/interest'
    import {
        filterTicketsByInterest,
        getTicketInterestNames,
        mergeInterestOptions,
        normalizeInterestList,
        normalizeTicket
    } from '../utils/ticket'

    const tickets = ref([])
    const interests = ref([])
    const loading = ref(false)
    const interestsError = ref('')
    const errorMessage = ref('')
    const deleteFailed = ref(false)
    const deletingId = ref(null)
    const filterInterestId = ref('')
    const detailLoadedIds = new Set()

    const interestOptions = computed(() => mergeInterestOptions(interests.value, tickets.value))

    const filteredTickets = computed(() =>
        filterTicketsByInterest(tickets.value, filterInterestId.value, interests.value)
    )

    const folderStorageKey = () =>
        `memoticket_ticket_folder_${localStorage.getItem('user_id') || 'guest'}`

    const folderName = ref(localStorage.getItem(folderStorageKey()) || '我的票夹')

    const handleRenameFolder = async () => {
        try {
            const { value } = await ElMessageBox.prompt('请输入票夹名称（1-20 个字符）', '重命名票夹', {
                inputValue: folderName.value,
                confirmButtonText: '保存',
                cancelButtonText: '取消',
                inputValidator: (input) => {
                    const text = String(input || '').trim()
                    if (!text) return '票夹名称不能为空'
                    if (text.length > 20) return '票夹名称不能超过 20 个字符'
                    return true
                }
            })
            const nextName = String(value || '').trim()
            folderName.value = nextName
            localStorage.setItem(folderStorageKey(), nextName)
            ElMessage.success('票夹已重命名')
        } catch {
            /* 取消重命名 */
        }
    }

    const loadInterests = async () => {
        interestsError.value = ''
        try {
            const res = await getInterestListApi()
            interests.value = normalizeInterestList(res.data || [])
        } catch (error) {
            console.error('兴趣分类加载失败', error)
            interests.value = []
            interestsError.value = '兴趣分类加载失败，筛选项可能不完整'
        }
    }

    // 列表接口未返回兴趣字段时，筛选前按需补拉详情
    const enrichMissingInterests = async () => {
        const missing = tickets.value.filter((ticket) => {
            const normalized = normalizeTicket(ticket) || {}
            return !normalized.hasInterestData && ticket.id !== undefined && !detailLoadedIds.has(String(ticket.id))
        })
        if (!missing.length) return

        await Promise.allSettled(
            missing.map(async (ticket) => {
                detailLoadedIds.add(String(ticket.id))
                try {
                    const res = await getTicketDetailApi(ticket.id)
                    const detail = normalizeTicket(res.data || {})
                    if (detail?.hasInterestData) {
                        ticket.interests = detail.interests
                        ticket.hasInterestData = true
                    }
                } catch (error) {
                    console.warn('补拉票根兴趣失败', ticket.id, error)
                }
            })
        )
        // 触发 computed 重新计算
        tickets.value = [...tickets.value]
    }

    const handleFilterChange = async () => {
        if (filterInterestId.value) {
            await enrichMissingInterests()
        }
    }

    const clearFilter = () => {
        filterInterestId.value = ''
    }

    // 获取列表数据
    const fetchList = async () => {
        loading.value = true
        errorMessage.value = ''
        deleteFailed.value = false
        try {
            const res = await getTicketListApi()
            tickets.value = Array.isArray(res.data) ? res.data.map(normalizeTicket) : []
            if (filterInterestId.value) {
                await enrichMissingInterests()
            }
        } catch (error) {
            console.error('获取列表失败', error)
            errorMessage.value = error?.response?.status === 404
                ? '票夹服务暂未开放，请稍后再试'
                : '票根列表加载失败，请检查网络后重试'
            tickets.value = []
        } finally {
            loading.value = false
        }
    }

    // 删除票根
    const handleDelete = async (id) => {
        if (deletingId.value !== null) return
        deletingId.value = id
        try {
            await deleteTicketApi(id)
            ElMessage.success('删除成功')
            await fetchList()
        } catch (error) {
            console.error('删除失败', error)
            deleteFailed.value = true
        } finally {
            deletingId.value = null
        }
    }

    onMounted(async () => {
        await Promise.all([fetchList(), loadInterests()])
    })
</script>

<style scoped>
    .ticket-list-page {
        padding-bottom: 12px;
    }

    .header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 16px;
    }

    .folder-title {
        display: flex;
        align-items: center;
        gap: 8px;
    }

    .folder-title h2 {
        margin: 0;
        font-size: 20px;
        color: #1f2d3d;
    }

    .filter-bar {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 10px;
        margin-bottom: 16px;
        padding: 12px 14px;
        background: #f7f9fc;
        border: 1px solid #ebeef5;
        border-radius: 10px;
    }

    .filter-label {
        font-size: 13px;
        color: #606266;
    }

    .interest-filter {
        width: 190px;
    }

    .filter-count {
        font-size: 12px;
        color: #909399;
    }

    .interest-tags {
        display: flex;
        flex-wrap: wrap;
        gap: 4px;
    }

    .muted-text {
        font-size: 12px;
        color: #c0c4cc;
    }

    .state-box {
        padding: 20px 0;
    }

    .inline-error {
        margin-bottom: 14px;
    }

    @media (max-width: 720px) {
        .header {
            flex-direction: column;
            align-items: flex-start;
            gap: 10px;
        }

        .interest-filter {
            width: 100%;
        }
    }
</style>
