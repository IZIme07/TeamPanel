import React from 'react';

interface ProjectData {
  id: string;
  name: string;
  hours: number;
  cost: number;
  budget: number;
}

interface WeeklyData {
  week: string;
  hours: number;
  cost: number;
}

interface ChartsProps {
  projects: ProjectData[];
  weeklyData: WeeklyData[];
}

const Charts: React.FC<ChartsProps> = ({ projects, weeklyData }) => {
  // Calculate max values for scaling
  const maxHours = Math.max(...projects.map((p) => p.hours));
  const maxCost = Math.max(...projects.map((p) => Math.max(p.cost, p.budget)));
  const maxWeeklyHours = Math.max(...weeklyData.map((w) => w.hours));

  // Calculate total for pie chart
  const totalCost = projects.reduce((sum, p) => sum + p.cost, 0);

  // Generate pie chart segments
  let currentAngle = 0;
  const pieColors = ['#066bf9', '#00d4ff', '#8b5cf6', '#10b981', '#f59e0b'];
  const pieSegments = projects.map((project, index) => {
    const percentage = (project.cost / totalCost) * 100;
    const angle = (percentage / 100) * 360;
    const startAngle = currentAngle;
    const endAngle = currentAngle + angle;
    currentAngle = endAngle;

    // Calculate SVG path for pie segment
    const startRad = (startAngle - 90) * (Math.PI / 180);
    const endRad = (endAngle - 90) * (Math.PI / 180);
    const x1 = 50 + 40 * Math.cos(startRad);
    const y1 = 50 + 40 * Math.sin(startRad);
    const x2 = 50 + 40 * Math.cos(endRad);
    const y2 = 50 + 40 * Math.sin(endRad);
    const largeArc = angle > 180 ? 1 : 0;

    const path = `M 50 50 L ${x1} ${y1} A 40 40 0 ${largeArc} 1 ${x2} ${y2} Z`;

    return {
      ...project,
      percentage,
      color: pieColors[index % pieColors.length],
      path,
    };
  });

  return (
    <div className="flex flex-col gap-6">
      {/* Cost Efficiency by Project - Bar Chart */}
      <div className="glass-panel rounded-xl p-6 border border-slate-700/50 shadow-lg animate-fade-in">
        <div className="flex justify-between items-end mb-6">
          <div>
            <h3 className="text-white font-display text-lg font-semibold">Cost Efficiency by Project</h3>
            <p className="text-slate-400 text-sm">Budget vs Actual Spend (Last 30 Days)</p>
          </div>
          <button className="text-primary text-sm font-medium hover:text-white transition-colors flex items-center gap-1">
            View Details <span className="material-symbols-outlined text-sm">arrow_forward</span>
          </button>
        </div>
        <div className="h-48 flex items-end gap-6 relative px-2">
          {/* Grid Lines */}
          <div className="absolute inset-0 flex flex-col justify-between pointer-events-none z-0">
            {[...Array(4)].map((_, i) => (
              <div
                key={i}
                className="w-full h-px bg-slate-800 border-t border-dashed border-slate-700"
              ></div>
            ))}
          </div>

          {/* Bars */}
          {projects.map((project) => {
            const budgetHeight = (project.budget / maxCost) * 100;
            const costHeight = (project.cost / maxCost) * 100;
            const isOverBudget = project.cost > project.budget;

            return (
              <div
                key={project.id}
                className="flex-1 flex flex-col justify-end items-center gap-2 z-10 group"
              >
                <div className="w-full flex gap-1 items-end h-full">
                  {/* Budget Bar */}
                  <div className="flex-1 bg-slate-700/50 rounded-t-sm transition-colors relative group-hover:bg-slate-600">
                    <div
                      className="absolute -top-6 left-1/2 -translate-x-1/2 text-[10px] text-slate-400 opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap"
                    >
                      Budget: ${(project.budget / 1000).toFixed(0)}k
                    </div>
                    <div className="absolute bottom-0 w-full" style={{ height: `${budgetHeight}%` }}></div>
                  </div>
                  {/* Cost Bar */}
                  <div
                    className={`flex-1 rounded-t-sm relative transition-all group-hover:brightness-110 ${
                      isOverBudget
                        ? 'bg-gradient-to-t from-red-500/20 to-red-500 shadow-[0_0_15px_rgba(239,68,68,0.3)]'
                        : 'bg-gradient-to-t from-primary/20 to-primary shadow-[0_0_15px_rgba(6,107,249,0.3)]'
                    }`}
                    style={{ height: `${costHeight}%` }}
                  >
                    <div
                      className={`absolute -top-6 left-1/2 -translate-x-1/2 text-[10px] font-bold opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap ${
                        isOverBudget ? 'text-red-400' : 'text-white'
                      }`}
                    >
                      ${(project.cost / 1000).toFixed(0)}k{isOverBudget ? ' (!)' : ''}
                    </div>
                  </div>
                </div>
                <span className="text-xs text-slate-400 font-display">{project.name}</span>
              </div>
            );
          })}
        </div>
      </div>

      {/* Hours by Project & Weekly Trend - Two Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Hours by Project - Horizontal Bar Chart */}
        <div className="glass-panel rounded-xl p-6 border border-slate-700/50 shadow-lg animate-fade-in">
          <div className="flex justify-between items-center mb-6">
            <div>
              <h3 className="text-white font-display text-lg font-semibold">Hours by Project</h3>
              <p className="text-slate-400 text-sm">Total hours logged per project</p>
            </div>
          </div>
          <div className="space-y-4">
            {projects.map((project, index) => {
              const percentage = (project.hours / maxHours) * 100;
              return (
                <div key={project.id} className="group">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-sm text-slate-300 font-medium">{project.name}</span>
                    <span className="text-xs text-slate-400 font-mono">{project.hours}h</span>
                  </div>
                  <div className="w-full bg-slate-800 h-3 rounded-full overflow-hidden">
                    <div
                      className="h-full rounded-full transition-all duration-500 group-hover:brightness-110"
                      style={{
                        width: `${percentage}%`,
                        background: `linear-gradient(90deg, ${pieColors[index % pieColors.length]}20, ${pieColors[index % pieColors.length]})`,
                        boxShadow: `0 0 10px ${pieColors[index % pieColors.length]}60`,
                      }}
                    ></div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Cost Distribution - Pie Chart */}
        <div className="glass-panel rounded-xl p-6 border border-slate-700/50 shadow-lg animate-fade-in">
          <div className="flex justify-between items-center mb-6">
            <div>
              <h3 className="text-white font-display text-lg font-semibold">Cost Distribution</h3>
              <p className="text-slate-400 text-sm">Percentage of total cost by project</p>
            </div>
          </div>
          <div className="flex items-center gap-6">
            {/* SVG Pie Chart */}
            <div className="relative w-32 h-32 flex-shrink-0">
              <svg viewBox="0 0 100 100" className="w-full h-full transform -rotate-90">
                {pieSegments.map((segment) => (
                  <path
                    key={segment.id}
                    d={segment.path}
                    fill={segment.color}
                    className="transition-all duration-300 hover:opacity-80 cursor-pointer"
                    style={{
                      filter: `drop-shadow(0 0 4px ${segment.color}80)`,
                    }}
                  />
                ))}
              </svg>
              {/* Center hole for donut effect */}
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="w-16 h-16 bg-card-dark rounded-full flex items-center justify-center">
                  <span className="text-xs text-slate-400 font-medium">Total</span>
                </div>
              </div>
            </div>

            {/* Legend */}
            <div className="flex-1 space-y-2">
              {pieSegments.map((segment) => (
                <div key={segment.id} className="flex items-center gap-2 group cursor-pointer">
                  <div
                    className="w-3 h-3 rounded-sm flex-shrink-0"
                    style={{
                      backgroundColor: segment.color,
                      boxShadow: `0 0 6px ${segment.color}80`,
                    }}
                  ></div>
                  <span className="text-xs text-slate-300 group-hover:text-white transition-colors">
                    {segment.name}
                  </span>
                  <span className="text-xs text-slate-500 font-mono ml-auto">
                    {segment.percentage.toFixed(1)}%
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Weekly Trend - Line Chart */}
      <div className="glass-panel rounded-xl p-6 border border-slate-700/50 shadow-lg animate-fade-in">
        <div className="flex justify-between items-center mb-6">
          <div>
            <h3 className="text-white font-display text-lg font-semibold">Weekly Trend</h3>
            <p className="text-slate-400 text-sm">Hours and cost over the last 4 weeks</p>
          </div>
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 rounded-full bg-primary shadow-[0_0_6px_rgba(6,107,249,0.8)]"></div>
              <span className="text-xs text-slate-400">Hours</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 rounded-full bg-accent-cyan shadow-[0_0_6px_rgba(0,212,255,0.8)]"></div>
              <span className="text-xs text-slate-400">Cost</span>
            </div>
          </div>
        </div>
        <div className="h-40 relative">
          {/* Grid Lines */}
          <div className="absolute inset-0 flex flex-col justify-between pointer-events-none z-0">
            {[...Array(5)].map((_, i) => (
              <div
                key={i}
                className="w-full h-px bg-slate-800 border-t border-dashed border-slate-700"
              ></div>
            ))}
          </div>

          {/* SVG Line Chart */}
          <svg viewBox="0 0 400 150" className="w-full h-full relative z-10">
            {/* Hours Line */}
            <defs>
              <linearGradient id="hoursGradient" x1="0%" y1="0%" x2="0%" y2="100%">
                <stop offset="0%" stopColor="#066bf9" stopOpacity="0.3" />
                <stop offset="100%" stopColor="#066bf9" stopOpacity="0" />
              </linearGradient>
              <linearGradient id="costGradient" x1="0%" y1="0%" x2="0%" y2="100%">
                <stop offset="0%" stopColor="#00d4ff" stopOpacity="0.3" />
                <stop offset="100%" stopColor="#00d4ff" stopOpacity="0" />
              </linearGradient>
            </defs>

            {/* Hours Area */}
            <path
              d={`M 0 150 L ${weeklyData
                .map((d, i) => `${(i / (weeklyData.length - 1)) * 400} ${150 - (d.hours / maxWeeklyHours) * 120}`)
                .join(' L ')} L 400 150 Z`}
              fill="url(#hoursGradient)"
            />

            {/* Hours Line */}
            <polyline
              fill="none"
              stroke="#066bf9"
              strokeWidth="2"
              points={weeklyData
                .map((d, i) => `${(i / (weeklyData.length - 1)) * 400},${150 - (d.hours / maxWeeklyHours) * 120}`)
                .join(' ')}
              className="drop-shadow-[0_0_4px_rgba(6,107,249,0.8)]"
            />

            {/* Hours Points */}
            {weeklyData.map((d, i) => (
              <circle
                key={`hours-${i}`}
                cx={(i / (weeklyData.length - 1)) * 400}
                cy={150 - (d.hours / maxWeeklyHours) * 120}
                r="4"
                fill="#066bf9"
                className="hover:r-6 transition-all cursor-pointer"
                style={{ filter: 'drop-shadow(0 0 4px rgba(6,107,249,0.8))' }}
              />
            ))}

            {/* Cost Line */}
            <polyline
              fill="none"
              stroke="#00d4ff"
              strokeWidth="2"
              strokeDasharray="4 2"
              points={weeklyData
                .map((d, i) => `${(i / (weeklyData.length - 1)) * 400},${150 - (d.cost / 36000) * 120}`)
                .join(' ')}
              className="drop-shadow-[0_0_4px_rgba(0,212,255,0.8)]"
            />

            {/* Cost Points */}
            {weeklyData.map((d, i) => (
              <circle
                key={`cost-${i}`}
                cx={(i / (weeklyData.length - 1)) * 400}
                cy={150 - (d.cost / 36000) * 120}
                r="4"
                fill="#00d4ff"
                className="hover:r-6 transition-all cursor-pointer"
                style={{ filter: 'drop-shadow(0 0 4px rgba(0,212,255,0.8))' }}
              />
            ))}
          </svg>

          {/* X-axis Labels */}
          <div className="absolute bottom-0 left-0 right-0 flex justify-between pointer-events-none">
            {weeklyData.map((d, i) => (
              <span key={i} className="text-[10px] text-slate-500 font-mono">
                {d.week}
              </span>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Charts;
