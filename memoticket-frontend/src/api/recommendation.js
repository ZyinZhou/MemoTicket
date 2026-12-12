import request from '../utils/request'

// ============================================================
// 推荐 / 避雷 API（后端 backend/share_api.py）
// ------------------------------------------------------------
// 统一约定（详见 docs/Beta第4周接口联调与验收记录.md）：
//   GET  /api/shares/types                分享类型字典（0 体验 / 1 推荐 / 2 避雷）
//   GET  /api/shares                      列表，参数 share_type、interest_id、page、page_size
//   GET  /api/shares/:id                  详情
//   POST /api/shares                      发布（需登录）
//        body: { title, content, interest_id, share_type, rating: { target_name, score } }
//   DELETE /api/shares/:id                删除（仅作者）
// ============================================================

export const getShareTypesApi = () => request.get('/api/shares/types')

export const getRecommendationListApi = (params = {}) =>
  request.get('/api/shares', { params })

export const getRecommendationDetailApi = (id) =>
  request.get(`/api/shares/${id}`)

export const createRecommendationApi = (payload) =>
  request.post('/api/shares', payload)

export const deleteRecommendationApi = (id) =>
  request.delete(`/api/shares/${id}`)
