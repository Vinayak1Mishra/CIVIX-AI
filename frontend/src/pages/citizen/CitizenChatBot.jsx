import React, { useState, useEffect, useRef } from 'react';
import api from '../../services/api';
import { useUI } from '../../context/UIContext';
import RichText from '../../components/RichText';
import { Bot, Send, User, RotateCcw } from 'lucide-react';

const SUGGESTED_QUESTIONS = [
  'Track my complaints',
  'How do I report garbage?',
  'Explain waste categories',
  'What does verification pending mean?',
  'The garbage is still not cleaned',
  'How long does resolution take?'
];

const WELCOME = {
  id: 'welcome',
  role: 'assistant',
  content: 'Hello! I am your CIVIX AI Civic Assistant. Ask me how to report waste, where your complaint has reached, or which bin something belongs in.'
};

export default function CitizenChatBot() {
  const { ask, toast } = useUI();
  const [messages, setMessages] = useState([WELCOME]);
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
  }, [messages, sending]);

  const clearChat = async () => {
    if ((await ask({ title: 'Start a new conversation?', message: 'The messages here will be deleted.', confirm: 'Start new', danger: true })) === null) return;
    try {
      await api.delete('/api/chatbot/history');
      setMessages([WELCOME]);
    } catch {
      toast('The conversation could not be cleared.', 'error');
    }
  };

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
        content: 'I could not reach the server. Please try again in a moment.'
      };
      setMessages(prev => [...prev, errMsg]);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="bg-white rounded-3xl border border-gray-200/80 shadow-sm flex flex-col h-[calc(100dvh-11rem)] md:h-[calc(100dvh-7rem)] min-h-[420px] max-h-[760px] max-w-3xl mx-auto overflow-hidden">
      {/* Chat Header */}
      <div className="p-4 sm:p-5 bg-gradient-to-r from-emerald-700 to-emerald-900 text-white flex items-center gap-3">
        <div className="p-2.5 bg-white/10 rounded-2xl backdrop-blur-sm">
          <Bot className="h-6 w-6 text-emerald-300" />
        </div>
        <div>
          <h2 className="font-black text-lg tracking-tight">AI Civic Assistant</h2>
          <p className="text-xs text-emerald-100">Civic help and complaint tracking</p>
        </div>
        {messages.length > 1 && (
          <button onClick={clearChat} className="ml-auto flex items-center gap-1.5 text-xs font-semibold text-emerald-50 hover:bg-white/10 px-3 py-1.5 rounded-lg transition-colors">
            <RotateCcw className="h-3.5 w-3.5" /> New chat
          </button>
        )}
      </div>

      {/* Message List */}
      <div ref={scrollRef} aria-live="polite" className="flex-1 p-4 sm:p-6 overflow-y-auto space-y-4 bg-slate-50/50">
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
              className={`p-4 rounded-2xl max-w-[82%] text-sm leading-relaxed whitespace-pre-wrap break-words ${
                m.role === 'user'
                  ? 'bg-slate-900 text-white rounded-tr-none'
                  : 'bg-white text-gray-800 border border-gray-200/80 shadow-sm rounded-tl-none'
              }`}
            >
              <RichText text={m.content} />
            </div>
          </div>
        ))}

        {sending && (
          <div className="flex items-center gap-3" role="status">
            <div className="h-8 w-8 rounded-full flex items-center justify-center bg-emerald-600 text-white"><Bot className="h-4 w-4" /></div>
            <span className="text-sm text-gray-600">Typing…</span>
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
            className="px-3 py-1.5 rounded-full bg-slate-100 hover:bg-emerald-50 hover:text-emerald-800 text-xs font-semibold text-gray-700 shrink-0 border border-gray-200 transition-colors"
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
          aria-label="Your message"
          maxLength={1000}
          placeholder="Ask a question or type a complaint ID"
          className="flex-1 min-w-0 px-4 py-2.5 rounded-xl border border-gray-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 font-medium"
        />
        <button
          type="submit"
          aria-label="Send message"
          disabled={sending || !input.trim()}
          className="p-2.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl shadow-md transition-colors disabled:opacity-50"
        >
          <Send className="h-4 w-4" />
        </button>
      </form>
    </div>
  );
}
