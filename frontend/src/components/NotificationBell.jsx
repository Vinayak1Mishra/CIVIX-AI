import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bell, CheckCheck } from 'lucide-react';
import api, { socketUrl, TOKEN_KEY } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useUI } from '../context/UIContext';
import { timeAgo } from '../lib/format';

const target = (role, n) => {
  if (n.notification_type === 'route_planned') return '/worker/dashboard';
  if (!n.complaint_id) return null;
  return { citizen: `/citizen/complaints/${n.complaint_id}`, worker: `/worker/tasks/${n.complaint_id}`, admin: `/admin/complaints?focus=${n.complaint_id}` }[role];
};

export default function NotificationBell({ className = 'text-gray-600 hover:text-emerald-700 hover:bg-gray-100' }) {
  const { user } = useAuth();
  const { toast } = useUI();
  const navigate = useNavigate();
  const [items, setItems] = useState([]);
  const [unread, setUnread] = useState(0);
  const [open, setOpen] = useState(false);
  const box = useRef(null);

  const known = useRef(null); // ids already shown, so only new ones pop up

  const refresh = useCallback(async () => {
    try {
      const { data } = await api.get('/api/notifications/?limit=15');
      const list = data.items || [];
      if (__POLL_NOTIFICATIONS__) {
        const fresh = known.current ? list.filter((n) => !n.is_read && !known.current.has(n.id)) : [];
        known.current = new Set([...(known.current || []), ...list.map((n) => n.id)]);
        fresh.slice(0, 3).reverse().forEach((n) => toast(n.message, 'info', n.title));
        if (fresh.length) window.dispatchEvent(new CustomEvent('civix:notification', { detail: fresh[0] }));
      }
      setItems(list);
      setUnread(data.unread || 0);
    } catch {
      // shown again on the next refresh
    }
  }, [toast]);

  // Live updates, with a slow refresh as a safety net when the connection is not possible
  useEffect(() => {
    refresh();
    if (__POLL_NOTIFICATIONS__) {
      const look = () => document.visibilityState === 'visible' && refresh();
      const poll = setInterval(look, 12000);
      document.addEventListener('visibilitychange', look);
      return () => {
        clearInterval(poll);
        document.removeEventListener('visibilitychange', look);
      };
    }
    const timer = setInterval(refresh, 60000);
    let socket, retry, ping, closed = false, wait = 2000;
    const connect = () => {
      const token = localStorage.getItem(TOKEN_KEY);
      if (closed || !token) return;
      socket = new WebSocket(socketUrl());
      socket.onopen = () => socket.send(JSON.stringify({ token }));
      socket.onmessage = (event) => {
        const msg = JSON.parse(event.data);
        if (msg.type === 'ready') {
          wait = 2000;
          clearInterval(ping);
          ping = setInterval(() => socket.readyState === 1 && socket.send('ping'), 25000);
        }
        if (msg.type === 'notification') {
          setItems((list) => [msg, ...list.filter((n) => n.id !== msg.id)].slice(0, 15));
          setUnread((n) => n + 1);
          toast(msg.message, 'info', msg.title);
          window.dispatchEvent(new CustomEvent('civix:notification', { detail: msg }));
        }
      };
      socket.onclose = (event) => {
        clearInterval(ping);
        if (closed || event.code === 4401) return;
        retry = setTimeout(connect, wait);
        wait = Math.min(wait * 2, 60000);
      };
    };
    // Waiting a moment avoids opening a connection that is dropped at once
    const start = setTimeout(connect, 50);
    return () => {
      closed = true;
      clearInterval(timer);
      clearInterval(ping);
      clearTimeout(retry);
      clearTimeout(start);
      socket?.close();
    };
  }, [refresh, toast]);

  useEffect(() => {
    if (!open) return undefined;
    const outside = (e) => !box.current?.contains(e.target) && setOpen(false);
    const escape = (e) => e.key === 'Escape' && setOpen(false);
    document.addEventListener('mousedown', outside);
    document.addEventListener('keydown', escape);
    return () => {
      document.removeEventListener('mousedown', outside);
      document.removeEventListener('keydown', escape);
    };
  }, [open]);

  const markAllRead = async () => {
    setUnread(0);
    setItems((list) => list.map((n) => ({ ...n, is_read: true })));
    api.patch('/api/notifications/read-all').catch(refresh);
  };

  const openItem = (n) => {
    if (!n.is_read) {
      setItems((list) => list.map((x) => (x.id === n.id ? { ...x, is_read: true } : x)));
      setUnread((c) => Math.max(0, c - 1));
      api.patch(`/api/notifications/${n.id}/read`).catch(refresh);
    }
    const to = target(user?.role, n);
    if (to) {
      setOpen(false);
      navigate(to);
    }
  };

  return (
    <div className="relative" ref={box}>
      <button
        onClick={() => setOpen(!open)}
        aria-expanded={open}
        aria-label={unread ? `Notifications, ${unread} unread` : 'Notifications'}
        className={`relative p-2 rounded-full transition-colors ${className}`}
      >
        <Bell className="h-5 w-5" />
        {unread > 0 && (
          <span className="absolute -top-0.5 -right-0.5 min-w-[18px] h-[18px] px-1 bg-red-600 text-white text-[11px] font-bold rounded-full flex items-center justify-center">
            {unread > 9 ? '9+' : unread}
          </span>
        )}
      </button>

      {open && (
        <div className="fixed left-3 right-3 top-16 sm:absolute sm:left-auto sm:right-0 sm:top-full sm:mt-2 sm:w-96 bg-white text-gray-900 rounded-2xl shadow-xl border border-gray-200 py-2 z-50 animate-pop">
          <div className="flex items-center justify-between px-4 py-2 border-b border-gray-100">
            <h4 className="font-bold text-gray-900 text-sm">Notifications</h4>
            {unread > 0 && (
              <button onClick={markAllRead} className="text-xs text-emerald-700 hover:text-emerald-900 flex items-center gap-1 font-semibold">
                <CheckCheck className="h-3.5 w-3.5" /> Mark all read
              </button>
            )}
          </div>
          <div className="max-h-96 overflow-y-auto divide-y divide-gray-100">
            {items.length === 0 ? (
              <p className="text-center text-sm text-gray-500 py-8">You have no notifications yet</p>
            ) : items.map((n) => (
              <button
                key={n.id}
                onClick={() => openItem(n)}
                className={`w-full text-left px-4 py-3 hover:bg-gray-50 transition-colors focus-visible:ring-inset focus-visible:ring-offset-0 ${n.is_read ? '' : 'bg-emerald-50/60'}`}
              >
                <span className="flex items-start justify-between gap-2">
                  <span className={`text-sm ${n.is_read ? 'text-gray-700' : 'font-semibold text-gray-900'}`}>{n.title}</span>
                  {!n.is_read && <span className="h-2 w-2 rounded-full bg-emerald-600 shrink-0 mt-1.5" aria-label="Unread" />}
                </span>
                <span className="block text-xs text-gray-600 mt-0.5 line-clamp-2">{n.message}</span>
                <span className="block text-xs text-gray-500 mt-1">{timeAgo(n.created_at)}</span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
