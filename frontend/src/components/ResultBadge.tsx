import React from 'react';
import { TestStatus } from '../types';
import { CheckCircle2, XCircle, AlertTriangle, HelpCircle, CircleDot } from 'lucide-react';

interface ResultBadgeProps {
  status: TestStatus;
  size?: 'sm' | 'md' | 'lg';
  showIcon?: boolean;
}

export const ResultBadge: React.FC<ResultBadgeProps> = ({
  status,
  size = 'md',
  showIcon = true,
}) => {
  const getBadgeStyle = () => {
    switch (status) {
      case 'PASS':
        return {
          bg: 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400',
          icon: CheckCircle2,
          label: 'PASS',
        };
      case 'FAIL':
        return {
          bg: 'bg-rose-500/10 border-rose-500/30 text-rose-400',
          icon: XCircle,
          label: 'FAIL',
        };
      case 'ERROR':
        return {
          bg: 'bg-amber-500/10 border-amber-500/30 text-amber-400',
          icon: AlertTriangle,
          label: 'ERROR',
        };
      case 'UNRESOLVED':
        return {
          bg: 'bg-orange-500/10 border-orange-500/30 text-orange-400',
          icon: HelpCircle,
          label: 'UNRESOLVED',
        };
      case 'UNTESTED':
      default:
        return {
          bg: 'bg-slate-700/30 border-slate-700 text-slate-400',
          icon: CircleDot,
          label: 'UNTESTED',
        };
    }
  };

  const { bg, icon: Icon, label } = getBadgeStyle();

  const sizeClasses = {
    sm: 'text-[10px] px-1.5 py-0.5 gap-1',
    md: 'text-xs px-2.5 py-1 gap-1.5',
    lg: 'text-sm px-3 py-1.5 gap-2 font-medium',
  }[size];

  return (
    <span
      className={`inline-flex items-center rounded-full border font-mono font-semibold tracking-wider ${bg} ${sizeClasses}`}
    >
      {showIcon && <Icon className={size === 'sm' ? 'w-3 h-3' : size === 'lg' ? 'w-4 h-4' : 'w-3.5 h-3.5'} />}
      {label}
    </span>
  );
};
