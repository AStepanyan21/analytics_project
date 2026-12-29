export function Pagination({ count, limit, offset, onChange }) {
  const pages = Math.max(1, Math.ceil(count / limit));
  const current = Math.floor(offset / limit) + 1;

  return (
    <nav
      className="d-flex justify-content-between align-items-center mt-3"
      aria-label="Пагинация"
    >
      <span className="text-muted small">
        Страница {current} из {pages} · всего {count}
      </span>
      <div className="btn-group">
        <button
          type="button"
          className="btn btn-outline-primary btn-sm"
          disabled={current <= 1}
          onClick={() => onChange(offset - limit)}
        >
          ← Назад
        </button>
        <button
          type="button"
          className="btn btn-outline-primary btn-sm"
          disabled={current >= pages}
          onClick={() => onChange(offset + limit)}
        >
          Вперёд →
        </button>
      </div>
    </nav>
  );
}
