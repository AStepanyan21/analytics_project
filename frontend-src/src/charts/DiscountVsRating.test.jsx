import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { DiscountVsRating } from "./DiscountVsRating";

vi.mock("recharts", () => ({
  ResponsiveContainer: ({ children }) => <div>{children}</div>,
  LineChart: ({ data }) => (
    <div data-testid="line-chart">{JSON.stringify(data)}</div>
  ),
  Line: () => <div />,
  XAxis: () => <div />,
  YAxis: () => <div />,
  Tooltip: () => <div />,
}));

describe("DiscountVsRating", () => {
  it("builds chart data from rating and price discount", () => {
    render(
      <DiscountVsRating
        products={[
          { rating: 4.5, price: 1000, discounted_price: 850 },
          { rating: 4.9, price: 2000, discounted_price: 1500 },
        ]}
      />
    );

    expect(screen.getByText("Discount vs Rating")).toBeInTheDocument();
    expect(screen.getByTestId("line-chart")).toHaveTextContent(
      JSON.stringify([
        { rating: 4.5, discount: 150 },
        { rating: 4.9, discount: 500 },
      ])
    );
  });
});
