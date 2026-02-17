import React, { useState } from 'react';
import ProjectStats from './ProjectStats';
import TeamHeatmap from './TeamHeatmap';
import Charts from './Charts';

type PeriodFilter = 'day' | 'week' | 'month' | 'all';

interface StatsData {
  totalHours: number;
  totalCost: number;
  activeProjects: number;
  teamMembers: number;
}

interface ProjectData {
  id: string;
  name: string;
  hours: number;
  cost: number;
  budget: number;
}

interface EmployeeData {
  id: string;
  name: string;
  avatar: string;
  commits: number;
  hours: number;
  activity: number[][];
}

// Mock data - replace with API calls
const mockStats: StatsData = {
  totalHours: 1240,
  totalCost: 124500,
  activeProjects: 5,
  teamMembers: 28,
};

const mockProjects: ProjectData[] = [
  { id: '1', name: 'Alpha', hours: 320, cost: 32000, budget: 40000 },
  { id: '2', name: 'Beta', hours: 450, cost: 52000, budget: 55000 },
  { id: '3', name: 'Gamma', hours: 180, cost: 24000, budget: 20000 },
  { id: '4', name: 'Delta', hours: 380, cost: 45000, budget: 60000 },
  { id: '5', name: 'Omega', hours: 210, cost: 21000, budget: 35000 },
];

const mockEmployees: EmployeeData[] = [
  {
    id: '1',
    name: 'Sarah Jenkins',
    avatar: 'https://i.pravatar.cc/150?img=1',
    commits: 45,
    hours: 42,
    activity: [
      [3, 12, 7, 0, 18, 0, 0],
      [5, 8, 15, 3, 10, 0, 2],
      [2, 6, 9, 1, 14, 0, 0],
      [8, 11, 4, 0, 20, 1, 0],
    ],
  },
  {
    id: '2',
    name: 'Mike Chen',
    avatar: 'https://i.pravatar.cc/150?img=2',
    commits: 38,
    hours: 38,
    activity: [
      [0, 3, 4, 12, 8, 0, 0],
      [2, 5, 7, 9, 6, 0, 1],
      [1, 4, 11, 5, 9, 0, 0],
      [3, 7, 6, 15, 4, 2, 0],
    ],
  },
  {
    id: '3',
    name: 'Alex Rivera',
    avatar: 'https://i.pravatar.cc/150?img=3',
    commits: 52,
    hours: 45,
    activity: [
      [18, 8, 14, 3, 0, 5, 9],
      [12, 6, 10, 2, 1, 8, 11],
      [15, 9, 7, 4, 0, 6, 13],
      [20, 11, 5, 1, 2, 10, 8],
    ],
  },
  {
    id: '4',
    name: 'Emma Wilson',
    avatar: 'https://i.pravatar.cc/150?img=4',
    commits: 31,
    hours: 35,
    activity: [
      [0, 0, 4, 5, 8, 12, 15],
      [1, 2, 6, 7, 10, 9, 11],
      [0, 1, 3, 4, 7, 14, 18],
      [2, 0, 5, 6, 9, 11, 13],
    ],
  },
];

const weeklyData = [
  { week: 'Week 1', hours: 280, cost: 28000 },
  { week: 'Week 2', hours: 320, cost: 32000 },
  { week: 'Week 3', hours: 290, cost: 29000 },
  { week: 'Week 4', hours: 350, cost: 35500 },
];

