import ReferencesCell from "./ReferencesCell";
import FilterInput    from "./FilterInput";
import Pagination     from "./Pagination";
import { useCPE }     from "../hooks/useCPE";

/* ── Date formatter: "Jan 14, 2020" (MMM DD, YYYY) ─────────────────────────── */
function fmtDate(iso) {
  if (!iso) return null;
  const [y, m, d] = iso.split("T")[0].split("-").map(Number);
  /* parse as UTC so timezone offset never shifts the day */
  return new Intl.DateTimeFormat("en-US", {
    month: "short", day: "2-digit", year: "numeric", timeZone: "UTC",
  }).format(new Date(Date.UTC(y, m - 1, d)));
}

/* ── Skeleton row while loading ─────────────────────────────────────────────── */
function SkeletonRow() {
  return (
    <tr className="sk-row">
      {[30, 55, 40, 42, 70, 70, 55].map((w, i) => (
        <td key={i}>
          <div className="sk-bar" style={{ width: w + "%" }} />
        </td>
      ))}
    </tr>
  );
}

/* ── Empty / No-data fallback ───────────────────────────────────────────────── */
function Fallback({ hasFilters, onClear }) {
  return (
    <tr>
      <td colSpan={7}>
        <div className="fallback">
          <div className="fallback-icon">{hasFilters ? "🔍" : "📭"}</div>
          <div className="fallback-title">
            {hasFilters ? "No results found" : "No data in database"}
          </div>
          <div className="fallback-sub">
            {hasFilters
              ? "No CPE entries match your current filters. Try changing or clearing them."
              : "The database is empty. Trigger an ingest via POST /api/admin/ingest to load CPE data."}
          </div>
          {hasFilters && (
            <button className="clear-filters-btn" onClick={onClear}>
              Clear all filters
            </button>
          )}
        </div>
      </td>
    </tr>
  );
}

