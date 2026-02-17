import React from 'react';
import { Compensation } from '../../services/api';
import { ApprovalIndicator } from '../../components/ui/ApprovalIndicator';
import { StatusBadge } from '../../components/ui/StatusBadge';
import Button from '../../components/ui/Button';

interface CompensationCardProps {
  compensation: Compensation;
  onEdit?: () => void;
  onApprove?: () => void;
  onReject?: () => void;
  showActions?: boolean;
}

const CompensationCard: React.FC<CompensationCardProps> = ({
  compensation,
  onEdit,
  onApprove,
  onReject,
  showActions = true,
}) => {
  const amount = new Intl.NumberFormat('ru-RU', {
    style: 'currency',
    currency: compensation.currency || 'USD',
  }).format(compensation.amount);

  const statusVariant =
    compensation.status === 'approved' || compensation.status === 'paid'
      ? 'success'
      : compensation.status === 'rejected'
        ? 'error'
        : 'warning';

  const approvalStatus =
    compensation.status === 'approved' || compensation.status === 'paid'
      ? 'approved'
      : compensation.status === 'rejected'
        ? 'rejected'
        : 'in_progress';

  return (
    <div className="rounded-xl border border-border-dark bg-surface p-4">
      <div className="mb-3 flex items-start justify-between gap-3">
        <div>
          <div className="text-sm font-semibold text-white">{compensation.category}</div>
          <div className="text-xs text-slate-400">
            {new Date(compensation.date).toLocaleDateString('ru-RU')}
          </div>
        </div>
        <StatusBadge status={compensation.status} variant={statusVariant} />
      </div>

      <div className="mb-2 text-2xl font-bold text-white">{amount}</div>
      <p className="mb-4 text-sm text-slate-300">{compensation.description}</p>

      <ApprovalIndicator
        currentStep={compensation.approvalStep || 1}
        status={approvalStatus}
      />

      {showActions && (
        <div className="mt-4 flex gap-2">
          {onEdit && (
            <Button variant="secondary" size="sm" onClick={onEdit}>
              Edit
            </Button>
          )}
          {onApprove && (
            <Button variant="primary" size="sm" onClick={onApprove}>
              Approve
            </Button>
          )}
          {onReject && (
            <Button variant="danger" size="sm" onClick={onReject}>
              Reject
            </Button>
          )}
        </div>
      )}
    </div>
  );
};

export default CompensationCard;
