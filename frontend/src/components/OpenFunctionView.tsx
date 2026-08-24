import React, { useEffect, useState } from 'react';
import { FunctionSourceResponse } from '../types';
import { fetchFunctionSource } from '../api/client';
import { X, Copy, Check, Code2, FileCode } from 'lucide-react';
import Prism from 'prismjs';
import 'prismjs/components/prism-python';

interface OpenFunctionViewProps {
  filePath: string;
  functionName: string;
  projectRoot?: string;
  onClose: () => void;
}

export const OpenFunctionView: React.FC<OpenFunctionViewProps> = ({
  filePath,
  functionName,
  projectRoot,
  onClose,
}) => {
  const [sourceData, setSourceData] = useState<FunctionSourceResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    let isMounted = true;
    setLoading(true);
    setError(null);

    fetchFunctionSource(filePath, functionName, projectRoot)
      .then((data) => {
        if (isMounted) {
          setSourceData(data);
          setLoading(false);
        }
      })
      .catch((err) => {
        if (isMounted) {
          setError(err.message || 'Failed to load function source');
          setLoading(false);
        }
      });

    return () => {
      isMounted = false;
    };
  }, [filePath, functionName, projectRoot]);

  useEffect(() => {
    if (sourceData?.source_code) {
      Prism.highlightAll();
    }
  }, [sourceData]);

  // Handle escape key
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onClose]);

  const handleCopy = () => {
    if (sourceData?.source_code) {
      navigator.clipboard.writeText(sourceData.source_code);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6 bg-black/75 backdrop-blur-sm animate-in fade-in duration-200">
      <div className="relative w-full max-w-4xl max-h-[90vh] bg-[#0c1322] border border-slate-700/80 rounded-2xl shadow-2xl flex flex-col overflow-hidden">
        {/* Header */}
        <div className="p-4 sm:p-5 border-b border-border flex items-center justify-between bg-slate-900/80">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-cyan-500/10 border border-cyan-500/20 text-cyan-400">
              <Code2 className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="font-mono font-bold text-lg text-slate-100">
                  {functionName}
                </h3>
                <span className="text-xs font-mono text-slate-400 bg-slate-800 px-2 py-0.5 rounded border border-slate-700">
                  {filePath}
                </span>
              </div>
              {sourceData?.line_start && (
                <p className="text-xs text-slate-400 font-mono mt-0.5">
                  Lines {sourceData.line_start} — {sourceData.line_end}
                </p>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={handleCopy}
              disabled={!sourceData?.source_code}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-colors disabled:opacity-40"
            >
              {copied ? (
                <>
                  <Check className="w-3.5 h-3.5 text-emerald-400" /> Copied!
                </>
              ) : (
                <>
                  <Copy className="w-3.5 h-3.5" /> Copy Source
                </>
              )}
            </button>

            <button
              onClick={onClose}
              className="p-1.5 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-slate-800 transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Content Body */}
        <div className="p-5 overflow-y-auto flex-1 font-mono text-xs sm:text-sm">
          {loading && (
            <div className="py-16 flex flex-col items-center justify-center text-slate-400 gap-3">
              <div className="w-6 h-6 border-2 border-cyan-500 border-t-transparent rounded-full animate-spin" />
              <p>Fetching function source...</p>
            </div>
          )}

          {error && (
            <div className="p-4 bg-rose-950/40 border border-rose-800 rounded-xl text-rose-300">
              <p className="font-semibold">Error Loading Source</p>
              <p className="text-xs mt-1">{error}</p>
            </div>
          )}

          {sourceData && (
            <div className="space-y-4">
              {sourceData.signature && (
                <div className="p-3 bg-slate-900/90 rounded-lg border border-slate-800 font-mono text-cyan-300">
                  <span className="text-slate-500 block text-xs uppercase mb-1">Signature</span>
                  {sourceData.signature}
                </div>
              )}

              {sourceData.docstring && (
                <div className="p-3 bg-slate-900/60 rounded-lg border border-slate-800 text-slate-300 text-xs">
                  <span className="text-slate-500 block uppercase mb-1">Docstring</span>
                  <p className="whitespace-pre-wrap">{sourceData.docstring}</p>
                </div>
              )}

              <div>
                <div className="flex items-center gap-2 mb-2">
                  <FileCode className="w-4 h-4 text-cyan-400" />
                  <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                    Full Function Source Code
                  </span>
                </div>
                <div className="rounded-xl border border-slate-800 bg-[#090d16] p-4 overflow-x-auto shadow-inner">
                  <pre className="language-python">
                    <code className="language-python">
                      {sourceData.source_code}
                    </code>
                  </pre>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="p-4 border-t border-border bg-slate-900/50 flex justify-end">
          <button
            onClick={onClose}
            className="px-4 py-1.5 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-300 transition-colors"
          >
            Close (Esc)
          </button>
        </div>
      </div>
    </div>
  );
};
