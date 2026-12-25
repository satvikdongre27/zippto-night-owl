# Zippto Night Owl
1. Put the dataset files in `data/raw/` (not committed to GitHub).
2. `pip install -r requirements.txt`
3. `python build.py` cleans the data, prints the 12 answers and writes the dashboard files.
4. `python tests/recheck_pandas.py` recalculates the answers a second way.
5. `python notebooks/experiment.py` prints the experiment results.
6. `streamlit run app/streamlit_app.py` opens the dashboard (after you build it).
