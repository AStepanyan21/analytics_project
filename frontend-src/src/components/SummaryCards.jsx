import { formatNumber, formatPercent, formatRub } from "../format";

export function SummaryCards({ summary }) {
  const items = [
    { label: "Товаров", value: formatNumber(summary?.count) },
    { label: "Средняя цена", value: formatRub(summary?.avg_discounted_price) },
    { label: "Средняя скидка", value: formatPercent(summary?.avg_discount_percent) },
    { label: "Средний рейтинг", value: summary?.avg_rating ?? "—" },
  ];

  return (
    <div className="row g-3 mb-4">
      {items.map(({ label, value }) => (
        <div key={label} className="col-6 col-md-3">
          <div className="card h-100">
            <div className="card-body">
              <div className="text-muted small">{label}</div>
              <div className="fs-4 fw-semibold">{value}</div>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
