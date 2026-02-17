import React, { useEffect, useState } from 'react';
import Modal from '../../components/ui/Modal';
import Input from '../../components/ui/Input';
import Select from '../../components/ui/Select';
import Button from '../../components/ui/Button';
import ErrorAlert from '../../components/ui/ErrorAlert';
import { Compensation } from '../../services/api';
import { useCreateCompensation, useUpdateCompensation } from '../../hooks/useCompensations';

interface CompensationModalProps {
  show: boolean;
  onHide: () => void;
  compensation?: Compensation | null;
}

interface FormData {
  projectId: string;
  category: string;
  amount: string;
  date: string;
  description: string;
}

const initialFormData: FormData = {
  projectId: '',
  category: '',
  amount: '',
  date: new Date().toISOString().split('T')[0],
  description: '',
};

const categoryOptions = [
  { value: 'transport', label: 'Transport' },
  { value: 'meals', label: 'Meals' },
  { value: 'equipment', label: 'Equipment' },
  { value: 'software', label: 'Software' },
  { value: 'training', label: 'Training' },
  { value: 'other', label: 'Other' },
];

const projectOptions = [
  { value: '1', label: 'Project Alpha' },
  { value: '2', label: 'Project Beta' },
  { value: '3', label: 'Project Gamma' },
];

const CompensationModal: React.FC<CompensationModalProps> = ({
  show,
  onHide,
  compensation,
}) => {
  const [formData, setFormData] = useState<FormData>(initialFormData);
  const [errors, setErrors] = useState<Partial<Record<keyof FormData, string>>>({});

  const createMutation = useCreateCompensation();
  const updateMutation = useUpdateCompensation();
  const isEditing = Boolean(compensation);
  const mutation = isEditing ? updateMutation : createMutation;

  useEffect(() => {
    if (compensation) {
      setFormData({
        projectId: compensation.projectId || '',
        category: compensation.category || '',
        amount: String(compensation.amount || ''),
        date: compensation.date ? compensation.date.split('T')[0] : initialFormData.date,
        description: compensation.description || '',
      });
    } else {
      setFormData(initialFormData);
    }
    setErrors({});
  }, [compensation, show]);

  const setField = <K extends keyof FormData>(key: K, value: FormData[K]) => {
    setFormData((prev) => ({ ...prev, [key]: value }));
    setErrors((prev) => ({ ...prev, [key]: undefined }));
  };

  const validate = (): boolean => {
    const nextErrors: Partial<Record<keyof FormData, string>> = {};

    if (!formData.projectId) nextErrors.projectId = 'Select project';
    if (!formData.category) nextErrors.category = 'Select category';
    if (!formData.amount || Number(formData.amount) <= 0) nextErrors.amount = 'Enter valid amount';
    if (!formData.date) nextErrors.date = 'Select date';
    if (!formData.description.trim()) nextErrors.description = 'Description is required';

    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const handleSubmit = async () => {
    if (!validate()) return;

    const payload = {
      projectId: formData.projectId,
      category: formData.category,
      amount: Number(formData.amount),
      date: formData.date,
      description: formData.description.trim(),
    };

    try {
      if (isEditing && compensation) {
        await updateMutation.mutateAsync({
          id: compensation.id,
          ...payload,
        });
      } else {
        await createMutation.mutateAsync(payload);
      }
      onHide();
    } catch {
      // handled by mutation state
    }
  };

  return (
    <Modal
      isOpen={show}
      onClose={onHide}
      title={isEditing ? 'Edit Compensation' : 'New Compensation'}
      size="lg"
      footer={
        <>
          <Button variant="secondary" onClick={onHide} disabled={mutation.isPending}>
            Cancel
          </Button>
          <Button variant="primary" onClick={handleSubmit} isLoading={mutation.isPending}>
            {isEditing ? 'Save' : 'Create'}
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        {mutation.isError && (
          <ErrorAlert
            error={mutation.error instanceof Error ? mutation.error : 'Failed to save compensation'}
            variant="danger"
          />
        )}

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <Select
            label="Project"
            options={projectOptions}
            value={formData.projectId}
            onChange={(e) => setField('projectId', e.target.value)}
            error={errors.projectId}
            placeholder="Choose project"
          />
          <Select
            label="Category"
            options={categoryOptions}
            value={formData.category}
            onChange={(e) => setField('category', e.target.value)}
            error={errors.category}
            placeholder="Choose category"
          />
          <Input
            label="Amount"
            type="number"
            min="0"
            step="0.01"
            value={formData.amount}
            onChange={(e) => setField('amount', e.target.value)}
            error={errors.amount}
            placeholder="0.00"
          />
          <Input
            label="Date"
            type="date"
            value={formData.date}
            onChange={(e) => setField('date', e.target.value)}
            error={errors.date}
          />
        </div>

        <Input
          label="Description"
          value={formData.description}
          onChange={(e) => setField('description', e.target.value)}
          error={errors.description}
          placeholder="Describe expense details"
        />
      </div>
    </Modal>
  );
};

export default CompensationModal;
