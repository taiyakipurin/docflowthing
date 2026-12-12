import type { RoleResponse } from './types'
import { apiRequest } from './client'

export async function getRoles(): Promise<RoleResponse[]>
{
    return apiRequest<RoleResponse[]>('roles/')
}