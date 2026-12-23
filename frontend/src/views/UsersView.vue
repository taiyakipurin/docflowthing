<script setup lang="ts">
import { computed, ref, onMounted, onBeforeUnmount } from 'vue'
import type { UserResponse, RoleResponse } from '../api/types'
import {
    getUsers,
    createUser,
    updateUser,
    updateUserRoles
} from '../api/user'
import { getRoles } from '../api/role'

type UserRole = 'INITIATOR' | 'APPROVER' | 'SYSADMIN' | 'ADMIN' | 'AUDITOR'
type UserStatus = 'ACTIVE' | 'BLOCKED'

const users = ref<UserResponse[]>([])
const roles = ref<RoleResponse[]>([])
const isLoading = ref(false)
const isSaving = ref(false)
const errorMessage = ref('')

const searchQuery = ref('')
const selectedRole = ref<UserRole | 'ALL'>('ALL')
const selectedStatus = ref<UserStatus | 'ALL'>('ALL')

type UserSortField =
    | 'username'
    | 'full_name'
    | 'roles'
    | 'status'
    | 'created_at'
type SortDirection = 'asc' | 'desc'

const sortKey = ref<UserSortField>('created_at')
const sortDirection = ref<SortDirection>('desc')

// Ширина колонок таблицы в пикселях. Значения по умолчанию можно менять здесь;
// пользователь также тянет границу колонки мышью (как в Excel).
// Сумма ширин задаёт минимальную ширину таблицы — при нехватке места
// появляется горизонтальный скролл в .table-wrapper.
const columnWidths = ref<Record<string, number>>(
{
    username: 130,
    full_name: 230,
    roles: 220,
    status: 140,
    created_at: 160
})

const tableMinWidth = computed(() =>
    Object.values(columnWidths.value).reduce((sum, w) => sum + w, 0)
)

const resizingColumn = ref<string | null>(null)

let resizeStartX = 0
let resizeStartWidth = 0

function startColumnResize(field: string, event: MouseEvent)
{
    resizingColumn.value = field
    resizeStartX = event.clientX
    resizeStartWidth = columnWidths.value[field]

    document.documentElement.style.userSelect = 'none'

    window.addEventListener('mousemove', onColumnResizeMove)
    window.addEventListener('mouseup', stopColumnResize)
}

function onColumnResizeMove(event: MouseEvent)
{
    if (resizingColumn.value === null)
    {
        return
    }

    const newWidth = Math.max(50, resizeStartWidth + event.clientX - resizeStartX)

    columnWidths.value[resizingColumn.value] = newWidth
}

function stopColumnResize()
{
    resizingColumn.value = null
    document.documentElement.style.userSelect = ''

    window.removeEventListener('mousemove', onColumnResizeMove)
    window.removeEventListener('mouseup', stopColumnResize)
}

// Снимаем слушатели, если пользователь уйдёт со страницы во время перетаскивания
onBeforeUnmount(stopColumnResize)

const selectedUser = ref<UserResponse | null>(null)

const isModalOpen = ref(false)
const editingUserId = ref<number | null>(null)

const form = ref(
{
    username: '',
    first_name: '',
    last_name: '',
    email: '',
    password: '',
    roles_ids: [] as number[]
})

onMounted(async () =>
{
    isLoading.value = true
    errorMessage.value = ''

    try
    {
        const [usersData, rolesData] = await Promise.all(
        [
            getUsers(),
            getRoles()
        ])

        users.value = usersData
        roles.value = rolesData

        if (users.value.length > 0)
        {
            selectedUser.value = users.value[0]
        }
    }
    catch (error)
    {
        errorMessage.value = error instanceof Error
            ? error.message
            : 'An error occurred while loading data'
    }
    finally
    {
        isLoading.value = false
    }
})

