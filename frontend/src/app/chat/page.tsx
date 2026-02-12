'use client';

import { useState, useRef, useEffect } from 'react';
import { Send, FileText, ChevronDown, ChevronUp, Bot, User } from 'lucide-react';
import { chat } from '@/lib/api';
import { ChatResponse, Citation } from '@/lib/types';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  citations?: Citation[];
}

function CitationCard({ citation }: { citation: Citation }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="border rounded p-2 text-xs bg-gray-50">
      <div
        className="flex justify-between items-start cursor-pointer"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-center space-x-1">
          <FileText className="h-3 w-3 text-gray-400" />
          <span className="font-medium">
            {citation.document_title || citation.document_filename}
          </span>
        </div>
        {expanded ? (
          <ChevronUp className="h-3 w-3" />
        ) : (
          <ChevronDown className="h-3 w-3" />
        )}
      </div>
      {citation.section_title && (
        <p className="text-gray-600 mt-1">{citation.section_title}</p>
      )}
      <p className="text-gray-500 mt-1">
        p.{citation.page_start + 1}-{citation.page_end + 1} | Score:{' '}
        {(citation.relevance_score * 100).toFixed(0)}%
      </p>
      {expanded && (
        <div className="mt-2 p-2 bg-white rounded text-gray-700">
          {citation.text_preview}
        </div>
      )}
    </div>
  );
}

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [conversationId, setConversationId] = useState<string | undefined>();
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || loading) return;

    const userMessage = input.trim();
    setInput('');
    setMessages((prev) => [...prev, { role: 'user', content: userMessage }]);
    setLoading(true);

    try {
      const response = await chat({
        message: userMessage,
        conversation_id: conversationId,
        top_k: 10,
        include_sources: true,
      });

      setConversationId(response.conversation_id);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: response.message,
          citations: response.citations,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `Error: ${err instanceof Error ? err.message : 'Failed to get response'}`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const clearChat = () => {
    setMessages([]);
    setConversationId(undefined);
  };

  return (
    <div className="flex flex-col h-[calc(100vh-12rem)]">
      <div className="flex justify-between items-center mb-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Research Chat</h1>
          <p className="text-sm text-gray-500">
            Ask questions about your research documents
          </p>
        </div>
        {messages.length > 0 && (
          <button
            onClick={clearChat}
            className="text-sm text-gray-500 hover:text-gray-700"
          >
            Clear Chat
          </button>
        )}
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto bg-white rounded-lg shadow p-4 space-y-4">
        {messages.length === 0 ? (
          <div className="text-center py-12 text-gray-500">
            <Bot className="h-12 w-12 mx-auto text-gray-300" />
            <p className="mt-4">
              Start a conversation by asking a question about your research
              documents.
            </p>
            <div className="mt-4 space-y-2 text-sm">
              <p className="font-medium">Example questions:</p>
              <p>"What are the main findings about neural networks?"</p>
              <p>"Summarize the methodology used in the latest papers"</p>
              <p>"Compare approaches to sentiment analysis"</p>
            </div>
          </div>
        ) : (
          messages.map((message, index) => (
            <div
              key={index}
              className={`flex ${
                message.role === 'user' ? 'justify-end' : 'justify-start'
              }`}
            >
              <div
                className={`max-w-3xl ${
                  message.role === 'user'
                    ? 'bg-primary-600 text-white rounded-lg rounded-br-none'
                    : 'bg-gray-100 text-gray-900 rounded-lg rounded-bl-none'
                } px-4 py-3`}
              >
                <div className="flex items-center space-x-2 mb-1">
                  {message.role === 'user' ? (
                    <User className="h-4 w-4" />
                  ) : (
                    <Bot className="h-4 w-4" />
                  )}
                  <span className="text-xs font-medium">
                    {message.role === 'user' ? 'You' : 'Assistant'}
                  </span>
                </div>
                <div className="whitespace-pre-wrap">{message.content}</div>
                {message.citations && message.citations.length > 0 && (
                  <div className="mt-3 pt-3 border-t border-gray-200 space-y-2">
                    <p className="text-xs font-medium text-gray-600">
                      Sources ({message.citations.length}):
                    </p>
                    {message.citations.slice(0, 5).map((citation, i) => (
                      <CitationCard key={i} citation={citation} />
                    ))}
                    {message.citations.length > 5 && (
                      <p className="text-xs text-gray-500">
                        +{message.citations.length - 5} more sources
                      </p>
                    )}
                  </div>
                )}
              </div>
            </div>
          ))
        )}
        {loading && (
          <div className="flex justify-start">
            <div className="bg-gray-100 text-gray-900 rounded-lg rounded-bl-none px-4 py-3">
              <div className="flex items-center space-x-2">
                <Bot className="h-4 w-4" />
                <span className="text-xs font-medium">Assistant</span>
              </div>
              <div className="mt-2 flex space-x-1">
                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" />
                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce delay-100" />
                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce delay-200" />
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="mt-4 bg-white rounded-lg shadow p-4">
        <div className="flex space-x-4">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask a question about your research documents..."
            rows={2}
            className="flex-1 resize-none border rounded-lg px-4 py-2 focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
          />
          <button
            onClick={handleSend}
            disabled={loading || !input.trim()}
            className="px-6 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 self-end"
          >
            <Send className="h-5 w-5" />
          </button>
        </div>
      </div>
    </div>
  );
}
