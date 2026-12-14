import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { PublicHeader } from "./public-header";
import { PublicPortalLanding } from "./public-portal-landing";
import { PublicPrivacyNotice } from "./public-privacy-notice";

describe("PublicPortalLanding", () => {
  it("presents the captured corpus and links to the assistant when enabled", () => {
    render(<PublicPortalLanding chatEnabled />);

    expect(
      screen.getByRole("heading", { level: 1, name: "Ask LDA about public services" }),
    ).toBeVisible();
    expect(screen.getByRole("link", { name: "Open the assistant" })).toHaveAttribute(
      "href",
      "/public/chat",
    );
    expect(screen.getByText("One Window application forms")).toBeVisible();
    expect(screen.getByText("Building and zoning rules")).toBeVisible();
    expect(screen.getByText("Lahore Master Plan and land use")).toBeVisible();
    expect(screen.getByText("34")).toBeVisible();
    expect(screen.getByRole("link", { name: "Read the full notice" })).toHaveAttribute(
      "href",
      "/public/privacy",
    );
  });

  it("explains when public chat is disabled without a dead link", () => {
    render(<PublicPortalLanding chatEnabled={false} />);

    expect(screen.getByRole("status")).toHaveTextContent(
      "The public assistant is not enabled on this deployment yet.",
    );
    expect(screen.queryByRole("link", { name: "Open the assistant" })).toBeNull();
  });
});

describe("PublicHeader", () => {
  it("exposes public links only", () => {
    render(<PublicHeader chatEnabled />);

    expect(screen.getByRole("link", { name: "Open assistant" })).toHaveAttribute(
      "href",
      "/public/chat",
    );
    expect(screen.getByRole("link", { name: "Privacy & model notice" })).toHaveAttribute(
      "href",
      "/public/privacy",
    );
    expect(screen.queryByRole("link", { name: /admin/i })).toBeNull();
    expect(screen.queryByRole("link", { name: /review/i })).toBeNull();
  });
});

describe("PublicPrivacyNotice", () => {
  it("states the public scope and cloud-provider disclosure", () => {
    render(<PublicPrivacyNotice />);

    expect(
      screen.getByRole("heading", { level: 1, name: "Privacy and model provider notice" }),
    ).toBeVisible();
    expect(screen.getByText(/may be sent to that model provider/i)).toBeVisible();
    expect(
      screen.getByText(/Only content from public knowledge bases is retrieved/i),
    ).toBeVisible();
    expect(
      screen.getByText(/returns an uncertainty response without calling the language model/i),
    ).toBeVisible();
  });
});
