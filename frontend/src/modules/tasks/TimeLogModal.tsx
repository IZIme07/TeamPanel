import React, { useState, useEffect } from 'react';
import { Task, TimeLog } from '../../services/api';
import { useLogTime, useGetTimeLogs } from '../../hooks/useTasks';
import LoadingSpinner from '../../components/ui/LoadingSpinner';

interface TimeLogModalProps {
  show: boolean;
  onHide: () => void;
  task?: Task | null;
}

interface FormData {
  date: string;
  hours: string;
  description: string;
}

const initialFormData: FormData = {
  date: new Date().toISOString().split('T')[0],
  hours: '',
  description: '',
};

const TimeLogModal: React.FC<TimeLogModalProps> = ({
  show,
  onHide,
  task,
}) => {
  const [formData, setFormData] = useState<FormData>(initialFormData);
  const [errors, setErrors] = useState<Partial<Record<keyof FormData, string>>>({});
  const [viewLogs, setViewLogs] = useState(false);

  const logTimeMutation = useLogTime();
  const { data: timeLogs, isLoading: logsLoading } = useGetTimeLogs(task?.id || '', viewLogs && !!task?.id);

  useEffect(() => {
    if (task) {
      setFormData({
        ...initialFormData,
        description: task.title,
      });
    }
    setErrors({});
  }, [task, show]);

  const validate = (): boolean => {
    const newErrors: Partial<Record<keyof FormData, string>> = {};

    if (!formData.date) {
      newErrors.date = 'Select a date';
    }
    if (!formData.hours || parseFloat(formData.hours) <= 0) {
      newErrors.hours = 'Enter valid hours';
    }
    if (parseFloat(formData.hours) > 24) {
      newErrors.hours = 'Maximum 24 hours per day';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async () => {
    if (!validate() || !task) return;

    try {
      await logTimeMutation.mutateAsync({
        taskId: task.id,
        date: formData.date,
        hours: parseFloat(formData.hours),
        description: formData.description,
      });
      onHide();
    } catch (err) {
      // Error handled by React Query
    }
  };

  const handleBackdropClick = (e: React.MouseEvent) => {
    if (e.target === e.currentTarget) {
      onHide();
    }
  };

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 2,
    }).format(amount);
  };

  const totalHours = timeLogs?.reduce((sum: number, log) => sum + log.hours, 0) || 0;
  const totalCost = timeLogs?.reduce((sum: number, log) => sum + (log.cost || 0), 0) || 0;

  if (!show) return null;

  return (
    <div 
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm"
      onClick={handleBackdropClick}
    >
      <div className="w-full max-w-xl mx-4 bg-[#101823] border border-[#2f486a] rounded-xl shadow-[0_0_40px_rgba(0,0,0,0.5)] overflow-hidden animate-in fade-in zoom-in duration-200">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-[#2f486a] bg-surface-dark/50">
          <div>
            <h3 className="text-lg font-bold text-white">Log Time</h3>
            {task && (
              <p className="text-xs text-slate-400 mt-0.5 line-clamp-1">{task.title}</p>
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
          {logTimeMutation.isError && (
            <div className="mb-4 p-3 bg-red-500/10 border border-red-500/30 rounded-lg">
              <p className="text-sm text-red-400">
                {logTimeMutation.error instanceof Error
                  ? logTimeMutation.error.message
                  : 'Error saving time log'}
              </p>
            </div>
          )}

          <div className="space-y-5">
            {/* Date & Hours */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
                  Date <span className="text-red-400">*</span>
                </label>
                <input
                  type="date"
                  value={formData.date}
                  onChange={(e) => setFormData((prev) => ({ ...prev, date: e.target.value }))}
                  className={`w-full bg-surface-dark border ${errors.date ? 'border-red-500/50' : 'border-[#2f486a]'} rounded-lg px-4 py-2.5 text-white focus:outline-none focus:border-primary/50 focus:ring-1 focus:ring-primary/50 transition-all`}
                />
                {errors.date && (
                  <p className="mt-1 text-xs text-red-400">{errors.date}</p>
                )}
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
                  Hours <span className="text-red-400">*</span>
                </label>
                <input
                  type="number"
                  min="0"
                  max="24"
                  step="0.5"
                  value={formData.hours}
                  onChange={(e) => setFormData((prev) => ({ ...prev, hours: e.target.value }))}
                  placeholder="0"
                  className={`w-full bg-surface-dark border ${errors.hours ? 'border-red-500/50' : 'border-[#2f486a]'} rounded-lg px-4 py-2.5 text-white placeholder-slate-500 focus:outline-none focus:border-primary/50 focus:ring-1 focus:ring-primary/50 transition-all`}
                />
                {errors.hours && (
                  <p className="mt-1 text-xs text-red-400">{errors.hours}</p>
                )}
              </div>
            </div>

            {/* Description */}
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
                Description
              </label>
              <textarea
                value={formData.description}
                onChange={(e) => setFormData((prev) => ({ ...prev, description: e.target.value }))}
                placeholder="What work was done?"
                rows={3}
                className="w-full bg-surface-dark border border-[#2f486a] rounded-lg px-4 py-2.5 text-white placeholder-slate-500 focus:outline-none focus:border-primary/50 focus:ring-1 focus:ring-primary/50 transition-all resize-none"
              />
            </div>
          </div>

          {/* Time Logs History */}
          {task && (
            <div className="mt-6">
              <div className="flex items-center justify-between mb-3">
                <h4 className="text-sm font-bold text-slate-300 uppercase tracking-wide">Time History</h4>
                <button
                  onClick={() => setViewLogs(!viewLogs)}
                  className="text-xs text-primary hover:underline font-medium"
                >
                  {viewLogs ? 'Hide' : 'Show'} Logs
                </button>
              </div>

              {viewLogs && (
                <div className="bg-surface-dark/50 border border-[#2f486a] rounded-lg overflow-hidden">
                  {logsLoading ? (
                    <div className="p-8 flex justify-center">
                      <LoadingSpinner size="sm" />
                    </div>
                  ) : timeLogs && timeLogs.length > 0 ? (
                    <>
                      <div className="overflow-x-auto">
                        <table className="w-full text-sm">
                          <thead className="bg-surface-dark border-b border-[#2f486a]">
                            <tr>
                              <th className="px-4 py-3 text-left text-xs font-bold text-slate-500 uppercase tracking-wider">Date</th>
                              <th className="px-4 py-3 text-left text-xs font-bold text-slate-500 uppercase tracking-wider">Hours</th>
                              <th className="px-4 py-3 text-left text-xs font-bold text-slate-500 uppercase tracking-wider">Description</th>
                              <th className="px-4 py-3 text-right text-xs font-bold text-slate-500 uppercase tracking-wider">Cost</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-[#2f486a]">
                            {timeLogs.map((log: TimeLog) => (
                              <tr key={log.id} className="hover:bg-surface-highlight/50 transition-colors">
                                <td className="px-4 py-3 text-white font-mono text-xs">
                                  {new Date(log.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}
                                </td>
                                <td className="px-4 py-3 text-slate-300 text-xs">{log.hours}h</td>
                                <td className="px-4 py-3 text-slate-400 text-xs max-w-[150px] truncate">{log.description}</td>
                                <td className="px-4 py-3 text-right text-primary font-mono text-xs">{formatCurrency(log.cost || 0)}</td>
                              </tr>
                            ))}
                          </tbody>
                          <tfoot className="bg-surface-dark border-t border-[#2f486a]">
                            <tr className="font-bold">
                              <td className="px-4 py-3 text-xs text-slate-300 uppercase">Total</td>
                              <td className="px-4 py-3 text-xs text-white">{totalHours}h</td>
                              <td className="px-4 py-3"></td>
                              <td className="px-4 py-3 text-right text-xs text-primary">{formatCurrency(totalCost)}</td>
                            </tr>
                          </tfoot>
                        </table>
                      </div>
                    </>
                  ) : (
                    <div className="p-8 text-center">
                      <span className="material-symbols-outlined text-4xl text-slate-600 mb-2">schedule</span>
                      <p className="text-sm text-slate-500">No time logs yet</p>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 px-6 py-4 border-t border-[#2f486a] bg-surface-dark/50">
          <button
            onClick={onHide}
            disabled={logTimeMutation.isPending}
            className="px-5 py-2.5 text-sm font-medium text-slate-400 bg-surface-dark border border-[#2f486a] rounded-lg hover:bg-slate-800 hover:text-white transition-all disabled:opacity-50"
          >
            Close
          </button>
          <button
            onClick={handleSubmit}
            disabled={logTimeMutation.isPending}
            className="px-5 py-2.5 text-sm font-medium text-white bg-gradient-to-r from-primary to-blue-500 hover:from-blue-600 hover:to-blue-700 rounded-lg transition-all shadow-[0_0_15px_rgba(6,107,249,0.3)] hover:shadow-[0_0_20px_rgba(6,107,249,0.4)] disabled:opacity-50 flex items-center gap-2"
          >
            {logTimeMutation.isPending ? (
              <>
                <span className="size-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></span>
                Saving...
              </>
            ) : (
              <>
                <span className="material-symbols-outlined text-[18px]">timer</span>
                Log Time
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
};

export default TimeLogModal;
