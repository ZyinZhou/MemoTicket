// ============================================================
// 社区 API（真实后端接口）
// ============================================================

import request from '../utils/request'
import { getInterestListApi } from './interest'
import { getTicketListApi } from './ticket'

export const getCommunityOverviewApi = () => request.get('/api/community/overview')

export const getFeedListApi = (params = {}) =>
  request.get('/api/community/feed', { params })

export const getMySharesApi = (params = {}) =>
  request.get('/api/community/shares/mine', { params })

export const getShareDetailApi = (id) =>
  request.get(`/api/community/shares/${id}`)

export const createShareApi = (payload) =>
  request.post('/api/community/shares', payload)

export const updateShareApi = (id, payload) =>
  request.put(`/api/community/shares/${id}`, payload)

export const deleteShareApi = (id) =>
  request.delete(`/api/community/shares/${id}`)

export const toggleShareLikeApi = (id) =>
  request.post(`/api/community/shares/${id}/like`)

export const toggleShareFavoriteApi = (id) =>
  request.post(`/api/community/shares/${id}/favorite`)

export const getCommentListApi = (id) =>
  request.get(`/api/community/shares/${id}/comments`)

export const createCommentApi = (id, content) =>
  request.post(`/api/community/shares/${id}/comments`, { content })

export const getCommunityInterestsApi = () => getInterestListApi()

export const getShareableTicketsApi = () => getTicketListApi()