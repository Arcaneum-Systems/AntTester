import React, { useState } from 'react';
import { TestCaseResult } from '../types';
import { ResultBadge } from './ResultBadge';
import {
  Play,
  Clock,
  Tag,
  ChevronDown,
  ChevronUp,
  AlertCircle,
  HelpCircle,
  Info,
} from 'lucide-react';

interface TestCardProps {
  test: TestCaseResult;
  onRunSingleTest?: (testId: string) => void;
  isRunning?: boolean;
}

/**
 * Derives the static intent and purpose of a test case.
 * NOTE: This function is strictly decoupled from and unaware of execution results
 * (no actual output, golden output, or pass/fail state).
 */
function getTestIntentExplanation(test: TestCaseResult) {
  const purpose = test.description || `Verifies behavior of function under given test inputs.`;
  const args = test.input?.args || [];
  const kwargs = test.input?.kwargs || {};

  const inputFactors: string[] = [];

  const hasZero = args.some((a) => a === 0);
  const hasNegative = args.some((a) => typeof a === 'number' && a < 0);
  const hasFloat = args.some((a) => typeof a === 'number' && !Number.isInteger(a));
  const hasEmptyString = args.some((a) => a === '');
  const hasEmptyList = args.some((a) => Array.isArray(a) && a.length === 0);
  const hasSpecialChars = args.some(
    (a) => typeof a === 'string' && /[^a-zA-Z0-9]/.test(a)
  );

  if (hasZero) inputFactors.push('zero value (divisibility or zero-state check)');
  if (hasNegative) inputFactors.push('negative numerical input (sign handling / domain limits)');
  if (hasFloat) inputFactors.push('floating-point values (precision & tolerance)');
  if (hasEmptyString) inputFactors.push('empty string (boundary / zero-length handling)');
  if (hasEmptyList) inputFactors.push('empty collection / sequence (empty dataset behavior)');
  if (hasSpecialChars) inputFactors.push('strings containing punctuation, spaces, or mixed casing');
  if (Object.keys(kwargs).length > 0) {
    inputFactors.push(`keyword parameter overrides (${Object.keys(kwargs).join(', ')})`);
  }

  let caseType = 'Standard Functional Case';
  const descLower = purpose.toLowerCase();

  if (
    hasZero ||
    hasEmptyString ||
    hasEmptyList ||
    descLower.includes('edge') ||
    descLower.includes('boundary') ||
    descLower.includes('empty')
  ) {
    caseType = 'Edge Case / Boundary Condition';
  } else if (
    descLower.includes('error') ||
    descLower.includes('exception') ||
    descLower.includes('invalid') ||
    descLower.includes('raise') ||
    descLower.includes('zero')
  ) {
    caseType = 'Invalid Input / Error Handling Case';
  } else if (hasNegative || descLower.includes('sign') || descLower.includes('negative')) {
    caseType = 'Sign Handling / Domain Boundary Case';
  } else if (
    hasFloat ||
    descLower.includes('float') ||
    descLower.includes('tolerance') ||
    descLower.includes('precision')
  ) {
    caseType = 'Precision & Floating-Point Case';
  }

  const relevance =
    inputFactors.length > 0
      ? `Supplies ${inputFactors.join(', ')} to target specific execution paths and logic branches.`
      : `Supplies standard parameter values to verify baseline behavior.`;

  return {
    purpose,
    caseType,
    relevance,
  };
}

