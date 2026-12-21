import request from '../utils/request'
import { getCommunityInterestsApi } from './community'

// 推荐/避雷已统一到社区分享链路（/api/community/shares），
// 保留本模块以兼容 Recommendation.vue 现有字段。

const SHARE_TYPE_MAP = { 0: '体验', 1: '推荐', 2: '避雷' }

const toNum = (v, d = 0) => {
  const n = Number(v)
  return Number.isFinite(n) ? n : d
}

const normalizeAuthor = (raw = {}) => ({
  user_id: raw.user_id ?? raw.id ?? raw.userId ?? null,
  username: raw.username || '',
  nickname: raw.nickname || raw.username || '匿名用户',
  avatar_url: raw.avatar_url ?? raw.avatarUrl ?? null,
  bio: raw.bio || ''
})

const normalizeInterest = (raw) => {
  if (!raw) return null
  return { id: raw.id ?? raw.interestId ?? null, name: raw.name || raw.interestName || '' }
}

const normalizeItem = (raw = {}) => {
  const shareType = toNum(raw.share_type ?? raw.shareType ?? 0, 0)
  const ratingDetail = raw.ratingDetail || raw.rating_detail || (raw.rating && typeof raw.rating === 'object' ? raw.rating : null)
  const createdAt = raw.created_at || raw.createTime || raw.createdAt || ''
  return {
    ...raw,
    share_id: raw.share_id ?? raw.id ?? null,
    id: raw.id ?? raw.share_id ?? null,
    title: raw.title || '',
    content: raw.content || '',
    share_type: shareType,
    share_type_label: raw.share_type_label || SHARE_TYPE_MAP[shareType] || '体验',
    created_at: createdAt,
    interest: normalizeInterest(raw.interest || (raw.interestId ? { id: raw.interestId, name: raw.interestName } : null)),
    author: normalizeAuthor(raw.author || raw.user || {}),
    rating: ratingDetail
      ? { target_name: ratingDetail.target_name || ratingDetail.targetName || '', score: ratingDetail.score ?? null }
      : null
  }
}

const normalizeList = (data = {}) => {
  const list = Array.isArray(data.list) ? data.list.map(normalizeItem) : (Array.isArray(data) ? data.map(normalizeItem) : [])
  const total = toNum(data.total ?? data.count ?? list.length, list.length)
  const page = toNum(data.page ?? 1, 1)
  const pageSize = toNum(data.pageSize ?? data.page_size ?? 10, 10)
  return {
    list,
    pagination: { page, page_size: pageSize, total, total_pages: Math.max(1, Math.ceil(total / (pageSize || 10))) }
  }
}

export const getShareTypesApi = async () => ({
  code: 200,
  data: [
    { value: 0, label: '体验' },
    { value: 1, label: '推荐' },
    { value: 2, label: '避雷' }
  ]
})

export const getRecommendationListApi = (params = {}) =>
  request.get('/api/community/feed', {
    params: {
      share_type: params.share_type ?? params.shareType,
      interest_id: params.interest_id ?? params.interestId,
      page: params.page,
      page_size: params.page_size ?? params.pageSize,
      sort: params.sort || 'latest'
    }
  }).then((res) => ({ ...res, data: normalizeList(res?.data || {}) }))

export const getRecommendationDetailApi = (id) =>
  request.get(`/api/community/shares/${id}`).then((res) => ({ ...res, data: res?.data ? normalizeItem(res.data) : null }))

export const createRecommendationApi = (payload) =>
  request.post('/api/community/shares', {
    title: payload.title,
    content: payload.content,
    interest_id: payload.interest_id ?? payload.interestId ?? null,
    share_type: payload.share_type ?? payload.shareType ?? 0,
    rating: payload.rating || null,
    tags: payload.tags || [],
    images: payload.images || []
  }).then((res) => ({ ...res, data: res?.data ? normalizeItem(res.data) : res?.data }))

export const deleteRecommendationApi = (id) =>
  request.delete(`/api/community/shares/${id}`)
