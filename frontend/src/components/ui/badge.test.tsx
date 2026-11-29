import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Badge } from "./badge";

describe("Badge", () => {
  it("uses the semantic status token for warning variants", () => {
    render(<Badge variant="warning">VALIDATING</Badge>);
    expect(screen.getByText("VALIDATING")).toHaveClass("bg-warning");
  });
});
