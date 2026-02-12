'use client';

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import Link from 'next/link';
import {
  ArrowLeft,
  FileText,
  Calendar,
  Users,
  Tag,
  Layers,
  RefreshCw,
} from 'lucide-react';
import { getDocument, getDocumentChunks, getDocumentJobs } from '@/lib/api';
import { Document, Chunk, Job } from '@/lib/types';

function StatusBadge({ status }: { status: string }) {
  const styles: Record<string, string> = {
    pending: 'bg-gray-100 text-gray-800',
    processing: 'bg-blue-100 text-blue-800',
    completed: 'bg-green-100 text-green-800',
    failed: 'bg-red-100 text-red-800',
    queued: 'bg-yellow-100 text-yellow-800',
  };

  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${styles[status] || styles.pending}`}
    >
      {status}
    </span>
  );
}

export default function DocumentDetailPage() {
  const params = useParams();
  const documentId = params.id as string;

  const [document, setDocument] = useState<Document | null>(null);
  const [chunks, setChunks] = useState<Chunk[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [chunkPage, setChunkPage] = useState(1);
  const [totalChunkPages, setTotalChunkPages] = useState(1);

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      try {
        const [docData, jobsData] = await Promise.all([
          getDocument(documentId),
          getDocumentJobs(documentId),
        ]);
        setDocument(docData);
        setJobs(jobsData.jobs);

        if (docData.status === 'completed') {
          const chunksData = await getDocumentChunks(documentId, 1, 20);
          setChunks(chunksData.chunks);
          setTotalChunkPages(chunksData.total_pages);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load document');
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [documentId]);

  const loadMoreChunks = async () => {
    const nextPage = chunkPage + 1;
    const chunksData = await getDocumentChunks(documentId, nextPage, 20);
    setChunks((prev) => [...prev, ...chunksData.chunks]);
    setChunkPage(nextPage);
  };

  if (loading) {
    return (
      <div className="flex justify-center py-12">
        <RefreshCw className="h-8 w-8 text-gray-400 animate-spin" />
      </div>
    );
  }

  if (error || !document) {
    return (
      <div className="text-center py-12">
        <p className="text-red-600">{error || 'Document not found'}</p>
        <Link href="/library" className="mt-4 text-primary-600 hover:underline">
          Back to Library
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center space-x-4">
        <Link href="/library" className="text-gray-500 hover:text-gray-700">
          <ArrowLeft className="h-5 w-5" />
        </Link>
        <div className="flex-1">
          <h1 className="text-2xl font-bold text-gray-900">
            {document.title || document.filename}
          </h1>
          {document.title && (
            <p className="text-sm text-gray-500">{document.filename}</p>
          )}
        </div>
        <StatusBadge status={document.status} />
      </div>

      {/* Metadata */}
      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-lg font-medium text-gray-900 mb-4">
          Document Information
        </h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {document.authors && document.authors.length > 0 && (
            <div>
              <div className="flex items-center text-sm text-gray-500">
                <Users className="h-4 w-4 mr-1" />
                Authors
              </div>
              <p className="text-sm text-gray-900">
                {document.authors.join(', ')}
              </p>
            </div>
          )}
          {document.year && (
            <div>
              <div className="flex items-center text-sm text-gray-500">
                <Calendar className="h-4 w-4 mr-1" />
                Year
              </div>
              <p className="text-sm text-gray-900">{document.year}</p>
            </div>
          )}
          <div>
            <div className="flex items-center text-sm text-gray-500">
              <FileText className="h-4 w-4 mr-1" />
              Pages
            </div>
            <p className="text-sm text-gray-900">{document.num_pages || '-'}</p>
          </div>
          <div>
            <div className="flex items-center text-sm text-gray-500">
              <Layers className="h-4 w-4 mr-1" />
              Chunks
            </div>
            <p className="text-sm text-gray-900">{document.chunk_count}</p>
          </div>
        </div>
        {document.tags && document.tags.length > 0 && (
          <div className="mt-4">
            <div className="flex items-center text-sm text-gray-500 mb-2">
              <Tag className="h-4 w-4 mr-1" />
              Tags
            </div>
            <div className="flex flex-wrap gap-2">
              {document.tags.map((tag) => (
                <span
                  key={tag}
                  className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-primary-100 text-primary-800"
                >
                  {tag}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Processing Jobs */}
      {jobs.length > 0 && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-lg font-medium text-gray-900 mb-4">
            Processing History
          </h2>
          <div className="space-y-3">
            {jobs.map((job) => (
              <div
                key={job.id}
                className="flex items-center justify-between border-b pb-3"
              >
                <div>
                  <StatusBadge status={job.status} />
                  <span className="ml-2 text-sm text-gray-600">
                    {job.current_step || 'Queued'}
                  </span>
                </div>
                <div className="text-sm text-gray-500">
                  {job.status === 'processing' && (
                    <span>
                      {Math.round(job.progress * 100)}% ({job.processed_pages}/
                      {job.total_pages} pages)
                    </span>
                  )}
                  {job.status === 'completed' && job.completed_at && (
                    <span>
                      Completed{' '}
                      {new Date(job.completed_at).toLocaleString()}
                    </span>
                  )}
                  {job.status === 'failed' && (
                    <span className="text-red-600">{job.error_message}</span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Chunks */}
      {chunks.length > 0 && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-lg font-medium text-gray-900 mb-4">
            Document Chunks
          </h2>
          <div className="space-y-4">
            {chunks.map((chunk) => (
              <div
                key={chunk.id}
                className="border rounded-lg p-4 hover:border-primary-300"
              >
                <div className="flex justify-between items-start mb-2">
                  <div>
                    {chunk.section_title && (
                      <span className="font-medium text-gray-900">
                        {chunk.section_title}
                      </span>
                    )}
                    {chunk.section_path && (
                      <span className="text-xs text-gray-500 ml-2">
                        {chunk.section_path}
                      </span>
                    )}
                  </div>
                  <span className="text-xs text-gray-500">
                    Pages {chunk.page_start + 1}-{chunk.page_end + 1} |{' '}
                    {chunk.token_count} tokens
                  </span>
                </div>
                <p className="text-sm text-gray-700 line-clamp-3">
                  {chunk.text}
                </p>
              </div>
            ))}
          </div>
          {chunkPage < totalChunkPages && (
            <button
              onClick={loadMoreChunks}
              className="mt-4 w-full py-2 text-sm text-primary-600 hover:text-primary-800"
            >
              Load More Chunks
            </button>
          )}
        </div>
      )}
    </div>
  );
}
