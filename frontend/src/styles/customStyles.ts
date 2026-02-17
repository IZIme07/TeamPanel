// Additional custom styles for TeamPanel

export const customStyles = `
  /* Cursor pointer for sortable table headers */
  .cursor-pointer {
    cursor: pointer;
  }

  /* Approval indicator sizes */
  .indicator-sm {
    font-size: 0.75rem;
  }

  .indicator-md {
    font-size: 0.875rem;
  }

  .indicator-lg {
    font-size: 1rem;
  }

  /* Pulse animation for overdue badges */
  @keyframes pulse {
    0%, 100% {
      opacity: 1;
    }
    50% {
      opacity: 0.5;
    }
  }

  .animate-pulse {
    animation: pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
  }

  /* Sidebar transition */
  .sidebar-transition {
    transition: transform 0.3s ease-in-out;
  }

  /* Card hover effect */
  .card-hover {
    transition: transform 0.2s ease, box-shadow 0.2s ease;
  }

  .card-hover:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  }

  /* Loading overlay */
  .loading-overlay {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background: rgba(255, 255, 255, 0.8);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 1000;
  }

  /* Status badge custom colors */
  .badge-soft-success {
    background-color: rgba(25, 135, 84, 0.1);
    color: #198754;
  }

  .badge-soft-danger {
    background-color: rgba(220, 53, 69, 0.1);
    color: #dc3545;
  }

  .badge-soft-warning {
    background-color: rgba(255, 193, 7, 0.1);
    color: #ffc107;
  }

  .badge-soft-info {
    background-color: rgba(13, 202, 240, 0.1);
    color: #0dcaf0;
  }

  .badge-soft-primary {
    background-color: rgba(13, 110, 253, 0.1);
    color: #0d6efd;
  }

  /* Form validation improvements */
  .form-control.is-invalid,
  .form-select.is-invalid {
    border-color: #dc3545;
  }

  .form-control.is-invalid:focus,
  .form-select.is-invalid:focus {
    border-color: #dc3545;
    box-shadow: 0 0 0 0.25rem rgba(220, 53, 69, 0.25);
  }

  /* Responsive table wrapper */
  .table-responsive {
    border-radius: 0.375rem;
  }

  /* Button group spacing */
  .btn-group-gap > * {
    margin-right: 0.5rem;
  }

  .btn-group-gap > *:last-child {
    margin-right: 0;
  }

  /* Text truncation */
  .text-truncate-2 {
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }

  .text-truncate-3 {
    display: -webkit-box;
    -webkit-line-clamp: 3;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }

  /* Main content area with sidebar offset */
  @media (min-width: 992px) {
    .main-with-sidebar {
      margin-left: 250px;
    }
  }

  /* Footer styles */
  footer {
    background-color: #f8f9fa;
  }

  /* Modal backdrop customization */
  .modal-backdrop {
    --bs-backdrop-bg: #000;
    --bs-backdrop-opacity: 0.5;
  }

  /* Progress bar animation */
  .progress-bar {
    transition: width 0.6s ease;
  }

  /* Card body min height for consistent layout */
  .card-body-min {
    min-height: 120px;
  }
`;

export default customStyles;
