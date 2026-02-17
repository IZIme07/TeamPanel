import React, { useState } from 'react';
import { useAnalytics } from '../../hooks/useReports';
import LoadingSpinner from '../../components/ui/LoadingSpinner';
import ErrorAlert from '../../components/ui/ErrorAlert';
import { StatusBadge } from '../../components/ui/StatusBadge';

const Analytics: React.FC = () => {
  const [period, setPeriod] = useState<'week' | 'month' | 'quarter' | 'year'>('month');
  const { data, isLoading, error, refetch } = useAnalytics(period);

  if (isLoading) {
    return <LoadingSpinner fullscreen text="Loading analytics..." />;
  }

  return (
    <div className="p-6">
      <div className="mb-6 flex items-center justify-between">
        <h2 className="text-2xl font-semibold text-white">Report Analytics</h2>
        <select
          value={period}
          onChange={(e) => setPeriod(e.target.value as typeof period)}
          className="rounded-lg border border-border-dark bg-surface px-3 py-2 text-sm text-white"
        >
          <option value="week">Week</option>
          <option value="month">Month</option>
          <option value="quarter">Quarter</option>
          <option value="year">Year</option>
        </select>
      </div>

      {error && (
        <ErrorAlert
          error={error}
          onRetry={() => {
            void refetch();
          }}
          showRetry
          className="mb-4"
        />
      )}

      <div className="mb-6 grid grid-cols-1 gap-4 md:grid-cols-3">
        <div className="rounded-xl border border-border-dark bg-surface p-4">
          <div className="text-sm text-slate-400">Total Hours</div>
          <div className="text-2xl font-bold text-white">{data?.totalHours || 0}</div>
        </div>
        <div className="rounded-xl border border-border-dark bg-surface p-4">
          <div className="text-sm text-slate-400">Total Cost</div>
          <div className="text-2xl font-bold text-white">
            {(data?.totalCost || 0).toLocaleString('en-US', { style: 'currency', currency: 'USD' })}
          </div>
        </div>
        <div className="rounded-xl border border-border-dark bg-surface p-4">
          <div className="text-sm text-slate-400">Projects</div>
          <div className="text-2xl font-bold text-white">{data?.byProject.length || 0}</div>
        </div>
      </div>

      <div className="rounded-xl border border-border-dark bg-surface p-4">
        <div className="mb-3 text-sm font-semibold text-slate-300">By Project</div>
        <div className="space-y-2">
          {data?.byProject.map((project) => (
            <div key={project.name} className="flex items-center justify-between rounded-lg bg-surface-darker p-3">
              <div className="text-sm text-white">{project.name}</div>
              <div className="flex items-center gap-3">
                <StatusBadge status={`${project.hours.toFixed(1)} h`} variant="info" />
                <span className="text-sm text-slate-300">
                  {project.cost.toLocaleString('en-US', { style: 'currency', currency: 'USD' })}
                </span>
              </div>
            </div>
          ))}
          {(!data || data.byProject.length === 0) && (
            <div className="text-sm text-slate-400">No data available</div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Analytics;
