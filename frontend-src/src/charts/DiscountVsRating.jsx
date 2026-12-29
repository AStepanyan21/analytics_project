import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export function toDiscountData(rows) {
  return rows.map((row) => ({
    rating: row.rating,
    discount: Number(row.avg_discount_percent),
    count: row.count,
  }));
}

export function DiscountVsRating({ rows }) {
  const data = toDiscountData(rows);

  return (
    <div className="card h-100">
      <div className="card-body">
        <h2 className="h5">Средняя скидка в зависимости от рейтинга</h2>
        {data.length === 0 ? (
          <p className="text-muted">Нет данных</p>
        ) : (
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="rating" />
              <YAxis unit="%" />
              <Tooltip
                labelFormatter={(rating) => `Рейтинг ${rating}`}
                formatter={(value) => [`${value}%`, "Средняя скидка"]}
              />
              <Line
                type="monotone"
                dataKey="discount"
                stroke="#198754"
                dot
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}
