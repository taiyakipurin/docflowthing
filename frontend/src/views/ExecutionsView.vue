<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { getJobs } from '@/api/jobs'
import type { AutomationJob } from '@/api/jobs'

type ExecutionStatus =
    'QUEUED' |
    'RUNNING' |
    'SUCCESS' |
    'FAILED' |
    'CANCELLED'

type ServerResultStatus =
    'SUCCESS' |
    'FAILED' |
    'UNREACHABLE' |
    'RUNNING' |
    'QUEUED'

interface ServerResult
{
    hostname: string
    ipAddress: string
    status: ServerResultStatus
    message: string
    duration: string
}

interface Execution
{
    id: number
    number: string
    documentNumber: string
    documentTitle: string
    scenario: string
    initiator: string
    startedAt: string
    finishedAt: string | null
    status: ExecutionStatus
    servers: ServerResult[]
    logs: string[]
}

const executions = ref<Execution[]>([])

const searchQuery = ref('')
const selectedStatus = ref('')
const selectedExecutionId = ref<number | null>(null)

const isLoading = ref(false)
const errorMessage = ref<string | null>(null)

function formatDate(value: string | null): string
{
    if (!value)
    {
        return '—'
    }

    return new Date(value).toLocaleString('ru-RU')
}

function formatDuration(
    startedAt: string | null,
    finishedAt: string | null
): string
{
    if (!startedAt || !finishedAt)
    {
        return '—'
    }

    const start = new Date(startedAt).getTime()
    const finish = new Date(finishedAt).getTime()

    const seconds = Math.round((finish - start) / 1000)

    return `${seconds} сек.`
}

function mapExecutionStatus(status: AutomationJob['status']): ExecutionStatus
{
    const statuses: Record<AutomationJob['status'], ExecutionStatus> = {
        pending: 'QUEUED',
        running: 'RUNNING',
        completed: 'SUCCESS',
        failed: 'FAILED',
        cancelled: 'CANCELLED'
    }

    return statuses[status]
}

function mapServerStatus(
    status: AutomationJob['server_results'][number]['status']
): ServerResultStatus
{
    const statuses: Record<
        AutomationJob['server_results'][number]['status'],
        ServerResultStatus
    > = {
        pending: 'QUEUED',
        running: 'RUNNING',
        success: 'SUCCESS',
        failed: 'FAILED',
        unreachable: 'UNREACHABLE'
    }

    return statuses[status]
}

function mapJob(job: AutomationJob): Execution
{
    const servers: ServerResult[] = job.server_results.map(result =>
    {
        return {
            hostname: result.server.hostname,
            ipAddress: result.server.ip_address,
            status: mapServerStatus(result.status),
            message: result.stderr || result.stdout || 'Нет вывода',
            duration: formatDuration(
                result.started_at,
                result.finished_at
            )
        }
    })

    const logs: string[] = []

    for (const result of job.server_results)
    {
        if (result.stdout)
        {
            logs.push(`[${result.server.hostname}] STDOUT`)
            logs.push(result.stdout)
        }

        if (result.stderr)
        {
            logs.push(`[${result.server.hostname}] STDERR`)
            logs.push(result.stderr)
        }
    }

    return {
        id: job.id,
        number: `JOB-${String(job.id).padStart(4, '0')}`,
        documentNumber: `DOC-${job.document_id}`,
        documentTitle: `Документ №${job.document_id}`,
        scenario: `Сценарий №${job.scenario_id}`,
        initiator: `Пользователь №${job.launched_by}`,
        startedAt: formatDate(job.started_at),
        finishedAt: job.finished_at
            ? formatDate(job.finished_at)
            : null,
        status: mapExecutionStatus(job.status),
        servers,
        logs
    }
}

async function loadJobs()
{
    isLoading.value = true
    errorMessage.value = null

    try
    {
        const jobs = await getJobs()

        executions.value = jobs.map(mapJob)

        if (
            !executions.value.some(
                execution => execution.id === selectedExecutionId.value
            )
        )
        {
            selectedExecutionId.value = executions.value[0]?.id ?? null
        }
    }
    catch (error)
    {
        errorMessage.value = error instanceof Error
            ? error.message
            : 'Не удалось загрузить задания'
    }
    finally
    {
        isLoading.value = false
    }
}

const filteredExecutions = computed(() =>
{
    const query = searchQuery.value.toLowerCase()

    return executions.value.filter(execution =>
    {
        const matchesSearch =
            execution.number.toLowerCase().includes(query) ||
            execution.documentNumber.toLowerCase().includes(query) ||
            execution.documentTitle.toLowerCase().includes(query) ||
            execution.scenario.toLowerCase().includes(query)

        const matchesStatus =
            !selectedStatus.value ||
            execution.status === selectedStatus.value

        return matchesSearch && matchesStatus
    })
})

