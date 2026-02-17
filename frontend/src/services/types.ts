// ==================== Task Types ====================

export interface Task {
  id: string;
  title: string;
  description?: string;
  status: 'backlog' | 'to_do' | 'in_progress' | 'in_review' | 'done' | 'blocked';
  priority: 'critical' | 'high' | 'medium' | 'low';
  assignee?: User;
  projectId?: string;
  dueDate?: string;
  estimatedHours?: number;
  loggedHours?: number;
  createdAt: string;
  updatedAt: string;
}

export interface CreateTaskDTO {
  title: string;
  description?: string;
  status?: Task['status'];
  priority?: Task['priority'];
  assigneeId?: string;
  projectId?: string;
  dueDate?: string;
  estimatedHours?: number;
}

export interface TimeLog {
  id: string;
  taskId: string;
  userId: string;
  date: string;
  hours: number;
  description?: string;
  createdAt: string;
}

// ==================== Report Types ====================

export interface WeeklyReport {
  id: string;
  userId: string;
  weekStart: string;
  weekEnd: string;
  status: 'draft' | 'submitted' | 'approved' | 'rejected';
  entries: WeeklyReportEntry[];
  totalHours: number;
  submittedAt?: string;
  createdAt: string;
}

export interface WeeklyReportEntry {
  id?: string;
  projectId: string;
  projectName?: string;
  hours: Record<string, number>;
  totalHours: number;
}

export interface CreateReportDTO {
  weekStart: string;
  weekEnd: string;
  entries: WeeklyReportEntry[];
}

export interface AnalyticsData {
  totalHours: number;
  totalCost: number;
  activeProjects: number;
  teamMembers: number;
  projects: ProjectAnalytics[];
  weeklyTrend: TrendData[];
}

export interface ProjectAnalytics {
  id: string;
  name: string;
  hours: number;
  cost: number;
  budget?: number;
}

export interface TrendData {
  week: string;
  hours: number;
  cost: number;
}

// ==================== Compensation Types ====================

export interface Compensation {
  id: string;
  employeeId: string;
  employee?: User;
  projectId?: string;
  category: 'software' | 'hardware' | 'travel' | 'meals' | 'other';
  amount: number;
  currency: string;
  description: string;
  receiptUrl?: string;
  status: 'pending' | 'in_progress' | 'approved' | 'rejected';
  approvalStep: number;
  createdAt: string;
  updatedAt: string;
}

export interface CreateCompensationDTO {
  employeeId: string;
  projectId?: string;
  category: Compensation['category'];
  amount: number;
  currency?: string;
  description: string;
  receiptUrl?: string;
}

// ==================== User Types ====================

export interface User {
  id: string;
  email: string;
  name?: string;
  role?: string;
  avatar?: string;
  department?: string;
}

// ==================== Project Types ====================

export interface Project {
  id: string;
  name: string;
  code: string;
  description?: string;
  budget?: number;
  status: 'active' | 'completed' | 'on_hold';
  members?: User[];
}
