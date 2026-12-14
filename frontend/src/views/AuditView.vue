<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { getAuditLogs } from '../api/audit'

import type { AuditLogResponse } from '../api/types'

const CATEGORY_LABELS: Record<string, string> =
{
    InfrastructureDocument: 'Документы',
    AutomationJob: 'Выполнение работ',
    Server: 'Серверы',
    ExecutionAct: 'Электронные акты',
    User: 'Пользователи',
    AutomationScenario: 'Сценарии'
}

const ACTION_LABELS: Record<string, string> =
{
    document_created: 'Создание документа',
    document_updated: 'Изменение документа',
    document_submitted: 'Отправка на согласование',
    document_approved: 'Согласование документа',
    document_rejected: 'Отклонение документа',
    automation_created: 'Создание задания',
    automation_started: 'Запуск выполнения',
    automation_completed: 'Завершение выполнения',
    automation_failed: 'Ошибка выполнения',
    execution_act_created: 'Формирование акта',
    server_created: 'Создание сервера',
    server_updated: 'Изменение сервера',
    server_deleted: 'Удаление сервера',
    scenario_created: 'Создание сценария',
    scenario_updated: 'Изменение сценария',
    user_created: 'Создание пользователя',
    user_updated: 'Изменение пользователя',
    user_roles_updated: 'Изменение ролей пользователя',
    user_deleted: 'Удаление пользователя'
}

const auditLogs = ref<AuditLogResponse[]>([])

const isLoading = ref(false)
const errorMessage = ref('')

const searchQuery = ref('')
const selectedCategory = ref('ALL')
const selectedResult = ref('ALL')
const selectedEvent = ref<AuditLogResponse | null>(null)

async function loadAuditLogs()
{
    isLoading.value = true
    errorMessage.value = ''

    try
    {
        auditLogs.value = await getAuditLogs()

        if (auditLogs.value.length > 0)
        {
            selectedEvent.value = auditLogs.value[0]
        }
    }
    catch (error)
    {
        errorMessage.value = error instanceof Error
            ? error.message
            : 'Не удалось загрузить журнал аудита.'
    }
    finally
    {
        isLoading.value = false
    }
}

onMounted(loadAuditLogs)

const categoryOptions = computed(() =>
{
    const usedCategories = new Set(
        auditLogs.value.map(log => log.entity_type)
    )

    return Array.from(usedCategories).map(category =>
    ({
        value: category,
        label: getCategoryLabel(category)
    }))
})

const filteredEvents = computed(() =>
{
    const query = searchQuery.value.toLowerCase().trim()

    return auditLogs.value.filter(event =>
    {
        const matchesSearch =
            (event.actor_name ?? '').toLowerCase().includes(query) ||
            event.action.toLowerCase().includes(query) ||
            (event.entity_title ?? '').toLowerCase().includes(query)

        const matchesCategory =
            selectedCategory.value === 'ALL' ||
            event.entity_type === selectedCategory.value

        const matchesResult =
            selectedResult.value === 'ALL' ||
            getEventResult(event) === selectedResult.value

        return matchesSearch && matchesCategory && matchesResult
    })
})

function getActionLabel(action: string)
{
    if (ACTION_LABELS[action])
    {
        return ACTION_LABELS[action]
    }

    const words = action.replace(/_/g, ' ').split(' ')

    return words
        .map(word => word.charAt(0).toUpperCase() + word.slice(1))
        .join(' ')
}

function getCategoryLabel(category: string)
{
    return CATEGORY_LABELS[category] ?? category
}

function getEventResult(event: AuditLogResponse): 'SUCCESS' | 'FAILURE'
{
    const action = event.action.toLowerCase()

    if (action.includes('fail') || action.includes('reject') || action.includes('error'))
    {
        return 'FAILURE'
    }

    return 'SUCCESS'
}

function getResultLabel(result: string)
{
    return result === 'SUCCESS' ? 'Успешно' : 'Ошибка'
}

function formatDate(timestamp: string)
{
    const date = new Date(timestamp)

    if (Number.isNaN(date.getTime()))
    {
        return timestamp
    }

    return date.toLocaleDateString('ru-RU',
    {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit'
    })
}

function formatTime(timestamp: string)
{
    const date = new Date(timestamp)

    if (Number.isNaN(date.getTime()))
    {
        return timestamp
    }

    return date.toLocaleTimeString('ru-RU',
    {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    })
}