/* ── Main Table ─────────────────────────────────────────────────────────────── */
export default function CPETable() {
  const {
    rows, total, totalPages, loading, error,
    page, setPage,
    limit, setLimit,
    filters, updateFilter, clearFilters, hasFilters,
  } = useCPE();

  return (
    <div className="page">

      {/* ── Header ── */}
      <div className="page-header">
        <div className="header-left">
          <h1 className="page-title">
            <span className="title-icon">⬡</span> CPE Dictionary
          </h1>
          <p className="page-sub">National Vulnerability Database · Common Platform Enumeration</p>
        </div>
        <div className="header-right">
          <div className="total-badge">
            <span className="pulse-dot" />
            {total.toLocaleString()} {hasFilters ? "results" : "entries"}
          </div>
          <a
            href="http://localhost:8000/docs"
            target="_blank"
            rel="noopener noreferrer"
            className="docs-link"
          >
            Swagger Docs ↗
          </a>
        </div>
      </div>

      {/* ── Active-filter summary strip ── */}
      {hasFilters && (
        <div className="filter-strip">
          <span className="filter-strip-label">Active filters:</span>
          {filters.cpe_title        && <span className="filter-tag">Title: <b>{filters.cpe_title}</b></span>}
          {filters.cpe_22_uri       && <span className="filter-tag">CPE 2.2: <b>{filters.cpe_22_uri}</b></span>}
          {filters.cpe_23_uri       && <span className="filter-tag">CPE 2.3: <b>{filters.cpe_23_uri}</b></span>}
          {filters.deprecation_date && <span className="filter-tag">Before: <b>{filters.deprecation_date}</b></span>}
          <button className="strip-clear" onClick={clearFilters}>✕ Clear all</button>
        </div>
      )}

      {/* ── Error banner ── */}
      {error && (
        <div className="error-bar">
          ⚠ {error} — make sure the backend is running on <code>http://localhost:8000</code>
        </div>
      )}

      {/* ── Table card ── */}
      <div className="table-card">
        <div className="table-scroll">
          <table className="cpe-table">

            {/* ── Column headers + filter inputs ── */}
            <thead>
              <tr className="head-row">
                <th className="th-num">#</th>

                {/* Title */}
                <th className="th" style={{ minWidth: 240 }}>
                  <span className="col-label">Title</span>
                  <FilterInput
                    value={filters.cpe_title}
                    onChange={v => updateFilter("cpe_title", v)}
                    placeholder="Filter title…"
                  />
                </th>

                {/* URL 22 */}
                <th className="th" style={{ minWidth: 200 }}>
                  <span className="col-label">URL 2.2</span>
                  <FilterInput
                    value={filters.cpe_22_uri}
                    onChange={v => updateFilter("cpe_22_uri", v)}
                    placeholder="Filter URI…"
                  />
                </th>

                {/* URL 23 */}
                <th className="th" style={{ minWidth: 200 }}>
                  <span className="col-label">URL 2.3</span>
                  <FilterInput
                    value={filters.cpe_23_uri}
                    onChange={v => updateFilter("cpe_23_uri", v)}
                    placeholder="Filter URI…"
                  />
                </th>

                {/* Deprecated Date 22 */}
                <th className="th" style={{ minWidth: 160 }}>
                  <span className="col-label">Deprecated Date 2.2</span>
                  <FilterInput
                    type="date"
                    value={filters.deprecation_date}
                    onChange={v => updateFilter("deprecation_date", v)}
                    placeholder="Before date…"
                  />
                </th>

                {/* Deprecated Date 23 — shares the same date filter per API spec */}
                <th className="th" style={{ minWidth: 160 }}>
                  <span className="col-label">Deprecated Date 2.3</span>
                  {/* spacer so header height matches */}
                  <div className="filter-spacer" />
                </th>

                {/* References */}
                <th className="th" style={{ minWidth: 220 }}>
                  <span className="col-label">References</span>
                  <div className="filter-spacer" />
                </th>
              </tr>
            </thead>

            {/* ── Table body ── */}
            <tbody>
              {/* Loading skeleton */}
              {loading && rows.length === 0 && (
                Array.from({ length: limit > 10 ? 10 : limit }).map((_, i) => (
                  <SkeletonRow key={i} />
                ))
              )}

              {/* Empty / no-data fallback */}
              {!loading && rows.length === 0 && (
                <Fallback hasFilters={hasFilters} onClear={clearFilters} />
              )}

              {/* Data rows */}
              {rows.map((row, i) => {
                const dep22 = fmtDate(row.cpe_22_deprecation_date);
                const dep23 = fmtDate(row.cpe_23_deprecation_date);
                const rowNum = (page - 1) * limit + i + 1;

                return (
                  <tr key={row.id} className={`data-row${dep22 || dep23 ? " dep-row" : ""}`}>

                    {/* Row number */}
                    <td className="td-num">{rowNum}</td>

                    {/* Title — truncated, full text in tooltip */}
                    <td className="td-title">
                      <span className="truncated" title={row.cpe_title}>
                        {row.cpe_title || <span className="cell-empty">—</span>}
                      </span>
                    </td>

                    {/* CPE 2.2 URI */}
                    <td className="td-uri">
                      <span className="truncated mono" title={row.cpe_22_uri}>
                        {row.cpe_22_uri || <span className="cell-empty">—</span>}
                      </span>
                    </td>

                    {/* CPE 2.3 URI */}
                    <td className="td-uri">
                      <span className="truncated mono" title={row.cpe_23_uri}>
                        {row.cpe_23_uri || <span className="cell-empty">—</span>}
                      </span>
                    </td>

                    {/* Deprecated Date 2.2 — MMM DD, YYYY */}
                    <td className={dep22 ? "td-dep has-dep" : "td-dep"}>
                      {dep22 || <span className="cell-empty">—</span>}
                    </td>

                    {/* Deprecated Date 2.3 — MMM DD, YYYY */}
                    <td className={dep23 ? "td-dep has-dep" : "td-dep"}>
                      {dep23 || <span className="cell-empty">—</span>}
                    </td>

                    {/* References with popover */}
                    <td className="td-refs">
                      <ReferencesCell links={row.reference_links} />
                    </td>

                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* ── Pagination ── */}
        {!loading && rows.length > 0 && (
          <Pagination
            page={page}
            totalPages={totalPages}
            total={total}
            limit={limit}
            onPageChange={setPage}
            onLimitChange={setLimit}
          />
        )}
      </div>
    </div>
  );
}
