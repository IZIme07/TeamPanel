import React from 'react';
import { WeeklyReport } from '../../services/api';

interface ReportCardProps {
  report: WeeklyReport;
  onClick?: () => void;
}

const ReportCard: React.FC<ReportCardProps> = ({ report, onClick }) => {
  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    const endDate = new Date(date);
    endDate.setDate(date.getDate() + 6);

    const options: Intl.DateTimeFormatOptions = { day: 'numeric', month: 'short' };
    return `${date.toLocaleDateString('en-US', options)} - ${endDate.toLocaleDateString('en-US', { ...options, year: 'numeric' })}`;
  };

  const getWeekNumber = (date: Date) => {
    const d = new Date(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()));
    const dayNum = d.getUTCDay() || 7;
    d.setUTCDate(d.getUTCDate() + 4 - dayNum);
    const yearStart = new Date(Date.UTC(d.getUTCFullYear(), 0, 1));
    return Math.ceil((((d.getTime() - yearStart.getTime()) / 86400000) + 1) / 7);
  };

  const getStatusConfig = (status?: string) => {
    switch (status) {
      case 'submitted':
        return {
          color: 'text-blue-400',
          bgColor: 'bg-blue-500/10',
          borderColor: 'border-blue-500/30',
          icon: 'send',
          label: 'Submitted',
        };
      case 'approved':
        return {
          color: 'text-emerald-400',
          bgColor: 'bg-emerald-500/10',
          borderColor: 'border-emerald-500/30',
          icon: 'check_circle',
          label: 'Approved',
        };
      case 'rejected':
        return {
          color: 'text-red-400',
          bgColor: 'bg-red-500/10',
          borderColor: 'border-red-500/30',
          icon: 'cancel',
          label: 'Rejected',
        };
      default:
        return {
          color: 'text-slate-400',
          bgColor: 'bg-slate-500/10',
          borderColor: 'border-slate-500/30',
          icon: 'draft',
          label: 'Draft',
        };
    }
  };

  const weekNum = getWeekNumber(new Date(report.weekStart));
  const statusConfig = getStatusConfig(report.status);

  return (
    <div
      onClick={onClick}
      className={`glass-panel rounded-2xl border border-border-dark overflow-hidden transition-all duration-300 hover:border-primary/50 hover:shadow-glow-sm ${
        onClick ? 'cursor-pointer hover:transform hover:-translate-y-1' : ''
      }`}
    >
      {/* Card Header */}
      <div className="px-5 py-4 border-b border-border-dark bg-surface-darker/30 flex justify-between items-center">
        <div className="flex items-center gap-2">
          <span className="material-symbols-outlined text-primary text-[20px]">calendar_month</span>
          <span className="text-white text-sm font-semibold">Week {weekNum}</span>
        </div>
        <div className={`px-2.5 py-1 rounded-full ${statusConfig.bgColor} ${statusConfig.color} border ${statusConfig.borderColor} flex items-center gap-1.5`}>
          <span className="material-symbols-outlined text-[14px]">{statusConfig.icon}</span>
          <span className="text-xs font-medium">{statusConfig.label}</span>
        </div>
      </div>

      {/* Card Body */}
      <div className="p-5 space-y-4">
        {/* Date Range */}
        <div className="flex items-center gap-2 text-slate-400 text-sm">
          <span className="material-symbols-outlined text-[16px]">date_range</span>
          <span>{formatDate(report.weekStart)}</span>
        </div>

        {/* Total Hours */}
        <div className="flex items-center justify-between p-4 rounded-xl bg-surface-darker/50 border border-border-dark/50">
          <div className="flex items-center gap-2">
            <span className="material-symbols-outlined text-slate-400 text-[20px]">schedule</span>
            <span className="text-slate-400 text-sm font-medium">Total Hours</span>
          </div>
          <div className="text-right">
            <span className="text-white text-2xl font-bold font-mono tracking-tight">
              {report.totalHours?.toFixed(1) || '0.0'}
            </span>
            <span className="text-slate-500 text-sm ml-1">h</span>
          </div>
        </div>

        {/* Projects Summary */}
        {report.entries && report.entries.length > 0 && (
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="material-symbols-outlined text-slate-400 text-[16px]">folder</span>
              <span className="text-slate-400 text-xs uppercase tracking-wider font-semibold">Projects</span>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {Array.from(new Set(report.entries.map((e) => e.projectName)))
                .filter(Boolean)
                .slice(0, 3)
                .map((name, i) => (
                  <span
                    key={i}
                    className="px-2.5 py-1 rounded-lg bg-surface-darker border border-border-dark text-slate-300 text-xs font-medium truncate max-w-[150px]"
                  >
                    {name}
                  </span>
                ))}
              {Array.from(new Set(report.entries.map((e) => e.projectName))).length > 3 && (
                <span className="px-2.5 py-1 rounded-lg bg-primary/10 border border-primary/30 text-primary text-xs font-medium">
                  +{Array.from(new Set(report.entries.map((e) => e.projectName))).length - 3}
                </span>
              )}
            </div>
          </div>
        )}

        {/* Days Progress Indicators */}
        {report.entries && report.entries.length > 0 && (
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="material-symbols-outlined text-slate-400 text-[16px]">view_week</span>
              <span className="text-slate-400 text-xs uppercase tracking-wider font-semibold">Week Overview</span>
            </div>
            <div className="flex gap-1.5">
              {['M', 'T', 'W', 'T', 'F', 'S', 'S'].map((day, i) => {
                const dayEntries = report.entries?.filter((e) => {
                  const entryDate = new Date(e.date);
                  const entryDay = entryDate.getDay() || 7;
                  return entryDay === i + 1 && e.hours > 0;
                });
                const hasHours = dayEntries && dayEntries.length > 0;
                
                return (
                  <div
                    key={i}
                    className={`flex-1 h-8 rounded-lg flex items-center justify-center text-xs font-medium transition-all ${
                      hasHours
                        ? 'bg-primary/20 text-primary border border-primary/30'
                        : 'bg-surface-darker/50 text-slate-500 border border-border-dark/50'
                    }`}
                  >
                    {day}
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Submitted Date */}
        {report.submittedAt && (
          <div className="flex items-center gap-2 pt-3 border-t border-border-dark/50">
            <span className="material-symbols-outlined text-slate-500 text-[14px]">check_circle</span>
            <span className="text-slate-500 text-xs">
              Submitted {new Date(report.submittedAt).toLocaleDateString('en-US', { 
                month: 'short', 
                day: 'numeric', 
                year: 'numeric' 
              })}
            </span>
          </div>
        )}
      </div>
    </div>
  );
};

export default ReportCard;
