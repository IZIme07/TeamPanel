import React from 'react';
import { AxiosError } from 'axios';
import Button from './Button';

interface ErrorAlertProps {
  error: Error | AxiosError | string | null;
  onDismiss?: () => void;
  onRetry?: () => void;
  showRetry?: boolean;
  className?: string;
  variant?: 'danger' | 'warning' | 'info';
}

const getErrorMessage = (error: Error | AxiosError | string): string => {
  if (typeof error === 'string') {
    return error;
  }

  if ('response' in error && error.response) {
    const axiosError = error as AxiosError<{ message?: string; error?: string }>;
    return (
      axiosError.response?.data?.message ||
      axiosError.response?.data?.error ||
      axiosError.message ||
      'Request failed'
    );
  }

  return error.message || 'Unknown error';
};

const variantClass: Record<NonNullable<ErrorAlertProps['variant']>, string> = {
  danger: 'border-red-500/40 bg-red-500/10 text-red-300',
  warning: 'border-orange-500/40 bg-orange-500/10 text-orange-300',
  info: 'border-sky-500/40 bg-sky-500/10 text-sky-300',
};

const ErrorAlert: React.FC<ErrorAlertProps> = ({
  error,
  onDismiss,
  onRetry,
  showRetry = false,
  className = '',
  variant = 'danger',
}) => {
  if (!error) return null;

  return (
    <div className={`rounded-xl border p-4 ${variantClass[variant]} ${className}`}>
      <div className="mb-2 text-sm font-semibold capitalize">{variant}</div>
      <p className="text-sm">{getErrorMessage(error)}</p>
      {(showRetry || onDismiss) && (
        <div className="mt-3 flex gap-2">
          {showRetry && onRetry && (
            <Button size="sm" variant="primary" onClick={onRetry}>
              Retry
            </Button>
          )}
          {onDismiss && (
            <Button size="sm" variant="secondary" onClick={onDismiss}>
              Close
            </Button>
          )}
        </div>
      )}
    </div>
  );
};

export default ErrorAlert;
