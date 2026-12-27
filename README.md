<div align="center">

# COVID-19 Data Explorer

**A Streamlit app for anyone comparing COVID-19 figures across countries.**

[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/built%20with-Streamlit-ff4b4b.svg)](https://streamlit.io/)

<img src="docs/screenshot-dashboard.png" alt="Dashboard showing cases per 100,000 people" width="800">

</div>

---

## About

I wanted to see how the ranking changes when you take population into account. The dashboard lets you compare total cases with cases per 100,000 people using a snapshot from the [disease.sh countries API](https://disease.sh/v3/covid-19/countries).

## Features

- Register and sign in with a password stored as a bcrypt hash.
- Search the country table, narrow down the case range and sort the results.
- Compare countries by cases per 100,000 people or group the data by continent.
- Admins can add, edit and delete SQLite records in **Manage** and ask Groq questions in **Ask AI**.

## Tech Stack

| Area | Tools |
|---|---|
| Language | Python 3.11 |
| Web app | Streamlit |
| Database | SQLite |
| Security | bcrypt, Streamlit secrets |
| Data | pandas, requests |
| AI | Groq via the OpenAI Python client |
| Testing | pytest |

## Getting Started

**Prerequisites:** Python 3.11+ and Git.
Download and extract the project ZIP or clone the repository with Git. Open a terminal in the folder containing `main.py`.

On Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run main.py
```

On macOS or Linux, use `python3 -m venv .venv` and `source .venv/bin/activate` for the first two steps.

The CSV is already included. To get newer data, run the commands below. Running `load_data.py` overwrites edits made in Manage.

```bash
python fetch_data.py
python load_data.py
```

### Configuration

You can register and explore the data without any settings. To try the admin pages locally, create `.streamlit/secrets.toml` before starting the app. Replace the example values with your own.

```toml
CW2_ADMIN_USERNAME = "choose-a-new-name"
CW2_ADMIN_PASSWORD = "replace-with-your-own-password"
AI_API_KEY = "your-groq-key"
```

Choose a new username and a password with at least 12 characters. You only need the API key for Ask AI.

### Tests

Run `python -m pytest -v` from the project folder. The 20 tests use temporary SQLite files and simulate external services, so you can run them offline without a Groq key.

## Usage

1. Register on **main** and log in.
2. In **Data**, sort by `cases` with **Largest first** selected.
3. Switch to **Dashboard** and compare the ranking with the chart above.
4. As an admin, try editing a record in **Manage**. Open **Ask AI** and ask “Which five countries have the most cases?” Groq gets a summary of the records and recent messages.

<img src="docs/screenshot-login.png" alt="Login page" width="400"> <img src="docs/screenshot-chat.png" alt="Chat AI page" width="400">

## Project Structure

```text
cst1510cw2/
├── main.py                 # Login, registration and first run
├── pages/
│   ├── 1_Data.py
│   ├── 2_Dashboard.py
│   ├── 3_Manage.py
│   └── 4_Ask_AI.py
├── app_model/
│   ├── db.py               # SQLite connection
│   ├── schema.py           # Table definitions
│   ├── users.py            # Accounts and passwords
│   ├── session.py          # Login state
│   ├── records.py          # Queries and edits
│   ├── analytics.py        # Country comparisons and rates
│   └── ai.py               # Data summary and Groq request
├── DATA/raw.csv
├── docs/                   # Screenshots
├── tests/test_project.py
├── fetch_data.py
├── load_data.py
├── .streamlit/
│   └── secrets.toml     # API keys (not committed)
├── requirements.txt
├── .gitignore
└── README.md
```

## Security

- Passwords are hashed using bcrypt.
- SQL queries use placeholders for values and check column names separately.
- The app checks login status and user roles using `st.session_state`.
- Git ignores `.streamlit/secrets.toml`, where you can store your API key locally.

## Deployment

The app is [deployed](https://cst1510cw2-git.streamlit.app/) on Streamlit Community Cloud. The admin credentials and Groq API key are stored in Streamlit Cloud Secrets.

1. Push the repository to GitHub.
2. Select the repository, main branch and main.py in Streamlit Community Cloud.
3. Add the admin credentials and Groq API key under Advanced settings → Secrets.
4. Click Deploy.

## Author

**Amal Iliasov** · M01091373 · [\[GitHub\]](https://github.com/CIMILOSTRINCIK)  Built for **CST1510**, Middlesex University.

## Acknowledgements

- **Data:** [disease.sh](https://disease.sh/v3/covid-19/countries)
- **Libraries:** [requests](https://docs.python-requests.org/en/latest/index.html),  [Streamlit](https://docs.streamlit.io/), [bcrypt](https://pypi.org/project/bcrypt/), [pandas](https://pandas.pydata.org/)
- **Generative AI:** I used ChatGPT to help debug my code, and to get feedback on my README and report without having it rewrite them.