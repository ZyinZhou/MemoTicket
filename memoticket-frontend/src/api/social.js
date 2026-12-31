import request from '../utils/request'

// 我的点赞/收藏记录（D 提供互动记录查询接口，A 接入个人主页）
export const getMyLikedSharesApi = (params = {}) =>
  request.get('/api/community/shares/interactions', { params: { ...params, type: 'liked' } })

export const getMyFavoritedSharesApi = (params = {}) =>
  request.get('/api/community/shares/interactions', { params: { ...params, type: 'favorited' } })

// 关注 / 粉丝
export const getFollowStatsApi = (userId) => request.get(`/api/users/${userId}/follow-stats`)
export const followUserApi = (userId) => request.post(`/api/users/${userId}/follow`)
export const unfollowUserApi = (userId) => request.delete(`/api/users/${userId}/follow`)
export const getFollowersApi = (userId) => request.get(`/api/users/${userId}/followers`)
export const getFollowingApi = (userId) => request.get(`/api/users/${userId}/following`)

// 消息（私信 + 组队群聊）
export const getConversationsApi = () => request.get('/api/messages/conversations')
export const getConversationMessagesApi = (partnerId) => request.get(`/api/messages/conversations/${partnerId}`)
export const getGroupConversationMessagesApi = (groupId) => request.get(`/api/messages/conversations/groups/${groupId}`)
export const sendMessageApi = (payload) => request.post('/api/messages', payload)
export const getUnreadMessagesCountApi = () => request.get('/api/messages/unread-count')
export const markMessagesReadApi = (params = {}) =>
  request.post('/api/messages/read', typeof params === 'object' ? params : (params ? { partnerId: params } : {}))
