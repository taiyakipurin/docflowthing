import { authorizedFetch } from './client'
import type { AuditLogResponse } from './types'

export async function getAuditLogs(): Promise<AuditLogResponse[]>
{
    const response = await authorizedFetch('/api/v1/audit/',
    {
        method: 'GET'
    })

    const data = await response.json()

    if (!response.ok)
    {
        throw new Error(data.detail || 'Failed to load audit logs')
    }

    return data
}
