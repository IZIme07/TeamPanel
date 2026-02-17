// Custom Hooks
export { useAuth } from './useAuth';
export type { User } from './useAuth';

export { 
  useCompensations,
  useCompensation,
  useCreateCompensation,
  useUpdateCompensation,
  useDeleteCompensation,
  useApproveCompensation,
  useRejectCompensation,
} from './useCompensations';

export {
  useReports,
  useReport,
  useCreateReport,
  useUpdateReport,
  useDeleteReport,
  useSubmitReport,
  useAnalytics,
  useExportReport,
} from './useReports';

export {
  useTasks,
  useTask,
  useCreateTask,
  useUpdateTask,
  useDeleteTask,
  useCompleteTask,
  useLogTime,
  useGetTimeLogs,
  useDeleteTimeLog,
} from './useTasks';
