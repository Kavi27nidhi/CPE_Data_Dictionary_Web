export default function Pagination({ page, totalPages, total, limit, onPageChange, onLimitChange }) {
  if (!totalPages) return null;

  /* Window of 5 page buttons centred on current page */
  let start = Math.max(1, page - 2);
  let end   = Math.min(totalPages, start + 4);
  if (end - start < 4) start = Math.max(1, end - 4);
  const pages = Array.from({ length: end - start + 1 }, (_, i) => start + i);

  const from = (page - 1) * limit + 1;
  const to   = Math.min(page * limit, total);

  return (
    <div className="pagination">
      {/* Row count summary */}
      <span className="page-summary">
        {total === 0
          ? "No results"
          : `${from.toLocaleString()} – ${to.toLocaleString()} of ${total.toLocaleString()} entries`}
      </span>

      {/* Page buttons */}
      <div className="page-btns">
        <button className="pg-btn" onClick={() => onPageChange(1)}          disabled={page === 1}>«</button>
        <button className="pg-btn" onClick={() => onPageChange(page - 1)}   disabled={page === 1}>‹</button>
        {pages.map(n => (
          <button
            key={n}
            className={`pg-btn${n === page ? " active" : ""}`}
            onClick={() => onPageChange(n)}
          >{n}</button>
        ))}
        <button className="pg-btn" onClick={() => onPageChange(page + 1)}   disabled={page === totalPages}>›</button>
        <button className="pg-btn" onClick={() => onPageChange(totalPages)} disabled={page === totalPages}>»</button>
      </div>

      {/* Rows per page — 15 to 50 per spec */}
      <div className="rows-per-page">
        <span>Rows per page</span>
        <select value={limit} onChange={e => onLimitChange(Number(e.target.value))}>
          <option value={15}>15</option>
          <option value={25}>25</option>
          <option value={50}>50</option>
        </select>
      </div>
    </div>
  );
}
