<script setup lang="ts">
import { computed, onMounted, ref, onUnmounted } from 'vue'
import { getJobs, getJobResults, createJob, runJob, getJob } from '../api/jobs'
import { getDocuments } from '../api/document'
import { getScenarios } from '../api/scenario'
import type { AutomationJob, JobServerResult, AutomationScenario, Document } from '../api/types'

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

const selectedExecutionId = ref<number | null>(null)

const isLoading = ref(false)
const isResultsLoading = ref(false)
const errorMessage = ref<string | null>(null)
const resultsError = ref<string | null>(null)

const availableDocuments = ref<Document[]>([])

const selectedLaunchDocumentId = ref<number | null>(null)
const isLaunchModalOpen = ref(false)

const scenarios = ref<AutomationScenario[]>([])
const selectedScenarioId = ref<number | null>(null)

const isLaunching = ref<number | null>(null)
const launchError = ref<string | null>(null)
const launchSuccess = ref<string | null>(null)

const activeJobIds = ref<number[]>([])

let isRefreshing = false
let refreshTimer: ReturnType<typeof setInterval> | null = null

const POLL_INTERVAL_MS = 3000
const MAX_POLL_ATTEMPTS = 100
const TERMINAL_JOB_STATUSES = new Set(['completed', 'failed', 'cancelled'])

function sleep(ms: number)
{
    return new Promise(resolve => setTimeout(resolve, ms))
}

async function pollUntilFinished(jobId: number): Promise<AutomationJob>
{
    for (let attempt = 0; attempt < MAX_POLL_ATTEMPTS; attempt++)
    {
        await sleep(POLL_INTERVAL_MS)

        const job = await getJob(jobId)

        if (selectedExecutionId.value === jobId)
        {
            executions.value = (await getJobs()).map(mapJob)
            await loadJobResults(jobId, false)
        }

        if (TERMINAL_JOB_STATUSES.has(job.status))
        {
            return job
        }
    }

    throw new Error(`Работа ${jobId} не завершилась за отведённое время`)
}

async function loadLaunchData()
{
    try
    {
        const [documents, scenarioList] = await Promise.all([
            getDocuments(),
            getScenarios()
        ])

        availableDocuments.value = documents.filter(
            document => document.status === 'approved'
        )

        scenarios.value = scenarioList.filter(
            scenario => scenario.is_active
        )

        if (selectedScenarioId.value === null)
        {
            selectedScenarioId.value = scenarios.value[0]?.id ?? null
        }

        if (
            !availableDocuments.value.some(
                document => document.id === selectedLaunchDocumentId.value
            )
        )
        {
            selectedLaunchDocumentId.value = availableDocuments.value[0]?.id ?? null
        }
    }
    catch (error)
    {
        launchError.value = error instanceof Error
            ? error.message
            : 'Не удалось загрузить документы и сценарии'
    }
}

const selectedLaunchDocument = computed(() =>
{
    return availableDocuments.value.find(
        document => document.id === selectedLaunchDocumentId.value
    ) ?? null
})

function selectLaunchDocument(documentId: number)
{
    selectedLaunchDocumentId.value = documentId
}

function openLaunchModal()
{
    isLaunchModalOpen.value = true
}

function closeLaunchModal()
{
    isLaunchModalOpen.value = false
}

async function confirmLaunch()
{
    isLaunchModalOpen.value = false

    if (selectedLaunchDocumentId.value !== null)
    {
        await launchDocument(selectedLaunchDocumentId.value)
    }
}

async function announceCompletion(jobId: number)
{
    try
    {
        const finishedJob = await pollUntilFinished(jobId)

        if (finishedJob.status === 'completed')
            launchSuccess.value = `Работа ${jobId} успешно завершена.`
        else
            launchError.value = `Работа ${jobId} завершилась со статусом: ${finishedJob.status}`
    }
    catch (error)
    {
        launchError.value = error instanceof Error
            ? error.message
            : `Не удалось отследить работу ${jobId}`
    }
    finally
    {
        activeJobIds.value = activeJobIds.value.filter(id => id !== jobId)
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
            scenario_id: selectedScenarioId.value
        })

        selectedExecutionId.value = job.id

        await refreshData()

        await runJob(job.id)

        isLaunching.value = null

        activeJobIds.value.push(job.id)

        void announceCompletion(job.id)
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

