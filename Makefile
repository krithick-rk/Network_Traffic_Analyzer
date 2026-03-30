.PHONY: install dev-frontend dev-backend build up train

# Install dependencies for both frontend and backend
install:
	@echo "Installing Frontend Dependencies..."
	cd frontend && npm install
	@echo "Installing Backend Dependencies..."
	cd backend && python -m venv .venv && .venv\Scripts\python -m pip install -r requirements.txt

# Start the frontend React development server
dev-frontend:
	cd frontend && npm run dev

# Start the backend FastAPI server inside the virtual environment
dev-backend:
	cd backend && .venv\Scripts\uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Build the Docker containers
build:
	docker-compose -f docker/docker-compose.yml build

# Start the full application stack using Docker Compose
up:
	docker-compose -f docker/docker-compose.yml up -d

# Stop the Docker containers
down:
	docker-compose -f docker/docker-compose.yml down

# Run the full ML training pipeline (Refactored AI Engine v2.0)
train:
	@echo "Starting full AI Engine training (Cleaning + Classification + Anomaly)..."
	cd backend && .venv\Scripts\python train.py
