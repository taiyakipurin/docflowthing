import { ref } from 'vue'

import type { UserResponse } from '../api/types'

import {
    login as apiLogin,
    logout as apiLogout,
    refresh,
    getMe
} from '../api/auth'

export const currentUser = ref<UserResponse | null>(null)
export const isInitialized = ref(false)

export async function initializeAuth(): Promise<void>
{
    try
    {
        await refresh()
        currentUser.value = await getMe()
    }
    catch
    {
        currentUser.value = null
    }
    finally
    {
        isInitialized.value = true
    }
}

export async function login(username: string, password: string): Promise<void>
{
    await apiLogin(username, password)
    currentUser.value = await getMe()
}

export async function logout(): Promise<void>
{
    await apiLogout()
    currentUser.value = null
}