function getEntityLabel(event: AuditLogResponse)
{
    return event.entity_title ?? `${getCategoryLabel(event.entity_type)} ${event.entity_id ?? ''}`.trim()
}

function humanizeDetailKey(key: string)
{
    const words = key.replace(/_/g, ' ').split(' ')

    return words
        .map(word => word.charAt(0).toUpperCase() + word.slice(1))
        .join(' ')
}

function selectEvent(event: AuditLogResponse)
{
    selectedEvent.value = event
}
</script>

<template>
    <div class="page">
        <div class="page-header">
            <div>
                <h1>Журнал аудита</h1>
                <p>История действий и событий информационной системы</p>
            </div>
        </div>

        <div v-if="isLoading" class="status-message">
            Загрузка журнала аудита...
        </div>

        <div v-else-if="errorMessage" class="status-message error">
            {{ errorMessage }}
        </div>

        <template v-else>
            <div class="filters">
                <input
                    v-model="searchQuery"
                    type="text"
                    placeholder="Поиск по пользователю, действию или объекту"
                >

                <select v-model="selectedCategory">
                    <option value="ALL">Все категории</option>
                    <option
                        v-for="category in categoryOptions"
                        :key="category.value"
                        :value="category.value"
                    >
                        {{ category.label }}
                    </option>
                </select>

                <select v-model="selectedResult">
                    <option value="ALL">Любой результат</option>
                    <option value="SUCCESS">Успешно</option>
                    <option value="FAILURE">Ошибка</option>
                </select>
            </div>

            <div class="audit-layout">
                <section class="events-section">
                    <div class="section-header">
                        <h2>События</h2>
                        <span>Найдено: {{ filteredEvents.length }}</span>
                    </div>

                    <div class="table-wrapper">
                        <table>
                            <thead>
                                <tr>
                                    <th>Дата</th>
                                    <th>Время</th>
                                    <th>Пользователь</th>
                                    <th>Действие</th>
                                    <th>Объект</th>
                                    <th>Результат</th>
                                </tr>
                            </thead>

                            <tbody>
                                <tr
                                    v-for="event in filteredEvents"
                                    :key="event.id"
                                    :class="{ selected: selectedEvent?.id === event.id }"
                                    @click="selectEvent(event)"
                                >
                                    <td class="date-cell">{{ formatDate(event.created_at) }}</td>
                                    <td class="time-cell">{{ formatTime(event.created_at) }}</td>
                                    <td>{{ event.actor_name ?? '—' }}</td>
                                    <td>{{ getActionLabel(event.action) }}</td>
                                    <td>{{ getEntityLabel(event) }}</td>
                                    <td>
                                        <span
                                            class="result"
                                            :class="getEventResult(event).toLowerCase()"
                                        >
                                            {{ getResultLabel(getEventResult(event)) }}
                                        </span>
                                    </td>
                                </tr>

                                <tr v-if="filteredEvents.length === 0">
                                    <td colspan="6" class="empty-state">
                                        События не найдены
                                    </td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                </section>

                <aside class="details-panel">
                    <div class="section-header">
                        <h2>Информация о событии</h2>
                    </div>

                    <div v-if="selectedEvent" class="event-details">
                        <div class="detail-field">
                            <span>Дата</span>
                            <strong>{{ formatDate(selectedEvent.created_at) }}</strong>
                        </div>

                        <div class="detail-field">
                            <span>Время</span>
                            <strong>{{ formatTime(selectedEvent.created_at) }}</strong>
                        </div>

                        <div class="detail-field">
                            <span>Пользователь</span>
                            <strong>{{ selectedEvent.actor_name ?? '—' }}</strong>
                        </div>

                        <div class="detail-field">
                            <span>Действие</span>
                            <strong>{{ getActionLabel(selectedEvent.action) }}</strong>
                        </div>

                        <div class="detail-field">
                            <span>Категория</span>
                            <strong>{{ getCategoryLabel(selectedEvent.entity_type) }}</strong>
                        </div>

                        <div class="detail-field">
                            <span>Объект</span>
                            <strong>{{ getEntityLabel(selectedEvent) }}</strong>
                        </div>

                        <div class="detail-field">
                            <span>Идентификатор объекта</span>
                            <strong>{{ selectedEvent.entity_id ?? '—' }}</strong>
                        </div>

                        <div class="detail-field">
                            <span>Результат</span>
                            <strong :class="getEventResult(selectedEvent).toLowerCase()">
                                {{ getResultLabel(getEventResult(selectedEvent)) }}
                            </strong>
                        </div>

                        <div v-if="selectedEvent.details" class="detail-field description-field">
                            <span>Подробности</span>
                            <p v-for="(value, key) in selectedEvent.details" :key="key">
                                {{ humanizeDetailKey(String(key)) }}: {{ value }}
                            </p>
                        </div>
                    </div>

                    <div v-else class="empty-details">
                        Выберите событие из списка.
                    </div>

                    <div class="readonly-note">
                        Журнал аудита доступен только для просмотра.
                        Записи не могут быть изменены или удалены через интерфейс.
                    </div>
                </aside>
            </div>
        </template>
    </div>
