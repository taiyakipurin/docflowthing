export interface RoleResponse
{
    id: number
    code: string
    name: string
}

export interface UserResponse
{
    id: number
    username: string
    first_name: string
    last_name: string
    email: string
    is_active: boolean
    created_at: string
    roles: RoleResponse[]
}

export interface UserCreate
{
    username: string
    password: string
    first_name: string
    last_name: string
    email: string
}

export interface UserUpdate
{
    first_name?: string
    last_name?: string
    email?: string
    is_active?: boolean
}

export interface UserRolesUpdate
{
    roles_ids: number[]
}


export type ServerType = 'WEB' | 'DATABASE' | 'APPLICATION' | 'OTHER'

export type ServerStatus = 'ACTIVE' | 'INACTIVE' | 'MAINTENANCE'

export type ServerEnvironment = 'PRODUCTION' | 'TEST' | 'DEVELOPMENT'

export interface ServerResponse
{
    id: number
    hostname: string
    ip_address: string
    server_type?: ServerType | null
    os?: string | null
    os_version?: string | null
    environment?: ServerEnvironment | null
    cpu?: number | null
    ram?: number | null
    description?: string | null
    status: ServerStatus
    created_at: string
}

export interface ServerCreate
{
    hostname: string
    ip_address: string
    server_type?: ServerType | null
    os?: string | null
    os_version?: string | null
    environment?: ServerEnvironment | null
    cpu?: number | null
    ram?: number | null
    description?: string | null
}

export interface ServerUpdate
{
    hostname?: string
    ip_address?: string
    server_type?: ServerType | null
    os?: string | null
    os_version?: string | null
    environment?: ServerEnvironment | null
    cpu?: number | null
    ram?: number | null
    description?: string | null
    status?: ServerStatus
}


export interface AutomationJob
{
    id: number
    scenario_id: number
    document_id: number
    launched_by: number
    status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'
    started_at: string | null
    finished_at: string | null
    created_at: string
}

export interface AutomationJobCreate
{
    server_ids?: number[] | null
    scenario_id: number
    document_id: number
}

export interface JobServerResult
{
    id: number
    job_id: number
    server_id: number
    status: 'pending' | 'running' | 'success' | 'failed' | 'unreachable'
    stdout: string | null
    stderr: string | null
    started_at: string | null
    finished_at: string | null
    server: ServerSummary
}

export interface ServerSummary
{
    id: number
    hostname: string
    ip_address: string
}

export interface AutomationScenario
{
    id: number
    name: string
    description: string
    playbook_path: string
    is_active: boolean
    created_at: string
}

export interface AuditLogResponse
{
    id: number
    user_id: number | null
    actor_name: string | null
    action: string
    entity_type: string
    entity_id: number | null
    entity_title: string | null
    details: Record<string, unknown> | null
    created_at: string
}

export interface Document
{
    id: number
    author_id: number
    title: string
    description: string | null
    justification: string | null
    status: 'draft' | 'submitted' | 'approved' | 'rejected'
    created_at: string
    updated_at: string | null
    author_name: string
    servers?: string[] | null
}

export interface ActServerResultResponse
{
    hostname: string
    result: string
    description: string | null
}

export interface ExecutionActResponse
{
    id: number
    document_id: number
    job_id: number | null
    generated_by: number
    created_at: string
    file_path: string
    document_title: string | null
    author_name: string | null
    scenario_name: string | null
    job_status: string | null
    servers: ActServerResultResponse[]
}
