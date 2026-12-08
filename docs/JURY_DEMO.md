# Jury presentation

Open the running local app at http://127.0.0.1:8000/app/projects.

1. Click **Try example analysis**. This sends the labeled demo Python file through the real source-analysis API. Open **Models & applications** to see LogisticRegression detection and validation guidance, then **Test sequence** for recommended checks. The app inspects source; it does not execute or train the model.
2. Open **Manual optimizer**, click **Example inputs**, then **Run optimization**. These are explicitly synthetic risks and durations. At the default 50% budget, the real API selects login and profile: 15 seconds within a 17.5-second budget. At 100%, all three fit in 35 seconds. Changing the budget clears the previous answer until you run optimization again.
3. For your own inputs, use the GitHub URL, Python/notebook/ZIP upload, history CSV, or manual test fields. Failed source requests clear the previous report. Sample inputs are opt-in and are never inserted as repository CI history.

History, Shadow, and readiness need an authenticated repository workspace and actual CI evidence. They display setup or missing-evidence states when those prerequisites are absent. Do not present the source review or sample optimizer as proof of executed CI tests, trained-model accuracy, or measured speedups.

To restart on this machine, run `powershell -NoProfile -File .\Start-QuantCI.ps1` from the repository root. The localhost app includes the latest local edits; the hosted website has not been redeployed.

Verification on 8 December: 79 frontend tests passed, along with lint and production build. The example source, model detection, failed-replacement clearing, and both optimization budgets were verified through the browser against the running API. New browser regression scenarios were added for future runs. A fresh full backend/ML suite could not run because automatic approval review hit an account usage limit; earlier test results are historical evidence, not a new full verification.
