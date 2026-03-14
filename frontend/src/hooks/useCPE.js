import { useState, useEffect, useCallback, useRef } from "react";

const API = "http://localhost:8000";

export function useCPE() {
  const [rows,        setRows]        = useState([]);
  const [total,       setTotal]       = useState(0);
  const [totalPages,  setTotalPages]  = useState(0);
  const [loading,     setLoading]     = useState(true);
  const [error,       setError]       = useState(null);
  const [page,        setPage]        = useState(1);
  const [limit,       setLimit]       = useState(15);
  const [filters,     setFilters]     = useState({
    cpe_title: "", cpe_22_uri: "", cpe_23_uri: "", deprecation_date: "",
  });

  const debounceRef  = useRef(null);
  const initialLoad  = useRef(true);

  const fetchData = useCallback(async (f, p, l) => {
    setLoading(true);
    setError(null);
    try {
      const hasFilter = Object.values(f).some(v => v.trim() !== "");
      const active    = Object.fromEntries(Object.entries(f).filter(([, v]) => v.trim() !== ""));
      const params    = new URLSearchParams({ page: p, limit: l, ...active });
      const url       = hasFilter
        ? `${API}/api/cpes/search?${params}`
        : `${API}/api/cpes?${params}`;
      const res  = await fetch(url);
      if (!res.ok) throw new Error(`Server responded with ${res.status}`);
      const json = await res.json();
      setRows(json.data       ?? []);
      setTotal(json.total     ?? 0);
      setTotalPages(json.total_pages ?? 0);
    } catch (e) {
      setError(e.message);
      setRows([]); setTotal(0); setTotalPages(0);
    } finally {
      setLoading(false);
      initialLoad.current = false;
    }
  }, []);

  useEffect(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current);
    // shorter delay on page/limit change, longer on filter keystrokes
    const delay = initialLoad.current ? 0 : 450;
    debounceRef.current = setTimeout(() => fetchData(filters, page, limit), delay);
    return () => clearTimeout(debounceRef.current);
  }, [filters, page, limit, fetchData]);

  const updateFilter = useCallback((field, value) => {
    setFilters(prev => ({ ...prev, [field]: value }));
    setPage(1);
  }, []);

  const clearFilters = useCallback(() => {
    setFilters({ cpe_title: "", cpe_22_uri: "", cpe_23_uri: "", deprecation_date: "" });
    setPage(1);
  }, []);

  const hasFilters = Object.values(filters).some(v => v.trim() !== "");

  return {
    rows, total, totalPages, loading, error,
    page, setPage,
    limit, setLimit: (n) => { setLimit(n); setPage(1); },
    filters, updateFilter, clearFilters, hasFilters,
  };
}
