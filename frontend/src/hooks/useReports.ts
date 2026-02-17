import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { reportsApi, WeeklyReport, CreateReportDTO, AnalyticsData } from '../services/api';

const QUERY_KEY = ['reports'];

export const useReports = () => {
  return useQuery<WeeklyReport[]>({
    queryKey: QUERY_KEY,
    queryFn: () => reportsApi.list(),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
};

export const useReport = (id: string) => {
  return useQuery<WeeklyReport>({
    queryKey: [...QUERY_KEY, id],
    queryFn: () => reportsApi.getById(id),
    enabled: !!id,
  });
};

export const useCreateReport = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CreateReportDTO) => reportsApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEY });
    },
  });
};

export const useUpdateReport = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: Partial<CreateReportDTO> & { id: string }) => {
      const { id, ...payload } = data;
      return reportsApi.update(id, payload);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEY });
    },
  });
};

export const useDeleteReport = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => reportsApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEY });
    },
  });
};

export const useSubmitReport = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => reportsApi.submit(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEY });
    },
  });
};

export const useAnalytics = (period: 'week' | 'month' | 'quarter' | 'year' = 'month') => {
  return useQuery<AnalyticsData>({
    queryKey: [...QUERY_KEY, 'analytics', period],
    queryFn: () => reportsApi.getAnalytics(period),
    staleTime: 10 * 60 * 1000, // 10 minutes
  });
};

export const useExportReport = () => {
  return useMutation({
    mutationFn: ({ format, id }: { format: 'pdf' | 'xlsx'; id?: string }) =>
      reportsApi.export(format, id),
  });
};

export default useReports;
