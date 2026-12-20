import request from '../utils/request'

export const getAchievementListApi = () => request.get('/api/achievements')
