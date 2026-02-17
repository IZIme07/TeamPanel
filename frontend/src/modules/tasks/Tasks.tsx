import React, { useState } from 'react';
import { useTasks, useUpdateTask } from '../../hooks/useTasks';
import TaskCard from './TaskCard';
import TaskModal from './TaskModal';
import TimeLogModal from './TimeLogModal';
import LoadingSpinner from '../../components/ui/LoadingSpinner';
import ErrorAlert from '../../components/ui/ErrorAlert';
import { Task } from '../../services/api';

type TaskStatus = 'backlog' | 'to_do' | 'in_progress' | 'in_review' | 'done' | 'blocked';

interface Column {
  id: TaskStatus;
  title: string;
  color: string;
  indicator: string;
}

const columns: Column[] = [
  { id: 'backlog', title: 'BACKLOG', color: 'bg-slate-500', indicator: 'bg-slate-500' },
  { id: 'to_do', title: 'TO DO', color: 'bg-blue-500', indicator: 'bg-blue-500' },
  { id: 'in_progress', title: 'IN PROGRESS', color: 'bg-primary', indicator: 'bg-primary animate-pulse' },
  { id: 'in_review', title: 'IN REVIEW', color: 'bg-orange-400', indicator: 'bg-orange-400' },
  { id: 'done', title: 'DONE', color: 'bg-green-500', indicator: 'bg-green-500' },
  { id: 'blocked', title: 'BLOCKED', color: 'bg-red-500', indicator: 'bg-red-500' },
];

const Tasks: React.FC = () => {
  const { data, isLoading, error, refetch } = useTasks();
  const updateTaskMutation = useUpdateTask();
  const [showTaskModal, setShowTaskModal] = useState(false);
  const [showTimeLogModal, setShowTimeLogModal] = useState(false);
  const [selectedTask, setSelectedTask] = useState<Task | null>(null);
  const [draggedTask, setDraggedTask] = useState<Task | null>(null);
  const [searchQuery, setSearchQuery] = useState('');

  const handleCreate = () => {
    setSelectedTask(null);
    setShowTaskModal(true);
  };

  const handleEdit = (task: Task) => {
    setSelectedTask(task);
    setShowTaskModal(true);
  };

  const handleLogTime = (task: Task) => {
    setSelectedTask(task);
    setShowTimeLogModal(true);
  };

  const handleTaskClick = (task: Task) => {
    handleEdit(task);
  };

  const handleDragStart = (e: React.DragEvent, task: Task) => {
    setDraggedTask(task);
    e.dataTransfer.effectAllowed = 'move';
    e.dataTransfer.setData('text/plain', task.id);
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
  };

  const handleDrop = (e: React.DragEvent, status: TaskStatus) => {
    e.preventDefault();
    if (draggedTask) {
      void updateTaskMutation.mutateAsync({
        id: draggedTask.id,
        status,
      });
    }
    setDraggedTask(null);
  };

  const filteredData = data?.filter((task) => {
    if (searchQuery && !task.title.toLowerCase().includes(searchQuery.toLowerCase())) {
      return false;
    }
    return true;
  });

  const getTasksByStatus = (status: TaskStatus) => {
    return filteredData?.filter((task) => task.status === status) || [];
  };

  if (isLoading) {
    return <LoadingSpinner fullscreen text="Загрузка задач..." />;
  }

  return (
    <div className="flex flex-1 overflow-hidden bg-background-dark">
      {/* Main Content */}
      <main className="flex-1 flex flex-col h-full overflow-hidden relative">
        {/* Header */}
        <header className="h-16 px-6 flex items-center justify-between border-b border-[#2f486a] bg-background-dark/95 backdrop-blur z-20 shrink-0">
          <div className="flex items-center gap-4">
            <div>
              <h2 className="text-xl font-bold text-white tracking-tight">Sprint Board</h2>
              <p className="text-xs text-slate-400 font-medium">Enterprise Team • Active Sprint</p>
            </div>
          </div>
          <div className="flex items-center gap-4">
            {/* Search */}
            <div className="relative">
              <input
                type="text"
                placeholder="Search tasks..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="bg-surface-dark border border-[#2f486a] rounded-lg px-4 py-2 pl-10 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-primary/50 focus:ring-1 focus:ring-primary/50 transition-all w-64"
              />
              <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-slate-500 text-[18px]">
                search
              </span>
            </div>
            <button
              onClick={handleCreate}
              className="flex items-center gap-2 bg-primary hover:bg-blue-600 text-white px-4 py-2 rounded-lg text-sm font-medium transition-all shadow-[0_0_15px_rgba(6,107,249,0.3)] hover:shadow-[0_0_20px_rgba(6,107,249,0.4)]"
            >
              <span className="material-symbols-outlined text-[18px]">add</span>
              <span className="hidden sm:inline">New Task</span>
            </button>
          </div>
        </header>

        {/* Error Alert */}
        {error && (
          <div className="px-6 py-3">
            <ErrorAlert error={error} onRetry={refetch} showRetry />
          </div>
        )}

        {/* Kanban Board Area */}
        <div className="flex-1 overflow-x-auto overflow-y-hidden p-6">
          <div className="flex h-full gap-6 min-w-max">
            {columns.map((column) => {
              const columnTasks = getTasksByStatus(column.id);
              return (
                <div
                  key={column.id}
                  className="flex flex-col w-80 h-full gap-4"
                  onDragOver={handleDragOver}
                  onDrop={(e) => handleDrop(e, column.id)}
                >
                  {/* Column Header */}
                  <div className="flex items-center justify-between px-1 shrink-0">
                    <div className="flex items-center gap-2">
                      <span className={`size-2 rounded-full ${column.indicator}`}></span>
                      <h3 className={`font-bold text-sm tracking-wide ${column.id === 'in_progress' ? 'text-primary' : 'text-slate-300'}`}>
                        {column.title}
                      </h3>
                      <span className={`px-2 py-0.5 rounded text-xs font-medium ${
                        column.id === 'in_progress' 
                          ? 'bg-primary/20 text-primary' 
                          : 'bg-surface-highlight text-slate-400'
                      }`}>
                        {columnTasks.length}
                      </span>
                    </div>
                    <button className="text-slate-500 hover:text-white transition-colors">
                      <span className="material-symbols-outlined text-[20px]">more_horiz</span>
                    </button>
                  </div>

                  {/* Column Content */}
                  <div className="flex-1 flex flex-col gap-3 overflow-y-auto pr-2 pb-2 custom-scrollbar">
                    {columnTasks.length === 0 ? (
                      <div className="flex-1 flex items-center justify-center border-2 border-dashed border-[#2f486a] rounded-lg p-4">
                        <p className="text-xs text-slate-500 text-center">No tasks</p>
                      </div>
                    ) : (
                      columnTasks.map((task) => (
                        <TaskCard
                          key={task.id}
                          task={task}
                          onClick={() => handleTaskClick(task)}
                          onLogTime={() => handleLogTime(task)}
                          onDragStart={(e) => handleDragStart(e, task)}
                        />
                      ))
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </main>

      {/* Modals */}
      <TaskModal
        show={showTaskModal}
        onHide={() => setShowTaskModal(false)}
        task={selectedTask}
      />

      <TimeLogModal
        show={showTimeLogModal}
        onHide={() => setShowTimeLogModal(false)}
        task={selectedTask}
      />
    </div>
  );
};

export default Tasks;
