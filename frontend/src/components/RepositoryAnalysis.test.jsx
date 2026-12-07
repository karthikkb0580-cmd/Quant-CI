import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import RepositoryAnalysis from "./RepositoryAnalysis";
import { requestJson } from "../lib/api";

vi.mock("../lib/api", () => ({
  requestJson: vi.fn(),
}));

afterEach(() => {
  cleanup();
  vi.resetAllMocks();
});

const repository = {
  id: "demo",
  url: "https://github.com/example/demo",
  github_metadata: {
    visibility: "public",
  },
};

it("displays actual analysis results returned by the API", async () => {
  requestJson
    .mockResolvedValueOnce({
      upload_id: "upload-id",
      access_token: "upload-token",
    })
    .mockResolvedValueOnce({
      summary: {
        total_files: 12,
        source_files: 8,
        languages: { Python: 10 },
        frameworks: ["pytest"],
      },
      test_discovery: {
        test_file_count: 2,
        python_test_case_count: 5,
        ci_configuration_count: 1,
        python_test_cases: [],
      },
      safety: {
        high_findings: 1,
        medium_findings: 0,
        low_findings: 0,
      },
      models: [],
      findings: [],
      test_plan: [],
    });

  render(<RepositoryAnalysis repository={repository} />);

  fireEvent.click(
    screen.getByRole("button", {
      name: "Analyze repository",
    }),
  );

  expect(
    await screen.findByText("Source analysis completed"),
  ).toBeInTheDocument();

  expect(screen.getByText("12")).toBeInTheDocument();
  expect(screen.getByText("5")).toBeInTheDocument();
  expect(screen.getByText("pytest")).toBeInTheDocument();

  expect(requestJson).toHaveBeenCalledTimes(2);
});

it("shows an API error rather than fabricated results", async () => {
  requestJson.mockRejectedValueOnce(new Error("Repository import timed out"));

  render(<RepositoryAnalysis repository={repository} />);

  fireEvent.click(
    screen.getByRole("button", {
      name: "Analyze repository",
    }),
  );

  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Repository import timed out",
  );

  expect(screen.queryByText("Files inventoried")).not.toBeInTheDocument();
});

it("does not attempt public cloning for a private repository", () => {
  render(
    <RepositoryAnalysis
      repository={{
        ...repository,
        github_metadata: { visibility: "private" },
      }}
    />,
  );

  expect(
    screen.queryByRole("button", {
      name: "Analyze repository",
    }),
  ).not.toBeInTheDocument();

  expect(requestJson).not.toHaveBeenCalled();
});