</template>

<style scoped>
.page
{
    display: flex;
    flex-direction: column;
    gap: 20px;
}

.page-header
{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
}

.page-header h1
{
    margin: 0 0 6px;
    font-size: 24px;
    font-weight: 600;
}

.page-header p
{
    margin: 0;
    color: var(--color-muted);
    font-size: 14px;
}

.status-message
{
    padding: 12px 16px;
    border: 1px solid var(--color-border);
    background: white;
    color: var(--color-muted);
    font-size: 13px;
}

.status-message.error
{
    color: #963d3d;
    border-color: #d9aaaa;
    background: #f9eeee;
}

.filters
{
    display: flex;
    gap: 10px;
}

.filters input
{
    flex: 1;
    min-width: 250px;
}

.filters select
{
    width: 190px;
    background: white;
}

.filters input,
.filters select
{
    height: 38px;
}

.audit-layout
{
    display: grid;
    grid-template-columns: minmax(0, 1fr) 350px;
    gap: 16px;
    align-items: start;
}

.events-section,
.details-panel
{
    background: white;
    border: 1px solid var(--color-border);
}

.section-header
{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 14px 16px;
    border-bottom: 1px solid var(--color-border);
}

.section-header h2
{
    margin: 0;
    font-size: 16px;
    font-weight: 600;
}

.section-header span
{
    color: var(--color-muted);
    font-size: 13px;
}

.table-wrapper
{
    overflow-x: auto;
}

table
{
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
}

th
{
    padding: 11px 12px;
    text-align: left;
    color: var(--color-muted);
    background: #f3f4f5;
    font-weight: 600;
    white-space: nowrap;
}

td
{
    padding: 12px;
    border-top: 1px solid #e3e5e8;
}

tbody tr
{
    cursor: pointer;
}

tbody tr:hover
{
    background: #f5f6f7;
}

tbody tr.selected
{
    background: #e9edf1;
}

.date-cell,
.time-cell
{
    white-space: nowrap;
}

.result
{
    display: inline-block;
    padding: 4px 7px;
    font-size: 12px;
    border: 1px solid;
    white-space: nowrap;
}

.result.success
{
    color: #28633c;
    border-color: #a8c9b2;
    background: #edf5ef;
}

.result.failure
{
    color: #963d3d;
    border-color: #d9aaaa;
    background: #f9eeee;
}

.empty-state
{
    padding: 30px;
    text-align: center;
    color: var(--color-muted);
}

.event-details
{
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 15px;
}

.detail-field
{
    display: flex;
    flex-direction: column;
    gap: 5px;
}

.detail-field span
{
    color: var(--color-muted);
    font-size: 12px;
}

.detail-field strong
{
    font-size: 13px;
    font-weight: 600;
    overflow-wrap: anywhere;
}

.detail-field p
{
    margin: 0;
    font-size: 13px;
    line-height: 1.5;
}

.detail-field strong.success
{
    color: #28633c;
}

.detail-field strong.failure
{
    color: #963d3d;
}

.readonly-note
{
    margin: 0 16px 16px;
    padding: 10px;
    border: 1px solid var(--color-border);
    background: #f3f4f5;
    color: var(--color-muted);
    font-size: 12px;
    line-height: 1.5;
}

.empty-details
{
    padding: 20px 16px;
    color: var(--color-muted);
    font-size: 13px;
}

@media (max-width: 1200px)
{
    .audit-layout
    {
        grid-template-columns: 1fr;
    }
}
</style>
