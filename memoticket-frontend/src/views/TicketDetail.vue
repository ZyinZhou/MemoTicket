<template>
    <CommunityPage active="tickets">
        <div class="ticket-detail-page">
            <el-card v-loading="loading">
                <template #header>
                    <div class="card-header">
                        <el-button link @click="$router.back()">← 返回</el-button>
                        <span>票根详情</span>
                        <div class="head-actions" v-if="ticketInfo.id">
                          <el-button size="small" :type="ticketInfo.liked ? 'danger' : 'default'" plain @click="likeTicket">❤ {{ ticketInfo.likeCount || 0 }}</el-button>
                        </div>
                    </div>
                </template>

                <div v-if="ticketInfo.id" class="detail-layout">
                    <div class="detail-main">
                        <div class="detail-content">
                            <TicketCard :ticket="ticketInfo" :model-value="ticketElements" />
                        </div>

                        <template v-if="!fromFolder">
                            <div class="section-head">
                                <h2>关联的帖子</h2>
                                <span class="sub">共 {{ relatedShares.length }} 篇</span>
                            </div>

                            <div v-if="loadingRelated" class="muted">加载中...</div>
                            <div v-for="s in relatedShares" :key="s.id" class="related-post">
                                <div class="post-title">{{ s.title }}</div>
                                <div class="post-content">{{ s.content }}</div>
                                <div class="post-comments">
                                    <div v-for="c in s.comments" :key="c.id" class="comment">
                                        <span class="comment-author">{{ c.author?.nickname || '用户' }}</span>
                                        <span class="comment-time">{{ c.createTime || '' }}</span>
                                        <div class="comment-content">{{ c.content }}</div>
                                    </div>
                                </div>
                            </div>
                            <el-empty v-if="!loadingRelated && !relatedShares.length" description="暂无关联的帖子" />
                        </template>
                    </div>

                    <aside class="side">
                        <template v-if="fromFolder">
                            <div class="card side-card">
                                <div class="side-head"><h3>票根详情</h3></div>
                                <div class="info-row">体验名称：{{ ticketInfo.title || '—' }}</div>
                                <div class="info-row">类型：{{ ticketInfo.type || '未分类' }}</div>
                                <div class="info-row">评分：{{ ticketInfo.rating || '—' }}</div>
                                <div class="info-row">活动日期：{{ ticketInfo.eventDate || '未记录' }}</div>
                                <div class="info-row">地点：{{ ticketInfo.venue || '未记录' }}</div>
                            </div>
                        </template>
                        <template v-else>
                            <div class="card side-card">
                                <div class="side-head"><h3>作者信息</h3></div>
                                <div class="info-row">作者：{{ ticketInfo.authorName || '用户' }}</div>
                                <div class="info-row">发布时间：{{ ticketInfo.createTime || '—' }}</div>
                            </div>
                        </template>
                        <div class="card side-card">
                            <div class="side-head"><h3>所属票夹</h3></div>
                            <div class="info-row">📁 {{ ticketInfo.folderName || '默认票夹' }}</div>
                        </div>
                    </aside>
                </div>

                <el-empty v-else-if="!loading" description="未找到该票根信息" />
            </el-card>
        </div>
    </CommunityPage>
</template>

<script setup>
    import { ref, onMounted, computed } from 'vue'
    import { useRoute, useRouter } from 'vue-router'
    import { ElMessage } from 'element-plus'
    import CommunityPage from '../components/CommunityPage.vue'
    import TicketCard from '../components/TicketCard.vue'
    import request from '../utils/request'
    import { toggleTicketLikeApi } from '../api/ticket'
    import { getFeedListApi, getCommentListApi } from '../api/community'

    const route = useRoute()
    const router = useRouter()
    const fromFolder = computed(() => route.query.from === 'folder')
    const loading = ref(false)
    const ticketInfo = ref({})
    const relatedShares = ref([])
    const loadingRelated = ref(false)
    const ticketElements = computed(() => {
      const els = ticketInfo.value?.style?.elements
      return Array.isArray(els) && els.length ? els : null
    })

    const load = async () => {
      const id = route.params.id
      if (!id) return
      loading.value = true
      try {
        const res = await request.get(`/api/tickets/${id}`)
        ticketInfo.value = res.data || {}
      } catch (error) {
        console.error('获取详情失败', error)
      } finally {
        loading.value = false
      }
      if (ticketInfo.value.id && !fromFolder.value) {
        loadRelatedShares(ticketInfo.value.id)
      }
    }

    const loadRelatedShares = async (id) => {
      loadingRelated.value = true
      try {
        const res = await getFeedListApi({ page: 1, page_size: 50 })
        const list = (res?.data?.list) || []
        const matches = list.filter((s) => String((s.ticketId ?? s.ticket?.id) ?? '') === String(id))
        const withComments = await Promise.all(matches.map(async (s) => {
          try {
            const c = await getCommentListApi(s.id)
            const list = Array.isArray(c) ? c : (c?.data || [])
            return { ...s, comments: list }
          } catch { return { ...s, comments: [] } }
        }))
        relatedShares.value = withComments
      } catch {
        relatedShares.value = []
      } finally {
        loadingRelated.value = false
      }
    }

    const likeTicket = async () => {
      if (!localStorage.getItem('token')) { ElMessage.warning('请先登录后再点赞'); router.push('/login'); return }
      try {
        const res = await toggleTicketLikeApi(ticketInfo.value.id)
        ticketInfo.value.liked = !!res?.data?.liked
        ticketInfo.value.likeCount = Number(res?.data?.likeCount || 0)
      } catch (e) { ElMessage.error(e?.msg || e?.response?.data?.msg || '点赞失败') }
    }

    onMounted(load)
</script>

<style scoped>
    .ticket-detail-page { max-width: 980px; margin: 0 auto; }
    .card-header { display: flex; align-items: center; gap: 16px; font-weight: bold; }
    .head-actions { margin-left:auto; }
    .detail-content { padding: 10px 0; display:flex; justify-content:center; }
    .detail-layout { display:grid; grid-template-columns: minmax(0,1fr) 320px; gap:20px; align-items:start; }
    .detail-main { min-width:0; }
    .section-head { display:flex; align-items:baseline; gap:10px; margin: 14px 0; }
    .section-head h2 { margin:0; font-size:20px; color:#303133; }
    .sub { color:#909399; font-size:13px; }
    .related-post { background:#fff; border:1px solid #ebeef5; border-radius:14px; padding:14px 16px; margin-bottom:12px; }
    .post-title { font-weight:600; color:#303133; margin-bottom:6px; }
    .post-content { color:#606266; font-size:14px; line-height:1.7; white-space:pre-wrap; }
    .post-comments { margin-top:10px; display:flex; flex-direction:column; gap:6px; }
    .comment { background:#f8fafc; border-radius:8px; padding:8px 10px; font-size:13px; color:#606266; }
    .comment-author { font-weight:600; color:#303133; }
    .comment-time { color:#909399; margin-left:8px; font-size:12px; }
    .comment-content { margin-top:2px; }
    .side { display:flex; flex-direction:column; gap:16px; }
    .side-card { padding:16px 20px; }
    .side-head h3 { margin:0 0 10px; font-size:16px; color:#303133; }
    .info-row { color:#606266; font-size:14px; padding:4px 0; }
    @media (max-width: 960px) { .detail-layout { grid-template-columns: 1fr; } }
</style>
