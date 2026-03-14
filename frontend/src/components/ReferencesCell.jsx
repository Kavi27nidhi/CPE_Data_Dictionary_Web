import { useState, useEffect, useRef } from "react";

/* Single truncated link — tooltip via title, opens new tab */
function RefLink({ href }) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      title={href}
      className="ref-link"
    >
      {href}
    </a>
  );
}

export default function ReferencesCell({ links = [] }) {
  const [open, setOpen]  = useState(false);
  const wrapRef          = useRef(null);

  /* Close popover on outside click */
  useEffect(() => {
    if (!open) return;
    const handler = (e) => {
      if (wrapRef.current && !wrapRef.current.contains(e.target)) setOpen(false);
    };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, [open]);

  if (!links || links.length === 0)
    return <span className="cell-empty">—</span>;

  const visible = links.slice(0, 2);   // always show first 2
  const extra   = links.slice(2);      // remaining go in popover

  return (
    <div className="refs-wrap" ref={wrapRef}>
      {/* First 2 links */}
      {visible.map((href, i) => <RefLink key={i} href={href} />)}

      {/* "+N more" button */}
      {extra.length > 0 && (
        <button
          className="more-btn"
          onClick={() => setOpen(o => !o)}
        >
          +{extra.length} more
        </button>
      )}

      {/* Popover — all links */}
      {open && (
        <div className="popover">
          <div className="popover-header">All {links.length} references</div>
          {links.map((href, i) => <RefLink key={i} href={href} />)}
        </div>
      )}
    </div>
  );
}
