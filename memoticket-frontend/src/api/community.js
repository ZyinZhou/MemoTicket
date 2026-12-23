// ============================================================
// 社区 · 体验分享 API
// ------------------------------------------------------------
// COMMUNITY_DEMO_MODE = true 时使用 src/mock/community.js 中的
// 本地演示数据（数据存在 localStorage，刷新后仍在），后端接口
// 就绪后改成 false 即切换到真实请求，页面代码无需改动。
//
// 最终接口字段（写入使用下划线命名，与票根接口 event_date 保持一致）：
//   POST / PUT /api/community/shares
//        body: { title, content, rating, interest_id, ticket_id, tags, images }
//   GET  /api/community/feed
//        参数: interest_id, sort(latest|hot), keyword, page, page_size
//   GET  /api/community/shares/mine
//        参数: page, page_size
//   读取接口兼容下划线与驼峰字段，统一在 API 层归一化为页面使用的驼峰结构。
// ============================================================

import request from '../utils/request'
import { getInterestListApi } from './interest'
import { getTicketListApi } from './ticket'
import {
  DEMO_INTERESTS,
  DEMO_TICKETS,
  demoOverview,
  demoFeed,
  demoShareDetail,
  demoCreateShare,
  demoMyShares,
  demoUpdateShare,
  demoDeleteShare,
  demoToggleLike,
  demoToggleFavorite,
  demoComments,
  demoAddComment
} from '../mock/community'

// 演示开关：后端社区接口就绪后改为 false
export const COMMUNITY_DEMO_MODE = false

// ---------------- 响应归一化 ----------------

const toCamelKey = (key) => key.replace(/_([a-z0-9])/g, (_, char) => char.toUpperCase())

const normalizeKeys = (value) => {
  if (Array.isArray(value)) return value.map(normalizeKeys)
  if (!value || typeof value !== 'object') return value
  const result = {}
  for (const [key, item] of Object.entries(value)) {
    result[toCamelKey(key)] = normalizeKeys(item)
  }
  return result
}

const toStringList = (value) => {
  if (Array.isArray(value)) return value.filter(Boolean).map(String)
  if (typeof value === 'string' && value.trim()) {
    try {
      const parsed = JSON.parse(value)
      if (Array.isArray(parsed)) return parsed.filter(Boolean).map(String)
    } catch {
      /* 不是 JSON，按逗号分隔处理 */
    }
    return value.split(',').map((item) => item.trim()).filter(Boolean)
  }
  return []
}

const toImageList = (value) => {
  const list = Array.isArray(value) ? value : toStringList(value)
  return list
    .map((item) => {
      if (typeof item === 'string') return item
      if (item && typeof item === 'object') return item.url || item.imageUrl || item.src || ''
      return ''
    })
    .filter(Boolean)
}

const normalizeAuthor = (raw, fallback = {}) => {
  const data = normalizeKeys(raw || {})
  return {
    id: data.id ?? data.userId ?? data.authorId ?? fallback.id ?? null,
    nickname: data.nickname ?? data.userName ?? data.username ?? data.name ?? fallback.nickname ?? '匿名用户',
    color: data.color ?? data.avatarColor ?? fallback.color
  }
}

const normalizeInterest = (raw) => {
  const data = normalizeKeys(raw || {})
  return {
    ...data,
    id: data.id ?? data.interestId ?? data.value ?? null,
    name: data.name ?? data.title ?? data.label ?? '',
    icon: data.icon ?? data.emoji ?? ''
  }
}

const normalizeTicket = (raw) => {
  if (!raw) return null
  if (typeof raw !== 'object') return null
  const data = normalizeKeys(raw)
  return {
    ...data,
    id: data.id ?? data.ticketId ?? null,
    title: data.title ?? data.name ?? '',
    type: data.type ?? data.category ?? '体验',
    rating: data.rating ?? data.score ?? null,
    eventDate: data.eventDate ?? data.date ?? '',
    venue: data.venue ?? data.place ?? ''
  }
}

