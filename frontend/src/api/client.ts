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

/**
 * fetch with the access token attached. On a 401 response it refreshes
 * the session once and retries the request, so an expired access token
 * does not surface as an error to callers. If the refresh itself fails,
 * the original response is returned instead.
 */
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
        catch
        {
            // Refresh token is gone too: fall back to the original 401.
        }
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
