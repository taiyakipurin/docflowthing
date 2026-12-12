<script setup lang="ts">
import { computed, onMounted, ref, onUnmounted, reactive } from 'vue'
import { getJobs, getJobResults, createJob, runJob } from '../api/jobs'
import { getDocuments } from '../api/document'
import { getScenarios } from '../api/scenario'
import { getServers, createServer } from '../api/server'
import type { AutomationJob, JobServerResult, AutomationScenario, Document, ServerResponse } from '../api/types'

type ExecutionStatus =
    'QUEUED' |
    'RUNNING' |
    'SUCCESS' |
    'FAILED' |
    'CANCELLED'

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
}

const executions = ref<Execution[]>([])
const serverResults = ref<JobServerResult[]>([])

const searchQuery = ref('')
const selectedStatus = ref('')
const selectedExecutionId = ref<number | null>(null)

const isLoading = ref(false)
const isResultsLoading = ref(false)
const errorMessage = ref<string | null>(null)
const resultsError = ref<string | null>(null)

const availableDocuments = ref<Document[]>([])
const availableServers = ref<ServerResponse[]>([])

const selectedTargetServerIds = ref<number[]>([])

const showAddServerForm = ref(false)
const isAddingServer = ref(false)
const addServerError = ref<string | null>(null)

const newServer = reactive({
    hostname: '',
    ip_address: '',
    server_type: 'OTHER',
    os: '',
    description: ''
})

const scenarios = ref<AutomationScenario[]>([])
const selectedScenarioId = ref<number | null>(null)

const isLaunching = ref<number | null>(null)
const launchError = ref<string | null>(null)
const launchSuccess = ref<string | null>(null)

let isRefreshing = false
let refreshTimer: ReturnType<typeof setInterval> | null = null

async function loadLaunchData()
{
    try
    {
        const [documents, scenarioList, servers] = await Promise.all([
            getDocuments(),
            getScenarios(),
            getServers()
        ])

        availableDocuments.value = documents.filter(
            document => document.status === 'approved'
        )

        availableServers.value = servers

        scenarios.value = scenarioList.filter(
            scenario => scenario.is_active
        )

        if (selectedScenarioId.value === null)
        {
            selectedScenarioId.value = scenarios.value[0]?.id ?? null
        }
    }
    catch (error)
    {
        launchError.value = error instanceof Error
            ? error.message
            : 'Не удалось загрузить документы и сценарии'
    }
}

async function launchDocument(documentId: number)
{
    if (selectedScenarioId.value === null)
    {
        launchError.value = 'Выберите сценарий автоматизации'
        return
    }

    isLaunching.value = documentId
    launchError.value = null
    launchSuccess.value = null

    try
    {
        const job = await createJob({
            document_id: documentId,
            scenario_id: selectedScenarioId.value,
            server_ids: selectedTargetServerIds.value
        })

        selectedExecutionId.value = job.id

        await refreshData()

        const result = await runJob(job.id)

        await refreshData()

        if (result.status === 'completed')
        {
            launchSuccess.value = `Работа ${job.id} успешно завершена.`
        }
        else
        {
            launchError.value =
                `Работа ${job.id} завершилась со статусом: ${result.status}`
        }
    }
    catch (error)
    {
        launchError.value = error instanceof Error
            ? error.message
            : 'Не удалось запустить работу'

        await refreshData()
    }
    finally
    {
        isLaunching.value = null
    }
}

function toggleTargetServer(serverId: number)
{
    if (selectedTargetServerIds.value.includes(serverId))
    {
        selectedTargetServerIds.value =
            selectedTargetServerIds.value.filter(id => id !== serverId)
    }
    else
    {
        selectedTargetServerIds.value.push(serverId)
    }
}

async function saveNewServer()
{
    if (!newServer.hostname || !newServer.ip_address || !newServer.os)
    {
        addServerError.value = 'Заполните hostname, IP-адрес и ОС сервера'
        return
    }

    isAddingServer.value = true
    addServerError.value = null

    try
    {
        await createServer({
            hostname: newServer.hostname,
            ip_address: newServer.ip_address,
            server_type: newServer.server_type || 'OTHER',
            os: newServer.os,
            description: newServer.description || null
        })

        newServer.hostname = ''
        newServer.ip_address = ''
        newServer.server_type = 'OTHER'
        newServer.os = ''
        newServer.description = ''

        showAddServerForm.value = false

        await loadLaunchData()
    }
    catch (error)
    {
        addServerError.value = error instanceof Error
            ? error.message
            : 'Не удалось сохранить сервер'
    }
    finally
    {
        isAddingServer.value = false
    }
}

function formatDate(value: string | null): string
{
    if (!value)
    {
        return '—'
    }

    return new Date(value).toLocaleString('ru-RU')
}

function mapExecutionStatus(
    status: AutomationJob['status']
): ExecutionStatus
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

function mapJob(job: AutomationJob): Execution
{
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
        status: mapExecutionStatus(job.status)
    }
}

