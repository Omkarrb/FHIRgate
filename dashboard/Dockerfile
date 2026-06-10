FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

COPY requirements.txt requirements-dashboard.txt ./
RUN pip install -r requirements-dashboard.txt

COPY app ./app
COPY dashboard ./dashboard
COPY data ./data

EXPOSE 8501
CMD ["streamlit", "run", "dashboard/streamlit_app.py", "--server.port=8501", "--server.address=0.0.0.0"]
