import React, { useState, useMemo, useEffect, useRef } from 'react';
import { FunctionResult, SuiteResult, TestStatus } from '../types';
import {
  ChevronDown,
  ChevronRight,
  FileCode2,
  Zap,
  Search,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  HelpCircle,
  CircleDot,
  X,
  ChevronsUpDown,
  Layers,
} from 'lucide-react';

interface ProjectTreeProps {
  suiteResult: SuiteResult | null;
  selectedFile: string | null;
  selectedFunction: string | null;
  onSelectFunction: (filePath: string, functionName: string) => void;
  statusFilter: TestStatus | 'ALL';
  onFilterChange: (filter: TestStatus | 'ALL') => void;
}

export const ProjectTree: React.FC<ProjectTreeProps> = ({
  suiteResult,
  selectedFile,
  selectedFunction,
  onSelectFunction,
  statusFilter,
  onFilterChange,
}) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [collapsedFiles, setCollapsedFiles] = useState<Record<string, boolean>>({});
  const containerRef = useRef<HTMLDivElement>(null);

  // Compute total metrics for sidebar header banner
  const metrics = useMemo(() => {
    if (!suiteResult) return { totalFunctions: 0, failedFunctions: 0, untestedFunctions: 0, errorFunctions: 0 };
    let total = 0;
    let failed = 0;
    let untested = 0;
    let errors = 0;

    for (const f of Object.values(suiteResult.files)) {
      for (const fn of Object.values(f.functions)) {
        total += 1;
        if (fn.status === 'FAIL') failed += 1;
        else if (fn.status === 'UNTESTED') untested += 1;
        else if (fn.status === 'ERROR') errors += 1;
      }
    }
    return { totalFunctions: total, failedFunctions: failed, untestedFunctions: untested, errorFunctions: errors };
  }, [suiteResult]);

  // Determine which files match search/filter and auto-expand them when searching
  const filteredFiles = useMemo(() => {
    if (!suiteResult) return [];

    const query = searchQuery.trim().toLowerCase();
    const result: Array<{ filePath: string; fileRes: any; matchingFunctions: [string, FunctionResult][] }> = [];

    for (const [filePath, fileRes] of Object.entries(suiteResult.files)) {
      const fileMatchesSearch = query ? filePath.toLowerCase().includes(query) : false;

      const matchingFunctions: [string, FunctionResult][] = [];

      for (const [fnName, fnRes] of Object.entries(fileRes.functions)) {
        // Status filter check
        if (statusFilter !== 'ALL' && fnRes.status !== statusFilter) {
          continue;
        }

        // Deep search check (filename, function name, test ID, test description)
        if (!query) {
          matchingFunctions.push([fnName, fnRes]);
          continue;
        }

        const fnMatches = fnName.toLowerCase().includes(query);
        const docMatches = fnRes.docstring ? fnRes.docstring.toLowerCase().includes(query) : false;
        const testMatches = fnRes.tests.some(
          (t) =>
            t.id.toLowerCase().includes(query) ||
            t.description.toLowerCase().includes(query)
        );

        if (fileMatchesSearch || fnMatches || docMatches || testMatches) {
          matchingFunctions.push([fnName, fnRes]);
        }
      }

      if (matchingFunctions.length > 0 || (fileMatchesSearch && statusFilter === 'ALL')) {
        result.push({ filePath, fileRes, matchingFunctions });
      }
    }

    return result;
  }, [suiteResult, searchQuery, statusFilter]);

  // Auto-expand files that match active search query or selected file
  useEffect(() => {
    if (searchQuery.trim()) {
      const newCollapsed: Record<string, boolean> = {};
      for (const { filePath } of filteredFiles) {
        newCollapsed[filePath] = false;
      }
      setCollapsedFiles(newCollapsed);
    }
  }, [searchQuery, filteredFiles]);

  const toggleFile = (filePath: string) => {
    setCollapsedFiles((prev) => ({
      ...prev,
      [filePath]: prev[filePath] === undefined ? false : !prev[filePath],
    }));
  };

  const toggleAll = () => {
    const areAllCollapsed = filteredFiles.every(({ filePath }) => collapsedFiles[filePath] !== false);
    const nextState: Record<string, boolean> = {};
    for (const { filePath } of filteredFiles) {
      nextState[filePath] = !areAllCollapsed;
    }
    setCollapsedFiles(nextState);
  };

  if (!suiteResult) {
    return (
      <div className="w-80 sm:w-88 border-r border-border bg-[#0b101d] p-6 text-center text-slate-500 text-xs">
        <div className="animate-pulse">Discovering codebase functions...</div>
      </div>
    );
  }

  // Render function status with test ratio (e.g. ✓ 3/3, ✕ 1/2, ? unres, ○ untested)
  const renderFunctionStatusBadge = (funcRes: FunctionResult) => {
    const tests = funcRes.tests || [];
    const passed = tests.filter((t) => t.status === 'PASS').length;
    const total = tests.length;

    switch (funcRes.status) {
      case 'PASS':
        return (
          <span className="inline-flex items-center gap-1 text-[10px] font-mono text-emerald-400 font-semibold bg-emerald-950/60 border border-emerald-800/40 px-1.5 py-0.5 rounded">
            <CheckCircle2 className="w-3 h-3 text-emerald-400" />
            {total > 0 ? `${passed}/${total}` : 'PASS'}
          </span>
        );
      case 'FAIL':
        return (
          <span className="inline-flex items-center gap-1 text-[10px] font-mono text-rose-400 font-semibold bg-rose-950/60 border border-rose-800/40 px-1.5 py-0.5 rounded">
            <XCircle className="w-3 h-3 text-rose-400" />
            {passed}/{total}
          </span>
        );
      case 'ERROR':
        return (
          <span className="inline-flex items-center gap-1 text-[10px] font-mono text-amber-400 font-semibold bg-amber-950/60 border border-amber-800/40 px-1.5 py-0.5 rounded">
            <AlertTriangle className="w-3 h-3 text-amber-400" />
            error
          </span>
        );
      case 'UNRESOLVED':
        return (
          <span className="inline-flex items-center gap-1 text-[10px] font-mono text-orange-400 font-semibold bg-orange-950/60 border border-orange-800/40 px-1.5 py-0.5 rounded">
            <HelpCircle className="w-3 h-3 text-orange-400" />
            unresolved
          </span>
        );
      case 'UNTESTED':
      default:
        return (
          <span className="inline-flex items-center gap-1 text-[10px] font-mono text-slate-500 bg-slate-900 border border-slate-800 px-1.5 py-0.5 rounded">
            <CircleDot className="w-3 h-3 text-slate-500" />
            untested
          </span>
        );
    }
  };

  const filterTabs: Array<{ id: TestStatus | 'ALL'; label: string; count?: number }> = [
    { id: 'ALL', label: 'All' },
    { id: 'FAIL', label: 'Failed', count: metrics.failedFunctions },
    { id: 'ERROR', label: 'Errors', count: metrics.errorFunctions },
    { id: 'UNTESTED', label: 'Untested', count: metrics.untestedFunctions },
    { id: 'PASS', label: 'Passed' },
  ];

  return (
    <div className="w-80 sm:w-92 border-r border-border bg-[#0b101d] flex flex-col h-full shrink-0 select-none overflow-hidden">
      {/* 1. Header Banner: Metrics summary */}
      <div className="px-4 py-2.5 bg-[#090d18] border-b border-border/80 flex items-center justify-between text-xs font-mono">
        <span className="text-slate-300 font-semibold truncate">
          <strong className="text-cyan-400">{metrics.totalFunctions}</strong> Functions
          {metrics.failedFunctions > 0 && (
            <span className="text-rose-400 ml-1.5">• {metrics.failedFunctions} Failed</span>
          )}
          {metrics.untestedFunctions > 0 && (
            <span className="text-slate-400 ml-1.5">• {metrics.untestedFunctions} Untested</span>
          )}
        </span>

        <button
          onClick={toggleAll}
          title="Expand / Collapse All"
          className="text-slate-400 hover:text-slate-200 p-1 rounded hover:bg-slate-800 transition-colors"
        >
          <ChevronsUpDown className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* 2. Deep Search Bar */}
      <div className="p-3 border-b border-border/70 bg-surface/30">
        <div className="relative">
          <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
          <input
            type="text"
            placeholder="Search functions, tests, docs..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full bg-[#070b16] border border-slate-800 rounded-lg pl-8 pr-7 py-1.5 text-xs text-slate-200 placeholder:text-slate-500 focus:outline-none focus:border-cyan-500/70 font-mono transition-colors"
          />
          {searchQuery && (
            <button
              onClick={() => setSearchQuery('')}
              className="absolute right-2 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300 p-0.5"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          )}
        </div>

        {/* 3. Quick Filter Tabs */}
        <div className="flex items-center gap-1 mt-2.5 overflow-x-auto pb-0.5 text-[11px] font-mono scrollbar-none">
          {filterTabs.map((tab) => {
            const isActive = statusFilter === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => onFilterChange(tab.id)}
                className={`px-2.5 py-1 rounded-md transition-all shrink-0 font-medium ${
                  isActive
                    ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 shadow-sm'
                    : 'bg-slate-900/60 text-slate-400 hover:text-slate-200 hover:bg-slate-800 border border-slate-800/60'
                }`}
              >
                {tab.label}
                {tab.count !== undefined && tab.count > 0 && (
                  <span
                    className={`ml-1 text-[10px] ${
                      tab.id === 'FAIL' ? 'text-rose-400 font-bold' : 'text-slate-400'
                    }`}
                  >
                    ({tab.count})
                  </span>
                )}
              </button>
            );
          })}
        </div>
      </div>

      {/* 4. Scalable 2-Level File -> Function List */}
      <div
        ref={containerRef}
        className="flex-1 overflow-y-auto p-2 space-y-1 text-xs font-mono divide-y divide-slate-900/50"
      >
        {filteredFiles.length === 0 ? (
          <div className="py-16 text-center text-slate-500 text-xs px-4">
            <Layers className="w-8 h-8 text-slate-700 mx-auto mb-2" />
            <p className="font-semibold text-slate-400">No matching functions found</p>
            <p className="text-[11px] text-slate-600 mt-1">Try clearing search or changing the filter</p>
          </div>
        ) : (
          filteredFiles.map(({ filePath, matchingFunctions }) => {
            // Files are collapsed by default unless explicitly expanded or selected/searched
            const isCollapsed =
              collapsedFiles[filePath] === undefined
                ? selectedFile !== filePath
                : collapsedFiles[filePath];

            return (
              <div key={filePath} className="pt-1 first:pt-0">
                {/* Level 1: File Node */}
                <div
                  onClick={() => toggleFile(filePath)}
                  className="flex items-center justify-between px-2.5 py-2 rounded-lg text-slate-300 hover:bg-slate-800/60 cursor-pointer group transition-colors"
                >
                  <div className="flex items-center gap-2 truncate pr-2">
                    <span className="text-slate-500 group-hover:text-slate-300 shrink-0">
                      {isCollapsed ? (
                        <ChevronRight className="w-3.5 h-3.5" />
                      ) : (
                        <ChevronDown className="w-3.5 h-3.5" />
                      )}
                    </span>
                    <FileCode2 className="w-4 h-4 text-cyan-400 shrink-0" />
                    <span className="font-semibold truncate text-slate-200">
                      {filePath}
                    </span>
                  </div>

                  <div className="flex items-center gap-2 shrink-0">
                    <span className="text-[10px] text-slate-500 font-mono bg-slate-900/90 px-1.5 py-0.5 rounded border border-slate-800">
                      {matchingFunctions.length} {matchingFunctions.length === 1 ? 'fn' : 'fns'}
                    </span>
                  </div>
                </div>

                {/* Level 2: Function Nodes under File (Tests are in Main Panel!) */}
                {!isCollapsed && (
                  <div className="pl-3 space-y-0.5 border-l border-slate-800/80 ml-3.5 my-1">
                    {matchingFunctions.map(([funcName, funcRes]) => {
                      const isSelected =
                        selectedFile === filePath && selectedFunction === funcName;

                      return (
                        <div
                          key={`${filePath}::${funcName}`}
                          onClick={() => onSelectFunction(filePath, funcName)}
                          className={`flex items-center justify-between px-2.5 py-1.5 rounded-lg cursor-pointer transition-all ${
                            isSelected
                              ? 'bg-cyan-500/15 text-cyan-200 border border-cyan-500/35 font-semibold shadow-sm'
                              : 'text-slate-300 hover:bg-slate-800/50 hover:text-slate-100'
                          }`}
                        >
                          <div className="flex items-center gap-2 truncate pr-2">
                            <Zap
                              className={`w-3.5 h-3.5 shrink-0 ${
                                isSelected ? 'text-cyan-400' : 'text-slate-500'
                              }`}
                            />
                            <span className="truncate">{funcName}</span>
                          </div>

                          <div className="shrink-0">
                            {renderFunctionStatusBadge(funcRes)}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>

      {/* 5. Footer summary */}
      <div className="p-3 border-t border-border/80 bg-[#090d18] text-[11px] text-slate-500 flex items-center justify-between">
        <span>Files: {suiteResult ? Object.keys(suiteResult.files).length : 0}</span>
        <span>Filter: {statusFilter}</span>
      </div>
    </div>
  );
};
