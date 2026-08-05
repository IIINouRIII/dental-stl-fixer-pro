# ---- Frontend build stage ----
FROM node:22-alpine AS frontend
WORKDIR /build
COPY package.json package-lock.json* ./
RUN npm install
COPY . .
RUN npm run build

# ---- Python runtime stage ----
FROM python:3.11-slim
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY api ./api
COPY --from=frontend /build/dist ./dist

EXPOSE 8000
ENV DENTAL_FIXER_DATA=/app/api/data
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
