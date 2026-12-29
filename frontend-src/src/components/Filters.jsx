import Slider from "rc-slider";
import "rc-slider/assets/index.css";

function toNumber(raw, fallback = 0) {
  const value = Number(raw);
  return Number.isFinite(value) ? value : fallback;
}

export function Filters({ filters, bounds, onChange, onReset }) {
  const hasBounds = bounds.max !== null && bounds.max > bounds.min;
  const priceRange = filters.priceRange ?? [bounds.min, bounds.max];

  const setPrice = (range) => {
    const [low, high] = range;
    const isFullRange = low <= bounds.min && high >= bounds.max;
    onChange({ priceRange: isFullRange ? null : [low, high] });
  };

  return (
    <div className="card mb-4">
      <div className="card-body">
        <div className="row g-3 align-items-end">
          <div className="col-lg-4">
            <label className="form-label" htmlFor="price-min">
              Цена, ₽
            </label>
            <div className="d-flex gap-2 mb-2">
              <input
                id="price-min"
                aria-label="Минимальная цена"
                type="number"
                min={0}
                className="form-control"
                value={priceRange[0] ?? ""}
                disabled={!hasBounds}
                onChange={(e) =>
                  setPrice([toNumber(e.target.value), priceRange[1]])
                }
              />
              <input
                aria-label="Максимальная цена"
                type="number"
                min={0}
                className="form-control"
                value={priceRange[1] ?? ""}
                disabled={!hasBounds}
                onChange={(e) =>
                  setPrice([priceRange[0], toNumber(e.target.value, bounds.max)])
                }
              />
            </div>
            {hasBounds && (
              <div className="px-2">
                <Slider
                  range
                  min={bounds.min}
                  max={bounds.max}
                  value={priceRange}
                  allowCross={false}
                  onChange={setPrice}
                />
              </div>
            )}
          </div>

          <div className="col-sm-6 col-lg-2">
            <label className="form-label" htmlFor="min-rating">
              Рейтинг от
            </label>
            <input
              id="min-rating"
              type="number"
              className="form-control"
              step="0.1"
              min="0"
              max="5"
              value={filters.minRating}
              onChange={(e) =>
                onChange({
                  minRating: Math.min(5, Math.max(0, toNumber(e.target.value))),
                })
              }
            />
          </div>

          <div className="col-sm-6 col-lg-2">
            <label className="form-label" htmlFor="min-reviews">
              Отзывов от
            </label>
            <input
              id="min-reviews"
              type="number"
              className="form-control"
              min="0"
              step="1"
              value={filters.minReviews}
              onChange={(e) =>
                onChange({
                  minReviews: Math.max(0, Math.trunc(toNumber(e.target.value))),
                })
              }
            />
          </div>

          <div className="col-sm-8 col-lg-3">
            <label className="form-label" htmlFor="search">
              Поиск по названию
            </label>
            <input
              id="search"
              type="search"
              className="form-control"
              placeholder="например, ноутбук"
              value={filters.search}
              onChange={(e) => onChange({ search: e.target.value })}
            />
          </div>

          <div className="col-sm-4 col-lg-1 d-grid">
            <button
              type="button"
              className="btn btn-outline-secondary"
              onClick={onReset}
            >
              Сброс
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
