import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Table } from "./Table";

describe("Table", () => {
  it("renders product rows and values", () => {
    render(
      <Table
        products={[
          {
            nm_id: 101,
            name: "Phone A",
            price: "1000.00",
            discounted_price: "900.00",
            rating: 4.5,
            reviews_count: 123,
          },
        ]}
      />
    );

    expect(screen.getByText("Phone A")).toBeInTheDocument();
    expect(screen.getByText("1000.00")).toBeInTheDocument();
    expect(screen.getByText("900.00")).toBeInTheDocument();
    expect(screen.getByText("4.5")).toBeInTheDocument();
    expect(screen.getByText("123")).toBeInTheDocument();
  });
});
