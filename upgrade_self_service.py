from pathlib import Path

changes = {}


def read(path):
    return changes.get(path, Path(path).read_text(encoding="utf-8-sig"))


def replace(path, old, new):
    content = read(path)

    if content.count(old) != 1:
        raise RuntimeError(f"Unexpected source or already updated: {path}")

    changes[path] = content.replace(old, new, 1)


oauth = "backend/app/api/oauth.py"

replace(
    oauth,
    "from backend.app.continuous.tables import (",
    """from backend.app.continuous.github_sessions import (
    github_app_enabled,
    remove_github_session,
    store_github_session,
)
from backend.app.continuous.tables import (""",
)

replace(
    oauth,
    '''    client_id = os.getenv("GITHUB_OAUTH_CLIENT_ID", "").strip()
    client_secret = os.getenv("GITHUB_OAUTH_CLIENT_SECRET", "").strip()''',
    '''    if github_app_enabled():
        client_id = os.getenv("GITHUB_APP_CLIENT_ID", "").strip()
        client_secret = os.getenv("GITHUB_APP_CLIENT_SECRET", "").strip()
    else:
        client_id = os.getenv("GITHUB_OAUTH_CLIENT_ID", "").strip()
        client_secret = os.getenv("GITHUB_OAUTH_CLIENT_SECRET", "").strip()''',
)

replace(
    oauth,
    '''    return github_id, github_login''',
    '''    if github_app_enabled():
        expires_in = token_response.get("expires_in")

        if (
            not access_token.startswith("ghu_")
            or len(access_token) > 500
            or type(expires_in) is not int
            or expires_in <= 0
        ):
            raise ValueError("Invalid GitHub App user authorization")

        return github_id, github_login, access_token, expires_in

    return github_id, github_login''',
)

replace(
    oauth,
    '''            "scope": "",''',
    '''            **({} if github_app_enabled() else {"scope": ""}),''',
)

replace(
    oauth,
    '''        github_id, github_login = get_github_identity(
            code,
            verifier,
        )''',
    '''        identity = get_github_identity(code, verifier)
        github_id, github_login = identity[:2]''',
)

replace(
    oauth,
    '''    response = RedirectResponse(
        url=f"{browser_origin()}/app/repositories",
        status_code=303,
    )''',
    '''    if github_app_enabled():
        store_github_session(token, identity[2], identity[3])

    response = RedirectResponse(
        url=f"{browser_origin()}/app/repositories",
        status_code=303,
    )''',
)

replace(
    oauth,
    '''            with live_engine(request).begin() as connection:
                connection.execute(
                    update(credentials)''',
    '''            remove_github_session(principal.credential_id)

            with live_engine(request).begin() as connection:
                connection.execute(
                    update(credentials)''',
)

repositories = "backend/app/api/repositories.py"

replace(
    repositories,
    "from backend.app.continuous.ingestion import ingest",
    """from backend.app.continuous.github_sessions import github_access_token
from backend.app.continuous.ingestion import ingest""",
)

replace(
    repositories,
    '''            GitHubClient(
                payload.github_token.get_secret_value()
                if payload.github_token
                else None
            ),''',
    '''            GitHubClient(github_access_token(user, payload.github_token)),''',
)

collections = "backend/app/api/collections.py"

replace(
    collections,
    "from backend.app.continuous.quality import data_quality",
    """from backend.app.continuous.github_sessions import github_access_token
from backend.app.continuous.quality import data_quality""",
)

content = read(collections)

