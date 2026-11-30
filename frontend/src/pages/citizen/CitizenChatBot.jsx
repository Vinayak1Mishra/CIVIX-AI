import React, { useState, useEffect, useRef } from 'react';
import api from '../../services/api';
import { Bot, Send, User, Sparkles, HelpCircle } from 'lucide-react';

const SUGGESTED_QUESTIONS = [
  'How do I report garbage?',
  'Explain waste categories',
  'What does verification pending mean?',
  'The garbage is still not cleaned',
  'How long does resolution take?'
];

export default function CitizenChatBot() {
  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      role: 'assistant',
      content: 'Hello! I am your CIVIX AI Civic Assistant. How can I help you today? You can ask me how to report waste, check complaint progress, or learn about municipal segregation guidelines.'
    }
  ]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const scrollRef = useRef(null);

  useEffect(() => {
    async function loadHistory() {
      try {
        const res = await api.get('/api/chatbot/history');
        if (res.data && res.data.length > 0) {
          setMessages(res.data);
        }
      } catch (err) {
        // history fetch error handled
      }
    }
    loadHistory();
  }, []);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const handleSend = async (textToSend) => {
    const text = textToSend || input;
    if (!text.trim() || sending) return;

    const userMsg = { id: Date.now().toString(), role: 'user', content: text };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setSending(true);

    try {
      const res = await api.post('/api/chatbot/message', { message: text });
      const botMsg = { id: (Date.now() + 1).toString(), role: 'assistant', content: res.data.response };
      setMessages(prev => [...prev, botMsg]);
    } catch (err) {
      const errMsg = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: 'I apologize, but I could not connect to the municipal assistant service. Please try again shortly.'
      };
      setMessages(prev => [...prev, errMsg]);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="bg-white rounded-3xl border border-gray-200/80 shadow-sm flex flex-col h-[650px] max-w-3xl mx-auto overflow-hidden">
      {/* Chat Header */}
      <div className="p-4 sm:p-5 bg-gradient-to-r from-emerald-700 to-emerald-900 text-white flex items-center gap-3">
        <div className="p-2.5 bg-white/10 rounded-2xl backdrop-blur-sm">
          <Bot className="h-6 w-6 text-emerald-300" />
        </div>
        <div>
          <h2 className="font-black text-lg tracking-tight">AI Civic Assistant</h2>
          <p className="text-xs text-emerald-200">Natural Language Civic Help & Complaint Tracking</p>
        </div>
      </div>

      {/* Message List */}
      <div ref={scrollRef} className="flex-1 p-4 sm:p-6 overflow-y-auto space-y-4 bg-slate-50/50">
        {messages.map((m) => (
          <div
            key={m.id}
            className={`flex items-start gap-3 ${m.role === 'user' ? 'flex-row-reverse' : ''}`}
          >
            <div
              className={`h-8 w-8 rounded-full flex items-center justify-center shrink-0 ${
                m.role === 'user'
                  ? 'bg-slate-900 text-white'
                  : 'bg-emerald-600 text-white shadow-sm'
              }`}
            >
              {m.role === 'user' ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
            </div>

            <div
              className={`p-4 rounded-2xl max-w-[80%] text-xs leading-relaxed whitespace-pre-wrap ${
                m.role === 'user'
                  ? 'bg-slate-900 text-white rounded-tr-none'
                  : 'bg-white text-gray-800 border border-gray-200/80 shadow-sm rounded-tl-none font-medium'
              }`}
            >
              {m.content}
            </div>
          </div>
        ))}

        {sending && (
          <div className="flex items-center gap-2 text-xs text-emerald-700 font-semibold p-2">
            <Sparkles className="h-4 w-4 animate-spin text-emerald-600" />
            <span>Assistant is typing...</span>
          </div>
        )}
      </div>

      {/* Suggested Quick Question Pills */}
      <div className="p-3 bg-white border-t border-gray-100 flex gap-2 overflow-x-auto no-scrollbar">
        {SUGGESTED_QUESTIONS.map((q, i) => (
          <button
            key={i}
            onClick={() => handleSend(q)}
            disabled={sending}
            className="px-3 py-1.5 rounded-full bg-slate-100 hover:bg-emerald-50 hover:text-emerald-800 text-[11px] font-semibold text-gray-600 shrink-0 border border-gray-200 transition-colors"
          >
            {q}
          </button>
        ))}
      </div>

      {/* Input Form */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSend();
        }}
        className="p-4 bg-white border-t border-gray-200 flex items-center gap-2"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a question or track complaint (e.g., CVX-2026-00052)..."
          className="flex-1 px-4 py-2.5 rounded-xl border border-gray-300 text-xs focus:outline-none focus:ring-2 focus:ring-emerald-500 font-medium"
        />
        <button
          type="submit"
          disabled={sending || !input.trim()}
          className="p-2.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl shadow-md transition-colors disabled:opacity-50"
        >
          <Send className="h-4 w-4" />
        </button>
      </form>
    </div>
  );
}
