# Dockerfile - the recipe the host follows to build and start Wearwise online.
# It goes in the main Wearwise folder, next to website/, backend/ and ml/.

# ---------- Part 1: turn the React website into plain files ----------
FROM node:22-slim AS website
WORKDIR /website
COPY website/package.json website/package-lock.json ./
RUN npm ci
COPY website/ ./
RUN npm run build

# ---------- Part 2: the Python server, which also shows the website ----------
FROM python:3.13-slim
WORKDIR /app

# The small version of PyTorch, without the parts for graphics cards
RUN pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

# Download FashionCLIP now, so visitors don't have to wait for it
ENV HF_HOME=/models
RUN python -c "import open_clip; name = 'hf-hub:Marqo/marqo-fashionCLIP'; open_clip.create_model_and_transforms(name); open_clip.get_tokenizer(name)"

COPY backend/ backend/
COPY ml/shared.py ml/shared.py
COPY ml/models/pairs.pt ml/models/pairs.pt
COPY --from=website /website/dist website/dist

# ONLINE makes the password required. OFFLINE only means: use the FashionCLIP saved above.
ENV ONLINE=1 HF_HUB_OFFLINE=1 PYTHONUNBUFFERED=1
WORKDIR /app/backend
CMD ["sh", "-c", "exec python -m uvicorn server:app --host 0.0.0.0 --port ${PORT:-8000}"]
