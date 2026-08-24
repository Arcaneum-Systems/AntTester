import React from 'react';
import { SuiteSummary, TestStatus } from '../types';
import {
  CheckCircle2,
  XCircle,
  AlertTriangle,
  HelpCircle,
  CircleDot,
  Layers,
} from 'lucide-react';

interface SummaryCardsProps {
  summary: SuiteSummary;
  activeFilter: TestStatus | 'ALL';
  onSelectFilter: (filter: TestStatus | 'ALL') => void;
}

export const SummaryCards: React.FC<SummaryCardsProps> = ({
  summary,
  activeFilter,
  onSelectFilter,
}) => {
  const cards = [
    {
      id: 'ALL',
      label: 'Total Tests',
      count: summary.total_tests,
      icon: Layers,
      color: 'text-slate-200',
      activeBorder: 'border-cyan-500 bg-cyan-500/10',
      badgeColor: 'bg-slate-800 text-slate-300',
    },
    {
      id: 'PASS',
      label: 'Passed',
      count: summary.passed,
      icon: CheckCircle2,
      color: 'text-emerald-400',
      activeBorder: 'border-emerald-500 bg-emerald-500/10',
      badgeColor: 'bg-emerald-950/80 text-emerald-300 border-emerald-800/60',
    },
    {
      id: 'FAIL',
      label: 'Failed',
      count: summary.failed,
      icon: XCircle,
      color: 'text-rose-400',
      activeBorder: 'border-rose-500 bg-rose-500/10',
      badgeColor: 'bg-rose-950/80 text-rose-300 border-rose-800/60',
    },
    {
      id: 'ERROR',
      label: 'Errors',
      count: summary.errors,
      icon: AlertTriangle,
      color: 'text-amber-400',
      activeBorder: 'border-amber-500 bg-amber-500/10',
      badgeColor: 'bg-amber-950/80 text-amber-300 border-amber-800/60',
    },
    {
      id: 'UNRESOLVED',
      label: 'Unresolved',
      count: summary.unresolved,
      icon: HelpCircle,
      color: 'text-orange-400',
      activeBorder: 'border-orange-500 bg-orange-500/10',
      badgeColor: 'bg-orange-950/80 text-orange-300 border-orange-800/60',
    },
    {
      id: 'UNTESTED',
      label: 'Untested Funcs',
      count: summary.untested_functions,
      icon: CircleDot,
      color: 'text-slate-400',
      activeBorder: 'border-slate-500 bg-slate-800/40',
      badgeColor: 'bg-slate-800 text-slate-400 border-slate-700',
    },
  ];

  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
      {cards.map((card) => {
        const Icon = card.icon;
        const isActive = activeFilter === card.id;

        return (
          <button
            key={card.id}
            onClick={() => onSelectFilter(card.id as TestStatus | 'ALL')}
            className={`p-3.5 rounded-xl border text-left transition-all duration-150 relative overflow-hidden group ${
              isActive
                ? `${card.activeBorder} shadow-lg shadow-cyan-950/20`
                : 'border-border bg-surface hover:border-slate-700 hover:bg-surface-hover'
            }`}
          >
            <div className="flex items-center justify-between mb-1.5">
              <span className="text-[11px] font-mono font-medium text-slate-400 uppercase tracking-wider">
                {card.label}
              </span>
              <Icon className={`w-3.5 h-3.5 ${card.color}`} />
            </div>
            <div className="flex items-baseline gap-2">
              <span className={`text-2xl font-mono font-bold ${card.color}`}>
                {card.count}
              </span>
              {summary.total_tests > 0 && card.id !== 'ALL' && card.id !== 'UNTESTED' && (
                <span className="text-[10px] font-mono text-slate-500">
                  {Math.round((card.count / summary.total_tests) * 100)}%
                </span>
              )}
            </div>
          </button>
        );
      })}
    </div>
  );
};
