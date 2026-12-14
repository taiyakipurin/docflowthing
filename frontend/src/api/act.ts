import { authorizedFetch } from './client'
import type { ExecutionActResponse } from './types'

export async function getActs(): Promise<ExecutionActResponse[]>
{
    const response = await authorizedFetch('/api/v1/acts/')

    const data = await response.json()

    if (!response.ok)
    {
        throw new Error(data.detail || 'Failed to load acts')
    }

    return data
}
