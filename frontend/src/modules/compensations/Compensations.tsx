import React, { useEffect, useMemo, useState } from 'react';
import { useApproveCompensation, useCompensations, useRejectCompensation } from '../../hooks/useCompensations';
import { Compensation } from '../../services/api';
import LoadingSpinner from '../../components/ui/LoadingSpinner';
import ErrorAlert from '../../components/ui/ErrorAlert';
import Button from '../../components/ui/Button';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { ApprovalIndicator } from '../../components/ui/ApprovalIndicator';
import CompensationModal from './CompensationModal';

const getBadgeVariant = (status: string): 'default' | 'success' | 'warning' | 'error' | 'info' => {
  if (status === 'approved' || status === 'paid') return 'success';
  if (status === 'rejected' || status === 'cancelled') return 'error';
  if (status === 'draft') return 'default';
  return 'warning';
};

const Compensations: React.FC = () => {
  const { data, isLoading, error, refetch } = useCompensations();
  const approveMutation = useApproveCompensation();
  const rejectMutation = useRejectCompensation();

  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [showModal, setShowModal] = useState(false);
  const [editingCompensation, setEditingCompensation] = useState<Compensation | null>(null);

  useEffect(() => {
    if (!selectedId && data && data.length > 0) {
      setSelectedId(data[0].id);
    }
  }, [data, selectedId]);

  const selectedCompensation = useMemo(
    () => data?.find((item) => item.id === selectedId) || null,
    [data, selectedId]
  );

  const pendingCount = useMemo(
    () => (data || []).filter((item) => item.status === 'pending').length,
    [data]
  );

  const handleCreate = () => {
    setEditingCompensation(null);
    setShowModal(true);
  };

  const handleEdit = (compensation: Compensation) => {
    setEditingCompensation(compensation);
    setShowModal(true);
  };

  const handleApprove = async (id: string) => {
    await approveMutation.mutateAsync({ id, approver: 'web-ui' });
  };

  const handleReject = async (id: string) => {
    await rejectMutation.mutateAsync({ id, approver: 'web-ui', reason: 'Rejected from dashboard' });
  };

  if (isLoading) {
    return <LoadingSpinner fullscreen text="Loading compensations..." />;
  }

  return (
    <div className="flex h-full min-h-[calc(100vh-64px)] flex-col bg-background-dark p-6">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Compensations</h1>
          <p className="text-sm text-slate-400">
            Pending: <span className="font-semibold text-primary">{pendingCount}</span>
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="secondary"
            onClick={() => {
              void refetch();
            }}
          >
            Refresh
          </Button>
          <Button variant="primary" onClick={handleCreate}>
            New compensation
          </Button>
        </div>
      </div>

      {error && (
        <ErrorAlert
          error={error}
          showRetry
          onRetry={() => {
            void refetch();
          }}
          className="mb-4"
        />
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="rounded-xl border border-border-dark bg-surface p-4 lg:col-span-2">
          <div className="mb-3 text-sm font-semibold text-slate-300">Requests</div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border-dark text-left text-xs uppercase tracking-wide text-slate-500">
                  <th className="px-3 py-2">ID</th>
                  <th className="px-3 py-2">Project</th>
                  <th className="px-3 py-2">Category</th>
                  <th className="px-3 py-2 text-right">Amount</th>
                  <th className="px-3 py-2">Status</th>
                </tr>
              </thead>
              <tbody>
                {(data || []).map((item) => (
                  <tr
                    key={item.id}
                    onClick={() => setSelectedId(item.id)}
                    className={`cursor-pointer border-b border-border-dark/40 transition-colors hover:bg-surface-darker ${
                      selectedId === item.id ? 'bg-primary/10' : ''
                    }`}
                  >
                    <td className="px-3 py-3 font-mono text-xs text-slate-300">#{item.id}</td>
                    <td className="px-3 py-3 text-slate-200">{item.projectName || '-'}</td>
                    <td className="px-3 py-3 text-slate-300">{item.category}</td>
                    <td className="px-3 py-3 text-right text-white">
                      {item.amount.toLocaleString('en-US', {
                        style: 'currency',
                        currency: item.currency || 'USD',
                      })}
                    </td>
                    <td className="px-3 py-3">
                      <StatusBadge status={item.status} variant={getBadgeVariant(item.status)} />
                    </td>
                  </tr>
                ))}
                {(!data || data.length === 0) && (
                  <tr>
                    <td colSpan={5} className="px-3 py-8 text-center text-slate-500">
                      No compensations found
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div className="rounded-xl border border-border-dark bg-surface p-4">
          <div className="mb-3 text-sm font-semibold text-slate-300">Details</div>
          {selectedCompensation ? (
            <div className="space-y-4">
              <div>
                <div className="text-xs text-slate-500">Request ID</div>
                <div className="font-mono text-sm text-white">#{selectedCompensation.id}</div>
              </div>
              <div>
                <div className="text-xs text-slate-500">Date</div>
                <div className="text-sm text-slate-200">
                  {new Date(selectedCompensation.date).toLocaleDateString('ru-RU')}
                </div>
              </div>
              <div>
                <div className="text-xs text-slate-500">Description</div>
                <div className="text-sm text-slate-300">{selectedCompensation.description}</div>
              </div>
              <ApprovalIndicator
                currentStep={selectedCompensation.approvalStep || 1}
                status={
                  selectedCompensation.status === 'approved' || selectedCompensation.status === 'paid'
                    ? 'approved'
                    : selectedCompensation.status === 'rejected'
                      ? 'rejected'
                      : 'in_progress'
                }
              />
              <div className="grid grid-cols-2 gap-2">
                <Button variant="secondary" size="sm" onClick={() => handleEdit(selectedCompensation)}>
                  Edit
                </Button>
                <Button
                  variant="primary"
                  size="sm"
                  onClick={() => {
                    void handleApprove(selectedCompensation.id);
                  }}
                  isLoading={approveMutation.isPending}
                >
                  Approve
                </Button>
                <Button
                  variant="danger"
                  size="sm"
                  onClick={() => {
                    void handleReject(selectedCompensation.id);
                  }}
                  isLoading={rejectMutation.isPending}
                  className="col-span-2"
                >
                  Reject
                </Button>
              </div>
            </div>
          ) : (
            <div className="text-sm text-slate-500">Select a request to see details</div>
          )}
        </div>
      </div>

      <CompensationModal
        show={showModal}
        onHide={() => setShowModal(false)}
        compensation={editingCompensation}
      />
    </div>
  );
};

export { Compensations };
