import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { PriceHistogram } from "./PriceHistogram";

vi.mock("recharts", () => ({
  ResponsiveContainer: ({ children }) => <div>{children}</div>,
  BarChart: ({ data }) => (
    <div data-testid="bar-chart">{JSON.stringify(data)}</div>
  ),
  Bar: () => <div />,
  XAxis: () => <div />,
  YAxis: () => <div />,
  Tooltip: () => <div />,
}));

describe("PriceHistogram", () => {
  it("groups products by configured price ranges", () => {
    render(
      <PriceHistogram
        products={[
          { price: 500 },
          { price: 1200 },
          { price: 9000 },
          { price: 9000 },
        ]}
      />
    );

    expect(screen.getByText("Price Histogram")).toBeInTheDocument();
    expect(screen.getByTestId("bar-chart")).toHaveTextContent(
      JSON.stringify([
        { name: "0-1000", count: 1 },
        { name: "1000-5000", count: 1 },
        { name: "5000-10000", count: 2 },
        { name: "10000-20000", count: 0 },
        { name: "20000-50000", count: 0 },
        { name: "50000-100000", count: 0 },
      ])
    );
  });
});
