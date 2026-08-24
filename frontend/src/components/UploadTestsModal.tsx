import React, { useState, useRef } from 'react';
import { uploadTestsFile } from '../api/client';
import {
  X,
  UploadCloud,
  FileJson,
  Code2,
  Sparkles,
  CheckCircle2,
  AlertCircle,
  Play,
  FileText,
} from 'lucide-react';

interface UploadTestsModalProps {
  isOpen: boolean;
  onClose: () => void;
  onApplyJson: (jsonText: string) => void;
  onApplyUploaded: () => void;
  targetFile?: string | null;
  targetFunction?: string | null;
}

export const UploadTestsModal: React.FC<UploadTestsModalProps> = ({
  isOpen,
  onClose,
  onApplyJson,
  onApplyUploaded,
  targetFile,
  targetFunction,
}) => {
  const [activeTab, setActiveTab] = useState<'upload' | 'paste' | 'sample'>('upload');
  const [dragOver, setDragOver] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);

  // Generate initial template
  const defaultTemplate = targetFile && targetFunction
    ? JSON.stringify(
        {
          files: {
            [targetFile]: {
              functions: {
                [targetFunction]: {
                  tests: [
                    {
                      id: `${targetFunction}_test_1`,
                      description: `Tests ${targetFunction}() with sample inputs`,
                      input: { args: [1, 2], kwargs: {} },
                      golden_output: { type: 'value', value: 3 },
                    },
                  ],
                },
              },
            },
          },
        },
        null,
        2
      )
    : JSON.stringify(
        {
          files: {
            'calculator.py': {
              functions: {
                add: {
                  tests: [
                    {
                      id: 'add_basic',
                      description: 'Adds two numbers',
                      input: { args: [2, 3], kwargs: {} },
                      golden_output: { type: 'value', value: 5 },
                    },
                  ],
                },
              },
            },
          },
        },
        null,
        2
      );

  const [pastedJson, setPastedJson] = useState(defaultTemplate);
  const [jsonError, setJsonError] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleFileDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileSelected(e.dataTransfer.files[0]);
    }
  };

  const handleFileSelected = (file: File) => {
    if (!file.name.endsWith('.json')) {
      setUploadError('Please select a valid .json file.');
      return;
    }
    setSelectedFile(file);
    setUploadError(null);
  };

  const handleUploadSubmit = async () => {
    if (!selectedFile) return;
    setUploading(true);
    setUploadError(null);
    try {
      const res = await uploadTestsFile(selectedFile);
      setUploadSuccess(`Successfully loaded ${res.total_tests} test cases across ${res.total_files} files.`);
      setTimeout(() => {
        onApplyUploaded();
        onClose();
      }, 700);
    } catch (err: any) {
      setUploadError(err.message || 'Failed to upload test file.');
    } finally {
      setUploading(false);
    }
  };

  const handleApplyPastedJson = () => {
    setJsonError(null);
    try {
      JSON.parse(pastedJson);
      onApplyJson(pastedJson);
      onClose();
    } catch (err: any) {
      setJsonError(`Invalid JSON syntax: ${err.message}`);
    }
  };

  const handleFormatJson = () => {
    try {
      const parsed = JSON.parse(pastedJson);
      setPastedJson(JSON.stringify(parsed, null, 2));
      setJsonError(null);
    } catch (err: any) {
      setJsonError(`Cannot format invalid JSON: ${err.message}`);
    }
  };

  const handleGenerateTemplate = () => {
    if (targetFile && targetFunction) {
      const tmpl = {
        files: {
          [targetFile]: {
            functions: {
              [targetFunction]: {
                tests: [
                  {
                    id: `${targetFunction}_test_1`,
                    description: `Tests ${targetFunction}() with sample inputs`,
                    input: { args: [], kwargs: {} },
                    golden_output: { type: 'value', value: null },
                  },
                ],
              },
            },
          },
        },
      };
      setPastedJson(JSON.stringify(tmpl, null, 2));
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6 bg-black/80 backdrop-blur-sm animate-in fade-in duration-150">
      <div className="relative w-full max-w-3xl bg-[#0d1424] border border-slate-700/80 rounded-2xl shadow-2xl flex flex-col overflow-hidden max-h-[90vh]">
        {/* Modal Header */}
        <div className="p-4 sm:p-5 border-b border-border flex items-center justify-between bg-slate-900/80">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-400">
              <FileJson className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-mono font-bold text-base sm:text-lg text-slate-100">
                Attach Test Cases (JSON)
              </h3>
              <p className="text-xs text-slate-400 font-sans">
                Upload a JSON test file, paste raw JSON, or generate test templates
              </p>
            </div>
          </div>

          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-slate-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Tab Switcher */}
        <div className="flex border-b border-border/80 bg-slate-950/40 px-5 pt-2 gap-2 text-xs font-mono">
          <button
            onClick={() => setActiveTab('upload')}
            className={`px-4 py-2 rounded-t-lg border-b-2 transition-all flex items-center gap-1.5 ${
              activeTab === 'upload'
                ? 'border-cyan-400 text-cyan-300 bg-slate-900/70 font-semibold'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <UploadCloud className="w-3.5 h-3.5" /> Upload File
          </button>

          <button
            onClick={() => setActiveTab('paste')}
            className={`px-4 py-2 rounded-t-lg border-b-2 transition-all flex items-center gap-1.5 ${
              activeTab === 'paste'
                ? 'border-cyan-400 text-cyan-300 bg-slate-900/70 font-semibold'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <Code2 className="w-3.5 h-3.5" /> Paste / Edit JSON
          </button>

          <button
            onClick={() => setActiveTab('sample')}
            className={`px-4 py-2 rounded-t-lg border-b-2 transition-all flex items-center gap-1.5 ${
              activeTab === 'sample'
                ? 'border-cyan-400 text-cyan-300 bg-slate-900/70 font-semibold'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <Sparkles className="w-3.5 h-3.5" /> Sample Suite
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-5 overflow-y-auto flex-1 text-xs">
          {/* TAB 1: UPLOAD FILE */}
          {activeTab === 'upload' && (
            <div className="space-y-4">
              <input
                ref={fileInputRef}
                type="file"
                accept=".json"
                className="hidden"
                onChange={(e) => {
                  if (e.target.files && e.target.files[0]) {
                    handleFileSelected(e.target.files[0]);
                  }
                }}
              />

              <div
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragOver(true);
                }}
                onDragLeave={() => setDragOver(false)}
                onDrop={handleFileDrop}
                onClick={() => fileInputRef.current?.click()}
                className={`border-2 border-dashed rounded-2xl p-8 text-center cursor-pointer transition-all duration-150 ${
                  dragOver
                    ? 'border-cyan-400 bg-cyan-500/10'
                    : selectedFile
                    ? 'border-emerald-500/50 bg-emerald-950/10'
                    : 'border-slate-800 hover:border-slate-700 bg-surface/50'
                }`}
              >
                <div className="w-12 h-12 rounded-2xl bg-slate-900 border border-slate-800 flex items-center justify-center mx-auto mb-3 text-cyan-400">
                  <UploadCloud className="w-6 h-6" />
                </div>

                {selectedFile ? (
                  <div>
                    <span className="font-mono font-semibold text-emerald-400 text-sm block">
                      {selectedFile.name}
                    </span>
                    <span className="text-slate-400 text-[11px] font-mono mt-0.5 block">
                      {(selectedFile.size / 1024).toFixed(1)} KB • Click or drop to replace
                    </span>
                  </div>
                ) : (
                  <div>
                    <span className="font-semibold text-slate-200 text-sm block">
                      Click to choose or drag & drop a Test JSON file
                    </span>
                    <span className="text-slate-400 text-xs mt-1 block">
                      Supports standardized schema and simplified compact formats (.json)
                    </span>
                  </div>
                )}
              </div>

              {uploadError && (
                <div className="p-3 bg-rose-950/40 border border-rose-800 rounded-xl text-rose-300 flex items-start gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>{uploadError}</span>
                </div>
              )}

              {uploadSuccess && (
                <div className="p-3 bg-emerald-950/40 border border-emerald-800 rounded-xl text-emerald-300 flex items-start gap-2">
                  <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>{uploadSuccess}</span>
                </div>
              )}
            </div>
          )}

          {/* TAB 2: PASTE / EDIT JSON */}
          {activeTab === 'paste' && (
            <div className="space-y-3 font-mono">
              <div className="flex items-center justify-between">
                <span className="text-slate-400 text-[11px]">
                  Paste or edit your test JSON below:
                </span>
                <div className="flex items-center gap-2">
                  {targetFile && targetFunction && (
                    <button
                      type="button"
                      onClick={handleGenerateTemplate}
                      className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 text-[11px] transition-colors"
                    >
                      Template for {targetFunction}()
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={handleFormatJson}
                    className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 text-[11px] transition-colors"
                  >
                    Format JSON
                  </button>
                </div>
              </div>

              <textarea
                value={pastedJson}
                onChange={(e) => setPastedJson(e.target.value)}
                rows={12}
                className="w-full bg-[#080d18] border border-slate-800 rounded-xl p-3.5 text-xs text-cyan-200 font-mono focus:outline-none focus:border-cyan-500/70 leading-relaxed shadow-inner"
              />

              {jsonError && (
                <div className="p-3 bg-rose-950/40 border border-rose-800 rounded-xl text-rose-300 flex items-start gap-2 text-xs">
                  <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>{jsonError}</span>
                </div>
              )}
            </div>
          )}

          {/* TAB 3: SAMPLE SUITE */}
          {activeTab === 'sample' && (
            <div className="space-y-4">
              <div className="p-4 bg-slate-900/60 rounded-xl border border-slate-800 space-y-2">
                <div className="flex items-center gap-2 font-mono font-semibold text-slate-200">
                  <FileText className="w-4 h-4 text-cyan-400" />
                  <span>Sample Test Suite (`sample_tests.json`)</span>
                </div>
                <p className="text-xs text-slate-400 leading-relaxed">
                  Includes 20 comprehensive test cases covering arithmetic, string utilities, statistical functions, float tolerances, exception verification, and diagnostic reports.
                </p>
                <div className="pt-2">
                  <button
                    onClick={() => {
                      onApplyJson('__DEFAULT_SAMPLE__');
                      onClose();
                    }}
                    className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold bg-cyan-600 hover:bg-cyan-500 text-white transition-colors"
                  >
                    <Play className="w-3.5 h-3.5 fill-white" /> Load & Run Sample Tests
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Modal Footer */}
        <div className="p-4 border-t border-border bg-slate-900/60 flex items-center justify-between">
          <button
            onClick={onClose}
            className="px-4 py-1.5 rounded-lg text-xs font-mono text-slate-400 hover:text-slate-200 bg-slate-800"
          >
            Cancel
          </button>

          {activeTab === 'upload' && (
            <button
              onClick={handleUploadSubmit}
              disabled={!selectedFile || uploading}
              className="inline-flex items-center gap-2 px-4 py-1.5 rounded-lg text-xs font-mono font-semibold bg-cyan-600 hover:bg-cyan-500 text-white disabled:opacity-40 transition-colors"
            >
              {uploading ? (
                <span>Uploading...</span>
              ) : (
                <>
                  <UploadCloud className="w-3.5 h-3.5" /> Attach & Run Tests
                </>
              )}
            </button>
          )}

          {activeTab === 'paste' && (
            <button
              onClick={handleApplyPastedJson}
              className="inline-flex items-center gap-2 px-4 py-1.5 rounded-lg text-xs font-mono font-semibold bg-cyan-600 hover:bg-cyan-500 text-white transition-colors"
            >
              <Play className="w-3.5 h-3.5 fill-white" /> Apply & Run Tests
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