const selectedExecution = computed(() =>
{
    return executions.value.find(
        execution => execution.id === selectedExecutionId.value
    ) ?? null
})

function selectExecution(id: number)
{
    selectedExecutionId.value = id
}

function getExecutionStatusLabel(status: ExecutionStatus): string
{
    const labels: Record<ExecutionStatus, string> = {
        QUEUED: 'В очереди',
        RUNNING: 'Выполняется',
        SUCCESS: 'Успешно',
        FAILED: 'Ошибка',
        CANCELLED: 'Отменено'
    }

    return labels[status]
}

function getServerStatusLabel(status: ServerResultStatus): string
{
    const labels: Record<ServerResultStatus, string> = {
        QUEUED: 'В очереди',
        RUNNING: 'Выполняется',
        SUCCESS: 'Успешно',
        FAILED: 'Ошибка',
        UNREACHABLE: 'Недоступен'
    }

    return labels[status]
}

onMounted(loadJobs)
</script>

<template>
    <div class="executions-view">
        <div class="page-heading">
            <div>
                <h1>Выполнение работ</h1>
                <p>Запуски сценариев автоматизации серверной инфраструктуры</p>
            </div>
        </div>

        <section class="filters-section">
            <input
                v-model="searchQuery"
                type="text"
                placeholder="Поиск по заданию, документу или сценарию..."
            >

            <select v-model="selectedStatus">
                <option value="">Все статусы</option>
                <option value="QUEUED">В очереди</option>
                <option value="RUNNING">Выполняется</option>
                <option value="SUCCESS">Успешно</option>
                <option value="FAILED">Ошибка</option>
                <option value="CANCELLED">Отменено</option>
            </select>
        </section>

        <div v-if="isLoading" class="empty-state">
            Загрузка заданий...
        </div>

        <div v-else-if="errorMessage" class="empty-state">
            {{ errorMessage }}
        </div>

        <div class="execution-layout">
            <section class="execution-list-section">
                <div class="section-heading">
                    <h2>История запусков</h2>
                    <span>{{ filteredExecutions.length }} записей</span>
                </div>

                <div v-if="filteredExecutions.length" class="execution-list">
                    <button
                        v-for="execution in filteredExecutions"
                        :key="execution.id"
                        class="execution-item"
                        :class="{
                            active: selectedExecutionId === execution.id
                        }"
                        @click="selectExecution(execution.id)"
                    >
                        <div class="execution-item-top">
                            <strong>{{ execution.number }}</strong>
                            <span>{{ execution.startedAt }}</span>
                        </div>

                        <div class="execution-title">
                            {{ execution.documentTitle }}
                        </div>

                        <div class="execution-item-bottom">
                            <span>{{ execution.scenario }}</span>
                            <span class="status">
                                {{ getExecutionStatusLabel(execution.status) }}
                            </span>
                        </div>
                    </button>
                </div>

                <div v-else class="empty-state">
                    Запуски не найдены.
                </div>
            </section>

            <section class="execution-details">
                <template v-if="selectedExecution">
                    <div class="details-heading">
                        <div>
                            <span class="execution-number">
                                {{ selectedExecution.number }}
                            </span>
                            <h2>{{ selectedExecution.documentTitle }}</h2>
                        </div>

                        <span class="status">
                            {{ getExecutionStatusLabel(selectedExecution.status) }}
                        </span>
                    </div>

                    <div class="details-content">
                        <section class="detail-section">
                            <h3>Информация о запуске</h3>

                            <div class="info-grid">
                                <div>
                                    <span>Исходный документ</span>
                                    <strong>{{ selectedExecution.documentNumber }}</strong>
                                </div>

                                <div>
                                    <span>Сценарий</span>
                                    <strong>{{ selectedExecution.scenario }}</strong>
                                </div>

                                <div>
                                    <span>Инициатор запуска</span>
                                    <strong>{{ selectedExecution.initiator }}</strong>
                                </div>

                                <div>
                                    <span>Начало выполнения</span>
                                    <strong>{{ selectedExecution.startedAt }}</strong>
                                </div>

                                <div>
                                    <span>Завершение</span>
                                    <strong>
                                        {{ selectedExecution.finishedAt ?? 'Не завершено' }}
                                    </strong>
                                </div>
                            </div>
                        </section>

                        <section class="detail-section">
                            <h3>Результаты по серверам</h3>

                            <table>
                                <thead>
                                    <tr>
                                        <th>Сервер</th>
                                        <th>IP-адрес</th>
                                        <th>Результат</th>
                                        <th>Время</th>
                                        <th>Описание</th>
                                    </tr>
                                </thead>

                                <tbody>
                                    <tr
                                        v-for="server in selectedExecution.servers"
                                        :key="server.hostname"
                                    >
                                        <td>{{ server.hostname }}</td>
                                        <td>{{ server.ipAddress }}</td>
                                        <td>
                                            {{ getServerStatusLabel(server.status) }}
                                        </td>
                                        <td>{{ server.duration }}</td>
                                        <td>{{ server.message }}</td>
                                    </tr>
                                </tbody>
                            </table>
                        </section>

                        <section class="detail-section">
                            <h3>Журнал выполнения</h3>

                            <div class="log-container">
                                <div
                                    v-for="(log, index) in selectedExecution.logs"
                                    :key="index"
                                    class="log-line"
                                >
                                    {{ log }}
                                </div>
                            </div>
                        </section>
                    </div>
                </template>

                <div v-else class="empty-details">
                    Выберите запуск из списка.
                </div>
            </section>
        </div>
    </div>