const filteredUsers = computed(() =>
{
    const query = searchQuery.value.toLowerCase().trim()

    return users.value.filter(user =>
    {
        const fullName =
            `${user.first_name} ${user.last_name}`.toLowerCase()

        const matchesSearch =
            user.username.toLowerCase().includes(query) ||
            user.first_name.toLowerCase().includes(query) ||
            user.last_name.toLowerCase().includes(query) ||
            user.email.toLowerCase().includes(query) ||
            fullName.includes(query)

        const matchesRole =
            selectedRole.value === 'ALL' ||
            user.roles.some(role => role.code === selectedRole.value)

        const matchesStatus =
            selectedStatus.value === 'ALL' ||
            (selectedStatus.value === 'ACTIVE' && user.is_active) ||
            (selectedStatus.value === 'BLOCKED' && !user.is_active)

        return matchesSearch && matchesRole && matchesStatus
    })
})

function toggleSort(field: UserSortField)
{
    if (sortKey.value === field)
    {
        sortDirection.value =
            sortDirection.value === 'desc' ? 'asc' : 'desc'
    }
    else
    {
        sortKey.value = field
        sortDirection.value = 'desc'
    }
}

function getSortValue(user: UserResponse, field: UserSortField): string | number
{
    switch (field)
    {
        case 'username':
            return user.username.toLowerCase()
        case 'full_name':
            return getFullName(user).toLowerCase()
        case 'roles':
            return getRoleLabel(user.roles).toLowerCase()
        case 'status':
            return user.is_active ? 1 : 0
        default:
            return new Date(user.created_at).getTime()
    }
}

function sortIndicator(field: UserSortField): string
{
    if (sortKey.value !== field)
    {
        return ''
    }

    return sortDirection.value === 'asc' ? '↑' : '↓'
}

const sortedUsers = computed(() =>
{
    const directionMultiplier = sortDirection.value === 'asc' ? 1 : -1

    return [...filteredUsers.value].sort((a, b) =>
    {
        const valueA = getSortValue(a, sortKey.value)
        const valueB = getSortValue(b, sortKey.value)

        let comparison: number

        if (typeof valueA === 'number' && typeof valueB === 'number')
        {
            comparison = valueA - valueB
        }
        else
        {
            comparison = String(valueA).localeCompare(String(valueB), 'ru')
        }

        return comparison * directionMultiplier
    })
})

function getFullName(user: UserResponse): string
{
    return `${user.first_name} ${user.last_name}`
}

function getRoleLabel(userRoles: RoleResponse[]): string
{
    return userRoles.map(role => role.name).join(', ')
}

function getStatusLabel(isActive: boolean): string
{
    return isActive ? 'Активен' : 'Заблокирован'
}

function formatDate(date: string): string
{
    return new Date(date).toLocaleDateString('ru-RU')
}

function formatDateTime(date: string): string
{
    return new Date(date).toLocaleString('ru-RU',
    {
        dateStyle: 'short',
        timeStyle: 'short'
    })
}

function selectUser(user: UserResponse)
{
    selectedUser.value = user
}

function openCreateModal()
{
    editingUserId.value = null

    form.value =
    {
        username: '',
        password: '',
        first_name: '',
        last_name: '',
        email: '',
        roles_ids: []
    }

    isModalOpen.value = true
}

function openEditModal(user: UserResponse)
{
    editingUserId.value = user.id

    form.value =
    {
        username: user.username,
        password: '',
        first_name: user.first_name,
        last_name: user.last_name,
        email: user.email,
        roles_ids: user.roles.map(role => role.id)
    }

    isModalOpen.value = true
}

