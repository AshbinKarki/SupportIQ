FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
WORKDIR /app
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock && pip check
RUN useradd --create-home --uid 10001 supportiq && mkdir /state && chown supportiq /state
COPY . .
USER supportiq
ENV SUPPORTIQ_KB_PATH=/state/knowledge.sqlite DATABASE_URL=sqlite:////state/tickets.sqlite
EXPOSE 8501
CMD ["python", "-m", "streamlit", "run", "Home.py", "--server.address=0.0.0.0", "--server.port=8501"]
