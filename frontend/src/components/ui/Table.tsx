import React, { useState, useMemo } from 'react';

export interface TableColumn<T> {
  key: string;
  title: string;
  sortable?: boolean;
  render?: (item: T, index: number) => React.ReactNode;
  className?: string;
  headerClassName?: string;
  width?: string | number;
}

export interface TableProps<T> {
  data: T[];
  columns: TableColumn<T>[];
  keyField?: keyof T | string;
  sortable?: boolean;
  striped?: boolean;
  hover?: boolean;
  responsive?: boolean;
  className?: string;
  emptyMessage?: string;
  onRowClick?: (item: T, index: number) => void;
  selectedRowKey?: string | number;
}

type SortDirection = 'asc' | 'desc' | null;

interface SortConfig {
  key: string;
  direction: SortDirection;
}

function Table<T extends Record<string, unknown>>({
  data,
  columns,
  keyField = 'id',
  sortable = true,
  striped = true,
  hover = true,
  responsive = true,
  className = '',
  emptyMessage = 'Нет данных',
  onRowClick,
  selectedRowKey,
}: TableProps<T>) {
  const [sortConfig, setSortConfig] = useState<SortConfig>({ key: '', direction: null });

  const sortedData = useMemo(() => {
    if (!sortConfig.key || !sortConfig.direction) {
      return data;
    }

    return [...data].sort((a, b) => {
      const aValue = getCellValue(a, sortConfig.key);
      const bValue = getCellValue(b, sortConfig.key);

      if (aValue === bValue) {
        return 0;
      }

      if (aValue === null || aValue === undefined) {
        return 1;
      }

      if (bValue === null || bValue === undefined) {
        return -1;
      }

      const comparison = String(aValue).localeCompare(String(bValue), undefined, {
        numeric: true,
        sensitivity: 'base',
      });
      return sortConfig.direction === 'asc' ? comparison : -comparison;
    });
  }, [data, sortConfig]);

  const handleSort = (key: string) => {
    setSortConfig((prev) => ({
      key,
      direction: prev.key === key && prev.direction === 'asc' ? 'desc' : 'asc',
    }));
  };

  const getSortIcon = (key: string) => {
    if (sortConfig.key !== key) return '↕';
    return sortConfig.direction === 'asc' ? '↑' : '↓';
  };

  const getCellValue = (item: T, key: string): unknown => {
    if (key.includes('.')) {
      const parts = key.split('.');
      let current: unknown = item;
      for (const part of parts) {
        if (current === null || current === undefined || typeof current !== 'object') {
          return undefined;
        }
        current = (current as Record<string, unknown>)[part];
      }
      return current;
    }
    return item[key as keyof T];
  };

  const getRowKey = (item: T, index: number): string => {
    const keyValue = item[keyField as keyof T];
    return keyValue !== undefined ? String(keyValue) : String(index);
  };

  return (
    <div className={`w-full ${className}`}>
      <div className={`overflow-x-auto ${responsive ? '' : 'overflow-x-visible'}`}>
        <table className="w-full border-collapse">
          <thead>
            <tr className="border-b border-border-dark">
              {columns.map((column) => {
                const isSortable = sortable && column.sortable !== false;
                const isSorted = sortConfig.key === column.key;

                return (
                  <th
                    key={column.key}
                    onClick={() => isSortable && handleSort(column.key)}
                    className={`
                      px-4 py-3 text-left text-sm font-semibold text-gray-300
                      ${isSortable ? 'cursor-pointer hover:text-white hover:bg-surface-highlight/50' : ''}
                      ${column.headerClassName || ''}
                      ${column.width ? '' : 'whitespace-nowrap'}
                    `}
                    style={column.width ? { width: column.width } : undefined}
                  >
                    <div className="flex items-center gap-2">
                      <span>{column.title}</span>
                      {isSortable && (
                        <span
                          className={`text-gray-500 transition-colors ${
                            isSorted ? 'text-primary' : ''
                          }`}
                        >
                          {getSortIcon(column.key)}
                        </span>
                      )}
                    </div>
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody>
            {sortedData.length === 0 ? (
              <tr>
                <td
                  colSpan={columns.length}
                  className="px-4 py-12 text-center text-gray-500"
                >
                  {emptyMessage}
                </td>
              </tr>
            ) : (
              sortedData.map((item, index) => {
                const rowKey = getRowKey(item, index);
                const isSelected = selectedRowKey !== undefined && selectedRowKey === rowKey;

                return (
                  <tr
                    key={rowKey}
                    onClick={() => onRowClick?.(item, index)}
                    className={`
                      border-b border-border-dark/50 transition-colors
                      ${striped && index % 2 === 0 ? 'bg-surface-darker/30' : 'bg-transparent'}
                      ${hover ? 'hover:bg-surface-highlight/30' : ''}
                      ${isSelected ? 'bg-primary/10 border-l-2 border-l-primary' : ''}
                      ${onRowClick ? 'cursor-pointer' : ''}
                    `}
                  >
                    {columns.map((column) => (
                      <td
                        key={`${rowKey}-${column.key}`}
                        className={`
                          px-4 py-3 text-sm text-gray-200
                          ${column.className || ''}
                        `}
                      >
                        {column.render
                          ? column.render(item, index)
                          : String(getCellValue(item, column.key) ?? '')}
                      </td>
                    ))}
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default Table;
