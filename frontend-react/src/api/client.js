// src/api/client.js
import axios from 'axios'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const api = axios.create({
    baseURL: API_URL,
})

// Automatically attach JWT token to every request
api.interceptors.request.use((config) => {
    const token = localStorage.getItem('token')
    if (token) {
        config.headers.Authorization = `Bearer ${token}`
    }
    return config
})

// Auth
export const signup = (data) => api.post('/auth/signup', data)
export const login = (data) => api.post('/auth/login', data)
export const getMe = () => api.get('/auth/me')

// Documents
export const getDocuments = () => api.get('/documents/')
export const uploadDocument = (formData) =>
    api.post('/documents/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
    })
export const deleteDocument = (id) => api.delete(`/documents/${id}`)

// Chat
export const askQuestion = (data) => api.post('/chat/ask', data)
export const getSessions = () => api.get('/chat/sessions')
export const getMessages = (sessionId) =>
    api.get(`/chat/sessions/${sessionId}/messages`)

export const getDocumentPersona = (id) => api.get(`/documents/${id}/persona`)