function formatDate(value: string | null): string
{
    if (!value)
    {
        return '—'
    }

    return new Date(value).toLocaleString('ru-RU')
}

function formatShortDate(value: string | null): string
{
    if (!value)
    {
        return '—'
    }

    return new Date(value).toLocaleString(
        'ru-RU',
        { dateStyle: 'short', timeStyle: 'short' }
    )
}

function getExecutionStatusClass(status: ExecutionStatus): string
{
    const classes: Record<ExecutionStatus, string> = {
        QUEUED: 'status--queued',
        RUNNING: 'status--running',
        SUCCESS: 'status--success',
        FAILED: 'status--failed',
        CANCELLED: 'status--cancelled'
    }

    return classes[status]
}

function getDocumentStatusClass(status: Document['status']): string
{
    const classes: Record<Document['status'], string> = {
        draft: '',
        submitted: 'status--running',
        approved: 'status--success',
        rejected: 'status--failed'
    }

    return classes[status] ?? ''
}

function getServerResultClass(status: JobServerResult['status']): string
{
    const classes: Record<JobServerResult['status'], string> = {
        pending: '',
        running: 'status--running',
        success: 'status--success',
        failed: 'status--failed',
        unreachable: 'status--unreachable'
    }

    return classes[status]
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
        startedAt: formatShortDate(job.started_at),
        finishedAt: job.finished_at
            ? formatShortDate(job.finished_at)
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

function getDocumentStatusLabel(status: Document['status']): string
{
    const labels: Record<Document['status'], string> = {
        draft: 'Черновик',
        submitted: 'На согласовании',
        approved: 'Утверждён',
        rejected: 'Отклонён'
    }

    return labels[status] ?? status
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

        <section class="launch-section">
            <div class="section-heading">
                <h2>Запуск работы</h2>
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

                <button
                    type="button"
                    class="btn btn--primary launch-button"
                    :disabled="
                        !selectedLaunchDocument ||
                        selectedScenarioId === null ||
                        isLaunching !== null
                    "
                    @click="openLaunchModal"
                >
                    {{
                        isLaunching !== null
                            ? 'Запуск...'
                            : 'Запустить работу'
                    }}
                </button>
            </div>

            <div v-if="activeJobIds.length > 0" class="launch-message info">
                В работе: {{ activeJobIds.map((id) => `#${id}`).join(', ') }}
            </div>

            <div v-if="launchError" class="launch-message error">
                {{ launchError }}
            </div>

            <div v-else-if="launchSuccess" class="launch-message success">
                {{ launchSuccess }}
            </div>

            <div class="document-layout">
                <div class="document-list-section">
                    <button
                        type="button"
                        v-for="document in availableDocuments"
                        :key="document.id"
                        class="document-item"
                        :class="{ active: selectedLaunchDocumentId === document.id }"
                        @click="selectLaunchDocument(document.id)"
                    >
                        <div class="document-item-top">
                            <strong>{{ document.title }}</strong>

                            <span
                                class="status"
                                :class="getDocumentStatusClass(document.status)"
                            >
                                {{ getDocumentStatusLabel(document.status) }}
                            </span>
                        </div>

                        <div class="document-number cell-mono">
                            DOC-{{ document.id }}
                        </div>

                        <div class="document-item-bottom">
                            <span>{{ document.author_name }}</span>
                            <span>{{ formatShortDate(document.created_at) }}</span>
                        </div>
                    </button>

                    <div v-if="!availableDocuments.length" class="empty-state">
                        Нет утверждённых документов для запуска.
                    </div>
                </div>

                <aside class="document-details">
                    <template v-if="selectedLaunchDocument">
                        <div class="details-heading">
                            <div>
                                <span class="execution-number cell-mono">
                                    DOC-{{ selectedLaunchDocument.id }}
                                </span>
                                <h3>{{ selectedLaunchDocument.title }}</h3>
                            </div>

                            <span
                                class="status"
                                :class="getDocumentStatusClass(selectedLaunchDocument.status)"
                            >
                                {{ getDocumentStatusLabel(selectedLaunchDocument.status) }}
                            </span>
                        </div>

                        <div class="details-content">
                            <section class="detail-section">
                                <h3>Информация о документе</h3>

                                <div class="info-grid">
                                    <div>
                                        <span>Автор</span>
                                        <strong>{{ selectedLaunchDocument.author_name }}</strong>
                                    </div>

                                    <div>
                                        <span>Дата создания</span>
                                        <strong>{{ formatDate(selectedLaunchDocument.created_at) }}</strong>
                                    </div>
                                </div>
                            </section>

                            <section class="detail-section">
                                <h3>Целевые серверы</h3>

                                <div v-if="selectedLaunchDocument.servers?.length" class="server-tags">
                                    <span
                                        v-for="hostname in selectedLaunchDocument.servers"
                                        :key="hostname"
                                        class="server-tag cell-mono"
                                    >
                                        {{ hostname }}
                                    </span>
                                </div>

                                <div v-else class="empty-state">
                                    Серверы документа не заданы.
                                </div>
                            </section>

                            <section class="detail-section">
                                <h3>Обоснование</h3>

                                <p class="justification-text">
                                    {{ selectedLaunchDocument.justification || '—' }}
                                </p>
                            </section>

                            <section v-if="selectedLaunchDocument.description" class="detail-section">
                                <h3>Описание работ</h3>

                                <p class="justification-text">
                                    {{ selectedLaunchDocument.description }}
                                </p>
                            </section>
                        </div>
                    </template>

                    <div v-else class="empty-details">
                        Выберите документ из списка.
                    </div>
                </aside>
            </div>
        </section>

        <div class="execution-layout">
            <section class="execution-list-section">
                <div class="section-heading">
                    <h2>История запусков</h2>
                    <span>{{ executions.length }} записей</span>
                </div>

                <div v-if="isLoading" class="empty-state">
                    Загрузка заданий...
                </div>

                <div v-else-if="errorMessage" class="empty-state">
                    {{ errorMessage }}
                </div>

                <div v-else-if="executions.length" class="execution-list">
                    <button
                        type="button"
                        v-for="execution in executions"
                        :key="execution.id"
                        class="execution-item"
                        :class="{ active: selectedExecutionId === execution.id }"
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
                            <span
                                class="status"
                                :class="getExecutionStatusClass(execution.status)"
                            >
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
                            <span class="execution-number cell-mono">
                                {{ selectedExecution.number }}
                            </span>
                            <h2>{{ selectedExecution.documentTitle }}</h2>
                        </div>

                        <span
                            class="status"
                            :class="getExecutionStatusClass(selectedExecution.status)"
                        >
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

                            <div class="table-wrap">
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
                                            <td class="cell-mono">{{ result.server.ip_address }}</td>
                                            <td>
                                                <span
                                                    class="status"
                                                    :class="getServerResultClass(result.status)"
                                                >
                                                    {{ getServerResultStatusLabel(result.status) }}
                                                </span>
                                            </td>
                                            <td class="cell-nowrap">
                                                {{ formatDate(result.finished_at ?? result.started_at) }}
                                            </td>
                                            <td class="cell-desc">
                                                {{ result.stderr || '—' }}
                                            </td>
                                        </tr>
                                    </tbody>
                                </table>
                            </div>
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

                                    <div v-else-if="result.stderr" class="log-stderr">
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

        <div
            v-if="isLaunchModalOpen && selectedLaunchDocument"
            class="modal-overlay"
            @click.self="closeLaunchModal"
        >
            <div class="launch-modal">
                <div class="modal-header">
                    <h2>Подтверждение запуска</h2>

                    <button
                        type="button"
                        class="close-button"
                        aria-label="Закрыть"
                        @click="closeLaunchModal"
                    >
                        ×
                    </button>
                </div>

                <div class="launch-modal-body">
                    <p class="launch-modal-question">
                        Запустить работу по выбранному документу?
                    </p>

                    <div class="info-grid">
                        <div>
                            <span>Документ</span>
                            <strong>
                                {{ selectedLaunchDocument.title }}
                                (DOC-{{ selectedLaunchDocument.id }})
                            </strong>
                        </div>

                        <div>
                            <span>Сценарий</span>
                            <strong>
                                {{
                                    scenarios.find(
                                        scenario => scenario.id === selectedScenarioId
                                    )?.name ?? '—'
                                }}
                            </strong>
                        </div>

                        <div class="full-width">
                            <span>Целевые серверы</span>
                            <strong>
                                {{
                                    selectedLaunchDocument.servers?.length
                                        ? selectedLaunchDocument.servers.join(', ')
                                        : 'Все серверы документа'
                                }}
                            </strong>
                        </div>

                        <div v-if="selectedLaunchDocument.justification" class="full-width">
                            <span>Обоснование</span>
                            <strong>{{ selectedLaunchDocument.justification }}</strong>
                        </div>
                    </div>
                </div>

                <div class="launch-modal-actions">
                    <button
                        type="button"
                        class="btn"
                        @click="closeLaunchModal"
                    >
                        Отмена
                    </button>

                    <button
                        type="button"
                        class="btn btn--primary"
                        :disabled="isLaunching !== null"
                        @click="confirmLaunch"
                    >
                        {{ isLaunching !== null ? 'Выполнение...' : 'Запустить' }}
                    </button>
                </div>
            </div>
        </div>
    </div>
</template>

<style scoped>
.executions-view
{
    --space-sm: 10px;
    --space-md: 16px;
    --space-lg: 24px;

    max-width: 1600px;
}

.page-heading
{
    margin-bottom: var(--space-lg);
}

.page-heading h1
{
    margin: 0 0 var(--space-sm) 0;
    font-size: 24px;
}

.page-heading p
{
    margin: 0;
    color: var(--color-muted);
    font-size: 14px;
}

.btn
{
    padding: 8px 14px;
    border: 1px solid var(--color-border);
    background: white;
    cursor: pointer;
}

.btn:hover:not(:disabled)
{
    background: #f5f7f8;
}

.btn--primary
{
    background: var(--color-primary);
    border-color: var(--color-primary);
    color: white;
    font-weight: 600;
}

.btn--primary:hover:not(:disabled)
{
    filter: brightness(0.95);
}

.btn:disabled
{
    opacity: 0.5;
    cursor: not-allowed;
}



.document-layout,
.execution-layout
{
    display: grid;
    grid-template-columns: 360px minmax(0, 1fr);
    gap: var(--space-lg);
    align-items: start;
}

.document-list-section,
.execution-list-section,
.document-details,
.execution-details
{
    background: white;
    border: 1px solid var(--color-border);
}

.document-list-section
{
    max-height: 520px;
    overflow-y: auto;
}

.section-heading
{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: var(--space-md);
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

.execution-list,
.document-list-section
{
    display: flex;
    flex-direction: column;
}

.execution-item,
.document-item
{
    width: 100%;
    padding: 14px;
    text-align: left;
    background: white;
    border: none;
    border-bottom: 1px solid var(--color-border);
    border-left: 3px solid transparent;
    cursor: pointer;
}

.execution-item:hover,
.document-item:hover
{
    background: #f5f7f8;
}

.execution-item.active,
.document-item.active
{
    background: #edf0f2;
    border-left-color: var(--color-primary);
}

.execution-item:focus-visible,
.document-item:focus-visible
{
    outline: 2px solid var(--color-primary);
    outline-offset: -2px;
}

.execution-list > *:last-child,
.document-list-section > *:last-child
{
    border-bottom: none;
}

.document-item-top,
.execution-item-top,
.document-item-bottom,
.execution-item-bottom
{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: var(--space-sm);
}

.document-item-top,
.execution-item-top
{
    margin-bottom: 8px;
}

.document-item-top strong,
.execution-item-top strong
{
    overflow-wrap: anywhere;
}

.execution-item-top span,
.document-item-bottom > span:first-child,
.execution-item-bottom > span:first-child
{
    color: var(--color-muted);
}

.execution-title
{
    margin-bottom: var(--space-sm);
    font-size: 14px;
    font-weight: 600;
}

.execution-item-bottom,
.document-item-bottom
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

.status--success
{
    color: #26733b;
    background: #eaf4ed;
    border-color: #b9d9c3;
}

.status--failed,
.status--unreachable
{
    color: #a12b2b;
    background: #f8ecec;
    border-color: #e3c0c0;
}

.status--running
{
    color: #2f5f93;
    background: #e9f0f7;
    border-color: #bcd0e4;
}

.document-details-heading,
.details-heading
{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding: var(--space-md);
    border-bottom: 1px solid var(--color-border);
}

.document-details-heading h3,
.details-heading h2
{
    margin: 7px 0 0;
    font-size: 17px;
}

.execution-number
{
    color: var(--color-muted);
    font-size: 13px;
}

.document-details-content,
.details-content
{
    padding: var(--space-md);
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

.detail-section .empty-state
{
    padding: 12px 0;
    text-align: left;
}

.info-grid
{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 18px;
    padding: var(--space-md);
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

.info-grid div:last-child:nth-child(odd)
{
    grid-column: 1 / -1;
}

.table-wrap
{
    overflow-x: auto;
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

.cell-mono
{
    font-family: Consolas, monospace;
    font-variant-numeric: tabular-nums;
}

.cell-nowrap
{
    white-space: nowrap;
}

.cell-desc
{
    overflow-wrap: anywhere;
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

.log-line + .log-line
{
    margin-top: 12px;
    padding-top: 12px;
    border-top: 1px solid #343b42;
}

.log-line strong
{
    color: #fff;
}

.log-stderr
{
    color: #f0a3a3;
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
    margin-bottom: var(--space-lg);
    background: white;
    border: 1px solid var(--color-border);
}

.launch-controls
{
    display: flex;
    align-items: center;
    gap: 15px;
    padding: var(--space-md);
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

.launch-button
{
    margin-left: auto;
}

.document-number
{
    margin-top: 5px;
    color: var(--color-muted);
    font-size: 12px;
}

.server-tags
{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
}

.server-tag
{
    padding: 5px 10px;
    background: #edf0f2;
    border: 1px solid var(--color-border);
    font-size: 13px;
}

.justification-text
{
    margin: 0;
    color: inherit;
    font-size: 14px;
    line-height: 1.6;
    white-space: pre-wrap;
}

.launch-message
{
    margin: var(--space-md);
    padding: 12px var(--space-md);
    border-left: 3px solid;
    font-size: 13px;
}

.launch-message.error
{
    background: #f8ecec;
    border-color: #a12b2b;
    color: #a12b2b;
}

.launch-message.success
{
    background: #eaf4ed;
    border-color: #26733b;
    color: #26733b;
}

.launch-message.info
{
    background: #eef2f8;
    border-color: #4a6fa5;
    color: #4a6fa5;
}

.modal-overlay
{
    position: fixed;
    inset: 0;
    z-index: 100;
    display: flex;
    justify-content: center;
    align-items: center;
    padding: 20px;
    background: rgba(0, 0, 0, 0.45);
}

.launch-modal
{
    width: 100%;
    max-width: 520px;
    background: white;
    border: 1px solid var(--color-border);
}

.modal-header
{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 14px var(--space-md);
    border-bottom: 1px solid var(--color-border);
}

.modal-header h2
{
    margin: 0;
    font-size: 17px;
    font-weight: 600;
}

.close-button
{
    padding: 0 5px;
    border: none;
    background: transparent;
    font-size: 24px;
    color: var(--color-muted);
    cursor: pointer;
}

.launch-modal-body
{
    padding: var(--space-md);
}

.launch-modal-question
{
    margin: 0 0 14px;
    font-weight: 600;
}

.launch-modal-body .info-grid div.full-width
{
    grid-column: 1 / -1;
}

.launch-modal-actions
{
    display: flex;
    justify-content: flex-end;
    gap: var(--space-sm);
    padding: 12px var(--space-md);
    border-top: 1px solid var(--color-border);
}

@media (max-width: 1100px)
{
    .document-layout,
    .execution-layout
    {
        grid-template-columns: 1fr;
    }

    .launch-controls
    {
        flex-wrap: wrap;
    }

    .launch-button
    {
        margin-left: 0;
    }
}
</style>