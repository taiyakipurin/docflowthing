import { getAccessToken, refresh } from './auth'

let refreshingPromise: Promise<void> | null = null

async function refreshOnce(): Promise<void>
{
    if (!refreshingPromise)
    {
        refreshingPromise = refresh().finally(() =>
        {
            refreshingPromise = null
        })
    }

    return refreshingPromise
}

function withAuthHeaders(input: string, init: RequestInit): [string, RequestInit]
{
    const headers = new Headers(init.headers)
    const accessToken = getAccessToken()

    if (accessToken)
    {
        headers.set('Authorization', `Bearer ${accessToken}`)
    }

    if (init.body && !headers.has('Content-Type'))
    {
        headers.set('Content-Type', 'application/json')
    }

    return [input, { ...init, headers }]
}

export async function authorizedFetch(
    input: string,
    init: RequestInit = {}
): Promise<Response>
{
    const [url, prepared] = withAuthHeaders(input, init)
    let response = await fetch(url, prepared)

    if (response.status === 401 && getAccessToken())
    {
        try
        {
            await refreshOnce()
            response = await fetch(...withAuthHeaders(input, init))
        }
        catch {}
    }

    return response
}

export async function apiRequest<T>(
    path: string,
    options: RequestInit = {}
): Promise<T>
{
    const normalizedPath = path.startsWith('/') ? path : `/${path}`
    const response = await authorizedFetch(`/api/v1${normalizedPath}`, options)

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