</template>

<style scoped>
.executions-view
{
    max-width: 1600px;
}

.page-heading
{
    margin-bottom: 24px;
}

.page-heading h1
{
    margin: 0 0 8px;
    font-size: 24px;
}

.page-heading p
{
    margin: 0;
    color: var(--color-muted);
    font-size: 14px;
}

.filters-section
{
    display: flex;
    gap: 10px;
    margin-bottom: 20px;
    padding: 14px;
    background: white;
    border: 1px solid var(--color-border);
}

.filters-section input
{
    flex: 1;
    min-width: 180px;
}

.filters-section select
{
    min-width: 190px;
    background: white;
}

.execution-layout
{
    display: grid;
    grid-template-columns: 360px minmax(0, 1fr);
    gap: 20px;
    align-items: start;
}

.execution-list-section,
.execution-details
{
    background: white;
    border: 1px solid var(--color-border);
}

.section-heading
{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 16px;
    border-bottom: 1px solid var(--color-border);
}

.section-heading h2
{
    margin: 0;
    font-size: 16px;
}

.section-heading span
{
    color: var(--color-muted);
    font-size: 13px;
}

.execution-list
{
    display: flex;
    flex-direction: column;
}

.execution-item
{
    width: 100%;
    padding: 14px;
    text-align: left;
    background: white;
    border: none;
    border-bottom: 1px solid var(--color-border);
}

.execution-item.active
{
    background: #edf0f2;
    border-left: 3px solid var(--color-primary);
}

.execution-item-top,
.execution-item-bottom
{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
}

.execution-item-top
{
    margin-bottom: 10px;
    font-size: 12px;
}

.execution-item-top span,
.execution-item-bottom > span:first-child
{
    color: var(--color-muted);
}

.execution-title
{
    margin-bottom: 10px;
    font-size: 14px;
    font-weight: 600;
}

.execution-item-bottom
{
    font-size: 12px;
}

.status
{
    padding: 5px 8px;
    background: #edf0f2;
    border: 1px solid var(--color-border);
    font-size: 12px;
    white-space: nowrap;
}

.details-heading
{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding: 20px;
    border-bottom: 1px solid var(--color-border);
}

.execution-number
{
    color: var(--color-muted);
    font-size: 13px;
}

.details-heading h2
{
    margin: 7px 0 0;
    font-size: 18px;
}

.details-content
{
    padding: 20px;
}

.detail-section
{
    margin-bottom: 26px;
}

.detail-section:last-child
{
    margin-bottom: 0;
}

.detail-section h3
{
    margin: 0 0 15px;
    font-size: 15px;
}

.info-grid
{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 18px;
    padding: 16px;
    background: #f5f5f5;
    border: 1px solid var(--color-border);
}

.info-grid div
{
    display: flex;
    flex-direction: column;
    gap: 7px;
    font-size: 13px;
}

.info-grid span
{
    color: var(--color-muted);
}

table
{
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
}

th,
td
{
    padding: 11px;
    text-align: left;
    border-bottom: 1px solid var(--color-border);
}

th
{
    background: #f0f1f2;
    font-weight: 600;
}

.log-container
{
    max-height: 300px;
    overflow-y: auto;
    padding: 15px;
    background: #20252a;
    border: 1px solid #111519;
    color: #d5dce2;
    font-family: Consolas, monospace;
    font-size: 12px;
    line-height: 1.8;
}

.log-line
{
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}

.empty-state,
.empty-details
{
    padding: 35px 15px;
    color: var(--color-muted);
    text-align: center;
    font-size: 14px;
}

.empty-details
{
    display: flex;
    min-height: 500px;
    align-items: center;
    justify-content: center;
}
</style>