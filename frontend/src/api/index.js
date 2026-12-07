import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '@/router'

const request = axios.create({
  baseURL: '/api/v1',
  timeout: 180000,
})

// 请求拦截：附加 token
request.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// 响应拦截：统一处理
request.interceptors.response.use(
  (response) => {
    const res = response.data
    // 文件下载等直接返回
    if (response.config.responseType === 'blob') {
      return response
    }
    if (res.code !== undefined && res.code !== 0) {
      ElMessage.error(res.message || '请求失败')
      return Promise.reject(new Error(res.message || 'Error'))
    }
    return res
  },
  (error) => {
    const status = error.response?.status
    const detail = error.response?.data
    let msg = error.message
    if (detail) {
      if (typeof detail === 'object' && detail.detail) msg = detail.detail
      else if (typeof detail === 'object' && detail.message) msg = detail.message
      else if (typeof detail === 'string') msg = detail
    }
    if (status === 401) {
      ElMessage.error('登录已失效，请重新登录')
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      router.push('/login')
    } else if (status === 403) {
      ElMessage.error(msg || '权限不足')
    } else if (status === 404) {
      ElMessage.error(msg || '资源不存在')
    } else if (status && status >= 500) {
      ElMessage.error(msg || '服务器错误')
    } else {
      ElMessage.error(msg || '请求失败')
    }
    return Promise.reject(error)
  }
)

export default request