export const TestCard: React.FC<TestCardProps> = ({
  test,
  onRunSingleTest,
  isRunning = false,
}) => {
  const [showTraceback, setShowTraceback] = useState(false);
  const [showExplanation, setShowExplanation] = useState(false);

  const formatJson = (obj: any) => {
    if (obj === undefined) return 'undefined';
    if (obj === null) return 'null';
    try {
      return JSON.stringify(obj, null, 2);
    } catch {
      return String(obj);
    }
  };

  const getBorderHighlight = () => {
    switch (test.status) {
      case 'PASS':
        return 'border-slate-800 hover:border-emerald-500/40';
      case 'FAIL':
        return 'border-rose-900/60 hover:border-rose-500/60 bg-rose-950/10';
      case 'ERROR':
        return 'border-amber-900/60 hover:border-amber-500/60 bg-amber-950/10';
      case 'UNRESOLVED':
        return 'border-orange-900/60 hover:border-orange-500/60 bg-orange-950/10';
      default:
        return 'border-slate-800 hover:border-slate-700';
    }
  };

  const explanation = getTestIntentExplanation(test);

  return (
    <div
      id={`test-${test.id}`}
      className={`rounded-xl border bg-surface-card transition-all duration-200 overflow-hidden shadow-lg ${getBorderHighlight()}`}
    >
      {/* Test Card Header */}
      <div className="p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-border/50 bg-slate-900/40">
        <div className="flex items-start sm:items-center gap-3">
          <div>
            <div className="flex items-center gap-2.5 flex-wrap">
              <span className="font-mono font-semibold text-cyan-300 text-sm sm:text-base">
                {test.id}
              </span>
              <ResultBadge status={test.status} size="sm" />
              {test.duration_ms > 0 && (
                <span className="inline-flex items-center gap-1 text-[11px] font-mono text-slate-400">
                  <Clock className="w-3 h-3 text-slate-500" />
                  {test.duration_ms.toFixed(2)} ms
                </span>
              )}
            </div>
            <p className="text-xs sm:text-sm text-slate-300 mt-1 leading-relaxed">
              {test.description}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 self-start sm:self-center shrink-0 flex-wrap">
          {/* Why this test? Button */}
          <button
            onClick={() => setShowExplanation(!showExplanation)}
            title="View test intent & purpose (result-agnostic)"
            className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-mono transition-colors border ${
              showExplanation
                ? 'bg-cyan-500/20 text-cyan-200 border-cyan-500/50'
                : 'bg-slate-800/80 text-slate-400 hover:text-slate-200 border-slate-700 hover:bg-slate-700'
            }`}
          >
            <HelpCircle className="w-3.5 h-3.5 text-cyan-400" />
            <span>Why this test?</span>
          </button>

          {onRunSingleTest && (
            <button
              onClick={() => onRunSingleTest(test.id)}
              disabled={isRunning}
              title="Run this test case"
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800 hover:bg-cyan-600/20 text-slate-300 hover:text-cyan-300 border border-slate-700 hover:border-cyan-500/40 transition-colors disabled:opacity-50"
            >
              <Play className={`w-3 h-3 ${isRunning ? 'animate-spin' : ''}`} />
              Run Test
            </button>
          )}
        </div>
      </div>

      {/* Test Explanation Section (Why this test?) */}
      {showExplanation && (
        <div className="p-4 sm:p-5 bg-gradient-to-br from-[#0c1527] to-[#0a1120] border-b border-cyan-900/40 animate-in slide-in-from-top-2 duration-150">
          <div className="flex items-start gap-3">
            <div className="p-1.5 rounded-lg bg-cyan-500/10 border border-cyan-500/20 text-cyan-400 shrink-0 mt-0.5">
              <Info className="w-4 h-4" />
            </div>
            <div className="space-y-2.5 text-xs font-sans text-slate-200 flex-1">
              <div className="flex items-center justify-between flex-wrap gap-2">
                <span className="font-mono font-semibold uppercase tracking-wider text-cyan-400 text-[11px]">
                  Test Intent & Purpose
                </span>
                <span className="px-2 py-0.5 rounded-md bg-cyan-950 border border-cyan-800/60 font-mono text-[10px] text-cyan-300">
                  {explanation.caseType}
                </span>
              </div>

              <div>
                <strong className="text-slate-400 font-mono text-[11px] block uppercase mb-0.5">
                  Target Behavior:
                </strong>
                <p className="text-slate-200 leading-relaxed font-sans">{explanation.purpose}</p>
              </div>

              <div>
                <strong className="text-slate-400 font-mono text-[11px] block uppercase mb-0.5">
                  Input Relevance:
                </strong>
                <p className="text-slate-300 leading-relaxed font-sans">{explanation.relevance}</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tags if any */}
      {test.tags && test.tags.length > 0 && (
        <div className="px-5 py-2 bg-slate-950/40 border-b border-border/30 flex items-center gap-2 flex-wrap">
          <Tag className="w-3 h-3 text-slate-500" />
          {test.tags.map((tag) => (
            <span
              key={tag}
              className="text-[10px] font-mono bg-slate-800 text-slate-300 px-2 py-0.5 rounded-md border border-slate-700"
            >
              #{tag}
            </span>
          ))}
        </div>
      )}

      {/* Test Body: Input, Golden, Actual */}
      <div className="p-4 sm:p-5 space-y-4">
        {/* Input Arguments */}
        <div>
          <span className="text-[11px] font-mono font-semibold uppercase tracking-wider text-slate-400 block mb-1.5">
            Input Arguments
          </span>
          <div className="bg-[#0b1120] rounded-lg p-3 border border-slate-800 text-xs font-mono text-slate-300 overflow-x-auto">
            <div className="flex flex-col gap-1">
              <div>
                <span className="text-cyan-400 font-semibold">args:</span>{' '}
                <span className="text-slate-200">
                  {test.input.args.length > 0
                    ? formatJson(test.input.args)
                    : '[]'}
                </span>
              </div>
              {test.input.kwargs && Object.keys(test.input.kwargs).length > 0 && (
                <div>
                  <span className="text-cyan-400 font-semibold">kwargs:</span>{' '}
                  <span className="text-slate-200">
                    {formatJson(test.input.kwargs)}
                  </span>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Comparison Grid: Golden Output vs Actual Output */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {/* Golden Output */}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <span className="text-[11px] font-mono font-semibold uppercase tracking-wider text-emerald-400">
                Golden Output ({test.golden_output.type})
              </span>
            </div>
            <div className="bg-[#0b1120] rounded-lg p-3 border border-emerald-950/60 text-xs font-mono text-emerald-200 overflow-x-auto min-h-[70px]">
              {test.golden_output.type === 'value' ? (
                <pre className="whitespace-pre-wrap">
                  {formatJson(test.golden_output.value)}
                </pre>
              ) : (
                <div className="space-y-1">
                  <div className="text-rose-400 font-semibold">
                    Exception: {test.golden_output.exception_type}
                  </div>
                  {test.golden_output.exception_message_contains && (
                    <div className="text-slate-400 text-[11px]">
                      Message contains: "{test.golden_output.exception_message_contains}"
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Actual Output */}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <span className="text-[11px] font-mono font-semibold uppercase tracking-wider text-slate-300">
                Actual Output {test.actual_output ? `(${test.actual_output.type})` : ''}
              </span>
            </div>
            <div className="bg-[#0b1120] rounded-lg p-3 border border-slate-800 text-xs font-mono overflow-x-auto min-h-[70px]">
              {test.actual_output ? (
                test.actual_output.type === 'value' ? (
                  <pre className="text-cyan-200 whitespace-pre-wrap">
                    {test.actual_output.value_repr || formatJson(test.actual_output.value)}
                  </pre>
                ) : (
                  <div className="space-y-1.5">
                    <div className="text-rose-400 font-semibold">
                      {test.actual_output.exception_type}: {test.actual_output.exception_message}
                    </div>
                    {test.actual_output.traceback && (
                      <button
                        onClick={() => setShowTraceback(!showTraceback)}
                        className="inline-flex items-center gap-1 text-[11px] text-slate-400 hover:text-slate-200 underline"
                      >
                        {showTraceback ? (
                          <>
                            <ChevronUp className="w-3 h-3" /> Hide Traceback
                          </>
                        ) : (
                          <>
                            <ChevronDown className="w-3 h-3" /> Show Traceback
                          </>
                        )}
                      </button>
                    )}
                  </div>
                )
              ) : (
                <span className="text-slate-500 italic">Not executed / Unresolved</span>
              )}
            </div>
          </div>
        </div>

        {/* Traceback Drawer if expanded */}
        {showTraceback && test.actual_output?.traceback && (
          <div className="mt-2 bg-red-950/20 border border-red-900/50 rounded-lg p-3 text-[11px] font-mono text-rose-300 overflow-x-auto">
            <span className="font-semibold block mb-1 text-rose-400">Traceback:</span>
            <pre className="whitespace-pre-wrap">{test.actual_output.traceback}</pre>
          </div>
        )}

        {/* Failure / Unresolved Diff & Diagnostic Alert */}
        {test.diff_message && test.status !== 'PASS' && (
          <div className="mt-3 p-3.5 bg-rose-950/25 border border-rose-800/40 rounded-lg flex items-start gap-3">
            <AlertCircle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
            <div className="text-xs font-mono text-rose-200 overflow-x-auto">
              <span className="font-bold text-rose-300 block mb-1">
                {test.status === 'UNRESOLVED' ? 'Resolution Failure:' : 'Comparison Mismatch:'}
              </span>
              <pre className="whitespace-pre-wrap leading-relaxed">{test.diff_message}</pre>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
