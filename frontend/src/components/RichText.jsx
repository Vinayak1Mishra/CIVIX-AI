import React from 'react';

/** Shows **bold** text from the assistant as bold. Nothing is inserted as HTML. */
export default function RichText({ text }) {
  return String(text).split(/(\*\*[^*]+\*\*)/g).map((part, i) =>
    part.startsWith('**') && part.endsWith('**') ? <strong key={i}>{part.slice(2, -2)}</strong> : part
  );
}
