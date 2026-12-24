import request from '../utils/request'

export const getTeamActivitiesApi = interestId => request.get('/api/activities', {
  params: interestId ? { interestId } : {}
})

export const getTeamActivityDetailApi = activityId => request.get(`/api/activities/${activityId}`)

export const createTeamActivityApi = payload => request.post('/api/activities', payload)

export const updateTeamActivityApi = (activityId, payload) => request.put(`/api/activities/${activityId}`, payload)

export const deleteTeamActivityApi = activityId => request.delete(`/api/activities/${activityId}`)

export const applyTeamActivityApi = activityId => request.post(`/api/activities/${activityId}/applications`)

export const withdrawTeamActivityApi = activityId => request.delete(`/api/activities/${activityId}/applications`)

export const getTeamApplicationsApi = activityId => request.get(`/api/activities/${activityId}/applications`)

export const reviewTeamApplicationApi = (activityId, applicationId, status) =>
  request.put(`/api/activities/${activityId}/applications/${applicationId}`, { status })
