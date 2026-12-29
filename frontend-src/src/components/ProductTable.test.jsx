import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { nextOrdering, ProductTable } from "./ProductTable";

const PRODUCT = {
  nm_id: 101,
  name: "Phone A",
  price: "1000.00",
  discounted_price: "900.00",
  discount_percent: "10.00",
  rating: 4.5,
  reviews_count: 1234,
  wb_url: "https://www.wildberries.ru/catalog/101/detail.aspx",
};

const normalize = (text) => text.replace(/\s/g, " ");

describe("ProductTable", () => {
  it("renders formatted product rows with a link to WB", () => {
    render(<ProductTable products={[PRODUCT]} />);

    const link = screen.getByRole("link", { name: "Phone A" });
    expect(link).toHaveAttribute("href", PRODUCT.wb_url);
    const cells = screen.getAllByRole("cell").map((c) => normalize(c.textContent));
    expect(cells).toEqual(["Phone A", "1 000 ₽", "900 ₽", "10%", "4.5", "1 234"]);
  });

  it("shows an empty state", () => {
    render(<ProductTable products={[]} />);

    expect(screen.getByText("Товары не найдены")).toBeInTheDocument();
  });

  it("marks the sorted column and reports the next ordering on click", () => {
    const onSort = vi.fn();
    render(<ProductTable products={[PRODUCT]} ordering="-rating" onSort={onSort} />);

    const header = screen.getByRole("columnheader", { name: /Рейтинг/ });
    expect(header).toHaveAttribute("aria-sort", "descending");

    fireEvent.click(screen.getByRole("button", { name: /Рейтинг/ }));
    expect(onSort).toHaveBeenCalledWith("");
  });
});

describe("nextOrdering", () => {
  it.each([
    ["", "price", "price"],
    ["price", "price", "-price"],
    ["-price", "price", ""],
    ["-rating", "price", "price"],
  ])("from %j clicking %s gives %j", (current, key, expected) => {
    expect(nextOrdering(current, key)).toBe(expected);
  });
});