const Analytics: React.FC = () => {
  const [period, setPeriod] = useState<PeriodFilter>('week');
  const [selectedProject, setSelectedProject] = useState<string>('all');
  const [selectedEmployee, setSelectedEmployee] = useState<string>('all');

  const handleExportCSV = () => {
    // CSV export logic
    const headers = ['Project', 'Hours', 'Cost', 'Budget'];
    const rows = mockProjects.map((p) => [p.name, p.hours, p.cost, p.budget]);
    const csvContent = [headers, ...rows].map((e) => e.join(',')).join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `analytics-${period}-${new Date().toISOString().split('T')[0]}.csv`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const handleExportXLSX = () => {
    // Simple XLSX-like export (HTML table)
    const table = `
      <table border="1">
        <tr><th>Project</th><th>Hours</th><th>Cost</th><th>Budget</th></tr>
        ${mockProjects.map((p) => `<tr><td>${p.name}</td><td>${p.hours}</td><td>$${p.cost}</td><td>$${p.budget}</td></tr>`).join('')}
      </table>
    `;
    const blob = new Blob([table], { type: 'application/vnd.ms-excel' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `analytics-${period}-${new Date().toISOString().split('T')[0]}.xls`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  return (
    <div className="flex flex-1 overflow-hidden bg-background-dark">
      <main className="flex-1 flex flex-col h-full overflow-hidden relative">
        {/* Decorative light bloom */}
        <div className="absolute top-[-10%] right-[10%] w-[500px] h-[500px] bg-primary/5 rounded-full blur-[120px] pointer-events-none z-0"></div>

        {/* Header */}
        <header className="flex-shrink-0 h-20 px-8 flex items-center justify-between border-b border-slate-800 bg-[#0f1723]/80 backdrop-blur-sm z-10">
          <div>
            <h2 className="text-white font-display text-2xl font-bold tracking-tight">Analytics Dashboard</h2>
            <p className="text-slate-400 text-sm">Real-time insights into team velocity and project health.</p>
          </div>
          <div className="flex items-center gap-4">
            {/* Time Range Filter */}
            <div className="flex p-1 bg-card-dark border border-slate-700 rounded-lg">
              {(['day', 'week', 'month', 'all'] as PeriodFilter[]).map((p) => (
                <button
                  key={p}
                  onClick={() => setPeriod(p)}
                  className={`px-4 py-1.5 text-xs font-display font-medium transition-all rounded-md capitalize ${
                    period === p
                      ? 'bg-primary text-white shadow-glow'
                      : 'text-slate-400 hover:text-white'
                  }`}
                >
                  {p}
                </button>
              ))}
            </div>

            {/* Project Filter */}
            <select
              value={selectedProject}
              onChange={(e) => setSelectedProject(e.target.value)}
              className="bg-card-dark border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white focus:outline-none focus:border-primary/50 cursor-pointer"
            >
              <option value="all">All Projects</option>
              {mockProjects.map((project) => (
                <option key={project.id} value={project.id}>
                  {project.name}
                </option>
              ))}
            </select>

            {/* Employee Filter */}
            <select
              value={selectedEmployee}
              onChange={(e) => setSelectedEmployee(e.target.value)}
              className="bg-card-dark border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white focus:outline-none focus:border-primary/50 cursor-pointer"
            >
              <option value="all">All Employees</option>
              {mockEmployees.map((emp) => (
                <option key={emp.id} value={emp.id}>
                  {emp.name}
                </option>
              ))}
            </select>

            {/* Export Buttons */}
            <div className="flex items-center gap-2">
              <button
                onClick={handleExportCSV}
                className="flex items-center gap-2 bg-card-dark hover:bg-slate-700 border border-slate-700 text-slate-300 hover:text-white px-3 py-1.5 rounded-lg text-xs font-medium transition-all"
              >
                <span className="material-symbols-outlined text-[16px]">download</span>
                CSV
              </button>
              <button
                onClick={handleExportXLSX}
                className="flex items-center gap-2 bg-card-dark hover:bg-slate-700 border border-slate-700 text-slate-300 hover:text-white px-3 py-1.5 rounded-lg text-xs font-medium transition-all"
              >
                <span className="material-symbols-outlined text-[16px]">table_chart</span>
                XLSX
              </button>
            </div>
          </div>
        </header>

        {/* Dashboard Content */}
        <div className="flex-1 overflow-y-auto p-8 z-10">
          <div className="grid grid-cols-12 gap-6 max-w-[1600px] mx-auto">
            {/* KPI Cards Row */}
            <div className="col-span-12 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-2">
              {/* Card 1 - Total Cost */}
              <div className="group relative overflow-hidden rounded-xl bg-card-dark border border-slate-800 p-5 hover:border-primary/30 transition-all duration-300 hover:shadow-glow hover:-translate-y-1 animate-fade-in">
                <div className="flex justify-between items-start mb-4">
                  <div>
                    <p className="text-slate-400 text-sm font-medium mb-1">Total Project Cost</p>
                    <h3 className="text-white font-display text-3xl font-bold tracking-tight">
                      ${mockStats.totalCost.toLocaleString()}
                    </h3>
                  </div>
                  <div className="p-2 rounded-lg bg-emerald-500/10 text-emerald-400">
                    <span className="material-symbols-outlined">trending_up</span>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-emerald-400 text-sm font-bold font-display">+12%</span>
                  <span className="text-slate-500 text-sm">vs last week</span>
                </div>
                {/* Subtle Background Chart */}
                <div className="absolute bottom-0 right-0 w-24 h-16 opacity-10">
                  <svg className="w-full h-full fill-primary" viewBox="0 0 100 50">
                    <path d="M0 50 L20 30 L40 40 L60 10 L80 20 L100 0 L100 50 Z"></path>
                  </svg>
                </div>
              </div>

              {/* Card 2 - Billable Hours */}
              <div className="group relative overflow-hidden rounded-xl bg-card-dark border border-slate-800 p-5 hover:border-primary/30 transition-all duration-300 hover:shadow-glow hover:-translate-y-1 animate-fade-in" style={{ animationDelay: '0.1s' }}>
                <div className="flex justify-between items-start mb-4">
                  <div>
                    <p className="text-slate-400 text-sm font-medium mb-1">Billable Hours</p>
                    <h3 className="text-white font-display text-3xl font-bold tracking-tight">
                      {mockStats.totalHours.toLocaleString()}h
                    </h3>
                  </div>
                  <div className="p-2 rounded-lg bg-primary/10 text-primary">
                    <span className="material-symbols-outlined">schedule</span>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-emerald-400 text-sm font-bold font-display">+5%</span>
                  <span className="text-slate-500 text-sm">vs last week</span>
                </div>
              </div>

              {/* Card 3 - Efficiency Score */}
              <div className="group relative overflow-hidden rounded-xl bg-card-dark border border-slate-800 p-5 hover:border-primary/30 transition-all duration-300 hover:shadow-glow hover:-translate-y-1 animate-fade-in" style={{ animationDelay: '0.2s' }}>
                <div className="flex justify-between items-start mb-4">
                  <div>
                    <p className="text-slate-400 text-sm font-medium mb-1">Efficiency Score</p>
                    <h3 className="text-white font-display text-3xl font-bold tracking-tight">
                      94<span className="text-slate-500 text-lg font-normal">/100</span>
                    </h3>
                  </div>
                  <div className="p-2 rounded-lg bg-purple-500/10 text-purple-400">
                    <span className="material-symbols-outlined">speed</span>
                  </div>
                </div>
                <div className="w-full bg-slate-800 h-1.5 rounded-full mt-2 overflow-hidden">
                  <div className="bg-gradient-to-r from-purple-500 to-accent-cyan h-full rounded-full w-[94%] shadow-[0_0_10px_rgba(168,85,247,0.5)]"></div>
                </div>
              </div>

              {/* Card 4 - Active Contributors */}
              <div className="group relative overflow-hidden rounded-xl bg-card-dark border border-slate-800 p-5 hover:border-primary/30 transition-all duration-300 hover:shadow-glow hover:-translate-y-1 animate-fade-in" style={{ animationDelay: '0.3s' }}>
                <div className="flex justify-between items-start mb-4">
                  <div>
                    <p className="text-slate-400 text-sm font-medium mb-1">Active Contributors</p>
                    <h3 className="text-white font-display text-3xl font-bold tracking-tight">
                      {mockStats.teamMembers}
                    </h3>
                  </div>
                  <div className="p-2 rounded-lg bg-accent-cyan/10 text-accent-cyan">
                    <span className="material-symbols-outlined">groups</span>
                  </div>
                </div>
                <div className="flex -space-x-2 mt-1">
                  {mockEmployees.slice(0, 4).map((emp) => (
                    <img
                      key={emp.id}
                      alt={emp.name}
                      className="w-8 h-8 rounded-full border-2 border-card-dark"
                      src={emp.avatar}
                    />
                  ))}
                  <div className="w-8 h-8 rounded-full border-2 border-card-dark bg-slate-700 flex items-center justify-center text-[10px] font-bold text-white">
                    +{mockStats.teamMembers - 4}
                  </div>
                </div>
              </div>
            </div>

            {/* Main Content - Heatmap and Charts */}
            <div className="col-span-12 lg:col-span-8 flex flex-col gap-6">
              {/* Team Heatmap */}
              <TeamHeatmap employees={mockEmployees} />

              {/* Charts */}
              <Charts projects={mockProjects} weeklyData={weeklyData} />
            </div>

            {/* Right Column - Project Stats */}
            <div className="col-span-12 lg:col-span-4">
              <ProjectStats projects={mockProjects} employees={mockEmployees} />
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};

export default Analytics;
