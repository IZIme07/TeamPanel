import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { compensationsApi, Compensation, CreateCompensationDTO } from '../services/api';

const QUERY_KEY = ['compensations'];

export const useCompensations = () => {
  return useQuery<Compensation[]>({
    queryKey: QUERY_KEY,
    queryFn: () => compensationsApi.list(),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
};

export const useCompensation = (id: string) => {
  return useQuery<Compensation>({
    queryKey: [...QUERY_KEY, id],
    queryFn: () => compensationsApi.getById(id),
    enabled: !!id,
  });
};

export const useCreateCompensation = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CreateCompensationDTO) => compensationsApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEY });
    },
  });
};

export const useUpdateCompensation = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: Partial<CreateCompensationDTO> & { id: string }) => {
      const { id, ...payload } = data;
      return compensationsApi.update(id, payload);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEY });
    },
  });
};

export const useDeleteCompensation = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => compensationsApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEY });
    },
  });
};

export const useApproveCompensation = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, approver }: { id: string; approver: string }) =>
      compensationsApi.approve(id, approver),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEY });
    },
  });
};

export const useRejectCompensation = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, approver, reason }: { id: string; approver: string; reason?: string }) =>
      compensationsApi.reject(id, approver, reason),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEY });
    },
  });
};

export default useCompensations;
