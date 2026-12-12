import { authorizedFetch } from './client'
import type { ServerCreate, ServerUpdate, ServerResponse }  from './types'

export async function getServers(): Promise<ServerResponse[]>
{
    const response = await authorizedFetch('/api/v1/servers/',
    {
        method: 'GET'
    })

    const data = await response.json()

    if (!response.ok)
    {
        throw new Error(data.detail || 'Failed to load servers')
    }

    return data
}

export async function getServer(serverId: number): Promise<ServerResponse>
{
    const response = await authorizedFetch(`/api/v1/servers/${serverId}`,
    {
        method: 'GET'
    })

    const data = await response.json()

    if (!response.ok)
    {
        throw new Error(data.detail || 'Failed to load server')
    }

    return data
}

export async function createServer(data: ServerCreate): Promise<ServerResponse>
{
    const response = await authorizedFetch('/api/v1/servers/',
    {
        method: 'POST',
        body: JSON.stringify(data)
    })

    const result = await response.json()

    if (!response.ok)
    {
        throw new Error(result.detail || 'Failed to create server')
    }

    return result
}

export async function updateServer(
    serverId: number,
    data: ServerUpdate
): Promise<ServerResponse>
{
    const response = await authorizedFetch(`/api/v1/servers/${serverId}`,
    {
        method: 'PATCH',
        body: JSON.stringify(data)
    })

    const result = await response.json()

    if (!response.ok)
    {
        throw new Error(result.detail || 'Failed to update server')
    }

    return result
}

export async function deleteServer(serverId: number): Promise<ServerResponse>
{
    const response = await authorizedFetch(`/api/v1/servers/${serverId}`,
    {
        method: 'DELETE'
    })

    const result = await response.json()

    if (!response.ok)
    {
        throw new Error(result.detail || 'Failed to delete server')
    }

    return result
}