const normalizeShare = (raw) => {
  if (!raw) return null
  if (typeof raw !== 'object') return null
  const data = normalizeKeys(raw)
  const interest = data.interest && typeof data.interest === 'object' ? data.interest : {}
  const authorRaw = data.author || data.user || data.creator || {}
  const ticketRaw = data.ticket || data.ticketInfo || null
  const ticketId = data.ticketId ?? data.ticket_id ?? null
  const ticket =
    normalizeTicket(ticketRaw) ||
    (ticketId
      ? normalizeTicket({
          id: ticketId,
          title: data.ticketTitle || data.ticketName || '',
          type: data.ticketType || '体验',
          eventDate: data.ticketDate || data.eventDate || '',
          venue: data.ticketVenue || ''
        })
      : null)

  return {
    ...data,
    id: data.id ?? data.shareId ?? data.share_id ?? null,
    title: data.title ?? data.shareTitle ?? '',
    content: data.content ?? data.body ?? data.text ?? '',
    author: normalizeAuthor(authorRaw, {
      id: data.authorId ?? data.userId,
      nickname: data.authorName ?? data.author_name,
      color: data.authorColor
    }),
    interestId: data.interestId ?? interest.id ?? interest.interestId ?? null,
    interestName: data.interestName ?? interest.name ?? data.interestTitle ?? '',
    ticketId: ticketId ?? ticket?.id ?? null,
    ticket,
    rating: Number(data.rating ?? data.score ?? 0),
    tags: toStringList(data.tags ?? data.tagList),
    images: toImageList(data.images ?? data.imageUrls ?? data.imageList ?? data.pictures),
    likeCount: Number(data.likeCount ?? data.likes ?? data.likeNum ?? 0),
    favoriteCount: Number(data.favoriteCount ?? data.favoriteNum ?? data.collectCount ?? data.favorites ?? 0),
    commentCount: Number(data.commentCount ?? data.commentsCount ?? data.commentNum ?? 0),
    liked: Boolean(data.liked ?? data.isLiked ?? data.likeStatus),
    favorited: Boolean(data.favorited ?? data.isFavorited ?? data.isCollected ?? data.favoriteStatus),
    createTime: data.createTime ?? data.createdAt ?? data.publishTime ?? '',
    updateTime: data.updateTime ?? data.updatedAt ?? ''
  }
}

const normalizeShareList = (data) => {
  const isArray = Array.isArray(data)
  const base = isArray ? {} : normalizeKeys(data || {})
  const rawList = isArray
    ? data
    : base.list ?? base.items ?? base.shares ?? base.records ?? base.rows ?? []
  const list = (Array.isArray(rawList) ? rawList : []).map(normalizeShare).filter(Boolean)
  return {
    ...base,
    list,
    total: Number(base.total ?? base.count ?? base.totalCount ?? list.length),
    page: Number(base.page ?? base.current ?? base.pageNum ?? 1),
    pageSize: Number((base.pageSize ?? base.size ?? base.limit ?? list.length) || 10)
  }
}

const normalizeComment = (raw) => {
  const data = normalizeKeys(raw || {})
  const authorRaw = data.author || data.user || data.creator || {}
  return {
    ...data,
    id: data.id ?? data.commentId ?? null,
    author: normalizeAuthor(authorRaw, {
      id: data.userId ?? data.authorId,
      nickname: data.userName ?? data.username ?? data.nickname,
      color: data.userColor
    }),
    content: data.content ?? data.text ?? data.body ?? '',
    createTime: data.createTime ?? data.createdAt ?? ''
  }
}

const normalizeOverview = (data) => {
  const base = normalizeKeys(data || {})
  const stats = base.stats || base.statistics || {}
  const interests = base.interests || base.interestList || base.categories || []
  const hot = base.hot || base.hotShares || base.hotList || base.list || []
  return {
    ...base,
    stats: {
      ...stats,
      shareCount: Number(stats.shareCount ?? stats.shareNum ?? 0),
      interestCount: Number(stats.interestCount ?? stats.interestNum ?? 0),
      authorCount: Number(stats.authorCount ?? stats.authorNum ?? stats.userCount ?? 0),
      commentCount: Number(stats.commentCount ?? stats.commentNum ?? 0)
    },
    interests: (Array.isArray(interests) ? interests : []).map(normalizeInterest),
    hot: (Array.isArray(hot) ? hot : []).map(normalizeShare).filter(Boolean)
  }
}

const normalizeLike = (data) => {
  if (!data) return data
  const item = normalizeKeys(data)
  return {
    ...item,
    liked: Boolean(item.liked ?? item.isLiked ?? item.isLike ?? item.likeStatus),
    likeCount: Number(item.likeCount ?? item.likes ?? item.likeNum ?? item.count ?? 0)
  }
}

const normalizeFavorite = (data) => {
  if (!data) return data
  const item = normalizeKeys(data)
  return {
    ...item,
    favorited: Boolean(item.favorited ?? item.isFavorited ?? item.isFavorite ?? item.isCollected),
    favoriteCount: Number(item.favoriteCount ?? item.favoriteNum ?? item.collectCount ?? item.favorites ?? 0)
  }
}

// 将页面驼峰 payload 转成最终接口字段
const buildSharePayload = (payload = {}) => ({
  title: payload.title,
  content: payload.content,
  rating: payload.rating,
  interest_id: payload.interestId ?? payload.interest_id ?? null,
  ticket_id: payload.ticketId ?? payload.ticket_id ?? null,
  tags: Array.isArray(payload.tags) ? payload.tags : [],
  images: Array.isArray(payload.images) ? payload.images : []
})