async function saveUser()
{
    if (form.value.roles_ids.length === 0)
    {
        errorMessage.value = 'Необходимо назначить хотя бы одну роль.'
        return
    }

    isSaving.value = true
    errorMessage.value = ''

    try
    {
        let savedUser: UserResponse

        if (editingUserId.value !== null)
        {
            const userId = editingUserId.value

            await updateUser(userId,
            {
                first_name: form.value.first_name,
                last_name: form.value.last_name,
                email: form.value.email
            })

            savedUser = await updateUserRoles(userId,
            {
                roles_ids: form.value.roles_ids
            })
        }
        else
        {
            savedUser = await createUser(
            {
                username: form.value.username,
                password: form.value.password,
                first_name: form.value.first_name,
                last_name: form.value.last_name,
                email: form.value.email
            })

            savedUser = await updateUserRoles(savedUser.id,
            {
                roles_ids: form.value.roles_ids
            })
        }

        const existingIndex = users.value.findIndex(
            user => user.id === savedUser.id
        )

        if (existingIndex !== -1)
        {
            users.value[existingIndex] = savedUser
        }
        else
        {
            users.value.unshift(savedUser)
        }

        selectedUser.value = savedUser
        isModalOpen.value = false
    }
    catch (error)
    {
        errorMessage.value = error instanceof Error
            ? error.message
            : 'Не удалось сохранить пользователя'
    }
    finally
    {
        isSaving.value = false
    }
}

async function toggleUserStatus(user: UserResponse)
{
    errorMessage.value = ''

    try
    {
        const updatedUser = await updateUser(user.id,
        {
            is_active: !user.is_active
        })

        const index = users.value.findIndex(
            item => item.id === updatedUser.id
        )

        if (index !== -1)
        {
            users.value[index] = updatedUser
        }

        selectedUser.value = updatedUser
    }
    catch (error)
    {
        errorMessage.value = error instanceof Error
            ? error.message
            : 'Не удалось изменить статус пользователя'
    }
}
</script>

