'use client';

import { useState } from 'react';
import { Search, Filter, FileText, ChevronDown, ChevronUp } from 'lucide-react';
import { search } from '@/lib/api';
import { SearchResponse, SearchResult, SearchFilters } from '@/lib/types';

function ResultCard({ result }: { result: SearchResult }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="bg-white rounded-lg shadow p-4 hover:shadow-md transition-shadow">
      <div className="flex justify-between items-start">
        <div className="flex-1">
          <div className="flex items-center space-x-2">
            <FileText className="h-4 w-4 text-gray-400" />
            <span className="font-medium text-gray-900">
              {result.document_title || result.document_filename}
            </span>
          </div>
          {result.section_title && (
            <p className="text-sm text-gray-600 mt-1">{result.section_title}</p>
          )}
          <p className="text-xs text-gray-500 mt-1">
            Pages {result.page_start + 1}-{result.page_end + 1} | Score:{' '}
            {(result.score * 100).toFixed(1)}%
          </p>
        </div>
        <button
          onClick={() => setExpanded(!expanded)}
          className="text-gray-400 hover:text-gray-600"
        >
          {expanded ? (
            <ChevronUp className="h-5 w-5" />
          ) : (
            <ChevronDown className="h-5 w-5" />
          )}
        </button>
      </div>
      {expanded && result.text && (
        <div className="mt-3 p-3 bg-gray-50 rounded text-sm text-gray-700">
          {result.text}
        </div>
      )}
    </div>
  );
}

export default function SearchPage() {
  const [query, setQuery] = useState('');
  const [topK, setTopK] = useState(10);
  const [topicFocus, setTopicFocus] = useState('');
  const [showFilters, setShowFilters] = useState(false);
  const [filters, setFilters] = useState<SearchFilters>({});
  const [results, setResults] = useState<SearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSearch = async () => {
    if (!query.trim()) return;

    setLoading(true);
    setError(null);

    try {
      const response = await search({
        query: query.trim(),
        top_k: topK,
        topic_focus: topicFocus || undefined,
        filters: Object.keys(filters).length > 0 ? filters : undefined,
        include_text: true,
      });
      setResults(response);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Search failed');
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      handleSearch();
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Semantic Search</h1>
        <p className="mt-1 text-sm text-gray-500">
          Search across your research documents using natural language.
        </p>
      </div>

      {/* Search box */}
      <div className="bg-white rounded-lg shadow p-4">
        <div className="flex space-x-4">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-5 w-5 text-gray-400" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Enter your search query..."
              className="w-full pl-10 pr-4 py-3 border rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
            />
          </div>
          <button
            onClick={() => setShowFilters(!showFilters)}
            className={`px-4 py-2 border rounded-lg flex items-center space-x-2 ${
              showFilters ? 'bg-gray-100' : ''
            }`}
          >
            <Filter className="h-5 w-5" />
            <span>Filters</span>
          </button>
          <button
            onClick={handleSearch}
            disabled={loading || !query.trim()}
            className="px-6 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50"
          >
            {loading ? 'Searching...' : 'Search'}
          </button>
        </div>

        {/* Filters */}
        {showFilters && (
          <div className="mt-4 pt-4 border-t grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700">
                Topic Focus
              </label>
              <input
                type="text"
                value={topicFocus}
                onChange={(e) => setTopicFocus(e.target.value)}
                placeholder="e.g., machine learning"
                className="mt-1 w-full border rounded-md px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">
                Results (Top K)
              </label>
              <input
                type="number"
                value={topK}
                onChange={(e) => setTopK(parseInt(e.target.value) || 10)}
                min={1}
                max={50}
                className="mt-1 w-full border rounded-md px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">
                Year Range
              </label>
              <div className="flex space-x-2 mt-1">
                <input
                  type="number"
                  value={filters.year_from || ''}
                  onChange={(e) =>
                    setFilters({
                      ...filters,
                      year_from: parseInt(e.target.value) || undefined,
                    })
                  }
                  placeholder="From"
                  className="w-1/2 border rounded-md px-3 py-2 text-sm"
                />
                <input
                  type="number"
                  value={filters.year_to || ''}
                  onChange={(e) =>
                    setFilters({
                      ...filters,
                      year_to: parseInt(e.target.value) || undefined,
                    })
                  }
                  placeholder="To"
                  className="w-1/2 border rounded-md px-3 py-2 text-sm"
                />
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Error */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-md p-4 text-red-700">
          {error}
        </div>
      )}

      {/* Results */}
      {results && (
        <div className="space-y-4">
          <div className="flex justify-between items-center">
            <h2 className="text-lg font-medium text-gray-900">
              {results.total_results} Results
            </h2>
            <span className="text-sm text-gray-500">
              Query: "{results.query}"
            </span>
          </div>
          {results.results.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              No results found. Try a different query.
            </div>
          ) : (
            <div className="space-y-3">
              {results.results.map((result) => (
                <ResultCard key={result.chunk_id} result={result} />
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