const compactParams = (params) =>
  Object.fromEntries(Object.entries(params).filter(([, value]) => value !== undefined && value !== null && value !== ''))

const delay = (data, ms = 220) =>
  new Promise((resolve) => {
    // 深拷贝：模拟网络序列化，避免页面直接持有演示数据的引用
    const payload = data === undefined || data === null ? data : JSON.parse(JSON.stringify(data))
    setTimeout(() => resolve({ code: 200, msg: 'ok', data: payload }), ms)
  })

const withNormalize = (promise, transform) =>
  promise.then((res) => {
    if (res && res.data !== undefined && res.data !== null) {
      res.data = transform(res.data)
    } else if (res && res.data === null) {
      res.data = null
    }
    return res
  })

// 首页聚合数据：统计 + 兴趣分类 + 热门分享
export const getCommunityOverviewApi = () =>
  withNormalize(
    COMMUNITY_DEMO_MODE ? delay(demoOverview()) : request.get('/api/community/overview'),
    normalizeOverview
  )

// 动态列表
export const getFeedListApi = (params = {}) => {
  const query = compactParams({
    interest_id: params.interestId ?? params.interest_id,
    share_type: params.shareType ?? params.share_type,
    sort: params.sort,
    keyword: params.keyword,
    page: params.page,
    page_size: params.pageSize ?? params.page_size
  })
  return withNormalize(
    COMMUNITY_DEMO_MODE ? delay(demoFeed(params)) : request.get('/api/community/feed', { params: query }),
    normalizeShareList
  )
}

// 个人分享列表（需登录）
export const getMySharesApi = (params = {}) => {
  const query = compactParams({
    page: params.page,
    page_size: params.pageSize ?? params.page_size
  })
  return withNormalize(
    COMMUNITY_DEMO_MODE ? delay(demoMyShares(params)) : request.get('/api/community/shares/mine', { params: query }),
    normalizeShareList
  )
}

// 分享详情
export const getShareDetailApi = (id) =>
  withNormalize(
    COMMUNITY_DEMO_MODE ? delay(demoShareDetail(id)) : request.get(`/api/community/shares/${id}`),
    normalizeShare
  )

// 发布分享
export const createShareApi = (payload) =>
  withNormalize(
    COMMUNITY_DEMO_MODE ? delay(demoCreateShare(payload), 420) : request.post('/api/community/shares', buildSharePayload(payload)),
    normalizeShare
  )

// 修改分享（仅作者）
export const updateShareApi = (id, payload) =>
  withNormalize(
    COMMUNITY_DEMO_MODE ? delay(demoUpdateShare(id, payload), 350) : request.put(`/api/community/shares/${id}`, buildSharePayload(payload)),
    normalizeShare
  )

// 删除分享（仅作者）
export const deleteShareApi = (id) =>
  COMMUNITY_DEMO_MODE ? delay(demoDeleteShare(id), 260) : request.delete(`/api/community/shares/${id}`)

// 点赞 / 取消点赞
export const toggleShareLikeApi = (id) =>
  withNormalize(
    COMMUNITY_DEMO_MODE ? delay(demoToggleLike(id), 120) : request.post(`/api/community/shares/${id}/like`),
    normalizeLike
  )

// 收藏 / 取消收藏
export const toggleShareFavoriteApi = (id) =>
  withNormalize(
    COMMUNITY_DEMO_MODE ? delay(demoToggleFavorite(id), 120) : request.post(`/api/community/shares/${id}/favorite`),
    normalizeFavorite
  )

// 评论列表
export const getCommentListApi = (id) =>
  withNormalize(
    COMMUNITY_DEMO_MODE ? delay(demoComments(id)) : request.get(`/api/community/shares/${id}/comments`),
    (data) => (Array.isArray(data) ? data : []).map(normalizeComment)
  )

// 发表评论
export const createCommentApi = (id, content) =>
  withNormalize(
    COMMUNITY_DEMO_MODE ? delay(demoAddComment(id, content), 260) : request.post(`/api/community/shares/${id}/comments`, { content }),
    normalizeComment
  )

// 兴趣分类（发布页下拉框复用兴趣接口）
export const getCommunityInterestsApi = () =>
  withNormalize(
    COMMUNITY_DEMO_MODE ? delay(DEMO_INTERESTS) : getInterestListApi(),
    (data) => (Array.isArray(data) ? data : []).map(normalizeInterest)
  )

// 可关联的票根（发布页下拉框复用票夹接口）
export const getShareableTicketsApi = () =>
  withNormalize(
    COMMUNITY_DEMO_MODE ? delay(DEMO_TICKETS) : getTicketListApi(),
    (data) => (Array.isArray(data) ? data : []).map(normalizeTicket).filter(Boolean)
  )