async function loadJobResults(jobId: number, showLoading = true)
{
    if (showLoading)
    {
        isResultsLoading.value = true
        serverResults.value = []
    }

    resultsError.value = null

    try
    {
        const results = await getJobResults(jobId)

        if (selectedExecutionId.value === jobId)
        {
            serverResults.value = results
        }
    }
    catch (error)
    {
        if (selectedExecutionId.value === jobId)
        {
            resultsError.value = error instanceof Error
                ? error.message
                : 'Не удалось загрузить результаты выполнения'
        }
    }
    finally
    {
        if (showLoading && selectedExecutionId.value === jobId)
        {
            isResultsLoading.value = false
        }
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

        if (selectedExecutionId.value !== null)
        {
            await loadJobResults(selectedExecutionId.value)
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

async function refreshData()
{
    if (isRefreshing)
    {
        return
    }

    isRefreshing = true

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

        if (selectedExecutionId.value !== null)
        {
            await loadJobResults(
                selectedExecutionId.value,
                false
            )
        }
    }
    catch (error)
    {
        console.error('Failed to refresh executions:', error)
    }
    finally
    {
        isRefreshing = false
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

async function selectExecution(id: number)
{
    selectedExecutionId.value = id
    await loadJobResults(id)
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

function getServerResultStatusLabel(
    status: JobServerResult['status']
): string
{
    const labels: Record<JobServerResult['status'], string> = {
        pending: 'В ожидании',
        running: 'Выполняется',
        success: 'Успешно',
        failed: 'Ошибка',
        unreachable: 'Недоступен'
    }

    return labels[status]
}

onMounted(async () =>
{
    await Promise.all([
        loadJobs(),
        loadLaunchData()
    ])

    refreshTimer = setInterval(refreshData, 5000)
})

onUnmounted(() =>
{
    if (refreshTimer !== null)
    {
        clearInterval(refreshTimer)
    }
})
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

        <section class="launch-section">
            <div class="section-heading">
                <h2>Доступные документы</h2>
                <span>{{ availableDocuments.length }} документов</span>
            </div>

            <div class="launch-controls">
                <label for="scenario-select">
                    Сценарий автоматизации
                </label>

                <select
                    id="scenario-select"
                    v-model.number="selectedScenarioId"
                >
                    <option :value="null" disabled>
                        Выберите сценарий
                    </option>

                    <option
                        v-for="scenario in scenarios"
                        :key="scenario.id"
                        :value="scenario.id"
                    >
                        {{ scenario.name }}
                    </option>
                </select>
            </div>

            <section class="target-servers-section">
                <div class="section-heading">
                    <h2>Целевые серверы</h2>
                    <span>Если ничего не выбрано, команда уйдёт всем серверам документа</span>
                </div>

                <div class="target-server-checkboxes">
                    <label
                        v-for="server in availableServers"
                        :key="server.id"
                        class="target-server-option"
                    >
                        <input
                            type="checkbox"
                            :checked="selectedTargetServerIds.includes(server.id)"
                            @change="toggleTargetServer(server.id)"
                        >
                        {{ server.hostname }} ({{ server.ip_address }})
                    </label>

                    <div v-if="!availableServers.length" class="empty-state">
                        Серверы не загружены.
                    </div>
                </div>

                <button
                    type="button"
                    class="add-server-toggle"
                    @click="showAddServerForm = !showAddServerForm"
                >
                    {{ showAddServerForm ? 'Скрыть форму' : 'Добавить сервер' }}
                </button>

                <div v-if="showAddServerForm" class="add-server-form">
                    <input
                        v-model="newServer.hostname"
                        type="text"
                        placeholder="Hostname (например web-03)"
                    >

                    <input
                        v-model="newServer.ip_address"
                        type="text"
                        placeholder="IP-адрес (например 192.0.2.40)"
                    >

                    <select v-model="newServer.server_type">
                        <option value="WEB">WEB</option>
                        <option value="DATABASE">DATABASE</option>
                        <option value="APPLICATION">APPLICATION</option>
                        <option value="OTHER">OTHER</option>
                    </select>

                    <input
                        v-model="newServer.os"
                        type="text"
                        placeholder="ОС (например Ubuntu)"
                    >

                    <input
                        v-model="newServer.description"
                        type="text"
                        placeholder="Описание (необязательно)"
                    >

                    <div class="add-server-actions">
                        <button
                            type="button"
                            :disabled="isAddingServer"
                            @click="saveNewServer"
                        >
                            {{ isAddingServer ? 'Сохранение...' : 'Сохранить сервер' }}
                        </button>

                        <button
                            type="button"
                            @click="showAddServerForm = false"
                        >
                            Отмена
                        </button>
                    </div>

                    <div v-if="addServerError" class="launch-message error">
                        {{ addServerError }}
                    </div>
                </div>
            </section>

            <div v-if="launchError" class="launch-message error">
                {{ launchError }}
            </div>

            <div v-if="launchSuccess" class="launch-message success">
                {{ launchSuccess }}
            </div>

            <table>
                <thead>
                    <tr>
                        <th>Документ</th>
                        <th>Автор</th>
                        <th>Дата создания</th>
                        <th>Действие</th>
                    </tr>
                </thead>

                <tbody>
                    <tr v-if="!availableDocuments.length">
                        <td colspan="4" class="empty-state">
                            Нет утверждённых документов для запуска.
                        </td>
                    </tr>

                    <tr
                        v-for="document in availableDocuments"
                        :key="document.id"
                    >
                        <td>
                            <strong>{{ document.title }}</strong>
                            <div class="document-number">
                                DOC-{{ document.id }}
                            </div>
                        </td>

                        <td>{{ document.author_name }}</td>

                        <td>
                            {{ formatDate(document.created_at) }}
                        </td>

                        <td>
                            <button
                                type="button"
                                :disabled="
                                    selectedScenarioId === null ||
                                    isLaunching !== null
                                "
                                @click="launchDocument(document.id)"
                            >
                                {{
                                    isLaunching === document.id
                                        ? 'Выполнение...'
                                        : 'Запустить'
                                }}
                            </button>
                        </td>
                    </tr>
                </tbody>
            </table>

            <div
                v-if="!scenarios.length"
                class="empty-state"
            >
                Нет активных сценариев автоматизации.
            </div>
        </section>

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
                                    <tr v-if="isResultsLoading">
                                        <td colspan="5" class="empty-state">
                                            Загрузка результатов...
                                        </td>
                                    </tr>

                                    <tr v-else-if="resultsError">
                                        <td colspan="5" class="empty-state">
                                            {{ resultsError }}
                                        </td>
                                    </tr>

                                    <tr v-else-if="!serverResults.length">
                                        <td colspan="5" class="empty-state">
                                            Результаты выполнения отсутствуют.
                                        </td>
                                    </tr>

                                    <tr
                                        v-for="result in serverResults"
                                        :key="result.id"
                                    >
                                        <td>{{ result.server.hostname }}</td>
                                        <td>{{ result.server.ip_address }}</td>
                                        <td>{{ getServerResultStatusLabel(result.status) }}</td>
                                        <td>
                                            {{ formatDate(result.finished_at ?? result.started_at) }}
                                        </td>
                                        <td>
                                            {{ result.stderr || '—' }}
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </section>

                        <section class="detail-section">
                            <h3>Журнал выполнения</h3>

                            <div class="log-container">
                                <div v-if="isResultsLoading">
                                    Загрузка журнала...
                                </div>

                                <div v-else-if="resultsError">
                                    {{ resultsError }}
                                </div>

                                <div v-else-if="!serverResults.length">
                                    Журнал выполнения отсутствует.
                                </div>

                                <div
                                    v-for="result in serverResults"
                                    :key="result.id"
                                    class="log-line"
                                >
                                    <strong>{{ result.server.hostname }}</strong>

                                    <div v-if="result.stdout">
                                        {{ result.stdout }}
                                    </div>

                                    <div v-if="result.stderr">
                                        {{ result.stderr }}
                                    </div>

                                    <div v-if="!result.stdout && !result.stderr">
                                        Вывод отсутствует.
                                    </div>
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

.launch-section
{
    margin-bottom: 24px;
    background: white;
    border: 1px solid var(--color-border);
}

.launch-controls
{
    display: flex;
    align-items: center;
    gap: 15px;
    padding: 16px;
    border-bottom: 1px solid var(--color-border);
}

.launch-controls label
{
    font-size: 13px;
    font-weight: 600;
}

.launch-controls select
{
    min-width: 250px;
    background: white;
}

.launch-section button
{
    padding: 8px 14px;
    border: 1px solid var(--color-border);
    background: white;
    cursor: pointer;
}

.launch-section button:disabled
{
    opacity: 0.5;
    cursor: not-allowed;
}

.document-number
{
    margin-top: 5px;
    color: var(--color-muted);
    font-size: 12px;
}

.launch-message
{
    padding: 12px 16px;
    font-size: 13px;
}

.launch-message.error
{
    color: #a12b2b;
}

.launch-message.success
{
    color: #26733b;
}

.target-servers-section
{
    border-bottom: 1px solid var(--color-border);
}

.target-server-checkboxes
{
    display: flex;
    flex-wrap: wrap;
    gap: 10px 20px;
    padding: 14px 16px;
}

.target-server-option
{
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 13px;
    cursor: pointer;
}

.add-server-toggle
{
    margin: 0 16px 14px;
}

.add-server-form
{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 10px;
    padding: 0 16px 16px;
}

.add-server-actions
{
    display: flex;
    align-items: center;
    gap: 10px;
    grid-column: 1 / -1;
}

.add-server-form .launch-message
{
    grid-column: 1 / -1;
    padding: 8px 12px;
}
</style>