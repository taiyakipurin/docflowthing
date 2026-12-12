import { apiRequest } from './client'
import type {
    UserResponse,
    UserCreate,
    UserUpdate,
    UserRolesUpdate
} from './types'

export async function getUser(userId: number): Promise<UserResponse>
{
    return apiRequest<UserResponse>(`users/${userId}`)
}

export async function getUsers(): Promise<UserResponse[]>
{
    return apiRequest<UserResponse[]>('users/')
}

export async function createUser(data: UserCreate): Promise<UserResponse>
{
    return apiRequest<UserResponse>('users/',
    {
        method: 'POST',
        body: JSON.stringify(data)
    })
}

export async function updateUser(userId: number, data: UserUpdate): Promise<UserResponse>
{
    return apiRequest<UserResponse>(`users/${userId}`,
    {
        method: 'PATCH',
        body: JSON.stringify(data)
    })
}

export async function updateUserRoles(
    userId: number,
    data: UserRolesUpdate
): Promise<UserResponse>
{
    return apiRequest<UserResponse>(`users/${userId}/roles`,
    {
        method: 'PATCH',
        body: JSON.stringify(data)
    })
}

export async function deleteUser(userId: number): Promise<UserResponse>
{
    return apiRequest<UserResponse>(`users/${userId}`,
    {
        method: 'DELETE',
    })
}