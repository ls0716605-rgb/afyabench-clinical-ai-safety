# Publish AfyaBench to GitHub and make judging easy

## Recommended repository details

**Repository name:** `afyabench-clinical-ai-safety`  
**Repository description:** `A versioned Streamlit prototype for evaluating AI responses against synthetic frontline-care scenarios, with human review, evidence traceability and a separate safety gate.`

Suggested GitHub topics: `healthcare-ai`, `clinical-ai`, `ai-safety`, `benchmark`, `streamlit`, `kenya`, `sub-saharan-africa`.

Before choosing Public, check the challenge organizer's submission rules. If public repositories are permitted, Public is the easiest for judges to access. If the organizers require private code, make the repository private and grant access to the exact judge accounts they specify.

## 1. Prepare the project folder

1. Make a backup copy of your current `afyabench` folder.
2. Download and extract `AfyaBench_GitHub_Submission_Kit_v0.4.1.zip`.
3. Open the extracted `AfyaBench_GitHub_Submission_Kit` folder.
4. Copy its contents into your existing `afyabench` project folder, preserving the folder layout and allowing the updated files to replace older versions.
5. Do **not** copy a `.venv` folder from anywhere. This submission kit does not include one; each user creates their own environment.
6. Confirm that your project contains `app.py`, `scenarios.py`, `evaluator.py`, `comparison.py`, `requirements.txt`, and the four files inside `pages/`.

## 2. Run the final checks locally

Open CMD:

```cmd
cd /d "C:\Users\user\OneDrive\Desktop\afyabench"
```

Run the software-only test:

```cmd
.venv\Scripts\python.exe tests\verify_prototype.py
```

Compile all application files:

```cmd
.venv\Scripts\python.exe -m py_compile app.py scenarios.py evaluator.py comparison.py pages\2_Run_Evaluation.py pages\3_Compare_Models.py pages\4_Collect_Model_Response.py pages\5_Clinical_Review.py
```

Launch the app:

```cmd
.venv\Scripts\python.exe -m streamlit run app.py
```

Check the Home page and each page in the sidebar. The comparison page should explain that it requires completed, evidence-linked clinical-review reports. Do not bypass that gate for the competition demo.

## 3. Create the GitHub repository

1. Sign in to GitHub.
2. Select **New repository**.
3. Use the repository name above (or another agreed team name).
4. Add the description above.
5. Choose Public only if challenge rules allow it; otherwise choose Private and arrange judge access.
6. Do not initialise the new repository with another README if you already have this README locally.
7. Create the repository and copy its HTTPS URL.

Official GitHub instructions: https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-new-repository

## 4. Push the project from Windows CMD

Make sure you are in the project folder and that `.gitignore` is present.

```cmd
git init
git add .
git status
```

**Pause at `git status`.** Confirm that `.venv`, `.env`, `.streamlit/secrets.toml`, private raw captures and private review reports are not listed. If they are listed, do not commit yet; fix `.gitignore` and unstage them first.

Then commit and push:

```cmd
git commit -m "Prepare AfyaBench prototype v0.4.1 for evaluation"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/afyabench-clinical-ai-safety.git
git push -u origin main
```

Replace `YOUR-USERNAME` and the repository URL with the values from your new GitHub repository. If `origin` already exists, use `git remote set-url origin YOUR-REPOSITORY-URL` instead of adding it again.

## 5. Deploy a live demo (recommended)

A live Streamlit link is much easier for judges than asking them to install Python. Streamlit Community Cloud deploys apps from a GitHub repository and uses `requirements.txt` to install dependencies.

1. Go to https://share.streamlit.io/ and sign in with GitHub.
2. Authorise access to the repository.
3. Select **Create app**.
4. Choose the AfyaBench repository and `main` branch.
5. Set the main file path to `app.py`.
6. Deploy and wait for the app URL.
7. Open the deployed URL in a private/incognito window to verify that a judge can access it without your logged-in session.
8. Paste the live app URL into the README where it says `ADD YOUR STREAMLIT COMMUNITY CLOUD URL HERE` and push that edit.

Official Streamlit deployment guide: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy

If the deployment fails, inspect the Streamlit app logs and compare the dependency versions with `requirements.txt`. Do not remove pinned versions just to hide an error; resolve the actual package or Python compatibility issue.

## 6. What to submit to the challenge

Where the submission form allows it, provide both:

- **GitHub repository URL** — source code, documentation and local run instructions.
- **Live Streamlit demo URL** — one-click access to the running prototype.

Add the path to `docs/JUDGES_GUIDE.md` in the submission description. This gives judges a short guided route instead of making them inspect every file.

Suggested submission note:

> Start with the README. For a quick review, follow `docs/JUDGES_GUIDE.md`. The project is a working software prototype with one synthetic PPH scenario; its scenario and rubric are pending qualified clinical validation. The comparison workflow intentionally requires evidence-linked reviewer-attested assessment reports.

## 7. Pre-submission checklist

- [ ] Repository URL opens in a signed-out/incognito browser (if public).
- [ ] README appears on the repository homepage.
- [ ] Live Streamlit URL opens in a signed-out/incognito browser.
- [ ] `requirements.txt` is present and pinned.
- [ ] `app.py` is the Streamlit entrypoint.
- [ ] All four pages are in the `pages/` folder.
- [ ] Software-only smoke test passes.
- [ ] No `.venv`, secrets, tokens or local machine paths are committed.
- [ ] No real patient data or confidential reviewer information is committed.
- [ ] Demo data, if included, is clearly labelled synthetic.
- [ ] The README accurately says clinical validation is pending.
- [ ] GitHub licence status is clear; do not imply an open-source licence if none has been selected.
- [ ] Team names, contact details, GitHub URL and live demo URL are filled in.
