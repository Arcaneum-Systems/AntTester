import React, { useState, useRef, useEffect } from 'react';
import { SuiteResult } from '../types';
import { downloadMarkdownExport, fetchMarkdownExportText } from '../api/client';
import {
  Play,
  RotateCw,
  FolderGit2,
  FileJson,
  Clock,
  Download,
  Check,
  ChevronDown,
  Sparkles,
  FileText,
  Copy,
} from 'lucide-react';

interface HeaderProps {
  suiteResult: SuiteResult | null;
  projectPath: string;
  testsPath: string;
  hasCustomJsonAttached: boolean;
  selectedFile?: string | null;
  selectedFunction?: string | null;
  onUpdateProjectPath: (project: string) => void;
  onOpenUploadModal: () => void;
  onRunAllTests: () => void;
  isRunning: boolean;
}

export const Header: React.FC<HeaderProps> = ({
  suiteResult,
  projectPath,
  hasCustomJsonAttached,
  selectedFile,
  selectedFunction,
  onUpdateProjectPath,
  onOpenUploadModal,
  onRunAllTests,
  isRunning,
}) => {
  const [showConfig, setShowConfig] = useState(false);
  const [tempProject, setTempProject] = useState(projectPath);
  const [showExportMenu, setShowExportMenu] = useState(false);
  const [copied, setCopied] = useState(false);
  const [isExporting, setIsExporting] = useState(false);

  const exportMenuRef = useRef<HTMLDivElement>(null);

  // Close export menu when clicking outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (exportMenuRef.current && !exportMenuRef.current.contains(event.target as Node)) {
        setShowExportMenu(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleSaveConfig = (e: React.FormEvent) => {
    e.preventDefault();
    onUpdateProjectPath(tempProject);
    setShowConfig(false);
  };

  const handleDownload = async (scope: 'all' | 'file' | 'function' = 'all') => {
    setIsExporting(true);
    setShowExportMenu(false);
    try {
      await downloadMarkdownExport(
        scope,
        scope === 'file' || scope === 'function' ? selectedFile || undefined : undefined,
        scope === 'function' ? selectedFunction || undefined : undefined,
        suiteResult?.project_name
      );
    } catch (err) {
      console.error(err);
    } finally {
      setIsExporting(false);
    }
  };

  const handleCopyMarkdown = async () => {
    setIsExporting(true);
    setShowExportMenu(false);
    try {
      const text = await fetchMarkdownExportText('all');
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error(err);
    } finally {
      setIsExporting(false);
    }
  };

  const totalFiles = suiteResult ? Object.keys(suiteResult.files).length : 0;
  const totalFunctions = suiteResult
    ? Object.values(suiteResult.files).reduce(
        (acc, f) => acc + Object.keys(f.functions).length,
        0
      )
    : 0;
  const totalTests = suiteResult ? suiteResult.summary.total_tests : 0;

  return (
    <header className="border-b border-border bg-[#090e1b] sticky top-0 z-40">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        {/* Brand & Project Info */}
        <div className="flex items-center gap-3.5">
          <div className="relative shrink-0">
            <img
              src="/logo.png"
              alt="Ant Tester logo"
              className="w-10 h-10 rounded-xl object-contain bg-slate-900 border border-slate-700 shadow-md"
            />
            <span className="absolute -bottom-1 -right-1 w-3 h-3 bg-emerald-500 border-2 border-[#090e1b] rounded-full" />
          </div>

          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <span className="font-bold text-lg tracking-tight text-white flex items-center gap-1.5 font-sans">
                Ant Tester
              </span>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-cyan-500/10 border border-cyan-500/30 text-cyan-400 font-semibold">
                Python Function Tester
              </span>
            </div>
            <p className="text-xs text-slate-400 font-mono flex items-center gap-2 truncate max-w-md">
              <span className="truncate text-slate-300 font-semibold">{suiteResult?.project_name || 'Codebase'}</span>
              <span className="text-slate-500">•</span>
              <span className="text-slate-400">{totalFiles} Files, {totalFunctions} Functions</span>
              {suiteResult?.summary.duration_ms !== undefined && suiteResult.summary.duration_ms > 0 && (
                <span className="inline-flex items-center gap-1 text-slate-500">
                  • <Clock className="w-3 h-3" /> {suiteResult.summary.duration_ms.toFixed(1)}ms
                </span>
              )}
            </p>
          </div>
        </div>

        {/* Action Controls */}
        <div className="flex items-center gap-2.5 flex-wrap">
          {/* Codebase Folder Config Button */}
          <button
            onClick={() => setShowConfig(!showConfig)}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-mono text-slate-300 hover:text-white bg-surface hover:bg-surface-hover border border-border transition-colors"
            title="Change Codebase Folder"
          >
            <FolderGit2 className="w-3.5 h-3.5 text-cyan-400" />
            <span className="hidden md:inline">Codebase</span>
          </button>

          {/* Attach / Upload Tests Modal Trigger */}
          <button
            onClick={onOpenUploadModal}
            className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-mono font-medium border transition-all ${
              totalTests > 0 || hasCustomJsonAttached
                ? 'bg-cyan-950/40 border-cyan-500/40 text-cyan-300 hover:bg-cyan-900/40'
                : 'bg-amber-950/30 border-amber-600/40 text-amber-300 hover:bg-amber-900/30 animate-pulse'
            }`}
          >
            <FileJson className="w-4 h-4 text-cyan-400" />
            <span>
              {totalTests > 0 ? `${totalTests} Tests Attached` : 'Attach Test JSON'}
            </span>
          </button>

          {/* Export for LLM Dropdown */}
          <div className="relative" ref={exportMenuRef}>
            <button
              onClick={() => setShowExportMenu(!showExportMenu)}
              disabled={isExporting}
              title="Export test suite as Markdown for LLM ingestion"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-mono font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-all shadow-sm"
            >
              <Download className="w-3.5 h-3.5 text-cyan-400" />
              <span>Export for LLM</span>
              <ChevronDown className="w-3 h-3 text-slate-400" />
            </button>

            {showExportMenu && (
              <div className="absolute right-0 mt-1.5 w-60 bg-[#0d1424] border border-slate-700/80 rounded-xl shadow-2xl z-50 p-1.5 space-y-1 animate-in fade-in-50 text-xs font-mono">
                <div className="px-2.5 py-1 text-[10px] uppercase font-semibold text-slate-400 border-b border-slate-800">
                  Export Markdown Document (.md)
                </div>

                <button
                  onClick={() => handleDownload('all')}
                  className="w-full flex items-center justify-between px-2.5 py-2 rounded-lg text-left text-slate-200 hover:bg-cyan-500/20 hover:text-cyan-200 transition-colors"
                >
                  <div className="flex items-center gap-2">
                    <Download className="w-3.5 h-3.5 text-cyan-400" />
                    <span>Export All (Entire Suite)</span>
                  </div>
                </button>

                {selectedFile && (
                  <button
                    onClick={() => handleDownload('file')}
                    className="w-full flex items-center justify-between px-2.5 py-2 rounded-lg text-left text-slate-200 hover:bg-cyan-500/20 hover:text-cyan-200 transition-colors truncate"
                  >
                    <div className="flex items-center gap-2 truncate">
                      <FileText className="w-3.5 h-3.5 text-cyan-400 shrink-0" />
                      <span className="truncate">Export File: {selectedFile}</span>
                    </div>
                  </button>
                )}

                {selectedFunction && (
                  <button
                    onClick={() => handleDownload('function')}
                    className="w-full flex items-center justify-between px-2.5 py-2 rounded-lg text-left text-slate-200 hover:bg-cyan-500/20 hover:text-cyan-200 transition-colors truncate"
                  >
                    <div className="flex items-center gap-2 truncate">
                      <Sparkles className="w-3.5 h-3.5 text-cyan-400 shrink-0" />
                      <span className="truncate">Export Function: {selectedFunction}()</span>
                    </div>
                  </button>
                )}

                <div className="border-t border-slate-800 my-1" />

                <button
                  onClick={handleCopyMarkdown}
                  className="w-full flex items-center justify-between px-2.5 py-2 rounded-lg text-left text-slate-300 hover:bg-slate-800 hover:text-white transition-colors"
                >
                  <div className="flex items-center gap-2">
                    {copied ? (
                      <Check className="w-3.5 h-3.5 text-emerald-400" />
                    ) : (
                      <Copy className="w-3.5 h-3.5 text-slate-400" />
                    )}
                    <span>{copied ? 'Copied to Clipboard!' : 'Copy Markdown to Clipboard'}</span>
                  </div>
                </button>
              </div>
            )}
          </div>

          {/* Primary Run Button */}
          <button
            onClick={onRunAllTests}
            disabled={isRunning}
            className="inline-flex items-center gap-2 px-4 sm:px-5 py-2 rounded-xl text-xs sm:text-sm font-semibold bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white shadow-lg shadow-cyan-500/20 transition-all active:scale-[0.98] disabled:opacity-50"
          >
            {isRunning ? (
              <>
                <RotateCw className="w-4 h-4 animate-spin" /> Running...
              </>
            ) : (
              <>
                <Play className="w-4 h-4 fill-white" /> Run Tests
              </>
            )}
          </button>
        </div>
      </div>

      {/* Target Codebase Configuration Drawer */}
      {showConfig && (
        <div className="border-t border-border/80 bg-[#0c1324] px-4 sm:px-6 py-4 animate-in slide-in-from-top-2">
          <form onSubmit={handleSaveConfig} className="max-w-4xl mx-auto space-y-3">
            <div className="flex items-center justify-between">
              <h4 className="text-xs font-mono font-semibold uppercase tracking-wider text-cyan-400">
                Target Python Codebase Root
              </h4>
              <span className="text-[11px] text-slate-500 font-mono">AST function scanner</span>
            </div>

            <div>
              <input
                type="text"
                value={tempProject}
                onChange={(e) => setTempProject(e.target.value)}
                placeholder="./examples/sample_project"
                className="w-full bg-[#070b14] border border-slate-800 rounded-lg px-3 py-2 text-xs font-mono text-slate-200 focus:outline-none focus:border-cyan-500/70"
              />
            </div>

            <div className="flex justify-end gap-2 pt-1">
              <button
                type="button"
                onClick={() => setShowConfig(false)}
                className="px-3 py-1.5 rounded-lg text-xs font-mono text-slate-400 hover:text-slate-200 bg-slate-800"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-4 py-1.5 rounded-lg text-xs font-mono font-semibold text-white bg-cyan-600 hover:bg-cyan-500"
              >
                Scan & Load Codebase
              </button>
            </div>
          </form>
        </div>
      )}
    </header>
  );
};