<template>
    <div class="page">
        <p v-if="errorMessage" class="error-message">
            {{ errorMessage }}
        </p>

        <p v-if="isLoading">
            Загрузка пользователей...
        </p>

        <div class="filters">
            <input
                v-model="searchQuery"
                type="text"
                placeholder="Поиск по имени или электронной почте"
            >

            <select v-model="selectedRole">
                <option value="ALL">Все роли</option>
                <option
                    v-for="role in roles"
                    :key="role.id"
                    :value="role.code"
                >
                    {{ role.name }}
                </option>
            </select>

            <select v-model="selectedStatus">
                <option value="ALL">Все статусы</option>
                <option value="ACTIVE">Активные</option>
                <option value="BLOCKED">Заблокированные</option>
            </select>

            <button
                type="button"
                class="primary-button add-user-button"
                @click="openCreateModal"
            >
                Добавить пользователя
            </button>
        </div>

        <div class="users-layout">
            <section class="users-section">
                <div class="section-header">
                    <h2>Учётные записи</h2>
                    <span>Найдено: {{ filteredUsers.length }}</span>
                </div>

                <div class="table-wrapper">


                    <table class="users-table" :style="{ minWidth: tableMinWidth + 'px' }">
                        <colgroup>
                            <col :style="{ width: columnWidths.username + 'px' }">
                            <col :style="{ width: columnWidths.full_name + 'px' }">
                            <col :style="{ width: columnWidths.roles + 'px' }">
                            <col :style="{ width: columnWidths.status + 'px' }">
                            <col :style="{ width: columnWidths.created_at + 'px' }">
                        </colgroup>

                        <thead>
                            <tr>
                                <th
                                    class="sortable"
                                    title="Сортировать"
                                    @click="toggleSort('username')"
                                >
                                    Пользователь
                                    <span class="sort-arrow">{{ sortIndicator('username') }}</span>
                                    <span
                                        class="column-resizer"
                                        :class="{ resizing: resizingColumn === 'username' }"
                                        @mousedown.prevent.stop="startColumnResize('username', $event)"
                                        @click.stop
                                    ></span>
                                </th>
                                <th
                                    class="sortable"
                                    title="Сортировать"
                                    @click="toggleSort('full_name')"
                                >
                                    Имя
                                    <span class="sort-arrow">{{ sortIndicator('full_name') }}</span>
                                    <span
                                        class="column-resizer"
                                        :class="{ resizing: resizingColumn === 'full_name' }"
                                        @mousedown.prevent.stop="startColumnResize('full_name', $event)"
                                        @click.stop
                                    ></span>
                                </th>
                                <th
                                    class="col-roles sortable"
                                    title="Сортировать"
                                    @click="toggleSort('roles')"
                                >
                                    Роль
                                    <span class="sort-arrow">{{ sortIndicator('roles') }}</span>
                                    <span
                                        class="column-resizer"
                                        :class="{ resizing: resizingColumn === 'roles' }"
                                        @mousedown.prevent.stop="startColumnResize('roles', $event)"
                                        @click.stop
                                    ></span>
                                </th>
                                <th
                                    class="sortable"
                                    title="Сортировать"
                                    @click="toggleSort('status')"
                                >
                                    Статус
                                    <span class="sort-arrow">{{ sortIndicator('status') }}</span>
                                    <span
                                        class="column-resizer"
                                        :class="{ resizing: resizingColumn === 'status' }"
                                        @mousedown.prevent.stop="startColumnResize('status', $event)"
                                        @click.stop
                                    ></span>
                                </th>
                                <th
                                    class="sortable"
                                    title="Сортировать"
                                    @click="toggleSort('created_at')"
                                >
                                    Дата регистрации
                                    <span class="sort-arrow">{{ sortIndicator('created_at') }}</span>
                                </th>
                            </tr>
                        </thead>

                        <tbody>
                            <tr
                                v-for="user in sortedUsers"
                                :key="user.id"
                                :class="{
                                    selected: selectedUser?.id === user.id
                                }"
                                @click="selectUser(user)"
                            >
                                <td class="col-username">{{ user.username }}</td>
                                <td class="col-fullname">{{ getFullName(user) }}</td>
                                <td class="col-roles" :title="getRoleLabel(user.roles)">{{ getRoleLabel(user.roles) }}</td>
                                <td class="col-status">
                                    <span
                                        class="status"
                                        :class="user.is_active ? 'active' : 'blocked'"
                                    >
                                        {{ getStatusLabel(user.is_active) }}
                                    </span>
                                </td>
                                <td class="col-date">{{ formatDate(user.created_at) }}</td>
                            </tr>

                            <tr v-if="sortedUsers.length === 0">
                                <td colspan="5" class="empty-state">
                                    Пользователи не найдены
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <aside class="details-panel">
                <div class="section-header">
                    <h2>Информация о пользователе</h2>
                </div>

                <div class="details-body">
                <template v-if="selectedUser">
                    <div class="user-details">
                        <div class="user-name">
                            {{ getFullName(selectedUser) }}
                        </div>

                        <div class="detail-field">
                            <span>Идентификатор</span>
                            <strong>{{ selectedUser.id }}</strong>
                        </div>

                        <div class="detail-field">
                            <span>Имя пользователя</span>
                            <strong>{{ selectedUser.username }}</strong>
                        </div>

                        <div class="detail-field">
                            <span>Электронная почта</span>
                            <strong>{{ selectedUser.email }}</strong>
                        </div>

                        <div class="detail-field">
                            <span>Роль</span>
                            <strong>{{ getRoleLabel(selectedUser.roles) }}</strong>
                        </div>

                        <div class="detail-field">
                            <span>Статус учётной записи</span>
                            <strong
                                :class="selectedUser.is_active ? 'active' : 'blocked'"
                            >
                                {{ getStatusLabel(selectedUser.is_active) }}
                            </strong>
                        </div>

                        <div class="detail-field">
                            <span>Дата регистрации</span>
                            <strong>{{ formatDateTime(selectedUser.created_at) }}</strong>
                        </div>
                    </div>
                </template>

                <div v-else class="empty-details">
                    Выберите пользователя из списка.
                </div>
                </div>

                <div v-if="selectedUser" class="panel-actions">
                    <button
                        class="primary-button"
                        @click="openEditModal(selectedUser)"
                    >
                        Редактировать
                    </button>

                    <button
                        class="secondary-button"
                        @click="toggleUserStatus(selectedUser)"
                    >
                        {{
                            selectedUser.is_active
                                ? 'Заблокировать'
                                : 'Активировать'
                        }}
                    </button>
                </div>
            </aside>
        </div>

        <div
            v-if="isModalOpen"
            class="modal-overlay"
            @click.self="isModalOpen = false"
        >
            <div class="modal">
                <div class="modal-header">
                    <h2>
                        {{
                            editingUserId !== null
                                ? 'Редактирование пользователя'
                                : 'Новый пользователь'
                        }}
                    </h2>

                    <button
                        class="close-button"
                        @click="isModalOpen = false"
                    >
                        ×
                    </button>
                </div>

                <form @submit.prevent="saveUser">
                    <div class="form-field">
                        <label for="username">Имя пользователя</label>
                        <input
                            id="username"
                            v-model="form.username"
                            type="text"
                            minlength="3"
                            maxlength="100"
                            :disabled="editingUserId !== null"
                            required
                        >
                    </div>

                    <div
                        v-if="editingUserId === null"
                        class="form-field"
                    >
                        <label for="password">Пароль</label>
                        <input
                            id="password"
                            v-model="form.password"
                            type="password"
                            minlength="8"
                            maxlength="120"
                            required
                        >
                    </div>

                    <div class="form-field">
                        <label for="firstName">Имя</label>
                        <input
                            id="firstName"
                            v-model="form.first_name"
                            type="text"
                            maxlength="50"
                            required
                        >
                    </div>

                    <div class="form-field">
                        <label for="lastName">Фамилия</label>
                        <input
                            id="lastName"
                            v-model="form.last_name"
                            type="text"
                            maxlength="50"
                            required
                        >
                    </div>

                    <div class="form-field">
                        <label for="email">Электронная почта</label>
                        <input
                            id="email"
                            v-model="form.email"
                            type="email"
                            maxlength="100"
                            required
                        >
                    </div>

                    <div class="form-field">
                        <label>Роли</label>

                        <div class="roles-list">
                            <label
                                v-for="role in roles"
                                :key="role.id"
                                class="role-option"
                            >
                                <input
                                    v-model="form.roles_ids"
                                    type="checkbox"
                                    :value="role.id"
                                >

                                <span>{{ role.name }}</span>
                            </label>
                        </div>
                    </div>

                    <div class="modal-actions">
                        <button
                            type="button"
                            class="secondary-button"
                            @click="isModalOpen = false"
                        >
                            Отмена
                        </button>

                        <button
                            type="submit"
                            class="primary-button"
                            :disabled="isSaving"
                        >
                            {{ isSaving ? 'Сохранение...' : 'Сохранить' }}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    </div>
