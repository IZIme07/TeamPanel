import React, { useState } from 'react';
import { Card, Form, Button, Row, Col, InputGroup } from 'react-bootstrap';

export interface FilterOption {
  value: string;
  label: string;
}

export interface FilterConfig {
  search?: {
    placeholder?: string;
    onSearch: (value: string) => void;
  };
  dateRange?: {
    startDate?: Date | null;
    endDate?: Date | null;
    onDateChange: (start: Date | null, end: Date | null) => void;
  };
  selects?: Array<{
    key: string;
    label: string;
    options: FilterOption[];
    value: string;
    onChange: (value: string) => void;
    placeholder?: string;
  }>;
  onReset?: () => void;
}

interface FilterPanelProps {
  config: FilterConfig;
  className?: string;
  collapsed?: boolean;
}

const FilterPanel: React.FC<FilterPanelProps> = ({
  config,
  className = '',
  collapsed = false,
}) => {
  const [searchValue, setSearchValue] = useState('');
  const [isCollapsed, setIsCollapsed] = useState(collapsed);

  const handleSearchChange = (value: string) => {
    setSearchValue(value);
    if (config.search) {
      const debounceTimer = setTimeout(() => {
        config.search?.onSearch(value);
      }, 300);
      return () => clearTimeout(debounceTimer);
    }
  };

  const handleReset = () => {
    setSearchValue('');
    config.onReset?.();
  };

  const hasActiveFilters = searchValue !== '' || 
    (config.selects?.some((s) => s.value !== '') ?? false) ||
    (config.dateRange?.startDate || config.dateRange?.endDate);

  return (
    <Card className={`mb-4 ${className}`}>
      <Card.Header className="d-flex justify-content-between align-items-center">
        <span className="fw-bold">Фильтры</span>
        <Button
          variant="link"
          size="sm"
          onClick={() => setIsCollapsed(!isCollapsed)}
          className="text-decoration-none"
        >
          {isCollapsed ? '▼' : '▲'}
        </Button>
      </Card.Header>
      
      {!isCollapsed && (
        <Card.Body>
          <Row className="g-3">
            {config.search && (
              <Col md={4}>
                <Form.Group>
                  <Form.Label>Поиск</Form.Label>
                  <InputGroup>
                    <Form.Control
                      type="text"
                      placeholder={config.search.placeholder || 'Поиск...'}
                      value={searchValue}
                      onChange={(e) => handleSearchChange(e.target.value)}
                    />
                    {searchValue && (
                      <Button
                        variant="outline-secondary"
                        onClick={() => handleSearchChange('')}
                      >
                        ×
                      </Button>
                    )}
                  </InputGroup>
                </Form.Group>
              </Col>
            )}

            {config.dateRange && (
              <Col md={4}>
                <Form.Group>
                  <Form.Label>Период</Form.Label>
                  <Row className="g-2">
                    <Col>
                      <Form.Control
                        type="date"
                        value={config.dateRange.startDate?.toISOString().split('T')[0] || ''}
                        onChange={(e) =>
                          config.dateRange?.onDateChange(
                            e.target.value ? new Date(e.target.value) : null,
                            config.dateRange.endDate || null
                          )
                        }
                      />
                      <Form.Text className="text-muted">С</Form.Text>
                    </Col>
                    <Col>
                      <Form.Control
                        type="date"
                        value={config.dateRange.endDate?.toISOString().split('T')[0] || ''}
                        onChange={(e) =>
                          config.dateRange?.onDateChange(
                            config.dateRange.startDate || null,
                            e.target.value ? new Date(e.target.value) : null
                          )
                        }
                      />
                      <Form.Text className="text-muted">По</Form.Text>
                    </Col>
                  </Row>
                </Form.Group>
              </Col>
            )}

            {config.selects?.map((select) => (
              <Col md={3} key={select.key}>
                <Form.Group>
                  <Form.Label>{select.label}</Form.Label>
                  <Form.Select
                    value={select.value}
                    onChange={(e) => select.onChange(e.target.value)}
                  >
                    <option value="">
                      {select.placeholder || `Все ${select.label.toLowerCase()}`}
                    </option>
                    {select.options.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </Form.Select>
                </Form.Group>
              </Col>
            ))}

            {hasActiveFilters && (
              <Col md="auto" className="d-flex align-items-end">
                <Button variant="outline-danger" onClick={handleReset}>
                  Сбросить
                </Button>
              </Col>
            )}
          </Row>
        </Card.Body>
      )}
    </Card>
  );
};

export default FilterPanel;
