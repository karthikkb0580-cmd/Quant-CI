import { useEffect, useRef, useState } from "react";
import { requestJson } from "../lib/api";

export default function useRepositories() {
  const [token, setToken] = useState("");
  const [repositories, setRepositories] = useState([]);
  const [detail, setDetail] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const pending = useRef(null);
  useEffect(() => () => pending.current?.abort(), []);

  async function run(task, message = "") {
    pending.current?.abort();
    const controller = new AbortController();
    pending.current = controller;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = await task(controller.signal);
      if (!controller.signal.aborted) setNotice(message);
      return result;
    } catch (failure) {
      if (!controller.signal.aborted) setError(failure.message);
      return null;
    } finally {
      if (pending.current === controller) setBusy(false);
    }
  }

  function api(path, signal, method = "GET", body, credential = token) {
    return requestJson(`/api/v1/repositories${path}`, {
      signal,
      method,
      headers: {
        Authorization: `Bearer ${credential}`,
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
    if (!signal.aborted)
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
      });
  }

  return {
    connected: Boolean(token),
    repositories,
    detail,
    busy,
    error,
    notice,
    connect: (credential) =>
      run(async (signal) => {
        const page = await api(
          "?limit=100",
          signal,
          "GET",
          undefined,
          credential,
        );
        if (!signal.aborted) {
          setToken(credential);
          setRepositories(page.items);
          setDetail(null);
        }
      }),
    disconnect: () => {
      pending.current?.abort();
      setToken("");
      setRepositories([]);
      setDetail(null);
      setError("");
      setNotice("");
      setBusy(false);
    },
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
        if (!signal.aborted)
          setRepositories((current) => [repository, ...current]);
        await api(`/${repository.id}/collections`, signal, "POST", {
          github_token: body.github_token,
        });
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
        if (!signal.aborted)
          setRepositories((current) =>
            current.map((item) =>
              item.id === repository.id ? repository : item,
            ),
          );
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
            headers: { Authorization: `Bearer ${token}` },
          },
        );
        if (!response.ok)
          throw new Error(
            "Could not revoke this credential. Refresh and try again.",
          );
        await load(detail.repository.id, signal);
      }),
    workflow: () =>
      run(async (signal) => {
        const response = await fetch(
          `/api/v1/repositories/${detail.repository.id}/workflow`,
          { signal, headers: { Authorization: `Bearer ${token}` } },
        );
        if (!response.ok) throw new Error("Workflow download failed.");
        const url = URL.createObjectURL(await response.blob());
        const anchor = document.createElement("a");
        anchor.href = url;
        anchor.download = "quantci.yml";
        anchor.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      }),
  };
}
