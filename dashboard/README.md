# FHIRgate dashboard

A small Streamlit UI over the FHIRgate API: pick a sample HL7 message (or paste your own),
see the **GO / NO-GO** verdict, the mapped ISiK FHIR bundle, and the defect table — then
click **Explain defects with AI** for plain-language explanations + fixes.

```bash
pip install -r requirements-dashboard.txt
uvicorn app.main:app --reload                 # API on http://localhost:8000
streamlit run dashboard/streamlit_app.py      # dashboard on http://localhost:8501
```

Set the API base URL in the sidebar if it isn't on `http://localhost:8000`.
