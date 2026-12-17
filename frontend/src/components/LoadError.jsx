import React from 'react';
import { RefreshCcw, WifiOff } from 'lucide-react';
import EmptyState from './EmptyState';

/** Shown when data could not be loaded, so a failure never looks like "you have nothing here". */
export default function LoadError({ message, onRetry }) {
  return (
    <EmptyState
      icon={WifiOff}
      title="Could not load this page"
      description={message}
      action={
        <button onClick={onRetry} className="inline-flex items-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-bold rounded-xl">
          <RefreshCcw className="h-4 w-4" /> Try again
        </button>
      }
    />
  );
}
