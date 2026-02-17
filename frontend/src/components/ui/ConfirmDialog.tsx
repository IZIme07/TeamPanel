import React from 'react';
import Modal from './Modal';
import Button from './Button';

export interface ConfirmDialogProps {
  show: boolean;
  title?: string;
  message: string;
  confirmText?: string;
  cancelText?: string;
  confirmVariant?: 'primary' | 'danger';
  onConfirm: () => void;
  onCancel: () => void;
  isLoading?: boolean;
  size?: 'sm' | 'md' | 'lg';
}

const ConfirmDialog: React.FC<ConfirmDialogProps> = ({
  show,
  title = 'Подтверждение',
  message,
  confirmText = 'Подтвердить',
  cancelText = 'Отмена',
  confirmVariant = 'primary',
  onConfirm,
  onCancel,
  isLoading = false,
  size = 'sm',
}) => {
  return (
    <Modal
      isOpen={show}
      onClose={onCancel}
      title={title}
      size={size}
      footer={
        <>
          <Button variant="secondary" onClick={onCancel} disabled={isLoading}>
            {cancelText}
          </Button>
          <Button
            variant={confirmVariant === 'danger' ? 'danger' : 'primary'}
            onClick={onConfirm}
            isLoading={isLoading}
            disabled={isLoading}
          >
            {confirmText}
          </Button>
        </>
      }
    >
      <p className="mb-0 text-slate-300">{message}</p>
    </Modal>
  );
};

export default ConfirmDialog;
