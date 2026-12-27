<template>
    <CommunityPage active="tickets">
        <div class="ticket-list-page">
            <el-card>
                <div class="header">
                    <h2>我的票夹</h2>
                    <div>
                        <el-button @click="$router.push('/profile')" style="margin-right: 15px;">返回个人中心</el-button>
                        <el-button type="primary" @click="$router.push('/ticket/edit')">记录新票根</el-button>
                    </div>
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

                    <el-table :data="tickets" style="width: 100%" v-loading="loading" border>
                        <el-table-column prop="title" label="体验名称" min-width="150" />
                        <el-table-column prop="type" label="类型" width="120">
                            <template #default="scope">
                                <el-tag>{{ scope.row.type || '未分类' }}</el-tag>
                            </template>
                        </el-table-column>
                        <el-table-column prop="rating" label="评分" width="150">
                            <template #default="scope">
                                <el-rate :model-value="Number(scope.row.rating) || 0" disabled />
                            </template>
                        </el-table-column>
                        <el-table-column prop="eventDate" label="活动日期" width="150" />
                        <el-table-column prop="venue" label="地点" width="150" />
                        <el-table-column label="操作" width="300" fixed="right">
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
                            <el-empty description="还没有记录过票根哦~" :image-size="90">
                                <el-button type="primary" @click="$router.push('/ticket/edit')">记录第一张票根</el-button>
                            </el-empty>
                        </template>
                    </el-table>
                </template>
            </el-card>
        </div>
    </CommunityPage>
</template>

<script setup>
    import { onMounted, ref } from 'vue'
    import CommunityPage from '../components/CommunityPage.vue'
    import request from '../utils/request'
    import { ElMessage } from 'element-plus'

    const tickets = ref([])
    const loading = ref(false)
    const errorMessage = ref('')
    const deleteFailed = ref(false)
    const deletingId = ref(null)

    // 获取列表数据
    const fetchList = async () => {
        loading.value = true
        errorMessage.value = ''
        deleteFailed.value = false
        try {
            const res = await request.get('/api/tickets')
            tickets.value = Array.isArray(res.data) ? res.data : []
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
            await request.delete(`/api/tickets/${id}`)
            ElMessage.success('删除成功')
            await fetchList()
        } catch (error) {
            console.error('删除失败', error)
            deleteFailed.value = true
        } finally {
            deletingId.value = null
        }
    }

    onMounted(fetchList)
</script>

<style scoped>
    .ticket-list-page {
        padding-bottom: 12px;
    }

    .header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 20px;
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
    }
</style>
