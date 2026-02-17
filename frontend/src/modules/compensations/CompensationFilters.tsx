import React from 'react';
import { Card, Form, Row, Col, Button } from 'react-bootstrap';
import { FilterOption } from '../../components/ui/FilterPanel';

export interface CompensationFilters {
  startDate: Date | null;
  endDate: Date | null;
  projectId: string;
  status: string;
  category: string;
}

interface CompensationFiltersProps {
  filters: CompensationFilters;
  onFilterChange: (filters: CompensationFilters) => void;
  onReset: () => void;
}

const projectOptions: FilterOption[] = [
  { value: 'project1', label: 'Проект Alpha' },
  { value: 'project2', label: 'Проект Beta' },
  { value: 'project3', label: 'Проект Gamma' },
];

const statusOptions: FilterOption[] = [
  { value: 'pending', label: 'Ожидает' },
  { value: 'approved', label: 'Одобрено' },
  { value: 'rejected', label: 'Отклонено' },
  { value: 'paid', label: 'Оплачено' },
];

const categoryOptions: FilterOption[] = [
  { value: 'transport', label: 'Транспорт' },
  { value: 'meals', label: 'Питание' },
  { value: 'equipment', label: 'Оборудование' },
  { value: 'software', label: 'ПО и подписки' },
  { value: 'education', label: 'Обучение' },
  { value: 'other', label: 'Другое' },
];

const CompensationFilters: React.FC<CompensationFiltersProps> = ({
  filters,
  onFilterChange,
  onReset,
}) => {
  const hasActiveFilters =
    filters.startDate ||
    filters.endDate ||
    filters.projectId ||
    filters.status ||
    filters.category;

  return (
    <Card className="mb-4">
      <Card.Header className="d-flex justify-content-between align-items-center">
        <span className="fw-bold">Фильтры</span>
        {hasActiveFilters && (
          <Button variant="outline-danger" size="sm" onClick={onReset}>
            Сбросить
          </Button>
        )}
      </Card.Header>
      <Card.Body>
        <Row className="g-3">
          <Col md={3}>
            <Form.Group>
              <Form.Label>Дата с</Form.Label>
              <Form.Control
                type="date"
                value={filters.startDate?.toISOString().split('T')[0] || ''}
                onChange={(e) =>
                  onFilterChange({
                    ...filters,
                    startDate: e.target.value ? new Date(e.target.value) : null,
                  })
                }
              />
            </Form.Group>
          </Col>

          <Col md={3}>
            <Form.Group>
              <Form.Label>Дата по</Form.Label>
              <Form.Control
                type="date"
                value={filters.endDate?.toISOString().split('T')[0] || ''}
                onChange={(e) =>
                  onFilterChange({
                    ...filters,
                    endDate: e.target.value ? new Date(e.target.value) : null,
                  })
                }
              />
            </Form.Group>
          </Col>

          <Col md={3}>
            <Form.Group>
              <Form.Label>Проект</Form.Label>
              <Form.Select
                value={filters.projectId}
                onChange={(e) =>
                  onFilterChange({ ...filters, projectId: e.target.value })
                }
              >
                <option value="">Все проекты</option>
                {projectOptions.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </Form.Select>
            </Form.Group>
          </Col>

          <Col md={3}>
            <Form.Group>
              <Form.Label>Статус</Form.Label>
              <Form.Select
                value={filters.status}
                onChange={(e) =>
                  onFilterChange({ ...filters, status: e.target.value })
                }
              >
                <option value="">Все статусы</option>
                {statusOptions.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </Form.Select>
            </Form.Group>
          </Col>

          <Col md={3}>
            <Form.Group>
              <Form.Label>Категория</Form.Label>
              <Form.Select
                value={filters.category}
                onChange={(e) =>
                  onFilterChange({ ...filters, category: e.target.value })
                }
              >
                <option value="">Все категории</option>
                {categoryOptions.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </Form.Select>
            </Form.Group>
          </Col>
        </Row>
      </Card.Body>
    </Card>
  );
};

export default CompensationFilters;
