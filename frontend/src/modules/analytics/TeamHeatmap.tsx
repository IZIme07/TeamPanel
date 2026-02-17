import React, { useState } from 'react';

interface EmployeeData {
  id: string;
  name: string;
  avatar: string;
  commits: number;
  hours: number;
  activity: number[][];
}

interface TeamHeatmapProps {
  employees: EmployeeData[];
}

const daysOfWeek = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

const getActivityColor = (commits: number): string => {
  if (commits === 0) return 'bg-slate-800';
  if (commits <= 3) return 'bg-primary/20';
  if (commits <= 7) return 'bg-primary/50';
  if (commits <= 12) return 'bg-primary shadow-[0_0_8px_rgba(6,107,249,0.6)]';
  return 'bg-accent-cyan shadow-[0_0_10px_rgba(0,212,255,0.8)]';
};

const TeamHeatmap: React.FC<TeamHeatmapProps> = ({ employees }) => {
  const [selectedCell, setSelectedCell] = useState<{
    employee: string;
    day: string;
    commits: number;
  } | null>(null);

  return (
    <div className="glass-panel rounded-xl p-6 border border-slate-700/50 shadow-lg relative overflow-hidden animate-fade-in">
      {/* Header */}
      <div className="flex justify-between items-center mb-6">
        <div>
          <h3 className="text-white font-display text-lg font-semibold">Employee Contribution Heatmap</h3>
          <p className="text-slate-400 text-sm">Code commit intensity across the team</p>
        </div>
        <div className="flex items-center gap-2 text-xs text-slate-400">
          <span>Less</span>
          <div className="flex gap-1">
            <div className="w-3 h-3 rounded-sm bg-slate-800"></div>
            <div className="w-3 h-3 rounded-sm bg-primary/20"></div>
            <div className="w-3 h-3 rounded-sm bg-primary/50"></div>
            <div className="w-3 h-3 rounded-sm bg-primary"></div>
            <div className="w-3 h-3 rounded-sm bg-accent-cyan shadow-[0_0_5px_rgba(0,212,255,0.8)]"></div>
          </div>
          <span>More</span>
        </div>
      </div>

      {/* Heatmap Grid */}
      <div className="overflow-x-auto pb-2">
        <div className="min-w-[600px] flex flex-col gap-1.5">
          {/* Days Header */}
          <div className="flex gap-1.5 ml-32 mb-2">
            {daysOfWeek.map((day) => (
              <span key={day} className="w-8 text-center text-xs text-slate-500 font-mono">
                {day}
              </span>
            ))}
            {/* Repeat for visual effect */}
            {daysOfWeek.slice(0, 5).map((day) => (
              <span key={`${day}-2`} className="w-8 text-center text-xs text-slate-500 font-mono opacity-50">
                {day}
              </span>
            ))}
          </div>

          {/* Employee Rows */}
          {employees.map((employee, empIndex) => (
            <div key={employee.id} className="flex items-center gap-3 group/row">
              <div className="w-28 flex items-center gap-2 justify-end">
                <span className="text-xs text-slate-300 font-medium truncate">{employee.name}</span>
                <div className="size-6 rounded-full bg-slate-700 overflow-hidden flex-shrink-0">
                  <img alt={employee.name} className="w-full h-full object-cover" src={employee.avatar} />
                </div>
              </div>
              <div className="flex gap-1.5">
                {/* Activity cells - using first week data */}
                {employee.activity[empIndex % employee.activity.length].map((commits, dayIndex) => (
                  <div
                    key={dayIndex}
                    className={`w-8 h-8 rounded transition-all cursor-pointer hover:ring-1 hover:ring-white/50 ${getActivityColor(
                      commits
                    )}`}
                    onClick={() =>
                      setSelectedCell({
                        employee: employee.name,
                        day: daysOfWeek[dayIndex],
                        commits,
                      })
                    }
                    title={`${commits} commits`}
                  ></div>
                ))}
                {/* Repeat for visual effect */}
                {employee.activity[(empIndex + 1) % employee.activity.length].slice(0, 5).map((commits, dayIndex) => (
                  <div
                    key={`repeat-${dayIndex}`}
                    className={`w-8 h-8 rounded transition-all cursor-pointer opacity-50 ${getActivityColor(commits)}`}
                    title={`${commits} commits`}
                  ></div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Tooltip for selected cell */}
      {selectedCell && (
        <div className="absolute bottom-4 left-4 bg-card-dark border border-slate-700 rounded-lg px-4 py-2 shadow-lg z-10">
          <p className="text-sm text-white">
            <span className="font-medium">{selectedCell.employee}</span> -{' '}
            <span className="text-primary">{selectedCell.commits} commits</span> on{' '}
            <span className="text-slate-400">{selectedCell.day}</span>
          </p>
        </div>
      )}
    </div>
  );
};

export default TeamHeatmap;
