import { apiRequest } from './client'
import type { AutomationScenario } from './types'

export async function getScenarios(): Promise<AutomationScenario[]>
{
    return apiRequest<AutomationScenario[]>('/scenario/')
}