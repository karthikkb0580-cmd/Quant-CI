import { useEffect, useRef, useState } from "react";
import { requestJson } from "../lib/api";
import { requestSourceAnalysis } from "../lib/sourceAnalysis";

export default function useRepositories() {
  const [token, setToken] = useState("");
  const [session, setSession] = useState(false);
  const [repositories, setRepositories] = useState([]);
  const [detail, setDetail] = useState(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const pending = useRef(null);
  const sourceAnalysisPending = useRef(false);

  useEffect(() => {
    const controller = new AbortController();
    pending.current = controller;

    async function restoreSession() {
      try {
        const response = await fetch("/api/v1/repositories?limit=100", {
          credentials: "same-origin",
          signal: AbortSignal.any([
            controller.signal,
            AbortSignal.timeout(45000),
          ]),
        });

        if (response.status === 401) return;

        if (!response.ok) {
          throw new Error("Unable to restore your workspace session.");
        }

        const page = await response.json();

        if (!controller.signal.aborted && Array.isArray(page.items)) {
          setSession(true);
          setRepositories(page.items);
        }
      } catch (failure) {
        if (!controller.signal.aborted) {
          setError(failure.message);
        }
      } finally {
        if (pending.current === controller) {
          setBusy(false);
        }
      }
    }

    restoreSession();

    return () => {
      controller.abort();
      pending.current?.abort();
    };
  }, []);

  async function run(task, message = "") {
    pending.current?.abort();

    const controller = new AbortController();

    pending.current = controller;

    setBusy(true);
    setError("");
    setNotice("");

    try {
      const result = await task(controller.signal);

      if (!controller.signal.aborted) {
        setNotice(message);
      }

      return result;
    } catch (failure) {
      if (!controller.signal.aborted) {
        setError(failure.message);
      }

      return null;
    } finally {
      if (pending.current === controller) {
        setBusy(false);
      }
    }
  }

  function authHeaders(credential = token) {
    return credential ? { Authorization: `Bearer ${credential}` } : {};
  }

  function api(path, signal, method = "GET", body, credential = token) {
    return requestJson(`/api/v1/repositories${path}`, {
      signal,
      method,
      credentials: "same-origin",
      headers: {
        ...authHeaders(credential),
        "Content-Type": "application/json",
      },
      ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    });
  }

  async function load(id, signal) {
    const names = [
      "",
      "/readiness",
      "/tests?limit=100",
      "/runs?limit=50",
      "/optimizations?limit=20",
      "/analytics",
      "/integrations",
      "/collections",
      "/data-quality",
    ];

    const [
      repository,
      readiness,
      tests,
      runs,
      optimizations,
      analytics,
      integrations,
      collections,
      quality,
    ] = await Promise.all(names.map((name) => api(`/${id}${name}`, signal)));

    const sourceResult = await api(`/${id}/source-analysis`, signal)
      .then((data) => ({ data, error: "" }))
      .catch((failure) => ({
        data: null,
        error: failure.message,
      }));

    if (!signal.aborted) {
      setDetail({
        repository,
        readiness,
        tests,
        runs,
        optimizations,
        analytics,
        integrations,
        collections,
        quality,
        sourceAnalysis: sourceResult.data,
        sourceAnalysisError: sourceResult.error,
      });
    }
  }

  return {
    connected: Boolean(token) || session,

    authenticatedWithGitHub: session,

    repositories,
    detail,
    busy,
    error,
    notice,

    connect: (credential) =>
      run(async (signal) => {
        const cleanCredential = credential.trim();

        if (!cleanCredential) {
          throw new Error("Enter your owner credential.");
        }

        const page = await api(
          "?limit=100",
          signal,
          "GET",
          undefined,
          cleanCredential,
        );

        if (!signal.aborted) {
          setToken(cleanCredential);
          setSession(false);
          setRepositories(page.items);
          setDetail(null);
        }
      }),

    disconnect: () =>
      run(async (signal) => {
        if (session) {
          const response = await fetch("/api/v1/auth/logout", {
            method: "POST",
            credentials: "same-origin",
            signal,
          });

          if (!response.ok) {
            throw new Error("Logout failed. Please try again.");
          }
        }

        if (!signal.aborted) {
          setToken("");
          setSession(false);
          setRepositories([]);
          setDetail(null);
          setError("");
          setNotice("");
        }
      }),

    open: (id) => run((signal) => load(id, signal)),

    back: () => {
      pending.current?.abort();

      setDetail(null);
      setError("");
      setNotice("");
      setBusy(false);
    },

    register: (body) =>
      run(async (signal) => {
        const repository = await api("/connect", signal, "POST", body);

        if (!signal.aborted) {
          setRepositories((current) => [repository, ...current]);
        }

        try {
          await api(`/${repository.id}/collections`, signal, "POST", {
            github_token: body.github_token,
          });
        } catch (failure) {
          if (!signal.aborted) {
            await load(repository.id, signal);

            throw new Error(
              `Repository registered, but collection could not start: ${failure.message}. Retry from Collection.`,
              { cause: failure },
            );
          }

          return;
        }

        await load(repository.id, signal);
      }, "Repository connected. Historical collection requested."),

    collect: (body) =>
      run(async (signal) => {
        await api(`/${detail.repository.id}/collections`, signal, "POST", body);

        await load(detail.repository.id, signal);
      }, "Collection requested. Progress reflects reports received from GitHub."),

    cancelCollection: (id) =>
      run(async (signal) => {
        await api(
          `/${detail.repository.id}/collections/${id}/cancel`,
          signal,
          "POST",
        );

        await load(detail.repository.id, signal);
      }),

    resumeCollection: (id, credential) =>
      run(async (signal) => {
        await api(
          `/${detail.repository.id}/collections/${id}/resume`,
          signal,
          "POST",
          credential ? { github_token: credential } : {},
        );

        await load(detail.repository.id, signal);
      }),

    analyzeSource: async () => {
      if (sourceAnalysisPending.current || !detail?.repository?.id) {
        return null;
      }

      sourceAnalysisPending.current = true;

      try {
        return await run(async (signal) => {
          const id = detail.repository.id;

          const report = await requestSourceAnalysis(
            `/api/v1/repositories/${id}/source-analysis`,
            {
              method: "POST",
              signal,
              credentials: "same-origin",
              headers: {
                ...authHeaders(),
                "Content-Type": "application/json",
              },
            },
            ({ attempt, maxRetries, delay }) => {
              if (!signal.aborted) {
                setNotice(
                  `Analysis worker busy. Retry ${attempt}/${maxRetries} in ${delay} seconds.`,
                );
              }
            },
          );

          if (!signal.aborted) {
            setDetail((current) =>
              current?.repository.id === id
                ? {
                    ...current,
                    sourceAnalysis: report,
                    sourceAnalysisError: "",
                  }
                : current,
            );
          }

          return report;
        }, "Repository source analysis completed.");
      } finally {
        sourceAnalysisPending.current = false;
      }
    },

    optimize: (body) =>
      run(async (signal) => {
        await api(`/${detail.repository.id}/optimize`, signal, "POST", body);

        await load(detail.repository.id, signal);
      }),

    change: (body) =>
      run(async (signal) => {
        const repository = await api(
          `/${detail.repository.id}`,
          signal,
          "PATCH",
          body,
        );

        if (!signal.aborted) {
          setRepositories((current) =>
            current.map((item) =>
              item.id === repository.id ? repository : item,
            ),
          );
        }

        await load(repository.id, signal);
      }, "Repository settings saved."),

    issue: (body) =>
      run(async (signal) => {
        const issued = await api(
          `/${detail.repository.id}/integrations`,
          signal,
          "POST",
          body,
        );

        await load(detail.repository.id, signal);

        return signal.aborted ? null : issued;
      }),

    revoke: (id) =>
      run(async (signal) => {
        const response = await fetch(
          `/api/v1/repositories/${detail.repository.id}/integrations/${id}`,
          {
            method: "DELETE",
            signal,
            credentials: "same-origin",
            headers: authHeaders(),
          },
        );

        if (!response.ok) {
          throw new Error(
            "Could not revoke this credential. Refresh and try again.",
          );
        }

        await load(detail.repository.id, signal);
      }),

    workflow: () =>
      run(async (signal) => {
        const response = await fetch(
          `/api/v1/repositories/${detail.repository.id}/workflow`,
          {
            signal,
            credentials: "same-origin",
            headers: authHeaders(),
          },
        );

        if (!response.ok) {
          throw new Error("Workflow download failed.");
        }

        const url = URL.createObjectURL(await response.blob());

        const anchor = document.createElement("a");

        anchor.href = url;
        anchor.download = "quantci.yml";
        anchor.click();

        setTimeout(() => URL.revokeObjectURL(url), 1000);
      }),
  };
}
