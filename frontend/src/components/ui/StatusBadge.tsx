import React from 'react';

interface StatusBadgeProps {
  status: string;
  variant?: 'default' | 'success' | 'warning' | 'error' | 'info';
  size?: 'sm' | 'md' | 'lg';
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({
  status,
  variant = 'default',
  size = 'md',
}) => {
  const variants = {
    default: 'bg-slate-800 text-slate-300 border-slate-700',
    success: 'bg-green-900/30 text-green-400 border-green-800',
    warning: 'bg-orange-900/30 text-orange-400 border-orange-800',
    error: 'bg-red-900/30 text-red-400 border-red-800',
    info: 'bg-primary/10 text-primary border-primary/20',
  };

  const sizes = {
    sm: 'px-1.5 py-0.5 text-xs',
    md: 'px-2 py-1 text-xs',
    lg: 'px-3 py-1.5 text-sm',
  };

  return (
    <span className={`inline-flex items-center rounded-md font-medium border ${variants[variant]} ${sizes[size]}`}>
      {status}
    </span>
  );
};
