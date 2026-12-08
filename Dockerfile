FROM python:3.12-slim
WORKDIR /app
COPY requirement.txt ./src/
RUN pip install --no-cache-dir -r ./src/requirement.txt
COPY *.py ./src/
EXPOSE 8501
CMD ["streamlit", "run", "src/app.py", "--server.address=0.0.0.0", "--server.port=8501"]