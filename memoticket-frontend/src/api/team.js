import request from '../utils/request'

export const getTeamActivitiesApi = interestId => request.get('/api/activities', {
  params: interestId ? { interestId } : {}
})

export const createTeamActivityApi = payload => request.post('/api/activities', payload)