old = '''        payload.github_token.get_secret_value() if payload.github_token else None,''

if content.count(old) != 2:
    raise RuntimeError("Unexpected historical collection implementation")

content = content.replace(old, "        access_token,")

old = '''    engine = live_engine(request)
    now = utcnow()'''

new = '''    access_token = github_access_token(user, payload.github_token)
    engine = live_engine(request)
    now = utcnow()'''

if content.count(old) != 1:
    raise RuntimeError("Unexpected collection start implementation")

content = content.replace(old, new)

old = '''    engine = live_engine(request)
    with engine.begin() as connection:
        repository_access(connection, user, repository_id, "reports", lock=True)
        find_job(connection, repository_id, collection_id)'''

new = '''    access_token = github_access_token(user, payload.github_token)
    engine = live_engine(request)
    with engine.begin() as connection:
        repository_access(connection, user, repository_id, "reports", lock=True)
        find_job(connection, repository_id, collection_id)'''

if content.count(old) != 1:
    raise RuntimeError("Unexpected collection resume implementation")

changes[collections] = content.replace(old, new)

page = "frontend/src/pages/Repositories.jsx"

replace(
    page,
    'import { useState } from "react";',
    'import { useEffect, useState } from "react";',
)

replace(
    page,
    'import { useSearchParams } from "react-router-dom";',
    'import { Link, useSearchParams } from "react-router-dom";',
)

replace(
    page,
    '''        <div className="auth-divider">''',
    '''        <Link className="button secondary" to="/app/projects">
          Continue as guest
        </Link>

        <div className="auth-divider">''',
)

replace(
    page,
    '''        <h2>Register a repository</h2>''',
    '''        <h2>Register a repository</h2>

        {import.meta.env.VITE_QUANTCI_GITHUB_APP_SLUG && (
          <div className="repository-toolbar">
            <a
              className="button secondary"
              href={`https://github.com/apps/${encodeURIComponent(import.meta.env.VITE_QUANTCI_GITHUB_APP_SLUG)}/installations/new`}
              target="_blank"
              rel="noopener noreferrer"
            >
              Authorize GitHub repositories
            </a>
          </div>
        )}

        <p>
          Authorize your own repositories through GitHub. Public source
          analysis is also available without a workspace.
        </p>''',
)

replace(
    page,
    '''    <label>
            GitHub read-only token (optional for public repositories)''',
    '''    <label>
            Advanced: optional GitHub read-only token''',
)

replace(
    page,
    '''  const detail = model.detail;
  return (''',
    '''  const detail = model.detail;
  const latest = detail?.collections.items[0];
  const active = latest && ["queued", "collecting"].includes(latest.status);

  useEffect(() => {
    if (!active || latest.interrupted || model.busy) return;

    const timer = setTimeout(() => {
      model.open(detail.repository.id);
    }, 5000);

    return () => clearTimeout(timer);
  }, [active, detail, latest, model]);

  return (''',
)

panel = "frontend/src/components/CollectionPanel.jsx"

replace(
    panel,
    'import { useEffect, useState } from "react";',
    'import { useState } from "react";',
)

replace(
    panel,
    '''  useEffect(() => {
    if (!active || stale || model.busy) return;
    const timer = setTimeout(
      () => model.open(model.detail.repository.id),
      5000,
    );
    return () => clearTimeout(timer);
  }, [active, stale, model]);
''',
    "",
)

hook = "frontend/src/hooks/useRepositories.js"

replace(
    hook,
    '''        await api(`/${repository.id}/collections`, signal, "POST", {
          github_token: body.github_token,
        });

        await load(repository.id, signal);''',
    '''        try {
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

        await load(repository.id, signal);''',
)

workflow = "integrations/github-actions/quantci.yml"

replace(
    workflow,
    '''      - name: Retain QuantCI reports
              - name: Retain QuantCI reports''',
    '''      - name: Retain QuantCI reports''',
)

replace(
    workflow,
    'name: quantci-reports-${{ github.run_id }}-${{ github.run_attempt }}',
    'name: quantci-test-report-${{ github.run_id }}-${{ github.run_attempt }}',
)

for path, content in changes.items():
    Path(path).write_text(content, encoding="utf-8")
    print(f"Updated: {path}")

print("Self-service foundation update completed")
