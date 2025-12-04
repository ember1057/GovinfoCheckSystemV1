FROM python:3.9-slim

WORKDIR /app

COPY requirements/base.txt requirements/prod.txt ./
RUN pip install -r prod.txt

COPY app app
COPY config config
COPY migrations migrations
COPY run.py .

EXPOSE 5000
CMD ["gunicorn", "-b", "0.0.0.0:5000", "run:app"]
