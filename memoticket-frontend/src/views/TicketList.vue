<template>
    <CommunityPage active="tickets">
        <div class="ticket-list-page">
            <el-card>
                <div class="header">
                    <h2>我的票夹</h2>
                    <div class="header-actions">
                        <el-button @click="$router.push('/my-home')">返回我的主页</el-button>
                        <el-button @click="createFolder">新建票夹</el-button>
                        <el-button type="primary" @click="$router.push('/ticket/edit')">记录新票根</el-button>
                    </div>
                </div>

                <div class="folder-bar">
                    <div class="folder-tabs">
                        <el-tag
                            :effect="activeFolder === '全部' ? 'dark' : 'plain'"
                            type="info"
                            class="folder-tag"
                            @click="activeFolder = '全部'"
                        >全部 ({{ tickets.length }})</el-tag>
                        <el-tag
                            v-for="folder in folders"
                            :key="folder.name"
                            :effect="activeFolder === folder.name ? 'dark' : 'plain'"
                            :type="folder.isPublic ? 'success' : 'info'"
                            class="folder-tag"
                            @click="activeFolder = folder.name"
                        >
                            {{ folder.name }} ({{ folder.ticketCount || 0 }}) · {{ folder.isPublic ? '公开' : '私密' }}
                        </el-tag>
                    </div>
                    <div class="folder-actions" v-if="activeFolderObj">
                        <span class="muted">{{ activeFolderObj.isPublic ? '该票夹公开可见' : '该票夹仅自己可见' }}</span>
                        <el-switch
                            :model-value="activeFolderObj.isPublic"
                            active-text="公开"
                            inactive-text="私密"
                            @change="(val) => toggleFolderPublic(activeFolder, val)"
                        />
                    </div>
                </div>

                <el-table :data="filteredTickets" style="width: 100%" v-loading="loading" border>
                    <el-table-column prop="title" label="体验名称" min-width="160" />
                    <el-table-column prop="folderName" label="所属票夹" width="130" />
                    <el-table-column prop="type" label="类型" width="110">
                        <template #default="scope">
                            <el-tag>{{ scope.row.type || '未分类' }}</el-tag>
                        </template>
                    </el-table-column>
                    <el-table-column prop="rating" label="评分" width="150">
                        <template #default="scope">
                            <el-rate v-model="scope.row.rating" disabled />
                        </template>
                    </el-table-column>
                    <el-table-column prop="eventDate" label="活动日期" width="130" />
                    <el-table-column prop="venue" label="地点" min-width="120" />
                    <el-table-column label="操作" width="300" fixed="right">
                        <template #default="scope">
                            <el-button size="small" type="primary" plain @click="$router.push({ path: '/share/create', query: { ticketId: scope.row.id } })">分享</el-button>
                            <el-button size="small" type="info" plain @click="$router.push(`/ticket/${scope.row.id}`)">详情</el-button>
                            <el-button size="small" type="primary" @click="$router.push(`/ticket/edit/${scope.row.id}`)">编辑</el-button>
                            <el-popconfirm title="确定要删除这张票根吗？" @confirm="handleDelete(scope.row.id)">
                                <template #reference>
                                    <el-button size="small" type="danger">删除</el-button>
                                </template>
                            </el-popconfirm>
                        </template>
                    </el-table-column>
                </el-table>

                <el-empty v-if="filteredTickets.length === 0 && !loading" :description="emptyText" />
            </el-card>
        </div>
    </CommunityPage>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import CommunityPage from '../components/CommunityPage.vue'
import { getTicketListApi, getTicketFoldersApi, updateTicketFolderVisibilityApi, deleteTicketApi, createTicketFolderApi } from '../api/ticket'

const route = useRoute()
const tickets = ref([])
const folders = ref([])
const activeFolder = ref('全部')
const loading = ref(false)

const activeFolderObj = computed(() => folders.value.find((f) => f.name === activeFolder.value) || null)
const filteredTickets = computed(() =>
    activeFolder.value === '全部'
        ? tickets.value
        : tickets.value.filter((t) => (t.folderName || '默认票夹') === activeFolder.value)
)
const emptyText = computed(() => activeFolder.value === '全部' ? '还没有票根，去记录一张吧~' : `「${activeFolder.value}」里还没有票根`)

const fetchList = async () => {
    loading.value = true
    try {
        const [t, f] = await Promise.all([getTicketListApi(), getTicketFoldersApi()])
        tickets.value = Array.isArray(t?.data) ? t.data : []
        folders.value = Array.isArray(f?.data) ? f.data : []
        // ensure active folder still exists (except "全部")
        if (activeFolder.value !== '全部' && !folders.value.some((x) => x.name === activeFolder.value)) {
            // keep it if user just created it but no tickets yet; add placeholder
            folders.value.push({ name: activeFolder.value, isPublic: false, ticketCount: 0 })
        }
    } catch (error) {
        ElMessage.error('获取票夹失败')
    } finally {
        loading.value = false
    }
}

const toggleFolderPublic = async (name, isPublic) => {
    try {
        await updateTicketFolderVisibilityApi(name, !!isPublic)
        ElMessage.success(isPublic ? '票夹已设为公开' : '票夹已设为私密')
        await fetchList()
    } catch (e) {
        ElMessage.error(e?.msg || e?.response?.data?.msg || '设置失败')
    }
}

const handleDelete = async (id) => {
    try {
        await deleteTicketApi(id)
        ElMessage.success('删除成功')
        await fetchList()
    } catch (error) {
        ElMessage.error('删除失败')
    }
}

const createFolder = async () => {
    try {
        const { value } = await ElMessageBox.prompt('请输入新票夹名称', '新建票夹', {
            confirmButtonText: '创建',
            cancelButtonText: '取消',
            inputPattern: /\S+/,
            inputErrorMessage: '票夹名称不能为空'
        })
        const name = value.trim()
        await createTicketFolderApi({ folderName: name, isPublic: false })
        ElMessage.success('票夹已创建')
        activeFolder.value = name
        await fetchList()
    } catch (e) {
        if (e !== 'cancel' && e !== 'close') ElMessage.error(e?.msg || e?.response?.data?.msg || '创建失败')
    }
}

onMounted(async () => {
    const qf = String(route.query.folder || '').trim()
    if (qf) activeFolder.value = qf
    await fetchList()
})

watch(() => route.query.folder, async (v) => {
    const qf = String(v || '').trim()
    if (qf) {
        activeFolder.value = qf
        if (!tickets.value.length) await fetchList()
    }
})
</script>

<style scoped>
.ticket-list-page { padding-bottom: 12px; }
.header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; gap: 12px; flex-wrap: wrap; }
.header-actions { display: flex; gap: 10px; flex-wrap: wrap; }
.folder-bar { display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 12px; margin-bottom: 18px; padding: 12px 14px; background: #f8fafc; border-radius: 10px; }
.folder-tabs { display: flex; flex-wrap: wrap; gap: 8px; }
.folder-tag { cursor: pointer; padding: 6px 10px; }
.folder-actions { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.muted { color: #909399; font-size: 13px; }
</style>
