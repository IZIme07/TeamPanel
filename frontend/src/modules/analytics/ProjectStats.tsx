import React from 'react';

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
}

interface ProjectStatsProps {
  projects: ProjectData[];
  employees: EmployeeData[];
}

const ProjectStats: React.FC<ProjectStatsProps> = ({ projects, employees }) => {
  // Calculate top contributors
  const topContributors = [...employees].sort((a, b) => b.commits - a.commits).slice(0, 5);

  // Calculate budget status
  const getBudgetStatus = (cost: number, budget: number) => {
    const percentage = (cost / budget) * 100;
    if (percentage > 100) return { status: 'over', color: 'text-red-400', bg: 'bg-red-500' };
    if (percentage > 85) return { status: 'warning', color: 'text-yellow-400', bg: 'bg-yellow-500' };
    return { status: 'good', color: 'text-emerald-400', bg: 'bg-emerald-500' };
  };

  return (
    <div className="flex flex-col gap-6">
      {/* Top Contributors */}
      <div className="glass-panel rounded-xl p-6 border border-slate-700/50 shadow-lg">
        <h3 className="text-white font-display text-lg font-semibold mb-4">Top Contributors</h3>
        <div className="flex flex-col gap-4">
          {topContributors.map((employee, index) => (
            <div key={employee.id} className="flex items-center justify-between group cursor-pointer">
              <div className="flex items-center gap-3">
                <div className="relative">
                  <img
                    alt={employee.name}
                    className="size-10 rounded-full border border-slate-700"
                    src={employee.avatar}
                  />
                  <div className="absolute -bottom-1 -right-1 size-4 bg-card-dark rounded-full flex items-center justify-center">
                    <div
                      className={`size-2.5 rounded-full ${
                        index === 0 ? 'bg-emerald-500' : index === 1 ? 'bg-emerald-500' : 'bg-yellow-500'
                      }`}
                    ></div>
                  </div>
                </div>
                <div>
                  <p className="text-white text-sm font-medium group-hover:text-primary transition-colors">
                    {employee.name}
                  </p>
                  <p className="text-slate-500 text-xs">
                    {index === 0 ? 'Senior Dev' : index === 1 ? 'Frontend Lead' : 'DevOps Engineer'}
                  </p>
                </div>
              </div>
              <div className="text-right">
                <p className="text-white font-mono text-sm">{employee.commits}</p>
                <p className="text-slate-500 text-[10px]">Commits</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Project Budget Status */}
      <div className="glass-panel rounded-xl p-6 border border-slate-700/50 shadow-lg">
        <h3 className="text-white font-display text-lg font-semibold mb-4">Budget Status</h3>
        <div className="flex flex-col gap-4">
          {projects.map((project) => {
            const budgetStatus = getBudgetStatus(project.cost, project.budget);
            const percentage = Math.min((project.cost / project.budget) * 100, 100);

            return (
              <div key={project.id} className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-slate-300 font-medium">{project.name}</span>
                  <span className={`text-xs font-mono ${budgetStatus.color}`}>
                    ${project.cost.toLocaleString()} / ${project.budget.toLocaleString()}
                  </span>
                </div>
                <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all duration-500 ${
                      budgetStatus.status === 'over'
                        ? 'bg-gradient-to-r from-red-500 to-red-400'
                        : budgetStatus.status === 'warning'
                        ? 'bg-gradient-to-r from-yellow-500 to-orange-400'
                        : 'bg-gradient-to-r from-primary to-accent-cyan'
                    }`}
                    style={{ width: `${percentage}%`, boxShadow: `0 0 10px ${budgetStatus.status === 'over' ? 'rgba(239,68,68,0.5)' : 'rgba(6,107,249,0.5)'}` }}
                  ></div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Live Alerts */}
      <div className="glass-panel rounded-xl p-6 border border-slate-700/50 shadow-lg">
        <h3 className="text-white font-display text-lg font-semibold mb-4">Live Alerts</h3>
        <div className="flex flex-col gap-3">
          <div className="flex gap-3 p-3 rounded-lg bg-card-dark hover:bg-slate-800 transition-colors border border-slate-800">
            <div className="mt-0.5 text-accent-cyan">
              <span className="material-symbols-outlined text-lg">deployed_code</span>
            </div>
            <div>
              <p className="text-sm text-slate-300">
                <span className="text-white font-medium">Production</span> deployed successfully.
              </p>
              <p className="text-xs text-slate-500 mt-1">2 mins ago</p>
            </div>
          </div>
          <div className="flex gap-3 p-3 rounded-lg bg-card-dark hover:bg-slate-800 transition-colors border border-slate-800">
            <div className="mt-0.5 text-orange-400">
              <span className="material-symbols-outlined text-lg">warning</span>
            </div>
            <div>
              <p className="text-sm text-slate-300">
                High memory usage on <span className="text-white font-medium">Server-04</span>.
              </p>
              <p className="text-xs text-slate-500 mt-1">15 mins ago</p>
            </div>
          </div>
          <div className="flex gap-3 p-3 rounded-lg bg-card-dark hover:bg-slate-800 transition-colors border border-slate-800">
            <div className="mt-0.5 text-primary">
              <span className="material-symbols-outlined text-lg">comment</span>
            </div>
            <div>
              <p className="text-sm text-slate-300">
                New comment on <span className="text-white font-medium">PR #402</span>.
              </p>
              <p className="text-xs text-slate-500 mt-1">1 hour ago</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ProjectStats;
