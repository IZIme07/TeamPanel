import React from 'react';
import { Task } from '../../services/api';

interface TaskCardProps {
  task: Task;
  onClick?: () => void;
  onLogTime?: () => void;
  onDragStart?: (e: React.DragEvent) => void;
}

const priorityConfig: Record<string, { color: string; bg: string; label: string }> = {
  critical: { color: 'text-red-400', bg: 'bg-red-500/10', label: 'CRITICAL' },
  high: { color: 'text-orange-400', bg: 'bg-orange-500/10', label: 'HIGH' },
  medium: { color: 'text-yellow-400', bg: 'bg-yellow-500/10', label: 'MEDIUM' },
  low: { color: 'text-green-400', bg: 'bg-green-500/10', label: 'LOW' },
};

const categoryColors: Record<string, string> = {
  Frontend: 'bg-blue-500/10 text-blue-400',
  Backend: 'bg-purple-500/10 text-purple-400',
  Design: 'bg-pink-500/10 text-pink-400',
  'Bug Fix': 'bg-red-500/10 text-red-400',
  Feature: 'bg-green-500/10 text-green-400',
  Default: 'bg-slate-500/10 text-slate-400',
};

const TaskCard: React.FC<TaskCardProps> = ({
  task,
  onClick,
  onLogTime,
  onDragStart,
}) => {
  const priority = priorityConfig[task.priority || 'medium'] || priorityConfig.medium;
  const category = task.projectName || 'Default';
  const categoryColor = categoryColors[category] || categoryColors.Default;

  const progress = task.timeLogged && task.estimatedHours
    ? Math.min((task.timeLogged / task.estimatedHours) * 100, 100)
    : 0;

  const isOverdue = task.dueDate && new Date(task.dueDate) < new Date() && task.status !== 'done';
  const isDueToday = task.dueDate && new Date(task.dueDate).toDateString() === new Date().toDateString();

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    const today = new Date();
    const tomorrow = new Date(today);
    tomorrow.setDate(tomorrow.getDate() + 1);

    if (date.toDateString() === today.toDateString()) return 'Due Today';
    if (date.toDateString() === tomorrow.toDateString()) return 'Due Tomorrow';
    
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  };

  return (
    <div
      draggable
      onDragStart={onDragStart}
      onClick={onClick}
      className="group relative bg-surface-dark border border-[#2f486a] rounded-lg p-4 cursor-pointer 
                 hover:border-primary/50 hover:shadow-[0_0_15px_rgba(6,107,249,0.1)] transition-all duration-200
                 active:scale-[0.98] active:cursor-grabbing"
    >
      {/* Header with category and menu */}
      <div className="flex justify-between items-start mb-2">
        <span className={`${categoryColor} text-[10px] font-bold px-2 py-1 rounded uppercase tracking-wider`}>
          {category}
        </span>
        <button 
          onClick={(e) => { e.stopPropagation(); onLogTime?.(); }}
          className="opacity-0 group-hover:opacity-100 text-slate-500 hover:text-primary transition-all"
        >
          <span className="material-symbols-outlined text-[18px]">timer</span>
        </button>
      </div>

      {/* Title */}
      <h4 className="text-white font-medium text-sm leading-snug mb-2 group-hover:text-primary transition-colors line-clamp-2">
        {task.title}
      </h4>

      {/* Description preview */}
      {task.description && (
        <p className="text-xs text-slate-400 mb-3 line-clamp-2">
          {task.description}
        </p>
      )}

      {/* Progress bar */}
      {task.estimatedHours && (
        <div className="flex items-center gap-1 mb-3">
          <div className="h-1.5 w-full bg-surface-highlight rounded-full overflow-hidden">
            <div 
              className="h-full bg-primary transition-all duration-300"
              style={{ width: `${progress}%` }}
            ></div>
          </div>
          <span className="text-[10px] text-slate-400 whitespace-nowrap">{progress.toFixed(0)}%</span>
        </div>
      )}

      {/* Footer with assignee and meta */}
      <div className="flex items-center justify-between mt-auto">
        <div className="flex items-center gap-2">
          {/* Time logged indicator */}
          {task.timeLogged && (
            <span className="flex items-center gap-1 text-[10px] text-slate-500 bg-surface-highlight px-1.5 py-0.5 rounded">
              <span className="material-symbols-outlined text-[12px]">timer</span>
              {task.timeLogged}h
            </span>
          )}
          
          {/* Estimate */}
          {task.estimatedHours && (
            <span className="flex items-center gap-1 text-[10px] text-slate-500">
              <span className="material-symbols-outlined text-[12px]">schedule</span>
              {task.estimatedHours}h
            </span>
          )}
        </div>

        <div className="flex items-center gap-2">
          {/* Due date */}
          {task.dueDate && (
            <span className={`text-[10px] font-mono ${isOverdue ? 'text-red-400' : isDueToday ? 'text-orange-400' : 'text-slate-500'}`}>
              {formatDate(task.dueDate)}
            </span>
          )}

          {/* Assignee avatar */}
          {task.assigneeName ? (
            <div className="size-6 rounded-full bg-gradient-to-br from-primary to-blue-400 flex items-center justify-center text-white text-xs font-bold border border-surface-dark">
              {task.assigneeName.charAt(0).toUpperCase()}
            </div>
          ) : (
            <div className="size-6 rounded-full bg-surface-highlight border border-surface-dark flex items-center justify-center">
              <span className="material-symbols-outlined text-[14px] text-slate-500">person</span>
            </div>
          )}
        </div>
      </div>

      {/* Priority badge overlay on hover */}
      <div className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 transition-opacity">
        <span className={`${priority.bg} ${priority.color} text-[9px] font-bold px-1.5 py-0.5 rounded uppercase tracking-wider`}>
          {priority.label}
        </span>
      </div>
    </div>
  );
};

export default TaskCard;
