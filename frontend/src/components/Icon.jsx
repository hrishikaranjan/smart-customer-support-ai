/** Small inline SVG icon set (no icon library dependency). */
const PATHS = {
  chat: <path d="M4 5h16v11H8l-4 4V5z" />,
  box: <><path d="M4 8l8-4 8 4v8l-8 4-8-4V8z" /><path d="M4 8l8 4 8-4M12 12v8" /></>,
  ticket: <path d="M4 8a2 2 0 012-2h12a2 2 0 012 2v2a1.5 1.5 0 000 3v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2a1.5 1.5 0 000-3V8z" />,
  history: <><path d="M4 4v6h6" /><path d="M5 13a8 8 0 108-9.4" /></>,
  dashboard: <><rect x="4" y="4" width="7" height="7" rx="1.3" /><rect x="13" y="4" width="7" height="4" rx="1.3" /><rect x="13" y="11" width="7" height="9" rx="1.3" /><rect x="4" y="14" width="7" height="6" rx="1.3" /></>,
  book: <><path d="M5 5a2 2 0 012-2h12v16H7a2 2 0 00-2 2V5z" /><path d="M5 19a2 2 0 012-2h12" /></>,
  menu: <path d="M4 6h16M4 12h16M4 18h16" />,
  send: <path d="M3 11l18-8-8 18-2.5-7.5L3 11z" />,
  thumb: <path d="M7 11v9H4v-9h3zm0 0l4-7a2 2 0 012 2v3h5a2 2 0 012 2l-1 6a2 2 0 01-2 2H7" />,
};

export default function Icon({ name, size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7"
         strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {PATHS[name]}
    </svg>
  );
}
