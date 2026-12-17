import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { StatusBadge } from "../components/ui/StatusBadge";

describe("StatusBadge", () => {
  it("renders human-readable status label", () => {
    render(<StatusBadge status="PENDING_APPROVAL" />);
    expect(screen.getByText("PENDING APPROVAL")).toBeInTheDocument();
  });

  it("renders verified status badge", () => {
    render(<StatusBadge status="VERIFIED" />);
    expect(screen.getByText("VERIFIED")).toBeInTheDocument();
  });
});
