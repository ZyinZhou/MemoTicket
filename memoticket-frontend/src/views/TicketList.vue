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
                        <el-button v-if="activeFolder !== '默认票夹'" type="danger" plain size="small" @click="removeFolder">删除票夹</el-button>
                    </div>
                </div>

                <el-table v-if="activeFolder === '全部'" :data="filteredTickets" style="width: 100%" v-loading="loading" border>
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
                            <el-button size="small" type="info" plain @click="$router.push({ path: `/ticket/${scope.row.id}`, query: { from: 'folder' } })">详情</el-button>
                            <el-button size="small" type="primary" @click="$router.push(`/ticket/edit/${scope.row.id}`)">编辑</el-button>
                            <el-popconfirm title="确定要删除这张票根吗？" @confirm="handleDelete(scope.row.id)">
                                <template #reference>
                                    <el-button size="small" type="danger">删除</el-button>
                                </template>
                            </el-popconfirm>
                        </template>
                    </el-table-column>
                </el-table>

                <div v-else class="ticket-grid">
                    <div v-for="t in filteredTickets" :key="t.id" class="ticket-grid-item">
                        <TicketCard :ticket="t" :model-value="ticketElements(t)" @click="goTicket(t)" />
                        <div class="ticket-bottom-bar">
                            <span class="folder-name">📁 {{ t.folderName || '默认票夹' }} · {{ t.authorName || '用户' }}</span>
                            <button class="like-btn" :class="{ liked: t.liked }" @click.stop="likeTicket(t)">❤ {{ t.likeCount || 0 }}</button>
                            <el-button size="small" type="info" plain @click="goEdit(t)">编辑</el-button>
                            <el-popconfirm title="确定要删除这张票根吗？" @confirm="handleDelete(t.id)">
                                <template #reference>
                                    <el-button size="small" type="danger">删除</el-button>
                                </template>
                            </el-popconfirm>
                        </div>
                    </div>
                </div>

                <el-empty v-if="filteredTickets.length === 0 && !loading" :description="emptyText" />
            </el-card>
        </div>
    </CommunityPage>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import CommunityPage from '../components/CommunityPage.vue'
import TicketCard from '../components/TicketCard.vue'
import { getTicketListApi, getTicketFoldersApi, updateTicketFolderVisibilityApi, deleteTicketApi, createTicketFolderApi, deleteTicketFolderApi, toggleTicketLikeApi } from '../api/ticket'
import { getInterestListApi } from '../api/interest'

const route = useRoute()
const router = useRouter()
const tickets = ref([])
const folders = ref([])
const activeFolder = ref('全部')
const loading = ref(false)
const interests = ref([])

const activeFolderObj = computed(() => folders.value.find((f) => f.name === activeFolder.value) || null)
const filteredTickets = computed(() =>
    activeFolder.value === '全部'
        ? tickets.value
        : tickets.value.filter((t) => (t.folderName || '默认票夹') === activeFolder.value)
)
const emptyText = computed(() => activeFolder.value === '全部' ? '还没有票根，去记录一张吧~' : `「${activeFolder.value}」里还没有票根`)

const ticketElements = (t) => {
    const els = t?.style?.elements
    return Array.isArray(els) && els.length ? els : null
}
const goTicket = (t) => router.push({ path: `/ticket/${t.id}`, query: { from: 'folder' } })
const goEdit = (t) => router.push(`/ticket/edit/${t.id}`)
const needLogin = () => {
    if (!localStorage.getItem('token')) { ElMessage.warning('请先登录后再点赞'); router.push('/login'); return true }
    return false
}
const likeTicket = async (t) => {
    if (needLogin()) return
    try {
        const res = await toggleTicketLikeApi(t.id)
        t.liked = !!res?.data?.liked
        t.likeCount = Number(res?.data?.likeCount || 0)
    } catch (e) { ElMessage.error(e?.msg || e?.response?.data?.msg || '点赞失败') }
}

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
        const { value: nameVal } = await ElMessageBox.prompt('请输入新票夹名称', '新建票夹', {
            confirmButtonText: '下一步',
            cancelButtonText: '取消',
            inputPattern: /\S+/,
            inputErrorMessage: '票夹名称不能为空'
        })
        const name = String(nameVal || '').trim()
        const isPublic = await ElMessageBox.confirm('请选择票夹可见性（创建时可设置）', '票夹可见性', {
            confirmButtonText: '公开', cancelButtonText: '私密', type: 'info'
        })
        let interestId = null
        if (interests.value.length) {
            const options = interests.value.map(i => `${i.id}:${i.name}`).join('\n')
            const { value: iv } = await ElMessageBox.prompt('可选：输入关联兴趣ID（留空则不关联）\n' + options, '关联兴趣', {
                confirmButtonText: '创建', cancelButtonText: '跳过并创建', inputPlaceholder: '例如 1', distinguishCancelAndClose: true
            }).catch((e) => { if (e === 'cancel' || e === 'close') return { value: '' }; throw e })
            const raw = String(iv || '').trim()
            if (raw) interestId = Number(raw)
        }
        await createTicketFolderApi({ folderName: name, isPublic, interestId })
        ElMessage.success('票夹已创建')
        activeFolder.value = name
        await fetchList()
    } catch (e) {
        if (e !== 'cancel' && e !== 'close') ElMessage.error(e?.msg || e?.response?.data?.msg || '创建失败')
    }
}

const removeFolder = async () => {
    const name = activeFolder.value
    if (!name || name === '全部') return
    if (name === '默认票夹') { ElMessage.warning('默认票夹不能删除'); return }
    try {
        await ElMessageBox.confirm(`确定删除票夹「${name}」吗？票夹内票根会移到默认票夹。`, '删除票夹', { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' })
        await deleteTicketFolderApi(name)
        ElMessage.success('票夹已删除')
        activeFolder.value = '全部'
        await fetchList()
    } catch (e) {
        if (e !== 'cancel' && e !== 'close') ElMessage.error(e?.msg || e?.response?.data?.msg || '删除失败')
    }
}

onMounted(async () => {
    const qf = String(route.query.folder || '').trim()
    if (qf) activeFolder.value = qf
    try { const ir = await getInterestListApi(); interests.value = Array.isArray(ir?.data) ? ir.data : (Array.isArray(ir) ? ir : []) } catch { interests.value = [] }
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
.ticket-grid { display:grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap: 18px; }
.ticket-grid-item { display:flex; flex-direction:column; gap:8px; }
.ticket-grid-item :deep(.ticket-card) { cursor:pointer; }
.ticket-bottom-bar { display:flex; justify-content:space-between; align-items:center; gap:10px; padding:0 4px; }
.folder-name { font-size:12px; color:#8a7a68; }
.like-btn { border:1px solid #f0d6d6; background:#fff; color:#e56a6a; border-radius:999px; padding:4px 10px; font-size:12px; cursor:pointer; }
.like-btn.liked { background:#fff1f1; border-color:#f3bcbc; }
@media (max-width: 700px) { .ticket-grid { grid-template-columns: 1fr; } }
</style>
