import React from 'react';
import { FunctionResult } from '../types';
import { ResultBadge } from './ResultBadge';
import { TestCard } from './TestCard';
import { Code2, Play, AlertCircle, Layers, PlusCircle } from 'lucide-react';

interface FunctionPanelProps {
  filePath: string;
  functionResult: FunctionResult;
  onOpenSource: () => void;
  onOpenAddTest: () => void;
  onRunFunctionTests: () => void;
  onRunSingleTest: (testId: string) => void;
  isRunning?: boolean;
}

export const FunctionPanel: React.FC<FunctionPanelProps> = ({
  filePath,
  functionResult,
  onOpenSource,
  onOpenAddTest,
  onRunFunctionTests,
  onRunSingleTest,
  isRunning = false,
}) => {
  const tests = functionResult.tests || [];
  const passedCount = tests.filter((t) => t.status === 'PASS').length;
  const failedCount = tests.filter((t) => t.status === 'FAIL').length;
  const errorCount = tests.filter((t) => t.status === 'ERROR').length;
  const unresolvedCount = tests.filter((t) => t.status === 'UNRESOLVED').length;

  return (
    <div className="flex-1 overflow-y-auto p-4 sm:p-6 lg:p-8 space-y-6">
      {/* Function Header Card */}
      <div className="rounded-2xl border border-border bg-surface p-5 sm:p-6 shadow-xl relative overflow-hidden">
        <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-cyan-500 via-blue-500 to-indigo-500 opacity-80" />

        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-2">
            <div className="flex items-center gap-2 text-xs font-mono text-slate-400">
              <span className="bg-slate-800 px-2 py-0.5 rounded text-slate-300 border border-slate-700">
                {filePath}
              </span>
              <span>/</span>
              <span className="text-cyan-400 font-semibold">{functionResult.name}()</span>
            </div>

            <div className="flex items-center gap-3 flex-wrap">
              <h1 className="text-xl sm:text-2xl font-mono font-bold text-slate-100">
                {functionResult.name}
              </h1>
              <ResultBadge status={functionResult.status} size="md" />
            </div>

            {functionResult.signature && (
              <p className="text-xs sm:text-sm font-mono text-cyan-300/90 bg-slate-900/80 px-3 py-1.5 rounded-lg border border-slate-800 inline-block">
                {functionResult.signature}
              </p>
            )}

            {functionResult.docstring && (
              <p className="text-xs sm:text-sm text-slate-300 italic max-w-3xl leading-relaxed">
                "{functionResult.docstring}"
              </p>
            )}

            {functionResult.unresolved_reason && (
              <div className="p-3 bg-orange-950/30 border border-orange-800/50 rounded-lg flex items-start gap-2.5 text-xs text-orange-200">
                <AlertCircle className="w-4 h-4 text-orange-400 shrink-0 mt-0.5" />
                <span>{functionResult.unresolved_reason}</span>
              </div>
            )}
          </div>

          {/* Action Buttons */}
          <div className="flex items-center gap-2.5 self-start md:self-center shrink-0 flex-wrap">
            <button
              onClick={onOpenSource}
              className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-all shadow hover:shadow-cyan-500/10"
            >
              <Code2 className="w-4 h-4 text-cyan-400" />
              Open Function
            </button>

            <button
              onClick={onOpenAddTest}
              className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-medium bg-slate-800 hover:bg-slate-700 text-cyan-300 border border-cyan-500/30 transition-all"
            >
              <PlusCircle className="w-4 h-4" />
              Add Test
            </button>

            {tests.length > 0 && (
              <button
                onClick={onRunFunctionTests}
                disabled={isRunning}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold bg-cyan-600 hover:bg-cyan-500 text-white transition-all shadow-md shadow-cyan-600/20 disabled:opacity-50"
              >
                <Play className={`w-3.5 h-3.5 ${isRunning ? 'animate-spin' : ''}`} />
                Run {tests.length} {tests.length === 1 ? 'Test' : 'Tests'}
              </button>
            )}
          </div>
        </div>

        {/* Stats summary bar */}
        {tests.length > 0 && (
          <div className="mt-6 pt-4 border-t border-border/60 flex items-center gap-4 sm:gap-6 text-xs font-mono text-slate-400 flex-wrap">
            <div className="flex items-center gap-1.5">
              <Layers className="w-3.5 h-3.5 text-slate-500" />
              <span>Total Tests:</span>
              <strong className="text-slate-200">{tests.length}</strong>
            </div>
            <div className="flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-emerald-500" />
              <span>Passed:</span>
              <strong className="text-emerald-400">{passedCount}</strong>
            </div>
            {failedCount > 0 && (
              <div className="flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-rose-500" />
                <span>Failed:</span>
                <strong className="text-rose-400">{failedCount}</strong>
              </div>
            )}
            {errorCount > 0 && (
              <div className="flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-amber-500" />
                <span>Errors:</span>
                <strong className="text-amber-400">{errorCount}</strong>
              </div>
            )}
            {unresolvedCount > 0 && (
              <div className="flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-orange-500" />
                <span>Unresolved:</span>
                <strong className="text-orange-400">{unresolvedCount}</strong>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Tests Section */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-mono font-semibold uppercase tracking-wider text-slate-400">
            Test Cases ({tests.length})
          </h2>
        </div>

        {tests.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-800 p-8 text-center bg-surface/40">
            <div className="w-12 h-12 rounded-2xl bg-slate-800/80 border border-slate-700/60 flex items-center justify-center mx-auto mb-3 text-cyan-400">
              <Code2 className="w-6 h-6" />
            </div>
            <h3 className="font-semibold text-slate-200 text-sm">Discovered from Codebase — 0 Tests Attached</h3>
            <p className="text-xs text-slate-400 mt-1 max-w-sm mx-auto">
              This function was discovered in <code className="text-cyan-300">{filePath}</code> via AST analysis. You can attach test cases for this function anytime.
            </p>
            <div className="mt-4">
              <button
                onClick={onOpenAddTest}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold bg-cyan-600 hover:bg-cyan-500 text-white transition-colors"
              >
                <PlusCircle className="w-3.5 h-3.5" />
                Create Test Case for {functionResult.name}()
              </button>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            {tests.map((test) => (
              <TestCard
                key={test.id}
                test={test}
                onRunSingleTest={onRunSingleTest}
                isRunning={isRunning}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
