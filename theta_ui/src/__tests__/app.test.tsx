import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

import App from "../App";
import { candidateScatterPoints } from "../api";
import type { RunDetail } from "../types";

vi.mock("../api", async () => {
  const actual = await vi.importActual<typeof import("../api")>("../api");
  return {
    ...actual,
    me: vi.fn().mockRejectedValue(new Error("unauthorized")),
    login: vi.fn().mockResolvedValue({
      id: "1",
      email: "operator@theta.local",
      display_name: "Operator",
      role: "operator",
    }),
  };
});

test("renders login shell when unauthenticated", async () => {
  render(
    <MemoryRouter>
      <App />
    </MemoryRouter>,
  );
  expect(await screen.findByText("Decision engine for client delivery")).toBeInTheDocument();
});

test("derives scatter points from a run detail report", () => {
  const detail = {
    report: {
      viable_candidates: [
        {
          genotype_id: "cartesian_fast",
          family: "cartesian",
          metrics: {
            throughput_pph: 2500,
            capex_estimated: 95000,
            utilisation_pct: 74,
            footprint_m2: 3.4,
          },
        },
      ],
    },
  } as RunDetail;
  expect(candidateScatterPoints(detail.report)).toEqual([
    {
      id: "cartesian_fast",
      x: 95000,
      y: 2500,
      aux: "cartesian / 3.40 m2",
    },
  ]);
});
