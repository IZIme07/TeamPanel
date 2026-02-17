import axios, { AxiosError, AxiosInstance, InternalAxiosRequestConfig } from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || import.meta.env.VITE_API_BASE_URL || '/api';

const api: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = localStorage.getItem('authToken');
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error: AxiosError) => Promise.reject(error)
);

api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('authToken');
      localStorage.removeItem('refreshToken');
      if (window.location.pathname !== '/login') {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

export default api;

// ==================== Types ====================

export interface User {
  id: string;
  email: string;
  name?: string;
  role?: string;
  roles?: string[];
  avatar?: string;
}

export interface LoginResponse {
  token: string;
  refreshToken?: string;
  user: User;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export type TaskStatus =
  | 'backlog'
  | 'to_do'
  | 'todo'
  | 'in_progress'
  | 'in_review'
  | 'done'
  | 'blocked'
  | 'cancelled'
  | 'pending'
  | 'completed';

export interface Task {
  id: string;
  title: string;
  description?: string;
  projectId?: string;
  projectName?: string;
  status: TaskStatus;
  priority?: 'critical' | 'high' | 'medium' | 'low';
  assigneeId?: string;
  assigneeName?: string;
  dueDate?: string;
  estimatedHours?: number;
  timeLogged?: number;
  createdAt: string;
  updatedAt: string;
}

export interface CreateTaskDTO {
  title: string;
  description?: string;
  projectId?: string;
  status?: TaskStatus;
  priority?: 'critical' | 'high' | 'medium' | 'low';
  assigneeId?: string;
  dueDate?: string;
  estimatedHours?: number;
}

export interface TimeLog {
  id: string;
  taskId?: string;
  userId: string;
  projectId?: string;
  date: string;
  hours: number;
  description: string;
  cost?: number;
  createdAt: string;
}

export interface LogTimeDTO {
  taskId: string;
  projectId?: string;
  date: string;
  hours: number;
  description: string;
}

export type CompensationStatus =
  | 'draft'
  | 'pending'
  | 'approved_step1'
  | 'approved_step2'
  | 'approved'
  | 'rejected'
  | 'cancelled'
  | 'paid'
  | 'in_progress';

export interface Compensation {
  id: string;
  projectId?: string;
  projectName?: string;
  category: string;
  amount: number;
  currency?: string;
  date: string;
  description: string;
  status: CompensationStatus;
  approvalStep: number;
  attachments?: string[];
  approvals?: {
    teamLead?: 'pending' | 'approved' | 'rejected';
    projectManager?: 'pending' | 'approved' | 'rejected';
    finance?: 'pending' | 'approved' | 'rejected';
  };
  submittedBy?: string;
  submittedAt?: string;
  createdAt: string;
  updatedAt: string;
}

export interface CreateCompensationDTO {
  projectId?: string;
  category: string;
  amount: number;
  currency?: string;
  date: string;
  description: string;
  attachment?: File | null;
}

export interface WeeklyReportEntry {
  id?: string;
  projectId: string;
  projectName?: string;
  hours: number;
  description?: string;
  date: string;
  cost?: number;
}

export interface WeeklyReport {
  id: string;
  weekStart: string;
  weekEnd?: string;
  entries: WeeklyReportEntry[];
  totalHours: number;
  totalCost?: number;
  status?: 'draft' | 'submitted' | 'approved' | 'rejected';
  submittedAt?: string;
  createdAt: string;
  updatedAt: string;
}

export interface CreateReportDTO {
  weekStart: string;
  entries: WeeklyReportEntry[];
  totalHours: number;
}

export interface AnalyticsData {
  totalHours: number;
  totalCost: number;
  byProject: Array<{
    name: string;
    hours: number;
    cost: number;
    percentage: number;
  }>;
  byCategory: Array<{
    name: string;
    hours: number;
    cost: number;
  }>;
  byPeriod: Array<{
    period: string;
    hours: number;
    cost: number;
  }>;
}

type ApiListResponse<T> = {
  items?: T[];
  total?: number;
  skip?: number;
  limit?: number;
};

const dayNames = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'] as const;
type DayName = (typeof dayNames)[number];
type HoursMap = Record<DayName, number>;

const emptyHoursMap = (): HoursMap => ({
  Mon: 0,
  Tue: 0,
  Wed: 0,
  Thu: 0,
  Fri: 0,
  Sat: 0,
  Sun: 0,
});

const parseNumber = (value: unknown): number | undefined => {
  if (value === null || value === undefined || value === '') {
    return undefined;
  }
  const numeric = Number(value);
  return Number.isFinite(numeric) ? numeric : undefined;
};

const normalizeTaskStatus = (value: unknown): TaskStatus => {
  const status = String(value || 'backlog').toLowerCase();
  if (status === 'todo') return 'to_do';
  if (status === 'to_do') return 'to_do';
  if (status === 'in_progress') return 'in_progress';
  if (status === 'in_review') return 'in_review';
  if (status === 'done') return 'done';
  if (status === 'blocked') return 'blocked';
  if (status === 'cancelled') return 'cancelled';
  if (status === 'completed') return 'completed';
  if (status === 'pending') return 'pending';
  return 'backlog';
};

const toBackendTaskStatus = (status: TaskStatus | undefined): string | undefined => {
  if (!status) return undefined;
  if (status === 'to_do') return 'todo';
  return status;
};

const toIsoWeek = (dateString: string): string => {
  const inputDate = new Date(dateString);
  const date = new Date(Date.UTC(inputDate.getFullYear(), inputDate.getMonth(), inputDate.getDate()));
  const day = date.getUTCDay() || 7;
  date.setUTCDate(date.getUTCDate() + 4 - day);
  const yearStart = new Date(Date.UTC(date.getUTCFullYear(), 0, 1));
  const weekNo = Math.ceil((((date.getTime() - yearStart.getTime()) / 86400000) + 1) / 7);
  return `${date.getUTCFullYear()}-W${String(weekNo).padStart(2, '0')}`;
};

const dateAtWeekOffset = (weekStart: string, offset: number): string => {
  const base = new Date(weekStart);
  if (Number.isNaN(base.getTime())) return weekStart;
  base.setDate(base.getDate() + offset);
  return base.toISOString().split('T')[0];
};

const mapTask = (raw: Record<string, unknown>): Task => {
  return {
    id: String(raw.id),
    title: String(raw.title || ''),
    description: raw.description ? String(raw.description) : undefined,
    projectId: raw.project_id !== undefined ? String(raw.project_id) : undefined,
    projectName: raw.project_name ? String(raw.project_name) : undefined,
    status: normalizeTaskStatus(raw.status),
    priority: (raw.priority as Task['priority']) || 'medium',
    assigneeId: raw.assignee_id !== undefined && raw.assignee_id !== null ? String(raw.assignee_id) : undefined,
    assigneeName: raw.assignee_name ? String(raw.assignee_name) : undefined,
    dueDate: raw.due_date ? String(raw.due_date) : undefined,
    estimatedHours: parseNumber(raw.estimate_hours),
    timeLogged: parseNumber(raw.actual_hours),
    createdAt: String(raw.created_at || new Date().toISOString()),
    updatedAt: String(raw.updated_at || raw.created_at || new Date().toISOString()),
  };
};

const mapTimeLog = (raw: Record<string, unknown>): TimeLog => {
  return {
    id: String(raw.id),
    taskId: raw.task_id !== undefined && raw.task_id !== null ? String(raw.task_id) : undefined,
    userId: String(raw.user_id || ''),
    projectId: raw.project_id !== undefined && raw.project_id !== null ? String(raw.project_id) : undefined,
    date: String(raw.work_date || raw.date || ''),
    hours: parseNumber(raw.hours) || 0,
    description: String(raw.comment || raw.description || ''),
    cost: parseNumber(raw.cost),
    createdAt: String(raw.created_at || new Date().toISOString()),
  };
};

const mapCompensationCategory = (category: string): string => {
  const value = category.toLowerCase();
  if (value === 'travel') return 'transport';
  if (value === 'hardware') return 'equipment';
  return value;
};

const mapCompensation = (raw: Record<string, unknown>): Compensation => {
  const approvalsRaw = Array.isArray(raw.approvals) ? raw.approvals : [];
  const findStepStatus = (step: number): 'pending' | 'approved' | 'rejected' => {
    const match = approvalsRaw.find(
      (item) => Number((item as { step_number?: number }).step_number) === step
    ) as { status?: string } | undefined;
    const status = (match?.status || 'pending').toLowerCase();
    if (status === 'approved') return 'approved';
    if (status === 'rejected') return 'rejected';
    return 'pending';
  };

  return {
    id: String(raw.id),
    projectId: raw.project_id !== undefined ? String(raw.project_id) : undefined,
    projectName: raw.project_name ? String(raw.project_name) : undefined,
    category: String(raw.category || 'other'),
    amount: parseNumber(raw.amount) || 0,
    currency: raw.currency ? String(raw.currency) : 'USD',
    date: String(raw.expense_date || raw.date || new Date().toISOString()),
    description: String(raw.description || ''),
    status: String(raw.status || 'pending') as CompensationStatus,
    approvalStep: parseNumber(raw.current_step) || 0,
    attachments: Array.isArray(raw.attachments)
      ? raw.attachments.map((item) => String(item))
      : [],
    approvals: {
      teamLead: findStepStatus(1),
      projectManager: findStepStatus(2),
      finance: findStepStatus(3),
    },
    submittedBy: raw.user_name ? String(raw.user_name) : undefined,
    submittedAt: raw.submitted_at ? String(raw.submitted_at) : undefined,
    createdAt: String(raw.created_at || new Date().toISOString()),
    updatedAt: String(raw.updated_at || raw.created_at || new Date().toISOString()),
  };
};

const expandReportLinesToEntries = (
  weekStart: string,
  lines: Array<Record<string, unknown>> | undefined
): WeeklyReportEntry[] => {
  if (!lines || lines.length === 0) return [];
  const entries: WeeklyReportEntry[] = [];
  for (const line of lines) {
    const hoursRaw = (line.hours || {}) as Record<string, unknown>;
    for (const [index, dayName] of dayNames.entries()) {
      const hours = parseNumber(hoursRaw[dayName]) || 0;
      if (hours > 0) {
        entries.push({
          projectId: String(line.project_id || ''),
          projectName: line.project_name ? String(line.project_name) : undefined,
          hours,
          date: dateAtWeekOffset(weekStart, index),
        });
      }
    }
  }
  return entries;
};

const mapWeeklyReport = (raw: Record<string, unknown>): WeeklyReport => {
  const weekStart = String(raw.week_start_date || raw.weekStart || '');
  const entriesRaw = Array.isArray(raw.entries)
    ? (raw.entries as Array<Record<string, unknown>>)
    : undefined;

  const entries: WeeklyReportEntry[] = entriesRaw
    ? entriesRaw.map((entry) => ({
        id: entry.id ? String(entry.id) : undefined,
        projectId: String(entry.project_id || entry.projectId || ''),
        projectName: entry.project_name ? String(entry.project_name) : undefined,
        hours: parseNumber(entry.hours) || 0,
        description: entry.description ? String(entry.description) : undefined,
        date: String(entry.date || ''),
        cost: parseNumber(entry.cost),
      }))
    : expandReportLinesToEntries(
        weekStart,
        Array.isArray(raw.lines) ? (raw.lines as Array<Record<string, unknown>>) : undefined
      );

  const totalFromEntries = entries.reduce((sum, item) => sum + (item.hours || 0), 0);

  return {
    id: String(raw.id),
    weekStart,
    weekEnd: raw.week_end_date ? String(raw.week_end_date) : undefined,
    entries,
    totalHours: parseNumber(raw.total_hours) || totalFromEntries,
    totalCost: parseNumber(raw.total_cost),
    status: raw.status ? String(raw.status) as WeeklyReport['status'] : 'draft',
    submittedAt: raw.submitted_at ? String(raw.submitted_at) : undefined,
    createdAt: String(raw.created_at || new Date().toISOString()),
    updatedAt: String(raw.updated_at || raw.created_at || new Date().toISOString()),
  };
};

const buildWeeklyReportLines = (entries: WeeklyReportEntry[]) => {
  const linesByProject = new Map<
    string,
    { project_id: number; hours: HoursMap }
  >();

  for (const entry of entries) {
    const projectId = Number(entry.projectId);
    if (!Number.isFinite(projectId) || projectId <= 0) {
      continue;
    }
    if (!linesByProject.has(entry.projectId)) {
      linesByProject.set(entry.projectId, {
        project_id: projectId,
        hours: emptyHoursMap(),
      });
    }

    const line = linesByProject.get(entry.projectId);
    if (!line) continue;

    const entryDate = new Date(entry.date);
    const weekDay = entryDate.getDay();
    const dayIndex = weekDay === 0 ? 6 : weekDay - 1;
    const dayName = dayNames[dayIndex];
    line.hours[dayName] += Math.max(0, Math.round(entry.hours || 0));
  }

  return Array.from(linesByProject.values());
};

const mapAnalytics = (raw: Record<string, unknown>): AnalyticsData => {
  const totalHours = parseNumber(raw.total_hours) || 0;
  const totalCost = parseNumber(raw.total_cost) || 0;

  const costsByProject = new Map<number, number>();
  if (Array.isArray(raw.costs_by_project)) {
    for (const item of raw.costs_by_project as Array<Record<string, unknown>>) {
      const projectId = parseNumber(item.project_id);
      if (!projectId) continue;
      costsByProject.set(projectId, parseNumber(item.total_cost) || 0);
    }
  }

  const byProject = Array.isArray(raw.hours_by_project)
    ? (raw.hours_by_project as Array<Record<string, unknown>>).map((item) => {
        const projectId = parseNumber(item.project_id) || 0;
        const hours = parseNumber(item.total_hours) || 0;
        const cost = costsByProject.get(projectId) || 0;
        return {
          name: String(item.project_name || `Project ${projectId}`),
          hours,
          cost,
          percentage: totalHours > 0 ? (hours / totalHours) * 100 : 0,
        };
      })
    : [];

  const byPeriod = Array.isArray(raw.breakdown)
    ? (raw.breakdown as Array<Record<string, unknown>>).map((item) => ({
        period: String(item.period || ''),
        hours: parseNumber(item.total_hours) || 0,
        cost: parseNumber(item.total_cost) || 0,
      }))
    : [];

  return {
    totalHours,
    totalCost,
    byProject,
    byCategory: [],
    byPeriod,
  };
};

// ==================== Auth API ====================

export const authApi = {
  login: async (credentials: LoginCredentials): Promise<LoginResponse> => {
    const response = await api.post('/auth/login/json', credentials);
    const token = String(response.data?.access_token || '');
    const refreshToken = response.data?.refresh_token
      ? String(response.data.refresh_token)
      : undefined;

    if (!token) {
      throw new Error('Authentication token is missing in response');
    }

    if (refreshToken) {
      localStorage.setItem('refreshToken', refreshToken);
    }

    return {
      token,
      refreshToken,
      user: {
        id: '',
        email: credentials.email,
      },
    };
  },

  me: async (): Promise<User> => {
    const response = await api.get('/auth/me');
    const raw = response.data as Record<string, unknown>;
    const roles = Array.isArray(raw.roles)
      ? raw.roles.map((role) => String(role))
      : [];

    return {
      id: String(raw.id || ''),
      email: String(raw.email || ''),
      name: raw.name ? String(raw.name) : undefined,
      role: roles[0],
      roles,
    };
  },

  logout: async (): Promise<void> => {
    const refreshToken = localStorage.getItem('refreshToken');
    await api.post('/auth/logout', {
      refresh_token: refreshToken || '',
    });
  },

  refreshToken: async (): Promise<LoginResponse> => {
    const refreshToken = localStorage.getItem('refreshToken');
    const response = await api.post('/auth/refresh', {
      refresh_token: refreshToken,
    });
    const token = String(response.data?.access_token || '');

    if (!token) {
      throw new Error('Authentication token is missing in response');
    }

    const nextRefreshToken = response.data?.refresh_token
      ? String(response.data.refresh_token)
      : undefined;

    if (nextRefreshToken) {
      localStorage.setItem('refreshToken', nextRefreshToken);
    }

    return {
      token,
      refreshToken: nextRefreshToken,
      user: {
        id: '',
        email: '',
      },
    };
  },
};

// ==================== Tasks API ====================

export const tasksApi = {
  list: async (): Promise<Task[]> => {
    const response = await api.get('/tasks');
    const payload = response.data as ApiListResponse<Record<string, unknown>> | Record<string, unknown>[];
    const items = Array.isArray(payload) ? payload : payload.items || [];
    return items.map(mapTask);
  },

  getById: async (id: string): Promise<Task> => {
    const response = await api.get(`/tasks/${id}`);
    return mapTask(response.data as Record<string, unknown>);
  },

  create: async (data: CreateTaskDTO): Promise<Task> => {
    const projectId = Number(data.projectId);
    if (!Number.isFinite(projectId) || projectId <= 0) {
      throw new Error('Task must have a valid project selected');
    }

    const response = await api.post('/tasks', {
      project_id: projectId,
      title: data.title,
      description: data.description || null,
      status: toBackendTaskStatus(data.status || 'to_do'),
      priority: data.priority || 'medium',
      assignee_id: data.assigneeId ? Number(data.assigneeId) : null,
      due_date: data.dueDate || null,
      estimate_hours: data.estimatedHours ?? null,
    });
    return mapTask(response.data as Record<string, unknown>);
  },

  update: async (id: string, data: Partial<CreateTaskDTO>): Promise<Task> => {
    const payload: Record<string, unknown> = {};

    if (data.title !== undefined) payload.title = data.title;
    if (data.description !== undefined) payload.description = data.description;
    if (data.status !== undefined) payload.status = toBackendTaskStatus(data.status);
    if (data.priority !== undefined) payload.priority = data.priority;
    if (data.assigneeId !== undefined) payload.assignee_id = data.assigneeId ? Number(data.assigneeId) : null;
    if (data.dueDate !== undefined) payload.due_date = data.dueDate || null;
    if (data.estimatedHours !== undefined) payload.estimate_hours = data.estimatedHours;
    if (data.projectId !== undefined) payload.project_id = Number(data.projectId);

    const response = await api.patch(`/tasks/${id}`, payload);
    return mapTask(response.data as Record<string, unknown>);
  },

  delete: async (id: string): Promise<void> => {
    await api.delete(`/tasks/${id}`);
  },

  complete: async (id: string): Promise<Task> => {
    const response = await api.post(`/tasks/${id}/status`, {
      status: 'done',
    });
    return mapTask(response.data as Record<string, unknown>);
  },

  logTime: async (data: LogTimeDTO): Promise<TimeLog> => {
    let projectId = data.projectId ? Number(data.projectId) : undefined;

    if ((!projectId || projectId <= 0) && data.taskId) {
      const task = await tasksApi.getById(data.taskId);
      projectId = task.projectId ? Number(task.projectId) : undefined;
    }

    if (!projectId || projectId <= 0) {
      throw new Error('Project is required to log time');
    }

    const response = await api.post('/timelogs', {
      task_id: Number(data.taskId),
      project_id: projectId,
      work_date: data.date,
      hours: data.hours,
      comment: data.description,
    });
    return mapTimeLog(response.data as Record<string, unknown>);
  },

  getTimeLogs: async (taskId: string): Promise<TimeLog[]> => {
    const response = await api.get('/timelogs', {
      params: {
        task_id: Number(taskId),
        limit: 500,
      },
    });

    const payload = response.data as ApiListResponse<Record<string, unknown>> | Record<string, unknown>[];
    const items = Array.isArray(payload) ? payload : payload.items || [];
    return items.map(mapTimeLog);
  },

  deleteTimeLog: async (logId: string): Promise<void> => {
    await api.delete(`/timelogs/${logId}`);
  },
};

// ==================== Compensations API ====================

export const compensationsApi = {
  list: async (): Promise<Compensation[]> => {
    const response = await api.get('/compensations');
    const payload = response.data as ApiListResponse<Record<string, unknown>> | Record<string, unknown>[];
    const items = Array.isArray(payload) ? payload : payload.items || [];
    return items.map(mapCompensation);
  },

  getById: async (id: string): Promise<Compensation> => {
    const response = await api.get(`/compensations/${id}`);
    return mapCompensation(response.data as Record<string, unknown>);
  },

  create: async (data: CreateCompensationDTO): Promise<Compensation> => {
    const projectId = Number(data.projectId);
    if (!Number.isFinite(projectId) || projectId <= 0) {
      throw new Error('Compensation must have a valid project selected');
    }

    const response = await api.post('/compensations', {
      project_id: projectId,
      category: mapCompensationCategory(data.category),
      amount: data.amount,
      currency: data.currency || 'USD',
      expense_date: data.date,
      description: data.description,
      submit: true,
    });
    return mapCompensation(response.data as Record<string, unknown>);
  },

  update: async (id: string, data: Partial<CreateCompensationDTO>): Promise<Compensation> => {
    const payload: Record<string, unknown> = {};

    if (data.projectId !== undefined) payload.project_id = Number(data.projectId);
    if (data.category !== undefined) payload.category = mapCompensationCategory(data.category);
    if (data.amount !== undefined) payload.amount = data.amount;
    if (data.currency !== undefined) payload.currency = data.currency;
    if (data.date !== undefined) payload.expense_date = data.date;
    if (data.description !== undefined) payload.description = data.description;

    const response = await api.patch(`/compensations/${id}`, payload);
    return mapCompensation(response.data as Record<string, unknown>);
  },

  delete: async (id: string): Promise<void> => {
    await api.delete(`/compensations/${id}`);
  },

  approve: async (id: string, approver: string): Promise<Compensation> => {
    const response = await api.post(`/compensations/${id}/approve`, {
      action: 'approve',
      comment: approver || null,
    });
    return mapCompensation(response.data as Record<string, unknown>);
  },

  reject: async (id: string, approver: string, reason?: string): Promise<Compensation> => {
    const response = await api.post(`/compensations/${id}/reject`, {
      reason: reason || `Rejected by ${approver}`,
    });
    return mapCompensation(response.data as Record<string, unknown>);
  },
};

// ==================== Reports API ====================

export const reportsApi = {
  list: async (): Promise<WeeklyReport[]> => {
    const response = await api.get('/reports/weekly');
    const payload = response.data as ApiListResponse<Record<string, unknown>> | Record<string, unknown>[];
    const items = Array.isArray(payload) ? payload : payload.items || [];
    return items.map(mapWeeklyReport);
  },

  getById: async (id: string): Promise<WeeklyReport> => {
    const response = await api.get(`/reports/weekly/${id}`);
    return mapWeeklyReport(response.data as Record<string, unknown>);
  },

  create: async (data: CreateReportDTO): Promise<WeeklyReport> => {
    const lines = buildWeeklyReportLines(data.entries);
    if (lines.length === 0) {
      throw new Error('Report must include at least one project with hours');
    }

    const response = await api.post('/reports/weekly', {
      week: toIsoWeek(data.weekStart),
      lines,
    });
    return mapWeeklyReport(response.data as Record<string, unknown>);
  },

  update: async (id: string, data: Partial<CreateReportDTO>): Promise<WeeklyReport> => {
    const entries = data.entries || [];
    const lines = buildWeeklyReportLines(entries);

    const response = await api.patch(`/reports/weekly/${id}`, {
      lines,
    });
    return mapWeeklyReport(response.data as Record<string, unknown>);
  },

  delete: async (_id: string): Promise<void> => {
    throw new Error('Delete report is not supported by current API');
  },

  submit: async (id: string): Promise<WeeklyReport> => {
    const response = await api.post(`/reports/weekly/${id}/submit`, {
      confirm: true,
    });
    return mapWeeklyReport(response.data as Record<string, unknown>);
  },

  getAnalytics: async (
    period: 'week' | 'month' | 'quarter' | 'year'
  ): Promise<AnalyticsData> => {
    const backendPeriod = period === 'week' || period === 'month' ? period : 'all';
    const response = await api.get('/reports/analytics', {
      params: {
        period: backendPeriod,
        include_costs: true,
      },
    });
    return mapAnalytics(response.data as Record<string, unknown>);
  },

  export: async (format: 'pdf' | 'xlsx', _id?: string): Promise<Blob> => {
    const backendFormat = format === 'pdf' ? 'csv' : 'xlsx';
    const response = await api.get('/reports/export', {
      params: { format: backendFormat },
    });

    const payload = response.data as {
      data?: string;
      content_type?: string;
    };

    if (!payload?.data) {
      return new Blob();
    }

    if (backendFormat === 'csv') {
      return new Blob([payload.data], { type: payload.content_type || 'text/csv' });
    }

    const binary = atob(payload.data);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i += 1) {
      bytes[i] = binary.charCodeAt(i);
    }
    return new Blob([bytes], { type: payload.content_type || 'application/octet-stream' });
  },
};

// ==================== Export all APIs ====================

export const apiServices = {
  auth: authApi,
  tasks: tasksApi,
  compensations: compensationsApi,
  reports: reportsApi,
};
