import React, { useEffect, useRef } from 'react';
import { NavLink, useLocation } from 'react-router-dom';

/** Side menu on computers; a single swipeable row on phones, so the page itself comes first. */
export default function PortalNav({ items, active, idle }) {
  const row = useRef(null);
  const { pathname } = useLocation();

  useEffect(() => {
    const link = row.current?.querySelector('[aria-current="page"]');
    if (link) row.current.scrollTo({ left: link.offsetLeft - 16 });
  }, [pathname]);

  return (
    <nav
      ref={row}
      aria-label="Main menu"
      className="relative bg-white p-2 md:p-3 rounded-2xl border border-slate-200 shadow-sm flex md:block gap-1 md:space-y-1 overflow-x-auto no-scrollbar"
    >
      {items.map(({ to, label, short, icon: Icon, end }) => (
        <NavLink
          key={to}
          to={to}
          end={end}
          className={({ isActive }) =>
            `shrink-0 flex items-center gap-2 md:gap-3 px-3 md:px-3.5 py-2 md:py-2.5 rounded-xl font-medium text-sm transition-colors whitespace-nowrap ${isActive ? active : idle}`
          }
        >
          <Icon className="h-4 w-4 shrink-0" />
          <span className="md:hidden">{short || label}</span>
          <span className="hidden md:inline">{label}</span>
        </NavLink>
      ))}
    </nav>
  );
}
