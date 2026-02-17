import React from 'react';
import { Nav, Offcanvas, Badge } from 'react-bootstrap';
import { Link, useLocation } from 'react-router-dom';

interface SidebarItem {
  path: string;
  label: string;
  icon: string;
  badge?: number;
  children?: SidebarItem[];
}

interface SidebarProps {
  show: boolean;
  onClose: () => void;
  pendingTasks?: number;
  pendingCompensations?: number;
}

const sidebarItems: SidebarItem[] = [
  {
    path: '/tasks',
    label: 'Задачи',
    icon: '📋',
  },
  {
    path: '/reports',
    label: 'Отчёты',
    icon: '📊',
    children: [
      { path: '/reports/weekly', label: 'Недельные', icon: '📅' },
      { path: '/reports/analytics', label: 'Аналитика', icon: '📈' },
    ],
  },
  {
    path: '/compensations',
    label: 'Компенсации',
    icon: '💰',
  },
  {
    path: '/analytics',
    label: 'Аналитика',
    icon: '📉',
  },
];

const Sidebar: React.FC<SidebarProps> = ({
  show,
  onClose,
  pendingTasks = 0,
  pendingCompensations = 0,
}) => {
  const location = useLocation();

  const isActive = (path: string) => {
    return location.pathname === path || location.pathname.startsWith(`${path}/`);
  };

  const renderNavItem = (item: SidebarItem, isChild = false) => {
    const active = isActive(item.path);
    const hasBadge = item.badge !== undefined && item.badge > 0;

    return (
      <Nav.Link
        key={item.path}
        as={Link}
        to={item.path}
        active={active}
        className={`d-flex align-items-center justify-content-between ${
          active ? 'bg-primary bg-opacity-10 border-end border-primary' : ''
        } ${isChild ? 'ps-4 small' : ''}`}
        onClick={onClose}
      >
        <span>
          <span className="me-2">{item.icon}</span>
          {item.label}
        </span>
        {hasBadge && (
          <Badge bg="danger" pill className="ms-2">
            {item.badge}
          </Badge>
        )}
      </Nav.Link>
    );
  };

  const sidebarContent = (
    <div className="d-flex flex-column h-100 bg-dark">
      <div className="p-3 border-bottom border-secondary">
        <h5 className="text-light mb-0">TeamPanel</h5>
        <small className="text-muted">Меню</small>
      </div>
      
      <Nav className="flex-column flex-grow-1 py-2">
        {sidebarItems.map((item) => (
          <React.Fragment key={item.path}>
            {renderNavItem({
              ...item,
              badge: item.path === '/tasks' ? pendingTasks : 
                     item.path === '/compensations' ? pendingCompensations : undefined,
            })}
            {item.children?.map((child) => renderNavItem(child, true))}
          </React.Fragment>
        ))}
      </Nav>

      <div className="p-3 border-top border-secondary">
        <small className="text-muted">
          © 2026 TeamPanel
        </small>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop sidebar */}
      <div
        className="d-none d-lg-block bg-dark"
        style={{ width: '250px', minHeight: '100vh', position: 'fixed', left: 0, top: 0 }}
      >
        {sidebarContent}
      </div>

      {/* Mobile sidebar */}
      <Offcanvas show={show} onHide={onClose} placement="start" className="d-lg-none">
        <Offcanvas.Header closeButton className="bg-dark">
          <Offcanvas.Title className="text-light">TeamPanel</Offcanvas.Title>
        </Offcanvas.Header>
        <Offcanvas.Body className="p-0">
          {sidebarContent}
        </Offcanvas.Body>
      </Offcanvas>
    </>
  );
};

export default Sidebar;
