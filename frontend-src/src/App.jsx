import { useEffect, useMemo, useState } from "react";

import { buildFilterParams, fetchProducts, fetchStats, isCancel } from "./api";
import { DiscountVsRating } from "./charts/DiscountVsRating";
import { PriceHistogram } from "./charts/PriceHistogram";
import { Filters } from "./components/Filters";
import { Pagination } from "./components/Pagination";
import { ProductTable } from "./components/ProductTable";
import { SummaryCards } from "./components/SummaryCards";
import { useDebouncedValue } from "./hooks/useDebouncedValue";

export const PAGE_SIZE = 20;
export const DEBOUNCE_MS = 400;

const INITIAL_FILTERS = {
  priceRange: null, // null = no price filter
  minRating: 0,
  minReviews: 0,
  search: "",
};

const EMPTY_BOUNDS = { min: 0, max: null };

export default function App() {
  const [filters, setFilters] = useState(INITIAL_FILTERS);
  const [ordering, setOrdering] = useState("");
  const [offset, setOffset] = useState(0);

  const [page, setPage] = useState({ count: 0, results: [] });
  const [stats, setStats] = useState(null);
  const [bounds, setBounds] = useState(EMPTY_BOUNDS);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const debouncedFilters = useDebouncedValue(filters, DEBOUNCE_MS);
  const filterParams = useMemo(
    () => buildFilterParams(debouncedFilters),
    [debouncedFilters],
  );

  // Table and charts are loaded together, so they always describe the same data.
  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);

    const listParams = { ...filterParams, limit: PAGE_SIZE, offset };
    if (ordering) listParams.ordering = ordering;

    Promise.all([
      fetchProducts(listParams, controller.signal),
      fetchStats(filterParams, controller.signal),
    ])
      .then(([productsPage, statsData]) => {
        setPage(productsPage);
        setStats(statsData);
        const { min, max } = statsData.price_bounds;
        if (max !== null) {
          setBounds({ min: Math.floor(Number(min)), max: Math.ceil(Number(max)) });
        }
        setLoading(false);
      })
      .catch((err) => {
        if (isCancel(err)) return;
        console.error("Failed to load products", err);
        setError("Не удалось загрузить данные. Попробуйте обновить страницу.");
        setLoading(false);
      });

    return () => controller.abort();
  }, [filterParams, ordering, offset]);

  const updateFilters = (patch) => {
    setFilters((prev) => ({ ...prev, ...patch }));
    setOffset(0);
  };

  const resetFilters = () => {
    setFilters(INITIAL_FILTERS);
    setOrdering("");
    setOffset(0);
  };

  const changeOrdering = (value) => {
    setOrdering(value);
    setOffset(0);
  };

  return (
    <div className="container py-4">
      <header className="d-flex align-items-center justify-content-between mb-4">
        <h1 className="h3 mb-0">Аналитика товаров Wildberries</h1>
        {loading && (
          <div
            className="spinner-border spinner-border-sm text-primary"
            role="status"
          >
            <span className="visually-hidden">Загрузка...</span>
          </div>
        )}
      </header>

      <Filters
        filters={filters}
        bounds={bounds}
        onChange={updateFilters}
        onReset={resetFilters}
      />

      {error && (
        <div className="alert alert-danger" role="alert">
          {error}
        </div>
      )}

      <SummaryCards summary={stats?.summary} />

      <div className="row g-3 mb-4">
        <div className="col-lg-6">
          <PriceHistogram bins={stats?.price_histogram ?? []} />
        </div>
        <div className="col-lg-6">
          <DiscountVsRating rows={stats?.discount_by_rating ?? []} />
        </div>
      </div>

      <div className="card">
        <div className="card-body" style={{ opacity: loading ? 0.6 : 1 }}>
          <ProductTable
            products={page.results}
            ordering={ordering}
            onSort={changeOrdering}
          />
          <Pagination
            count={page.count}
            limit={PAGE_SIZE}
            offset={offset}
            onChange={setOffset}
          />
        </div>
      </div>
    </div>
  );
}
