import { apiRequest } from './client'
import type { AutomationJob, AutomationJobCreate, JobServerResult } from './types'


export async function getJobs(): Promise<AutomationJob[]>
{
    return apiRequest<AutomationJob[]>('/automation-job/')
}

export async function getJob(jobId: number): Promise<AutomationJob>
{
    return apiRequest<AutomationJob>(`/automation-job/${jobId}`)
}

export async function createJob(
    data: AutomationJobCreate
): Promise<AutomationJob>
{
    return apiRequest<AutomationJob>('/automation-job/',
    {
        method: 'POST',
        body: JSON.stringify(data)
    })
}

export async function runJob(jobId: number): Promise<AutomationJob>
{
    return apiRequest<AutomationJob>(`/automation-job/${jobId}/run`,
    {
        method: 'POST'
    })
}

export async function getJobResults(
    jobId: number
): Promise<JobServerResult[]>
{
    return apiRequest<JobServerResult[]>(
        `/automation-job/${jobId}/results`
    )
}