import { createRouter, createWebHistory } from 'vue-router'
import { currentUser, initializeAuth, isInitialized } from '../stores/auth'

import MainLayout from '../layouts/MainLayout.vue'
import DocumentsView from '../views/DocumentsView.vue'
import LoginView from '../views/LoginView.vue'

const router = createRouter (
{
    history: createWebHistory(),

    routes:
    [
        {
            path: '/login',
            name: 'login',
            component: LoginView,
            meta: { guestOnly: true }
        },
        {
            path: '/',
            component: MainLayout,
            meta: { requiresAuth: true },

            children:
            [
                {
                    path: '',
                    redirect: '/login'
                },
                {
                    name: 'documents',
                    path: 'documents',
                    component: DocumentsView,
                    meta: { title: 'Документы' }
                },
                {
                    path: 'documents/new',
                    component: () => import('../views/DocumentCreateView.vue'),
                    meta: { title: 'Создание документа' }
                },
                {
                    path: 'documents/:id',
                    component: () => import('../views/DocumentDetailView.vue'),
                    meta: { title: 'Документ' }
                },
                {
                    path: 'approvals',
                    component: () => import('../views/ApprovalsView.vue'),
                    meta: { title: 'Согласование' }
                },
                {
                    path: 'servers',
                    component: () => import('../views/ServersView.vue'),
                    meta: { title: 'Серверы' }
                },
                {
                    path: 'executions',
                    component: () => import('../views/ExecutionsView.vue'),
                    meta: { title: 'Выполнение работ' }
                },
                {
                    path: 'acts',
                    component: () => import('../views/ActsView.vue'),
                    meta: { title: 'Акты' }
                },
                {
                    path: 'audit',
                    component: () => import('../views/AuditView.vue'),
                    meta: { title: 'Аудит' }
                },
                {
                    path: 'users',
                    component: () => import('../views/UsersView.vue'),
                    meta: { title: 'Пользователи' }
                }
            ]
        },
    ]
})

router.beforeEach(async (to) =>
{
    if (!isInitialized.value)
    {
        await initializeAuth()
    }

    if (to.meta.requiresAuth && !currentUser.value)
    {
        return { name: 'login' }
    }

    if (to.meta.guestOnly && currentUser.value)
    {
        return { name: 'documents' }
    }
})

export default router
