import React, { useState, useEffect } from 'react';
import { Task } from '../../services/api';
import { useCreateTask, useUpdateTask } from '../../hooks/useTasks';

interface TaskModalProps {
  show: boolean;
  onHide: () => void;
  task?: Task | null;
}

interface FormData {
  title: string;
  description: string;
  projectId: string;
  status: Task['status'];
  priority: 'critical' | 'high' | 'medium' | 'low';
  assigneeId: string;
  dueDate: string;
  estimatedHours: string;
}

const initialFormData: FormData = {
  title: '',
  description: '',
  projectId: '',
  status: 'backlog',
  priority: 'medium',
  assigneeId: '',
  dueDate: '',
  estimatedHours: '',
};

const TaskModal: React.FC<TaskModalProps> = ({
  show,
  onHide,
  task,
}) => {
  const [formData, setFormData] = useState<FormData>(initialFormData);
  const [errors, setErrors] = useState<Partial<Record<keyof FormData, string>>>({});

  const createMutation = useCreateTask();
  const updateMutation = useUpdateTask();

  const isEditing = !!task;
  const mutation = isEditing ? updateMutation : createMutation;

  useEffect(() => {
    if (task) {
      setFormData({
        title: task.title,
        description: task.description || '',
        projectId: task.projectId || '',
        status: task.status,
        priority: (task.priority as FormData['priority']) || 'medium',
        assigneeId: task.assigneeId || '',
        dueDate: task.dueDate ? task.dueDate.split('T')[0] || '' : '',
        estimatedHours: task.estimatedHours?.toString() || '',
      });
    } else {
      setFormData(initialFormData);
    }
    setErrors({});
  }, [task, show]);

  const validate = (): boolean => {
    const newErrors: Partial<Record<keyof FormData, string>> = {};

    if (!formData.title.trim()) {
      newErrors.title = 'Task title is required';
    }
    if (!formData.projectId) {
      newErrors.projectId = 'Please select a project';
    }
    if (formData.estimatedHours && parseFloat(formData.estimatedHours) <= 0) {
      newErrors.estimatedHours = 'Enter valid hours';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async () => {
    if (!validate()) return;

    try {
      const payload = {
        ...formData,
        estimatedHours: formData.estimatedHours ? parseFloat(formData.estimatedHours) : undefined,
      };

      if (isEditing && task) {
        await updateMutation.mutateAsync({
          id: task.id,
          ...payload,
        });
      } else {
        await createMutation.mutateAsync(payload);
      }
      onHide();
    } catch {
      // Error handled by React Query
    }
  };

  const handleBackdropClick = (e: React.MouseEvent) => {
    if (e.target === e.currentTarget) {
      onHide();
    }
  };

  if (!show) return null;

  return (
    <div 
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm"
      onClick={handleBackdropClick}
    >
      <div className="w-full max-w-2xl mx-4 bg-[#101823] border border-[#2f486a] rounded-xl shadow-[0_0_40px_rgba(0,0,0,0.5)] overflow-hidden animate-in fade-in zoom-in duration-200">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-[#2f486a] bg-surface-dark/50">
          <div>
            <h3 className="text-lg font-bold text-white">
              {isEditing ? 'Edit Task' : 'Create New Task'}
            </h3>
            {isEditing && (
              <p className="text-xs text-slate-400 font-mono mt-0.5">{task?.id}</p>
            )}
          </div>
          <button
            onClick={onHide}
            className="size-8 flex items-center justify-center rounded-lg hover:bg-surface-highlight text-slate-400 hover:text-white transition-colors"
          >
            <span className="material-symbols-outlined text-[20px]">close</span>
          </button>
        </div>

        {/* Content */}
        <div className="px-6 py-6 max-h-[70vh] overflow-y-auto custom-scrollbar">
          {mutation.isError && (
            <div className="mb-4 p-3 bg-red-500/10 border border-red-500/30 rounded-lg">
              <p className="text-sm text-red-400">
                {mutation.error instanceof Error ? mutation.error.message : 'Error saving task'}
              </p>
            </div>
          )}

          <div className="space-y-5">
            {/* Title */}
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
                Title <span className="text-red-400">*</span>
              </label>
              <input
                type="text"
                value={formData.title}
                onChange={(e) => setFormData((prev) => ({ ...prev, title: e.target.value }))}
                placeholder="Enter task title..."
                className={`w-full bg-surface-dark border ${errors.title ? 'border-red-500/50' : 'border-[#2f486a]'} rounded-lg px-4 py-2.5 text-white placeholder-slate-500 focus:outline-none focus:border-primary/50 focus:ring-1 focus:ring-primary/50 transition-all`}
              />
              {errors.title && (
                <p className="mt-1 text-xs text-red-400">{errors.title}</p>
              )}
            </div>

            {/* Description */}
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
                Description
              </label>
              <textarea
                value={formData.description}
                onChange={(e) => setFormData((prev) => ({ ...prev, description: e.target.value }))}
                placeholder="Describe the task..."
                rows={4}
                className="w-full bg-surface-dark border border-[#2f486a] rounded-lg px-4 py-2.5 text-white placeholder-slate-500 focus:outline-none focus:border-primary/50 focus:ring-1 focus:ring-primary/50 transition-all resize-none"
              />
            </div>

            {/* Project & Assignee */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
                  Project <span className="text-red-400">*</span>
                </label>
                <select
                  value={formData.projectId}
                  onChange={(e) => setFormData((prev) => ({ ...prev, projectId: e.target.value }))}
                  className={`w-full bg-surface-dark border ${errors.projectId ? 'border-red-500/50' : 'border-[#2f486a]'} rounded-lg px-4 py-2.5 text-white focus:outline-none focus:border-primary/50 focus:ring-1 focus:ring-primary/50 transition-all appearance-none cursor-pointer`}
                >
                  <option value="">Select project</option>
                  <option value="1">Project Alpha</option>
                  <option value="2">Project Beta</option>
                  <option value="3">Project Gamma</option>
                </select>
                {errors.projectId && (
                  <p className="mt-1 text-xs text-red-400">{errors.projectId}</p>
                )}
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
                  Assignee
                </label>
                <select
                  value={formData.assigneeId}
                  onChange={(e) => setFormData((prev) => ({ ...prev, assigneeId: e.target.value }))}
                  className="w-full bg-surface-dark border border-[#2f486a] rounded-lg px-4 py-2.5 text-white focus:outline-none focus:border-primary/50 focus:ring-1 focus:ring-primary/50 transition-all appearance-none cursor-pointer"
                >
                  <option value="">Unassigned</option>
                  <option value="1">John Doe</option>
                  <option value="2">Jane Smith</option>
                  <option value="3">Alex Johnson</option>
                </select>
              </div>
            </div>

            {/* Status & Priority */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
                  Status
                </label>
                <select
                  value={formData.status}
                  onChange={(e) => setFormData((prev) => ({ ...prev, status: e.target.value as FormData['status'] }))}
                  className="w-full bg-surface-dark border border-[#2f486a] rounded-lg px-4 py-2.5 text-white focus:outline-none focus:border-primary/50 focus:ring-1 focus:ring-primary/50 transition-all appearance-none cursor-pointer"
                >
                  <option value="backlog">Backlog</option>
                  <option value="to_do">To Do</option>
                  <option value="in_progress">In Progress</option>
                  <option value="in_review">In Review</option>
                  <option value="done">Done</option>
                  <option value="blocked">Blocked</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
                  Priority
                </label>
                <select
                  value={formData.priority}
                  onChange={(e) => setFormData((prev) => ({ ...prev, priority: e.target.value as FormData['priority'] }))}
                  className="w-full bg-surface-dark border border-[#2f486a] rounded-lg px-4 py-2.5 text-white focus:outline-none focus:border-primary/50 focus:ring-1 focus:ring-primary/50 transition-all appearance-none cursor-pointer"
                >
                  <option value="critical">Critical</option>
                  <option value="high">High</option>
                  <option value="medium">Medium</option>
                  <option value="low">Low</option>
                </select>
              </div>
            </div>

            {/* Due Date & Estimate */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
                  Due Date
                </label>
                <input
                  type="date"
                  value={formData.dueDate}
                  onChange={(e) => setFormData((prev) => ({ ...prev, dueDate: e.target.value }))}
                  className="w-full bg-surface-dark border border-[#2f486a] rounded-lg px-4 py-2.5 text-white focus:outline-none focus:border-primary/50 focus:ring-1 focus:ring-primary/50 transition-all"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
                  Estimate (hours)
                </label>
                <input
                  type="number"
                  min="0"
                  step="0.5"
                  value={formData.estimatedHours}
                  onChange={(e) => setFormData((prev) => ({ ...prev, estimatedHours: e.target.value }))}
                  placeholder="0"
                  className={`w-full bg-surface-dark border ${errors.estimatedHours ? 'border-red-500/50' : 'border-[#2f486a]'} rounded-lg px-4 py-2.5 text-white placeholder-slate-500 focus:outline-none focus:border-primary/50 focus:ring-1 focus:ring-primary/50 transition-all`}
                />
                {errors.estimatedHours && (
                  <p className="mt-1 text-xs text-red-400">{errors.estimatedHours}</p>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 px-6 py-4 border-t border-[#2f486a] bg-surface-dark/50">
          <button
            onClick={onHide}
            disabled={mutation.isPending}
            className="px-5 py-2.5 text-sm font-medium text-slate-400 bg-surface-dark border border-[#2f486a] rounded-lg hover:bg-slate-800 hover:text-white transition-all disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            onClick={handleSubmit}
            disabled={mutation.isPending}
            className="px-5 py-2.5 text-sm font-medium text-white bg-primary hover:bg-blue-600 rounded-lg transition-all shadow-[0_0_15px_rgba(6,107,249,0.3)] hover:shadow-[0_0_20px_rgba(6,107,249,0.4)] disabled:opacity-50 flex items-center gap-2"
          >
            {mutation.isPending ? (
              <>
                <span className="size-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></span>
                Saving...
              </>
            ) : isEditing ? (
              <>
                <span className="material-symbols-outlined text-[18px]">save</span>
                Save Changes
              </>
            ) : (
              <>
                <span className="material-symbols-outlined text-[18px]">add_task</span>
                Create Task
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
};

export default TaskModal;
