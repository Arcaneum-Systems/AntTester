import React, { useEffect, useState, useCallback } from 'react';
import { SuiteResult, TestStatus } from './types';
import { runTests, checkHealth, loadProject } from './api/client';
import { Header } from './components/Header';
import { SummaryCards } from './components/SummaryCards';
import { ProjectTree } from './components/ProjectTree';
import { FunctionPanel } from './components/FunctionPanel';
import { OpenFunctionView } from './components/OpenFunctionView';
import { UploadTestsModal } from './components/UploadTestsModal';
import { AlertTriangle, Terminal } from 'lucide-react';

export const App: React.FC = () => {
  const [projectPath, setProjectPath] = useState('examples/sample_project');
  const [testsPath, setTestsPath] = useState('examples/sample_tests.json');
  const [currentTestsJson, setCurrentTestsJson] = useState<string | null>(null);
  const [suiteResult, setSuiteResult] = useState<SuiteResult | null>(null);
  const [selectedFile, setSelectedFile] = useState<string | null>(null);
  const [selectedFunction, setSelectedFunction] = useState<string | null>(null);
  const [statusFilter, setStatusFilter] = useState<TestStatus | 'ALL'>('ALL');
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);
  const [uploadTarget, setUploadTarget] = useState<{ file: string | null; func: string | null }>({
    file: null,
    func: null,
  });

  const [sourceModal, setSourceModal] = useState<{
    isOpen: boolean;
    filePath: string;
    functionName: string;
  }>({ isOpen: false, filePath: '', functionName: '' });

  const initCodebaseDiscovery = useCallback(async (root: string) => {
    setIsRunning(true);
    setError(null);
    try {
      const baseline = await loadProject(root);
      setSuiteResult(baseline);
      setSelectedFile(null);
      setSelectedFunction(null);
      setStatusFilter('ALL');
    } catch (err: any) {
      setSuiteResult(null);
      setSelectedFile(null);
      setSelectedFunction(null);
      setError(err.message || 'Failed to scan Python codebase.');
    } finally {
      setIsRunning(false);
    }
  }, []);

  const executeSuite = useCallback(
    async (overrideParams?: {
      tests_json?: string;
      tests_path?: string;
      filter_file?: string;
      filter_function?: string;
      filter_test_id?: string;
    }) => {
      setIsRunning(true);
      setError(null);
      try {
        const params: any = { project_path: projectPath, ...overrideParams };
        if (!overrideParams?.tests_json && !overrideParams?.tests_path) {
          if (currentTestsJson) params.tests_json = currentTestsJson;
          else if (testsPath) params.tests_path = testsPath;
        }

        const res = await runTests(params);

        // A filtered run is an update to the selected function only. A full run replaces
        // the entire navigation tree so results from a previous project cannot survive.
        if (overrideParams?.filter_file && overrideParams?.filter_function) {
          setSuiteResult((prev) => {
            if (!prev || prev.project_root !== res.project_root) return res;
            const nextFiles = { ...prev.files };
            const file = nextFiles[overrideParams.filter_file];
            const resultFile = res.files[overrideParams.filter_file];
            if (file && resultFile?.functions[overrideParams.filter_function]) {
              nextFiles[overrideParams.filter_file] = {
                ...file,
                functions: {
                  ...file.functions,
                  [overrideParams.filter_function]: resultFile.functions[overrideParams.filter_function],
                },
              };
            }
            return { ...prev, summary: res.summary, files: nextFiles };
          });
        } else {
          setSuiteResult(res);
          if (selectedFile && selectedFunction && res.files[selectedFile]?.functions[selectedFunction]) {
            // Preserve selection only if it exists in the new result.
          } else {
            setSelectedFile(null);
            setSelectedFunction(null);
          }
        }
      } catch (err: any) {
        setError(err.message || 'Failed to execute test suite.');
      } finally {
        setIsRunning(false);
      }
    },
    [projectPath, testsPath, currentTestsJson, selectedFile, selectedFunction]
  );

  useEffect(() => {
    checkHealth()
      .then((health) => {
        if (health.default_project) setProjectPath(health.default_project);
        if (health.default_tests) setTestsPath(health.default_tests);
      })
      .catch(() => {});
    initCodebaseDiscovery(projectPath);
  }, []);

  const handleSelectFunction = (filePath: string, functionName: string) => {
    setSelectedFile(filePath);
    setSelectedFunction(functionName);
  };

  const handleOpenSource = (filePath: string, functionName: string) => {
    setSourceModal({ isOpen: true, filePath, functionName });
  };

  const handleOpenUploadModal = (targetF: string | null = null, targetFn: string | null = null) => {
    setUploadTarget({ file: targetF || selectedFile, func: targetFn || selectedFunction });
    setIsUploadModalOpen(true);
  };

  const handleApplyJson = (jsonText: string) => {
    if (jsonText === '__DEFAULT_SAMPLE__') {
      setCurrentTestsJson(null);
      setTestsPath('examples/sample_tests.json');
      executeSuite({ tests_path: 'examples/sample_tests.json' });
    } else {
      setCurrentTestsJson(jsonText);
      setTestsPath('');
      executeSuite({ tests_json: jsonText });
    }
  };

  const handleApplyUploaded = () => executeSuite({});

  const handleRunFunctionTests = () => {
    if (selectedFile && selectedFunction) {
      executeSuite({ filter_file: selectedFile, filter_function: selectedFunction });
    }
  };

  const handleRunSingleTest = (testId: string) => {
    if (selectedFile && selectedFunction) {
      executeSuite({ filter_file: selectedFile, filter_function: selectedFunction, filter_test_id: testId });
    }
  };

  const selectedFunctionData =
    selectedFile && selectedFunction && suiteResult?.files[selectedFile]?.functions[selectedFunction]
      ? suiteResult.files[selectedFile].functions[selectedFunction]
      : null;

  const handleUpdateProjectPath = (newPath: string) => {
    // Project changes invalidate all test JSON and selection state.
    setProjectPath(newPath);
    setCurrentTestsJson(null);
    setTestsPath('');
    setSelectedFile(null);
    setSelectedFunction(null);
    setSuiteResult(null);
    initCodebaseDiscovery(newPath);
  };

  return (
    <div className="flex flex-col h-screen overflow-hidden bg-background text-slate-100 font-sans">
      <Header
        suiteResult={suiteResult}
        projectPath={projectPath}
        testsPath={testsPath}
        hasCustomJsonAttached={!!currentTestsJson}
        selectedFile={selectedFile}
        selectedFunction={selectedFunction}
        onUpdateProjectPath={handleUpdateProjectPath}
        onOpenUploadModal={() => handleOpenUploadModal()}
        onRunAllTests={() => executeSuite()}
        isRunning={isRunning}
      />

      <div className="flex-1 flex flex-col min-h-0 overflow-hidden">
        {suiteResult?.summary && (
          <div className="p-4 sm:px-6 bg-[#080c17] border-b border-border">
            <SummaryCards summary={suiteResult.summary} activeFilter={statusFilter} onSelectFilter={setStatusFilter} />
          </div>
        )}

        {error && (
          <div className="m-4 p-4 rounded-xl bg-rose-950/40 border border-rose-800 flex items-start gap-3 text-rose-200 text-sm font-mono">
            <AlertTriangle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
            <div className="flex-1"><strong className="block text-rose-300 font-bold">Execution Error</strong><p className="mt-0.5 text-xs">{error}</p></div>
            <button onClick={() => setError(null)} className="text-xs text-rose-400 hover:text-rose-200 underline">Dismiss</button>
          </div>
        )}

        <div className="flex-1 flex min-h-0 overflow-hidden">
          <ProjectTree
            suiteResult={suiteResult}
            selectedFile={selectedFile}
            selectedFunction={selectedFunction}
            onSelectFunction={handleSelectFunction}
            statusFilter={statusFilter}
            onFilterChange={setStatusFilter}
          />

          {selectedFunctionData && selectedFile ? (
            <FunctionPanel
              filePath={selectedFile}
              functionResult={selectedFunctionData}
              onOpenSource={() => handleOpenSource(selectedFile, selectedFunctionData.name)}
              onOpenAddTest={() => handleOpenUploadModal(selectedFile, selectedFunctionData.name)}
              onRunFunctionTests={handleRunFunctionTests}
              onRunSingleTest={handleRunSingleTest}
              isRunning={isRunning}
            />
          ) : (
            <div className="flex-1 flex flex-col items-center justify-center p-8 text-center text-slate-500">
              <div className="w-14 h-14 rounded-2xl bg-slate-900 border border-slate-800 flex items-center justify-center mb-3"><Terminal className="w-7 h-7 text-cyan-400/60" /></div>
              <h3 className="text-base font-semibold text-slate-300">Select a function to inspect</h3>
              <p className="text-xs text-slate-500 mt-1 max-w-sm">Choose any function from the project tree to view its details, inspect full source code, or attach test cases.</p>
            </div>
          )}
        </div>
      </div>

      {sourceModal.isOpen && (
        <OpenFunctionView filePath={sourceModal.filePath} functionName={sourceModal.functionName} projectRoot={projectPath} onClose={() => setSourceModal({ isOpen: false, filePath: '', functionName: '' })} />
      )}

      <UploadTestsModal
        isOpen={isUploadModalOpen}
        onClose={() => setIsUploadModalOpen(false)}
        onApplyJson={handleApplyJson}
        onApplyUploaded={handleApplyUploaded}
        targetFile={uploadTarget.file}
        targetFunction={uploadTarget.func}
      />
    </div>
  );
};
