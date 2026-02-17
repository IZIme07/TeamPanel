import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { tasksApi, Task, CreateTaskDTO, TimeLog } from '../services/api';

const QUERY_KEY = ['tasks'];

export const useTasks = () => {
  return useQuery<Task[]>({
    queryKey: QUERY_KEY,
    queryFn: () => tasksApi.list(),
    staleTime: 2 * 60 * 1000, // 2 minutes
  });
};

export const useTask = (id: string) => {
  return useQuery<Task>({
    queryKey: [...QUERY_KEY, id],
    queryFn: () => tasksApi.getById(id),
    enabled: !!id,
  });
};

export const useCreateTask = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CreateTaskDTO) => tasksApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEY });
    },
  });
};

export const useUpdateTask = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: Partial<CreateTaskDTO> & { id: string }) => {
      const { id, ...payload } = data;
      return tasksApi.update(id, payload);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEY });
    },
  });
};

export const useDeleteTask = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => tasksApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEY });
    },
  });
};

export const useCompleteTask = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => tasksApi.complete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEY });
    },
  });
};

export const useLogTime = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: {
      taskId: string;
      date: string;
      hours: number;
      description: string;
    }) =>
      tasksApi.logTime({
        taskId: data.taskId,
        date: data.date,
        hours: data.hours,
        description: data.description,
      }),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEY });
      queryClient.invalidateQueries({ queryKey: ['timeLogs', variables.taskId] });
    },
  });
};

export const useGetTimeLogs = (taskId: string, enabled: boolean = true) => {
  return useQuery<TimeLog[]>({
    queryKey: ['timeLogs', taskId],
    queryFn: () => tasksApi.getTimeLogs(taskId),
    enabled: enabled && !!taskId,
  });
};

export const useDeleteTimeLog = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (logId: string) => tasksApi.deleteTimeLog(logId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['timeLogs'] });
      queryClient.invalidateQueries({ queryKey: QUERY_KEY });
    },
  });
};

export default useTasks;
