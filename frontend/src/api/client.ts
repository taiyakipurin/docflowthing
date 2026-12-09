import { getAccessToken } from './auth'

export async function apiRequest<T>(
    path: string,
    options: RequestInit = {}
): Promise<T>
{
    const headers = new Headers(options.headers)
    const accessToken = getAccessToken()

    if (accessToken)
    {
        headers.set('Authorization', `Bearer ${accessToken}`)
    }

    if (options.body && !headers.has('Content-Type'))
    {
        headers.set('Content-Type', 'application/json')
    }

    const response = await fetch(`/api/v1${path}`,
    {
        ...options,
        headers
    })

    const text = await response.text()
    const data = text ? JSON.parse(text) : null

    if (!response.ok)
    {
        throw new Error(
            data?.detail || `Request failed: ${response.status}`
        )
    }

    return data as T
}