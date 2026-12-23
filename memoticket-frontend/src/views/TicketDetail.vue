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

                <div v-if="ticketInfo.id" class="detail-content">
                    <TicketCard :ticket="ticketInfo" :model-value="ticketElements" />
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

    const route = useRoute()
    const router = useRouter()
    const loading = ref(false)
    const ticketInfo = ref({})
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
    .detail-content :deep(.ticket-card) { width:min(760px, 100%); min-height: 340px; }
</style>
