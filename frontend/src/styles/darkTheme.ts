// Dark Theme Styles for TeamPanel
// Import this file in main.tsx or App.tsx to enable dark theme

export const darkThemeStyles = `
  :root[data-theme='dark'] {
    --bs-body-bg: #1a1a2e;
    --bs-body-color: #eaeaea;
    --bs-card-bg: #16213e;
    --bs-card-border-color: #0f3460;
    --bs-modal-bg: #16213e;
    --bs-modal-header-border-color: #0f3460;
    --bs-modal-footer-border-color: #0f3460;
    --bs-table-bg: #16213e;
    --bs-table-color: #eaeaea;
    --bs-table-border-color: #0f3460;
    --bs-table-striped-bg: #1a2744;
    --bs-table-hover-bg: #1f3052;
    --bs-input-bg: #0f3460;
    --bs-input-color: #eaeaea;
    --bs-input-border-color: #1a4a8a;
    --bs-input-placeholder-color: #888;
    --bs-dropdown-bg: #16213e;
    --bs-dropdown-color: #eaeaea;
    --bs-dropdown-border-color: #0f3460;
    --bs-dropdown-link-hover-bg: #1a2744;
  }

  [data-theme='dark'] body {
    background-color: var(--bs-body-bg);
    color: var(--bs-body-color);
  }

  [data-theme='dark'] .card {
    background-color: var(--bs-card-bg);
    border-color: var(--bs-card-border-color);
    color: var(--bs-body-color);
  }

  [data-theme='dark'] .card-header,
  [data-theme='dark'] .card-footer {
    background-color: rgba(255, 255, 255, 0.05);
    border-color: var(--bs-card-border-color);
  }

  [data-theme='dark'] .modal-content {
    background-color: var(--bs-modal-bg);
    color: var(--bs-body-color);
  }

  [data-theme='dark'] .table {
    --bs-table-bg: var(--bs-table-bg);
    --bs-table-color: var(--bs-table-color);
    --bs-table-border-color: var(--bs-table-border-color);
  }

  [data-theme='dark'] .table-striped > tbody > tr:nth-of-type(odd) {
    --bs-table-accent-bg: var(--bs-table-striped-bg);
  }

  [data-theme='dark'] .table-hover > tbody > tr:hover {
    --bs-table-hover-bg: var(--bs-table-hover-bg);
  }

  [data-theme='dark'] .form-control,
  [data-theme='dark'] .form-select {
    background-color: var(--bs-input-bg);
    color: var(--bs-input-color);
    border-color: var(--bs-input-border-color);
  }

  [data-theme='dark'] .form-control::placeholder {
    color: var(--bs-input-placeholder-color);
  }

  [data-theme='dark'] .form-control:focus,
  [data-theme='dark'] .form-select:focus {
    background-color: var(--bs-input-bg);
    color: var(--bs-input-color);
    border-color: #3d7bbd;
    box-shadow: 0 0 0 0.25rem rgba(61, 123, 189, 0.25);
  }

  [data-theme='dark'] .dropdown-menu {
    background-color: var(--bs-dropdown-bg);
    border-color: var(--bs-dropdown-border-color);
  }

  [data-theme='dark'] .dropdown-item {
    color: var(--bs-dropdown-color);
  }

  [data-theme='dark'] .dropdown-item:hover,
  [data-theme='dark'] .dropdown-item:focus {
    background-color: var(--bs-dropdown-link-hover-bg);
    color: var(--bs-dropdown-color);
  }

  [data-theme='dark'] .border {
    border-color: var(--bs-card-border-color) !important;
  }

  [data-theme='dark'] .bg-light {
    background-color: #1a2744 !important;
  }

  [data-theme='dark'] .text-muted {
    color: #888 !important;
  }

  /* Custom scrollbar for dark theme */
  [data-theme='dark'] ::-webkit-scrollbar {
    width: 8px;
    height: 8px;
  }

  [data-theme='dark'] ::-webkit-scrollbar-track {
    background: #1a1a2e;
  }

  [data-theme='dark'] ::-webkit-scrollbar-thumb {
    background: #0f3460;
    border-radius: 4px;
  }

  [data-theme='dark'] ::-webkit-scrollbar-thumb:hover {
    background: #1a4a8a;
  }
`;

// Hook to toggle dark theme
export const useDarkTheme = () => {
  const toggleDarkTheme = () => {
    const currentTheme = document.documentElement.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme);
  };

  const initTheme = () => {
    const savedTheme = localStorage.getItem('theme') || 'light';
    document.documentElement.setAttribute('data-theme', savedTheme);
  };

  return { toggleDarkTheme, initTheme };
};

export default darkThemeStyles;
