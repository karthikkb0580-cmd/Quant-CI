import report from "../../../results/evaluation/heldout_summary_v2.json";

export const repositories = [
  { id: "activemq", name: "ActiveMQ", records: 159402 },
  { id: "hbase", name: "HBase", records: 547289 },
];
export const recordCount = repositories.reduce(
  (sum, repository) => sum + repository.records,
  0,
);
export const evaluation = [0.1, 0.25, 1].map((fraction) => {
  const rows = report.results.filter(
    (row) => row.method === "quantci" && row.budget_fraction === fraction,
  );
  return {
    budget: fraction * 100,
    caught: rows.reduce((sum, row) => sum + row.detected_failures, 0),
    total: rows.reduce((sum, row) => sum + row.total_failures, 0),
  };
});
