import React, { useEffect, useMemo, useState } from 'react';
import Modal from '../../components/ui/Modal';
import Input from '../../components/ui/Input';
import Select from '../../components/ui/Select';
import Button from '../../components/ui/Button';
import ErrorAlert from '../../components/ui/ErrorAlert';
import { WeeklyReport, WeeklyReportEntry } from '../../services/api';
import { useCreateReport, useUpdateReport } from '../../hooks/useReports';

interface WeeklyReportModalProps {
  show: boolean;
  onHide: () => void;
  report?: WeeklyReport | null;
}

const dayNames = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'] as const;

const projectOptions = [
  { value: '1', label: 'Project Alpha' },
  { value: '2', label: 'Project Beta' },
  { value: '3', label: 'Project Gamma' },
];

const getMonday = (date: Date): Date => {
  const day = date.getDay() || 7;
  const monday = new Date(date);
  monday.setDate(monday.getDate() - day + 1);
  return monday;
};

const dateOffset = (start: string, offset: number): string => {
  const base = new Date(start);
  base.setDate(base.getDate() + offset);
  return base.toISOString().split('T')[0];
};

const WeeklyReportModal: React.FC<WeeklyReportModalProps> = ({
  show,
  onHide,
  report,
}) => {
  const [weekStart, setWeekStart] = useState<string>(getMonday(new Date()).toISOString().split('T')[0]);
  const [projectId, setProjectId] = useState<string>('');
  const [hours, setHours] = useState<number[]>([0, 0, 0, 0, 0, 0, 0]);
  const [summary, setSummary] = useState('');
  const [certified, setCertified] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const createMutation = useCreateReport();
  const updateMutation = useUpdateReport();
  const isEditing = Boolean(report);
  const mutation = isEditing ? updateMutation : createMutation;

  useEffect(() => {
    if (!show) return;

    if (report) {
      const start = report.weekStart ? report.weekStart.split('T')[0] : weekStart;
      setWeekStart(start);
      setProjectId(report.entries[0]?.projectId || '');
      setSummary(report.entries[0]?.description || '');

      const nextHours = [0, 0, 0, 0, 0, 0, 0];
      for (const entry of report.entries) {
        const date = new Date(entry.date);
        const index = (date.getDay() || 7) - 1;
        if (index >= 0 && index <= 6) {
          nextHours[index] += Number(entry.hours || 0);
        }
      }
      setHours(nextHours);
    } else {
      setWeekStart(getMonday(new Date()).toISOString().split('T')[0]);
      setProjectId('');
      setSummary('');
      setHours([0, 0, 0, 0, 0, 0, 0]);
    }

    setCertified(false);
    setError(null);
  }, [report, show]);

  const totalHours = useMemo(
    () => hours.reduce((sum, value) => sum + value, 0),
    [hours]
  );

  const handleHoursChange = (index: number, value: string) => {
    const parsed = value === '' ? 0 : Number(value);
    if (!Number.isFinite(parsed) || parsed < 0 || parsed > 24) return;
    setHours((prev) => {
      const next = [...prev];
      next[index] = parsed;
      return next;
    });
  };

  const buildEntries = (): WeeklyReportEntry[] => {
    return hours
      .map((value, index) => ({
        projectId,
        projectName: projectOptions.find((option) => option.value === projectId)?.label,
        hours: value,
        date: dateOffset(weekStart, index),
        description: summary.trim(),
      }))
      .filter((entry) => entry.hours > 0);
  };

  const validate = (): boolean => {
    if (!projectId) {
      setError('Select a project');
      return false;
    }
    if (totalHours <= 0) {
      setError('At least one day must contain hours');
      return false;
    }
    if (!certified) {
      setError('You must confirm report accuracy');
      return false;
    }
    setError(null);
    return true;
  };

  const handleSubmit = async () => {
    if (!validate()) return;

    const payload = {
      weekStart,
      entries: buildEntries(),
      totalHours,
    };

    try {
      if (isEditing && report) {
        await updateMutation.mutateAsync({ id: report.id, ...payload });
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
      title={isEditing ? 'Edit Weekly Report' : 'Weekly Time Submission'}
      size="xl"
      footer={
        <>
          <Button variant="secondary" onClick={onHide} disabled={mutation.isPending}>
            Cancel
          </Button>
          <Button
            variant="primary"
            onClick={handleSubmit}
            isLoading={mutation.isPending}
            disabled={mutation.isPending}
          >
            {isEditing ? 'Save' : 'Submit'}
          </Button>
        </>
      }
    >
      <div className="space-y-5">
        {error && <ErrorAlert error={error} variant="warning" />}
        {mutation.isError && (
          <ErrorAlert
            error={mutation.error instanceof Error ? mutation.error.message : 'Failed to save report'}
            variant="danger"
          />
        )}

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <Input
            label="Week Start (Monday)"
            type="date"
            value={weekStart}
            onChange={(e) => setWeekStart(e.target.value)}
          />
          <Select
            label="Project"
            options={projectOptions}
            value={projectId}
            onChange={(e) => setProjectId(e.target.value)}
            placeholder="Choose project"
          />
        </div>

        <div>
          <div className="mb-2 text-sm font-medium text-slate-200">Daily Hours</div>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-4 lg:grid-cols-7">
            {dayNames.map((day, index) => (
              <Input
                key={day}
                label={day}
                type="number"
                min="0"
                max="24"
                step="0.5"
                value={hours[index] === 0 ? '' : String(hours[index])}
                onChange={(e) => handleHoursChange(index, e.target.value)}
                placeholder="0"
              />
            ))}
          </div>
        </div>

        <Input
          label="Summary"
          value={summary}
          onChange={(e) => setSummary(e.target.value)}
          placeholder="Briefly describe weekly work"
        />

        <label className="flex items-center gap-2 text-sm text-slate-300">
          <input
            type="checkbox"
            checked={certified}
            onChange={(e) => setCertified(e.target.checked)}
            className="h-4 w-4 rounded border-border-dark bg-surface"
          />
          I confirm the reported hours are correct.
        </label>

        <div className="rounded-lg border border-border-dark bg-surface-darker p-3 text-sm text-slate-300">
          Total: <span className="font-semibold text-white">{totalHours.toFixed(1)}h</span>
        </div>
      </div>
    </Modal>
  );
};

export default WeeklyReportModal;
