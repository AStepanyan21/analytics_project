import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import App from "./App";
import axios from "axios";

vi.mock("axios");
vi.mock("rc-slider", () => ({
  default: () => <div data-testid="price-slider" />,
}));
vi.mock("./charts/PriceHistogram", () => ({
  PriceHistogram: ({ products }) => (
    <div data-testid="price-histogram">{products.length}</div>
  ),
}));
vi.mock("./charts/DiscountVsRating", () => ({
  DiscountVsRating: ({ products }) => (
    <div data-testid="discount-vs-rating">{products.length}</div>
  ),
}));

describe("App", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("loads products on mount and renders them in the table", async () => {
    axios.get.mockResolvedValueOnce({
      data: {
        results: [
          {
            id: 1,
            nm_id: 101,
            name: "Phone A",
            price: "1000.00",
            discounted_price: "900.00",
            rating: 4.5,
            reviews_count: 12,
          },
        ],
      },
    });

    render(<App />);

    expect(screen.getByText("Loading...")).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("Phone A")).toBeInTheDocument();
    });

    expect(axios.get).toHaveBeenCalledWith("/api/products/", {
      params: {
        rating__gte: 0,
        reviews_count__gte: 0,
        price__gte: 0,
        price__lte: 100000,
        limit: 100,
      },
    });
    expect(screen.getByTestId("price-histogram")).toHaveTextContent("1");
    expect(screen.getByTestId("discount-vs-rating")).toHaveTextContent("1");
  });

  it("applies filter values in the next API request", async () => {
    axios.get
      .mockResolvedValueOnce({ data: { results: [] } })
      .mockResolvedValueOnce({ data: { results: [] } });

    const user = userEvent.setup();
    render(<App />);

    await waitFor(() => {
      expect(axios.get).toHaveBeenCalledTimes(1);
    });

    const spinbuttons = screen.getAllByRole("spinbutton");
    fireEvent.change(spinbuttons[0], { target: { value: "1000" } });
    fireEvent.change(spinbuttons[1], { target: { value: "5000" } });
    fireEvent.change(spinbuttons[2], { target: { value: "4.7" } });
    fireEvent.change(spinbuttons[3], { target: { value: "300" } });
    await user.click(screen.getByRole("button", { name: "Apply Filters" }));

    await waitFor(() => {
      expect(axios.get).toHaveBeenCalledTimes(2);
    });

    expect(axios.get).toHaveBeenLastCalledWith("/api/products/", {
      params: {
        rating__gte: 4.7,
        reviews_count__gte: 300,
        price__gte: 1000,
        price__lte: 5000,
        limit: 100,
      },
    });
  });
});
