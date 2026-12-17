import React, { createContext, useCallback, useContext, useMemo, useRef, useState } from 'react';
import { AlertCircle, Bell, CheckCircle, X } from 'lucide-react';
import Modal from '../components/Modal';

const UIContext = createContext(null);
export const useUI = () => useContext(UIContext);

const TONES = {
  success: { icon: CheckCircle, cls: 'text-emerald-600' },
  error: { icon: AlertCircle, cls: 'text-red-600' },
  info: { icon: Bell, cls: 'text-slate-700' },
};

/** Messages in the corner, and "are you sure" questions that look like the rest of the app. */
export function UIProvider({ children }) {
  const [toasts, setToasts] = useState([]);
  const [question, setQuestion] = useState(null);
  const [text, setText] = useState('');
  const nextId = useRef(1);

  const dismiss = useCallback((id) => setToasts((list) => list.filter((t) => t.id !== id)), []);
  const toast = useCallback((message, tone = 'success', title) => {
    const id = nextId.current++;
    setToasts((list) => [...list.slice(-2), { id, message, tone, title }]);
    setTimeout(() => dismiss(id), tone === 'error' ? 8000 : 5000);
  }, [dismiss]);

  /** Resolves to null when cancelled, otherwise to the note typed (an empty string if there is no note). */
  const ask = useCallback((options) => new Promise((resolve) => {
    setText(options.input?.value ?? '');
    setQuestion({ ...options, resolve });
  }), []);

  const answer = (value) => {
    question?.resolve(value);
    setQuestion(null);
  };

  const value = useMemo(() => ({ toast, ask }), [toast, ask]);
  const blocked = question?.input?.required && !text.trim();

  return (
    <UIContext.Provider value={value}>
      {children}

      {question && (
        <Modal title={question.title} onClose={() => answer(null)} size="max-w-md">
          <form onSubmit={(e) => { e.preventDefault(); if (!blocked) answer(text.trim()); }} className="space-y-4">
            {question.message && <p className="text-sm text-gray-600 leading-relaxed">{question.message}</p>}
            {question.input && (
              <label className="block text-xs font-semibold text-gray-700">
                {question.input.label}
                <textarea
                  rows={2}
                  autoFocus
                  maxLength={1000}
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  placeholder={question.input.placeholder}
                  className="mt-1 w-full px-3.5 py-2 rounded-xl border border-gray-300 text-sm font-normal"
                />
              </label>
            )}
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => answer(null)} className="px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 text-sm font-bold rounded-xl transition-colors">
                Cancel
              </button>
              <button type="submit" disabled={blocked} className={`px-4 py-2 text-white text-sm font-bold rounded-xl shadow-sm transition-colors disabled:opacity-50 ${question.danger ? 'bg-red-600 hover:bg-red-700' : 'bg-emerald-600 hover:bg-emerald-700'}`}>
                {question.confirm || 'Confirm'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      <div className="fixed z-[70] top-[4.5rem] sm:top-auto sm:bottom-4 left-4 right-4 sm:right-auto sm:w-96 space-y-2 pointer-events-none" role="status" aria-live="polite">
        {toasts.map(({ id, message, tone, title }) => {
          const { icon: Icon, cls } = TONES[tone] || TONES.info;
          return (
            <div key={id} className="pointer-events-auto animate-pop flex items-start gap-3 bg-white border border-gray-200 shadow-xl rounded-2xl p-4">
              <Icon className={`h-5 w-5 shrink-0 ${cls}`} />
              <div className="min-w-0 flex-1 text-sm text-gray-700">
                {title && <p className="font-bold text-gray-900">{title}</p>}
                <p className="break-words">{message}</p>
              </div>
              <button onClick={() => dismiss(id)} aria-label="Dismiss message" className="text-gray-500 hover:text-gray-800 rounded">
                <X className="h-4 w-4" />
              </button>
            </div>
          );
        })}
      </div>
    </UIContext.Provider>
  );
}