</template>

<style scoped>
.page
{
    flex: 1;
    /* min-height: 0, иначе .page растёт по содержимому и вся цепочка
       высот ломается — таблица вылезает за экран */
    min-height: 0;
    display: flex;
    flex-direction: column;
    gap: 20px;
}

.add-user-button
{
    margin-left: auto;
    white-space: nowrap;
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

.primary-button,
.secondary-button
{
    min-height: 36px;
    padding: 8px 13px;
    font-size: 13px;
}

.primary-button
{
    color: white;
    background: var(--color-primary);
    border: 1px solid var(--color-primary);
}

.primary-button:hover
{
    background: #46515d;
}

.secondary-button
{
    color: var(--color-text);
    background: white;
}

.secondary-button:hover
{
    background: #f0f1f2;
}

.users-layout
{
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: minmax(0, 1fr) 280px;
    grid-template-rows: minmax(0, 1fr);
    gap: 12px;
    align-items: stretch;
}

.users-section,
.details-panel
{
    align-self: stretch;
    min-width: 0;
    background: white;
    border: 1px solid var(--color-border);
}

.users-section
{
    display: flex;
    flex-direction: column;
    min-height: 0;
}

.details-panel
{
    display: flex;
    flex-direction: column;
}

.details-body
{
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    scrollbar-gutter: stable;
}

.section-header
{
    flex-shrink: 0;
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

.users-table
{
    width: 100%;
    table-layout: fixed;
    border-collapse: collapse;
}

.users-table th,
.users-table td
{
    box-sizing: border-box;
    overflow: hidden;
    text-overflow: ellipsis;
}

.users-table th
{
    position: sticky;
    top: 0;
    z-index: 1;
}

.users-table td
{
    position: relative;
}

.column-resizer
{
    position: absolute;
    top: 0;
    right: -1px;
    width: 9px;
    height: 100%;
    cursor: col-resize;
}

.column-resizer:hover,
.column-resizer.resizing
{
    background: rgba(71, 85, 105, 0.35);
}

.table-wrapper
{
    flex: 1;
    min-height: 0;
    min-width: 0;
    overflow: auto;
}

table
{
    flex: 1;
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

table th.sortable
{
    cursor: pointer;
    user-select: none;
}

table th.sortable:hover
{
    background: #e7eaec;
}

.sort-arrow
{
    display: inline-block;
    width: 10px;
    margin-left: 4px;
    color: var(--color-primary);
}

td
{
    padding: 12px;
    border-top: 1px solid #e3e5e8;
    white-space: nowrap;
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

.status
{
    display: inline-block;
    padding: 4px 7px;
    border: 1px solid;
    font-size: 12px;
}

.status.active
{
    color: #28633c;
    border-color: #a8c9b2;
    background: #edf5ef;
}

.status.blocked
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

.user-details
{
    padding: 12px;
    display: flex;
    flex-direction: column;
    gap: 11px;
}

.user-name
{
    padding-bottom: 10px;
    border-bottom: 1px solid var(--color-border);
    font-size: 15px;
    font-weight: 600;
}

.detail-field
{
    display: flex;
    flex-direction: column;
    gap: 2px;
}

.detail-field span
{
    color: var(--color-muted);
    font-size: 11px;
}

.detail-field strong
{
    font-size: 12px;
    font-weight: 600;
    overflow-wrap: anywhere;
}

.detail-field strong.active
{
    color: #28633c;
}

.detail-field strong.blocked
{
    color: #963d3d;
}

.panel-actions
{
    flex-shrink: 0;
    display: flex;
    flex-direction: column;
    gap: 6px;
    padding: 0 12px 12px;
}

.panel-actions button
{
    min-height: 32px;
    padding: 6px 10px;
    font-size: 12px;
}

.empty-details
{
    padding: 20px 16px;
    color: var(--color-muted);
    font-size: 13px;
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

.modal
{
    width: 100%;
    max-width: 480px;
    max-height: calc(100vh - 40px);
    overflow-y: auto;
    background: white;
    border: 1px solid var(--color-border);
}

.modal-header
{
    padding: 12px 16px;
}

.modal-header h2
{
    margin: 0;
    font-size: 17px;
    font-weight: 600;
}

.modal
{
    position: relative;
}

.close-button
{
    position: absolute;
    top: 10px;
    right: 14px;
    padding: 0 5px;
    border: none;
    background: transparent;
    font-size: 24px;
    line-height: 1;
    color: var(--color-muted);
}

.close-button:hover
{
    color: var(--color-text);
}

.modal form
{
    display: flex;
    flex-direction: column;
    gap: 12px;
    padding: 16px;
}

.form-field
{
    display: flex;
    flex-direction: column;
    gap: 5px;
}

.form-field label
{
    font-size: 13px;
    font-weight: 600;
}

.form-field input:not([type="checkbox"])
{
    width: 100%;
    height: 36px;
    min-height: 36px;
    padding: 7px 9px;
    box-sizing: border-box;
    background: white;
}

.roles-list
{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 9px 14px;
    padding: 10px;
    border: 1px solid var(--color-border);
}

.role-option
{
    display: flex;
    align-items: center;
    gap: 8px;
    cursor: pointer;
    font-size: 13px;
    font-weight: 400;
}

.role-option input
{
    width: 15px;
    height: 15px;
    min-height: 0;
    margin: 0;
    cursor: pointer;
}

.modal-actions
{
    display: flex;
    justify-content: flex-end;
    gap: 8px;
    padding-top: 10px;
    border-top: 1px solid var(--color-border);
}

.error-message
{
    color: #963d3d;
    font-size: 13px;
}

@media (max-width: 1200px)
{
    .users-layout
    {
        grid-template-columns: 1fr;
    }
}


</style>