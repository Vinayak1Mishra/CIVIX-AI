import React, { useEffect, useState } from 'react';
import { Maximize2, ScanSearch, X } from 'lucide-react';
import { photoUrl } from '../services/api';

/** A photo with the AI's boxes drawn on top. Click to see it full size. */
export default function EvidencePhoto({ src, alt, boxes = [], empty = 'No photo', className = 'h-56' }) {
  const [size, setSize] = useState(null);
  const [failed, setFailed] = useState(false);
  const [showBoxes, setShowBoxes] = useState(true);
  const [large, setLarge] = useState(false);

  useEffect(() => {
    if (!large) return undefined;
    const onKey = (e) => {
      if (e.key === 'Escape') {
        e.stopImmediatePropagation();
        setLarge(false);
      }
    };
    document.addEventListener('keydown', onKey, true);
    return () => document.removeEventListener('keydown', onKey, true);
  }, [large]);

  if (!src || failed) {
    return (
      <div className={`${className} rounded-2xl bg-slate-100 border border-slate-200 flex items-center justify-center text-slate-600 text-sm text-center p-4`}>
        {failed ? 'This photo is no longer stored on the server' : empty}
      </div>
    );
  }

  const drawn = showBoxes && size ? boxes.filter((b) => b && b.x2 > b.x1) : [];
  const picture = (fit) => (
    <>
      <img
        src={photoUrl(src)}
        alt={alt}
        loading="lazy"
        onLoad={(e) => setSize({ w: e.target.naturalWidth, h: e.target.naturalHeight })}
        onError={() => setFailed(true)}
        className={`absolute inset-0 w-full h-full ${fit}`}
      />
      {drawn.length > 0 && (
        <svg viewBox={`0 0 ${size.w} ${size.h}`} className="absolute inset-0 w-full h-full pointer-events-none" aria-hidden="true">
          {drawn.map((b, i) => {
            const unit = Math.max(size.w, size.h) / 100;
            const text = `${b.class_name} ${Math.round(b.confidence * 100)}%`;
            const tagY = b.y1 > unit * 5 ? b.y1 - unit * 4.6 : b.y1;
            const tagW = text.length * unit * 2.05 + unit * 1.6;
            const tagX = Math.min(b.x1, size.w - tagW);
            return (
              <g key={i}>
                <rect x={b.x1} y={b.y1} width={b.x2 - b.x1} height={b.y2 - b.y1} fill="none" stroke="#10b981" strokeWidth={unit * 0.7} rx={unit * 0.6} />
                <rect x={Math.max(0, tagX)} y={tagY} width={tagW} height={unit * 4.6} fill="#047857" rx={unit * 0.6} />
                <text x={Math.max(0, tagX) + unit * 0.8} y={tagY + unit * 3.3} fontSize={unit * 3.2} fill="#fff" fontWeight="600">{text}</text>
              </g>
            );
          })}
        </svg>
      )}
    </>
  );

  return (
    <div className={`${className} relative rounded-2xl overflow-hidden bg-slate-900 border border-slate-200`}>
      {picture('object-contain')}
      <div className="absolute top-2 right-2 flex gap-1.5">
        {boxes.length > 0 && (
          <button type="button" onClick={() => setShowBoxes(!showBoxes)} aria-pressed={showBoxes} title={showBoxes ? 'Hide AI boxes' : 'Show AI boxes'}
            className={`p-1.5 rounded-lg shadow ${showBoxes ? 'bg-emerald-600 text-white' : 'bg-white text-slate-700'}`}>
            <ScanSearch className="h-4 w-4" />
          </button>
        )}
        <button type="button" onClick={() => setLarge(true)} title="View full size" className="p-1.5 rounded-lg bg-white text-slate-700 shadow">
          <Maximize2 className="h-4 w-4" />
        </button>
      </div>
      {large && (
        <div className="fixed inset-0 z-[80] bg-black/90 p-4" onClick={() => setLarge(false)}>
          <div className="relative w-full h-full">{picture('object-contain')}</div>
          <button type="button" aria-label="Close full size photo" className="absolute top-4 right-4 p-2 rounded-full bg-white text-slate-800">
            <X className="h-5 w-5" />
          </button>
        </div>
      )}
    </div>
  );
}
