FROM python:3.12-slim
WORKDIR /desk
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
COPY web web
COPY prompts prompts
COPY data data
CMD ["python","-m","uvicorn","advanced:api","--host","0.0.0.0","--port","8765"]
