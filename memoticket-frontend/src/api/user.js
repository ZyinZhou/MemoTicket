// JavaScript source code
import request from '../utils/request'

export const loginApi = (data) => request.post('/api/login', data)
export const registerApi = (data) => request.post('/api/register', data)
export const logoutApi = () => request.post('/api/logout')
export const getUserInfoApi = () => request.get('/api/user/profile')
export const updateUserInfoApi = (data) => request.put('/api/user/profile', data)
export const getPublicUserProfileApi = (userId) => request.get(`/api/users/${userId}/profile`)