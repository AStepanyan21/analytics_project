import { formatNumber, formatPercent, formatRub } from "../format";

export const COLUMNS = [
  { key: "name", label: "Название" },
  { key: "price", label: "Цена", numeric: true, format: formatRub },
  {
    key: "discounted_price",
    label: "Цена со скидкой",
    numeric: true,
    format: formatRub,
  },
  { key: "discount_percent", label: "Скидка", numeric: true, format: formatPercent },
  { key: "rating", label: "Рейтинг", numeric: true },
  { key: "reviews_count", label: "Отзывы", numeric: true, format: formatNumber },
];

/** `ordering` uses the DRF convention: "price" asc, "-price" desc. */
export function nextOrdering(current, key) {
  if (current === key) return `-${key}`;
  if (current === `-${key}`) return "";
  return key;
}

function SortIndicator({ ordering, columnKey }) {
  if (ordering === columnKey) return <span aria-hidden="true"> ▲</span>;
  if (ordering === `-${columnKey}`) return <span aria-hidden="true"> ▼</span>;
  return null;
}

function ariaSort(ordering, key) {
  if (ordering === key) return "ascending";
  if (ordering === `-${key}`) return "descending";
  return "none";
}

export function ProductTable({ products, ordering = "", onSort = () => {} }) {
  return (
    <div className="table-responsive">
      <table className="table table-striped table-hover align-middle mb-0">
        <thead className="table-light">
          <tr>
            {COLUMNS.map((column) => (
              <th
                key={column.key}
                scope="col"
                aria-sort={ariaSort(ordering, column.key)}
                className={column.numeric ? "text-end text-nowrap" : ""}
              >
                <button
                  type="button"
                  className="btn btn-link p-0 text-decoration-none text-reset fw-semibold"
                  onClick={() => onSort(nextOrdering(ordering, column.key))}
                >
                  {column.label}
                  <SortIndicator ordering={ordering} columnKey={column.key} />
                </button>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {products.length === 0 ? (
            <tr>
              <td colSpan={COLUMNS.length} className="text-center text-muted py-4">
                Товары не найдены
              </td>
            </tr>
          ) : (
            products.map((product) => (
              <tr key={product.nm_id}>
                <td>
                  {product.wb_url ? (
                    <a href={product.wb_url} target="_blank" rel="noreferrer">
                      {product.name}
                    </a>
                  ) : (
                    product.name
                  )}
                </td>
                {COLUMNS.slice(1).map(({ key, format }) => (
                  <td key={key} className="text-end text-nowrap">
                    {format ? format(product[key]) : product[key]}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
