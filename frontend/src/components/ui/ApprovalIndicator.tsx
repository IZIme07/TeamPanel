import React from 'react';

interface ApprovalIndicatorProps {
  currentStep: number;  // 1, 2, or 3
  totalSteps?: number;  // default 3
  status: 'pending' | 'in_progress' | 'approved' | 'rejected';
}

export const ApprovalIndicator: React.FC<ApprovalIndicatorProps> = ({
  currentStep,
  totalSteps = 3,
  status,
}) => {
  const getSegmentClass = (step: number) => {
    if (status === 'rejected' && step <= currentStep) {
      return 'approval-segment rejected';
    }
    if (step < currentStep || (status === 'approved' && step <= currentStep)) {
      return 'approval-segment approved';
    }
    if (step === currentStep && status === 'in_progress') {
      return 'approval-segment approved animate-pulse';
    }
    return 'approval-segment pending';
  };

  const getStatusText = () => {
    if (status === 'approved') return 'Approved';
    if (status === 'rejected') return 'Rejected';
    return `${currentStep}/${totalSteps} Approved`;
  };

  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex items-center justify-between text-xs text-slate-400 mb-0.5">
        <span>{getStatusText()}</span>
        <span className={status === 'in_progress' ? 'text-primary' : status === 'approved' ? 'text-accent-green' : 'text-accent-red'}>
          {status === 'in_progress' ? 'In Progress' : status}
        </span>
      </div>
      <div className="flex gap-1 h-2 w-full">
        {Array.from({ length: totalSteps }).map((_, i) => (
          <div
            key={i}
            className={getSegmentClass(i + 1)}
          />
        ))}
      </div>
    </div>
  );
};
