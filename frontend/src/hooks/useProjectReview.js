import { useState } from "react";
import { requestJson } from "../lib/api";

export default function useProjectReview() {
  const [session, setSession] = useState(null);
  const [report, setReport] = useState(null);

  async function reviewUpload(upload, signal, budget = 60, estimates = {}) {
    const data = await requestJson(
      `/api/v1/intelligence/uploads/${upload.upload_id}/review`,
      {
        method: "POST",
        signal,
        timeout: 90000,
        headers: {
          "Content-Type": "application/json",
          "X-Upload-Token": upload.access_token,
        },
        body: JSON.stringify({ budget_seconds: budget, estimates }),
      },
    );
    return { upload, data };
  }

  function accept({ upload, data }) {
    setSession(upload);
    setReport(data);
  }

  function clear() {
    setSession(null);
    setReport(null);
  }

  return { session, report, reviewUpload, accept, clear };
}
