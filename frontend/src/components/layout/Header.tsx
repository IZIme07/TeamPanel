import React from 'react';
import { Link, useLocation } from 'react-router-dom';

interface HeaderProps {
  userName?: string;
}

export const Header: React.FC<HeaderProps> = ({ userName = 'Admin User' }) => {
  const location = useLocation();

  const navItems = [
    { path: '/compensations', label: 'Approvals', icon: 'approval' },
    { path: '/reports', label: 'Reports', icon: 'assignment' },
    { path: '/tasks', label: 'Tasks', icon: 'task' },
    { path: '/analytics', label: 'Analytics', icon: 'insights' },
  ];

  return (
    <header className="h-16 border-b border-border-dark bg-surface flex items-center justify-between px-6 shrink-0 z-20 relative">
      {/* Logo & Navigation */}
      <div className="flex items-center gap-6">
        <div className="flex items-center gap-2 text-primary">
          <span className="material-symbols-outlined text-3xl">hub</span>
          <h1 className="text-xl font-bold tracking-tight text-white uppercase">
            TeamPanel <span className="text-slate-500 text-sm font-normal">// v1.0</span>
          </h1>
        </div>
        
        <nav className="hidden md:flex items-center gap-1 ml-8">
          {navItems.map((item) => (
            <Link
              key={item.path}
              to={item.path}
              className={`px-3 py-2 text-sm font-medium transition-colors flex items-center gap-2 rounded ${
                location.pathname === item.path
                  ? 'text-white bg-slate-800/50'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              <span className="material-symbols-outlined text-sm">{item.icon}</span>
              {item.label}
            </Link>
          ))}
        </nav>
      </div>

      {/* Right side */}
      <div className="flex items-center gap-4">
        {/* Search */}
        <div className="relative group">
          <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-500 group-focus-within:text-primary">
            <span className="material-symbols-outlined text-lg">search</span>
          </div>
          <input
            type="text"
            placeholder="Search..."
            className="bg-surface-darker border border-border-dark text-slate-200 text-sm rounded-lg focus:ring-primary focus:border-primary block w-64 pl-10 p-2 placeholder-slate-600 transition-all"
          />
        </div>

        {/* Notifications */}
        <button className="relative p-2 text-slate-400 hover:text-white transition-colors">
          <span className="absolute top-2 right-2 w-2 h-2 bg-primary rounded-full animate-pulse"></span>
          <span className="material-symbols-outlined">notifications</span>
        </button>

        {/* User Avatar */}
        <div
          className="w-8 h-8 rounded-full bg-slate-700 overflow-hidden border border-slate-600 flex items-center justify-center text-xs font-semibold text-slate-200"
          title={userName}
        >
          {userName.slice(0, 1).toUpperCase()}
        </div>
      </div>
    </header>
  );
};
