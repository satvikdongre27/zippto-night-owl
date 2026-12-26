# Zippto Night Owl

Is Zippto's night delivery (12 am to 4 am) making money, and should it stay?

**Short answer:** no, not as it runs today. The decision is in the CFO memo.

| What | Link |
|---|---|
| CFO memo (1 page) | [PDF](docs/cfo_memo.pdf) or [text](docs/cfo_memo.md) |
| Full report | [PDF](docs/report.pdf) or [text](docs/report.md) |
| Memo and report in one file | [PDF](docs/memo_and_report.pdf) |
| The 12 answers with their queries | [docs/answers.md](docs/answers.md) |
| Live dashboard | [zipptoo.streamlit.app](https://zipptoo.streamlit.app/) |
| AI note | [docs/ai_log.md](docs/ai_log.md) |
| How the cleaning and margin were built | [docs/method.md](docs/method.md) |

## Who did what

- **Satvik Dongre:** made the final decision on night delivery, including the ₹9 late night fee, the city trials and the first-order offer. Chose the dashboard's look, and found and reported the chart zoom fault.
- **Claude Code (AI):** wrote most of the code and the first drafts. See the [AI note](docs/ai_log.md).

## Run it yourself

1. Put the dataset files in `data/raw/`. They are not on GitHub.
2. `pip install -r requirements.txt`
3. `python build.py` cleans the data, prints the 12 answers and writes the dashboard files.
4. `python make_report.py` runs the experiment and forecast scripts, then builds the report and memo. The PDFs need Google Chrome.
5. `streamlit run app/streamlit_app.py` opens the dashboard. This works without the raw data.

## Check it

- `python tests/recheck_pandas.py` calculates the 12 answers a second way.
- `python tests/checks.py` checks the totals, the report, the memo and the forecast.
- `python tests/check_page.py` opens the dashboard and tries every filter.
