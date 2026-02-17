import React from 'react';

export interface LoadingSpinnerProps {
  size?: 'sm' | 'md' | 'lg';
  variant?: 'primary' | 'secondary' | 'accent';
  fullscreen?: boolean;
  text?: string;
  className?: string;
}

const sizeClasses: Record<string, string> = {
  sm: 'w-4 h-4',
  md: 'w-8 h-8',
  lg: 'w-12 h-12',
};

const variantClasses: Record<string, string> = {
  primary: 'text-primary',
  secondary: 'text-gray-400',
  accent: 'text-accent-cyan',
};

const LoadingSpinner: React.FC<LoadingSpinnerProps> = ({
  size = 'md',
  variant = 'primary',
  fullscreen = false,
  text,
  className = '',
}) => {
  const spinner = (
    <div
      className={`flex flex-col items-center justify-center gap-3 ${className}`}
    >
      <div className="relative">
        {/* Outer ring with shimmer effect */}
        <div
          className={`
            ${sizeClasses[size]} rounded-full
            border-2 border-gray-700 border-t-transparent
            ${variantClasses[variant]}
            animate-spin
          `}
        />
        {/* Inner glow effect */}
        <div
          className={`
            absolute inset-0 ${sizeClasses[size]} rounded-full
            ${variantClasses[variant]} opacity-20
            animate-pulse
          `}
        />
      </div>
      {text && (
        <span className="text-sm text-gray-400 animate-pulse">{text}</span>
      )}
    </div>
  );

  if (fullscreen) {
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-surface/80 backdrop-blur-sm">
        {spinner}
      </div>
    );
  }

  return spinner;
};

export default LoadingSpinner;
