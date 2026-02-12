'use client';

import { useState, useEffect } from 'react';
import {
  FileText,
  Layers,
  Sparkles,
  RefreshCw,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import {
  getDocuments,
  summarizeDocument,
  crossPaperSummary,
  analyzeLastDocument,
  getSummaries,
} from '@/lib/api';
import { Document, SummaryResponse } from '@/lib/types';

type SummaryMode = 'document' | 'cross' | 'novelty';

export default function SummariesPage() {
  const [mode, setMode] = useState<SummaryMode>('document');
  const [documents, setDocuments] = useState<Document[]>([]);
  const [selectedDocs, setSelectedDocs] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<SummaryResponse | null>(null);
  const [pastSummaries, setPastSummaries] = useState<any[]>([]);
  const [focusTopics, setFocusTopics] = useState('');
  const [comparisonAspects, setComparisonAspects] = useState('');
  const [noveltyThreshold, setNoveltyThreshold] = useState(0.7);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [docsResponse, summariesResponse] = await Promise.all([
          getDocuments(1, 100, 'completed'),
          getSummaries(20),
        ]);
        setDocuments(docsResponse.documents);
        setPastSummaries(summariesResponse.summaries);
      } catch (err) {
        console.error('Failed to load data:', err);
      }
    };
    fetchData();
  }, []);

  const toggleDocument = (id: string) => {
    setSelectedDocs((prev) =>
      prev.includes(id) ? prev.filter((d) => d !== id) : [...prev, id]
    );
  };

  const handleGenerate = async () => {
    if (mode === 'document' && selectedDocs.length !== 1) {
      setError('Please select exactly one document for single document summary');
      return;
    }
    if (mode === 'cross' && selectedDocs.length < 2) {
      setError('Please select at least 2 documents for cross-paper summary');
      return;
    }
    if (mode === 'novelty' && selectedDocs.length !== 1) {
      setError('Please select exactly one document for novelty analysis');
      return;
    }

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      let response: SummaryResponse;

      if (mode === 'document') {
        response = await summarizeDocument({
          document_id: selectedDocs[0],
          focus_topics: focusTopics
            ? focusTopics.split(',').map((t) => t.trim())
            : undefined,
        });
      } else if (mode === 'cross') {
        response = await crossPaperSummary({
          document_ids: selectedDocs,
          comparison_aspects: comparisonAspects
            ? comparisonAspects.split(',').map((a) => a.trim())
            : undefined,
        });
      } else {
        response = await analyzeLastDocument({
          document_id: selectedDocs[0],
          novelty_threshold: noveltyThreshold,
        });
      }

      setResult(response);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to generate summary');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Summaries & Analysis</h1>
        <p className="mt-1 text-sm text-gray-500">
          Generate summaries and analyze your research documents.
        </p>
      </div>

      {/* Mode selection */}
      <div className="flex space-x-4">
        <button
          onClick={() => setMode('document')}
          className={`flex items-center space-x-2 px-4 py-2 rounded-lg border ${
            mode === 'document'
              ? 'bg-primary-50 border-primary-500 text-primary-700'
              : 'border-gray-300 hover:bg-gray-50'
          }`}
        >
          <FileText className="h-5 w-5" />
          <span>Single Document</span>
        </button>
        <button
          onClick={() => setMode('cross')}
          className={`flex items-center space-x-2 px-4 py-2 rounded-lg border ${
            mode === 'cross'
              ? 'bg-primary-50 border-primary-500 text-primary-700'
              : 'border-gray-300 hover:bg-gray-50'
          }`}
        >
          <Layers className="h-5 w-5" />
          <span>Cross-Paper</span>
        </button>
        <button
          onClick={() => setMode('novelty')}
          className={`flex items-center space-x-2 px-4 py-2 rounded-lg border ${
            mode === 'novelty'
              ? 'bg-primary-50 border-primary-500 text-primary-700'
              : 'border-gray-300 hover:bg-gray-50'
          }`}
        >
          <Sparkles className="h-5 w-5" />
          <span>Novelty Analysis</span>
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Document selection */}
        <div className="lg:col-span-2 bg-white rounded-lg shadow p-6">
          <h2 className="text-lg font-medium text-gray-900 mb-4">
            Select Documents
            {mode === 'document' && (
              <span className="text-sm font-normal text-gray-500 ml-2">
                (select 1)
              </span>
            )}
            {mode === 'cross' && (
              <span className="text-sm font-normal text-gray-500 ml-2">
                (select 2+)
              </span>
            )}
            {mode === 'novelty' && (
              <span className="text-sm font-normal text-gray-500 ml-2">
                (select the newest document)
              </span>
            )}
          </h2>

          {documents.length === 0 ? (
            <p className="text-gray-500">
              No completed documents available. Upload and process documents
              first.
            </p>
          ) : (
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {documents.map((doc) => (
                <label
                  key={doc.id}
                  className={`flex items-center p-3 border rounded-lg cursor-pointer hover:bg-gray-50 ${
                    selectedDocs.includes(doc.id)
                      ? 'border-primary-500 bg-primary-50'
                      : 'border-gray-200'
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={selectedDocs.includes(doc.id)}
                    onChange={() => toggleDocument(doc.id)}
                    className="h-4 w-4 text-primary-600 rounded"
                  />
                  <div className="ml-3">
                    <p className="text-sm font-medium text-gray-900">
                      {doc.title || doc.filename}
                    </p>
                    <p className="text-xs text-gray-500">
                      {doc.num_pages} pages | {doc.chunk_count} chunks
                    </p>
                  </div>
                </label>
              ))}
            </div>
          )}

          {/* Mode-specific options */}
          <div className="mt-4 pt-4 border-t space-y-4">
            {mode === 'document' && (
              <div>
                <label className="block text-sm font-medium text-gray-700">
                  Focus Topics (optional)
                </label>
                <input
                  type="text"
                  value={focusTopics}
                  onChange={(e) => setFocusTopics(e.target.value)}
                  placeholder="e.g., methodology, results, conclusions"
                  className="mt-1 w-full border rounded-md px-3 py-2 text-sm"
                />
              </div>
            )}
            {mode === 'cross' && (
              <div>
                <label className="block text-sm font-medium text-gray-700">
                  Comparison Aspects (optional)
                </label>
                <input
                  type="text"
                  value={comparisonAspects}
                  onChange={(e) => setComparisonAspects(e.target.value)}
                  placeholder="e.g., methodology, findings, limitations"
                  className="mt-1 w-full border rounded-md px-3 py-2 text-sm"
                />
              </div>
            )}
            {mode === 'novelty' && (
              <div>
                <label className="block text-sm font-medium text-gray-700">
                  Novelty Threshold: {noveltyThreshold}
                </label>
                <input
                  type="range"
                  min={0}
                  max={1}
                  step={0.1}
                  value={noveltyThreshold}
                  onChange={(e) => setNoveltyThreshold(parseFloat(e.target.value))}
                  className="mt-1 w-full"
                />
                <p className="text-xs text-gray-500">
                  Lower = more content considered novel
                </p>
              </div>
            )}
          </div>

          {error && (
            <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded text-red-700 text-sm">
              {error}
            </div>
          )}

          <button
            onClick={handleGenerate}
            disabled={loading || selectedDocs.length === 0}
            className="mt-4 w-full px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 flex items-center justify-center space-x-2"
          >
            {loading ? (
              <>
                <RefreshCw className="h-5 w-5 animate-spin" />
                <span>Generating...</span>
              </>
            ) : (
              <>
                <Sparkles className="h-5 w-5" />
                <span>Generate Summary</span>
              </>
            )}
          </button>
        </div>

        {/* Past summaries */}
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-lg font-medium text-gray-900 mb-4">
            Recent Summaries
          </h2>
          {pastSummaries.length === 0 ? (
            <p className="text-gray-500 text-sm">No summaries yet.</p>
          ) : (
            <div className="space-y-2">
              {pastSummaries.map((summary) => (
                <div
                  key={summary.id}
                  className="p-2 border rounded text-sm hover:bg-gray-50"
                >
                  <p className="font-medium capitalize">
                    {summary.summary_type.replace('_', ' ')}
                  </p>
                  <p className="text-xs text-gray-500">
                    {new Date(summary.created_at).toLocaleString()}
                  </p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Result */}
      {result && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-lg font-medium text-gray-900 mb-4">
            Generated Summary
          </h2>
          <div className="prose max-w-none">
            <div className="whitespace-pre-wrap text-gray-700">
              {result.content}
            </div>
          </div>
          {result.citations && result.citations.length > 0 && (
            <div className="mt-4 pt-4 border-t">
              <h3 className="text-sm font-medium text-gray-900 mb-2">
                Sources ({result.citations.length})
              </h3>
              <div className="space-y-1 text-xs text-gray-600">
                {result.citations.slice(0, 10).map((citation, i) => (
                  <p key={i}>
                    [{i + 1}] {citation.document_title || 'Document'} - p.
                    {citation.page_start + 1}-{citation.page_end + 1}
                  </p>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
