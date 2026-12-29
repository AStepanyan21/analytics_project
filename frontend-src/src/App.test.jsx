import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { fetchProducts, fetchStats } from "./api";
import App, { DEBOUNCE_MS } from "./App";

vi.mock("./api", async (importOriginal) => ({
  ...(await importOriginal()),
  fetchProducts: vi.fn(),
  fetchStats: vi.fn(),
}));

vi.mock("rc-slider", () => ({
  default: () => <div data-testid="price-slider" />,
}));
vi.mock("./charts/PriceHistogram", () => ({
  PriceHistogram: ({ bins }) => <div data-testid="price-histogram">{bins.length}</div>,
}));
vi.mock("./charts/DiscountVsRating", () => ({
  DiscountVsRating: ({ rows }) => (
    <div data-testid="discount-vs-rating">{rows.length}</div>
  ),
}));

const PRODUCT = {
  id: 1,
  nm_id: 101,
  name: "Phone A",
  price: "1000.00",
  discounted_price: "900.00",
  discount_percent: "10.00",
  rating: 4.5,
  reviews_count: 12,
  wb_url: "https://www.wildberries.ru/catalog/101/detail.aspx",
};

const STATS = {
  summary: {
    count: 1,
    avg_price: "1000.00",
    avg_discounted_price: "900.00",
    avg_discount_percent: "10.00",
    avg_rating: 4.5,
  },
  price_bounds: { min: "500.00", max: "5000.00" },
  price_histogram: [{ range_start: "0.00", range_end: "1000.00", count: 1 }],
  discount_by_rating: [{ rating: 4.5, avg_discount_percent: "10.00", count: 1 }],
};

describe("App", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    fetchProducts.mockResolvedValue({ count: 1, results: [PRODUCT] });
    fetchStats.mockResolvedValue(STATS);
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("loads products and stats on mount", async () => {
    render(<App />);

    expect(await screen.findByText("Phone A")).toBeInTheDocument();
    expect(fetchProducts).toHaveBeenCalledWith(
      { limit: 20, offset: 0 },
      expect.any(AbortSignal),
    );
    expect(fetchStats).toHaveBeenCalledWith({}, expect.any(AbortSignal));
    expect(screen.getByTestId("price-histogram")).toHaveTextContent("1");
    expect(screen.getByTestId("discount-vs-rating")).toHaveTextContent("1");
    expect(screen.getByText("4.5", { selector: ".fs-4" })).toBeInTheDocument();
  });

  it("refetches with debounced filters without a submit button", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    render(<App />);
    await screen.findByText("Phone A");

    fireEvent.change(screen.getByLabelText("Рейтинг от"), {
      target: { value: "4.7" },
    });
    fireEvent.change(screen.getByLabelText("Отзывов от"), {
      target: { value: "300" },
    });
    fireEvent.change(screen.getByLabelText("Минимальная цена"), {
      target: { value: "1000" },
    });

    // nothing is sent until the debounce delay passes
    expect(fetchProducts).toHaveBeenCalledTimes(1);
    await act(async () => {
      vi.advanceTimersByTime(DEBOUNCE_MS);
    });

    await waitFor(() => expect(fetchProducts).toHaveBeenCalledTimes(2));
    const expectedFilters = {
      min_rating: 4.7,
      min_reviews: 300,
      min_price: 1000,
      max_price: 5000,
    };
    expect(fetchProducts).toHaveBeenLastCalledWith(
      { ...expectedFilters, limit: 20, offset: 0 },
      expect.any(AbortSignal),
    );
    expect(fetchStats).toHaveBeenLastCalledWith(
      expectedFilters,
      expect.any(AbortSignal),
    );
  });

  it("sorts by a column when its header is clicked", async () => {
    render(<App />);
    await screen.findByText("Phone A");

    fireEvent.click(screen.getByRole("button", { name: "Цена" }));
    await waitFor(() =>
      expect(fetchProducts).toHaveBeenLastCalledWith(
        { limit: 20, offset: 0, ordering: "price" },
        expect.any(AbortSignal),
      ),
    );

    fireEvent.click(screen.getByRole("button", { name: "Цена" }));
    await waitFor(() =>
      expect(fetchProducts).toHaveBeenLastCalledWith(
        { limit: 20, offset: 0, ordering: "-price" },
        expect.any(AbortSignal),
      ),
    );
  });

  it("paginates", async () => {
    fetchProducts.mockResolvedValue({ count: 45, results: [PRODUCT] });
    render(<App />);
    await screen.findByText("Страница 1 из 3 · всего 45");

    fireEvent.click(screen.getByRole("button", { name: "Вперёд →" }));

    expect(await screen.findByText("Страница 2 из 3 · всего 45")).toBeInTheDocument();
    expect(fetchProducts).toHaveBeenLastCalledWith(
      { limit: 20, offset: 20 },
      expect.any(AbortSignal),
    );
  });

  it("shows an error when the API fails", async () => {
    const consoleError = vi.spyOn(console, "error").mockImplementation(() => {});
    fetchProducts.mockRejectedValue(new Error("network"));

    render(<App />);

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Не удалось загрузить данные",
    );
    consoleError.mockRestore();
  });
});
