import React, { useState } from 'react';
import { useReports } from '../../hooks/useReports';
import ReportCard from './ReportCard';
import WeeklyReportModal from './WeeklyReportModal';
import LoadingSpinner from '../../components/ui/LoadingSpinner';
import { WeeklyReport } from '../../services/api';

const Reports: React.FC = () => {
  const { data, isLoading, error, refetch } = useReports();
  const [showModal, setShowModal] = useState(false);
  const [selectedReport, setSelectedReport] = useState<WeeklyReport | null>(null);

  const handleCreate = () => {
    setSelectedReport(null);
    setShowModal(true);
  };

  const handleView = (report: WeeklyReport) => {
    setSelectedReport(report);
    setShowModal(true);
  };

  if (isLoading) {
    return <LoadingSpinner fullscreen text="Loading reports..." />;
  }

  return (
    <div className="min-h-screen bg-background-dark font-display relative overflow-hidden">
      {/* Background gradient overlay */}
      <div className="absolute inset-0 bg-gradient-to-br from-background-dark/90 via-background-dark/80 to-primary/10 pointer-events-none" />
      
      {/* Content */}
      <div className="relative z-10 p-8">
        {/* Header */}
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-white text-3xl font-bold tracking-tight">Weekly Reports</h1>
            <p className="text-slate-400 text-sm mt-1 flex items-center gap-2">
              <span className="material-symbols-outlined text-[18px]">calendar_today</span>
              Track and submit your weekly time entries
            </p>
          </div>
          <button
            onClick={handleCreate}
            className="group relative px-6 py-3 rounded-xl bg-primary text-white text-sm font-semibold shadow-lg shadow-primary/30 hover:shadow-primary/50 hover:bg-blue-600 transition-all overflow-hidden"
          >
            <div className="absolute inset-0 w-full h-full bg-gradient-to-r from-transparent via-white/20 to-transparent -translate-x-full group-hover:animate-[shimmer_1s_infinite]" />
            <span className="relative flex items-center gap-2">
              <span className="material-symbols-outlined text-[18px]">add_circle</span>
              New Report
            </span>
          </button>
        </div>

        {/* Error State */}
        {error && (
          <div className="mb-6 p-4 rounded-xl border border-red-500/30 bg-red-500/10 flex items-center gap-3">
            <span className="material-symbols-outlined text-red-500">error</span>
            <span className="text-red-400 text-sm">Failed to load reports. Please try again.</span>
            <button
              onClick={() => {
                void refetch();
              }}
              className="ml-auto px-4 py-2 rounded-lg bg-red-500/20 text-red-400 hover:bg-red-500/30 transition-colors text-sm font-medium"
            >
              Retry
            </button>
          </div>
        )}

        {/* Reports Grid */}
        {data?.length === 0 ? (
          <div className="glass-panel rounded-2xl border border-border-dark p-12 text-center">
            <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mx-auto mb-4">
              <span className="material-symbols-outlined text-primary text-3xl">assignment</span>
            </div>
            <h3 className="text-white text-xl font-semibold mb-2">No Reports Yet</h3>
            <p className="text-slate-400 text-sm mb-6">Submit your first weekly time report to get started</p>
            <button
              onClick={handleCreate}
              className="px-6 py-3 rounded-xl bg-primary text-white text-sm font-semibold shadow-lg shadow-primary/30 hover:shadow-primary/50 transition-all"
            >
              Create Report
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {data?.map((report) => (
              <ReportCard
                key={report.id}
                report={report}
                onClick={() => handleView(report)}
              />
            ))}
          </div>
        )}
      </div>

      {/* Modal */}
      <WeeklyReportModal
        show={showModal}
        onHide={() => setShowModal(false)}
        report={selectedReport}
      />
    </div>
  );
};

export default Reports;
