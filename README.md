# Connect-4 Backend - Team 1

A modular Connect-4 game backend that integrates with a gaming platform, featuring ML-powered AI opponents and comprehensive game session management.

## Overview

This backend manages:

- **Game Sessions** - Multi-instance game management with player tracking
- **AI Opponents** - ML-powered AI with 10 difficulty levels using MCTS and neural networks
- **Achievement System** - Achievement tracking, unlocking, and platform synchronization
- **Platform Integration** - RabbitMQ-based communication with the gaming platform
- **ML Pipeline** - DVC-managed training pipeline for policy and win-probability models

## Tech Stack

- **Python 3.11+**
- **FastAPI** (async web framework)
- **Uvicorn** (ASGI server)
- **RabbitMQ** (message broker for platform integration)
- **Pika** (RabbitMQ client)
- **scikit-learn** (ML models)
- **MLflow** (experiment tracking)
- **DVC** (data & model versioning)
- **TensorBoard** (training monitoring)
- **Docker + Docker Compose** (containerization)

## Architecture

- **Clean Architecture** with **Domain-Driven Design**
- **Hexagonal Architecture** (ports & adapters pattern)
- **Repository Pattern** for data access
- **Service Layer** for business logic
- **Strategy Pattern** for AI implementations
- **RabbitMQ Consumer** for platform event integration

---

## Project Structure

```
connect-4-backend/
├── api/                           # ML API service (policy & win-prob endpoints)
│   └── main.py                    # FastAPI ML inference API
├── backend/                       # Main game backend service
│   ├── consumers/                 # RabbitMQ consumers (platform integration)
│   ├── domain/                    # Domain models (game state, achievements, moves)
│   ├── infrastructure/            # Infrastructure concerns (constants, platform sync)
│   ├── models/                    # Data models (game models, player)
│   ├── monitoring/                # Gameplay analytics & TensorBoard
│   ├── repositories/              # Repository pattern implementations
│   │   ├── interfaces/            # Repository interfaces (ports)
│   │   └── implementations/       # In-memory implementations (adapters)
│   ├── routes/                    # FastAPI routes & mappers
│   ├── services/                  # Service layer (business logic)
│   │   ├── ai_strategies/         # AI strategy implementations (MCTS, Neural)
│   │   ├── implementations/       # Service implementations
│   │   └── interfaces/            # Service interfaces
│   ├── config.py                  # Configuration management
│   ├── main.py                    # FastAPI application entry point
│   └── run_with_platform.py       # Platform integration runner
├── connect4_game/                 # Game engine (board logic, rules)
├── connect4_ai/                   # AI implementations (MCTS, neural players)
├── dataset_generation/            # Self-play dataset generation
├── training/                      # ML model training scripts
├── models/                        # Trained ML models (*.joblib)
├── data/                          # DVC-tracked datasets
├── reports/                       # Model evaluation reports
├── monitoring/                    # Monitoring dashboards & analytics
├── mlruns/                        # MLflow experiment tracking
├── dvc.yaml                       # DVC pipeline definition
├── params.yaml                    # DVC pipeline parameters
├── requirements.txt               # Python dependencies
└── docker-compose.yml             # Docker Compose configuration
```

---

## Modules & Services

### 1. Game Backend Service (backend/)

The main FastAPI application that manages game sessions, players, and achievements.

#### Key HTTP APIs:

- `POST /games` - Create a new game session
- `GET /games/{game_id}` - Get game state
- `POST /games/{game_id}/move` - Make a player move
- `POST /games/{game_id}/ai-move` - Request AI move
- `GET /games` - List all active games
- `POST /games/{game_id}/reset` - Reset a game
- `DELETE /games/{game_id}` - Delete a game

#### Architecture Layers:

**Domain Layer** (`backend/domain/`)
- Core business entities: `GameState`, `Achievement`, `Move`, `PlayerInfo`
- Domain enums: `GameStatus`, `PlayerType`, `AchievementType`

**Service Layer** (`backend/services/`)
- `GameService` - Game lifecycle management
- `AIService` - AI opponent coordination
- `AchievementService` - Achievement checking and unlocking
- `RabbitMQService` - Platform message handling

**Repository Layer** (`backend/repositories/`)
- `GameRepository` - Game state persistence
- `AchievementRepository` - Achievement data access
- In-memory implementations (can be swapped for database implementations)

**Routes Layer** (`backend/routes/`)
- REST API endpoints
- Request/response mappers

#### AI Strategy Pattern:

The service supports multiple AI strategies:
- **MCTS Strategy** (`mcts_strategy.py`) - Monte Carlo Tree Search
- **Neural Strategy** (`neural_strategy.py`) - ML model-based play
- **AI Strategy Factory** - Dynamic strategy selection based on difficulty

#### Platform Integration:

- **RabbitMQ Consumer** (`game_consumer.py`) - Listens to platform events
- **Achievement Sync** (`platform_achievement_sync.py`) - Syncs achievements to platform
- Handles game lifecycle events: `GAME_READY`, `GAME_ENDED`, `GAME_ERROR`

---

### 2. ML API Service (api/)

FastAPI service exposing ML models for AI gameplay.

#### Key HTTP APIs:

- `POST /policy?difficulty={1-10}` - Get best move prediction
- `POST /win-prob?difficulty={1-10}` - Get win probability estimation

#### Features:

- **Multi-difficulty support** - 10 AI difficulty levels (1=easy, 10=expert)
- **Model caching** - Lazy loading with in-memory cache
- **Startup warmup** - Preloads models for difficulties 1, 3, 6
- **Request validation** - Pydantic models for board state

#### Request Format:

```json
{
  "board": [
    [0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 1, 0, 0, 0],
    [0, 0, 2, 1, 0, 0, 0],
    [0, 0, 2, 1, 2, 0, 0]
  ],
  "player_to_move": 1
}
```

---

### 3. ML Training Pipeline (DVC)

DVC-managed pipeline for training policy and win-probability models.

#### Pipeline Stages:

1. `train_difficulty_1` - Train models for difficulty 1 (10k games)
2. `train_difficulty_3` - Train models for difficulty 3 (5k games)
3. `train_difficulty_6` - Train models for difficulty 6 (5k games)
4. `train_difficulty_8` - Train models for difficulty 8 (5k games)

#### Outputs:

- **Models**: `models/policy_model_{difficulty}.joblib`
- **Models**: `models/winprob_model_{difficulty}.joblib`
- **Reports**: `reports/policy_report_diff_{difficulty}.txt`
- **Reports**: `reports/winprob_report_diff_{difficulty}.txt`

#### DVC Commands:

```bash
# Run entire pipeline
dvc repro

# Run specific stage
dvc repro train_difficulty_3

# Show pipeline DAG
dvc dag

# Push models to remote storage
dvc push
```

---

### 4. Dataset Generation

Self-play dataset generation for training ML models.

#### Scripts:

- `dataset_generation/generator.py` - Single-threaded self-play
- `dataset_generation/generator_parallel.py` - Parallel self-play generation

#### Features:

- MCTS-based self-play
- Configurable game count and MCTS iterations
- Outputs in Parquet format for efficient storage
- Tracks board states, moves, and game outcomes

---

### 5. Monitoring & Analytics

#### TensorBoard Integration:

```bash
# View training metrics
tensorboard --logdir=runs/
```

#### Gameplay Analysis:

- `monitoring/analyze_gameplay.py` - Post-game analytics
- `monitoring/tensorboard_monitor.py` - Real-time training monitoring

#### MLflow Tracking:

```bash
# View experiment tracking UI
mlflow ui --backend-store-uri file:./mlruns
```

---

## How the System Works

### Game Flow

1. **Game Creation** - Platform or player creates a game via `POST /games`
2. **Player Moves** - Players make moves via `POST /games/{game_id}/move`
3. **AI Moves** - AI responds via `POST /games/{game_id}/ai-move`
   - GameService delegates to AIService
   - AIService uses AIStrategyFactory to get appropriate strategy
   - Neural strategy calls ML API for move prediction
4. **Achievement Checking** - AchievementChecker evaluates after each move
5. **Platform Events** - RabbitMQ service publishes game events to platform

### Platform Integration Flow

1. **Platform sends message** → RabbitMQ queue
2. **GameConsumer receives message** → Parses event type
3. **Service layer processes** → Updates game state
4. **Achievements synced** → POST to platform achievements endpoint
5. **Response sent** → RabbitMQ publishes result back to platform

### ML Inference Flow

1. **Game requests AI move** → Calls ML API service
2. **ML API loads model** → Gets model for requested difficulty
3. **Model predicts** → Returns column to play
4. **Game applies move** → Updates game state
5. **Achievement check** → Evaluates achievement criteria

---

## Prerequisites

- **Python 3.11+**
- **Docker + Docker Compose** (for RabbitMQ and containerized deployment)
- **Git** (for version control)
- **DVC** (for data/model versioning) - `pip install dvc`

---

## Environment Files

Copy `.env.example` to `.env` and configure:

```bash
cp .env.example .env
```

### Key Environment Variables:

```env
# FastAPI Settings
FASTAPI_HOST=0.0.0.0
FASTAPI_PORT=8000
GAME_PORT=8001

# RabbitMQ Settings
RABBITMQ_HOST=localhost
RABBITMQ_PORT=5672
RABBITMQ_USER=guest
RABBITMQ_PASSWORD=guest

# Game Settings
GAME_ID=11111111-1111-1111-1111-111111111111

# Platform Integration
PLATFORM_SYNC_ACHIEVEMENTS=false
PLATFORM_BASE_URL=http://localhost:6969
PLATFORM_TOKEN_URL=http://localhost:8180/realms/platform-core/protocol/openid-connect/token
PLATFORM_CLIENT_ID=backend-client
PLATFORM_CLIENT_SECRET=
PLATFORM_USERNAME=dev@example.com
PLATFORM_PASSWORD=password
```

---

## Run Locally (Development)

This runs the backend locally with hot-reloading.

### 1. Create Python Virtual Environment

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env with your configuration
```

### 4. Run Game Backend Service

```bash
python backend/main.py
```

The game backend runs on **http://localhost:8000**

### 5. Run ML API Service (Optional - for AI opponents)

```bash
cd api
uvicorn main:app --host 0.0.0.0 --port 8001
```

The ML API runs on **http://localhost:8001**

### 6. Access API Documentation

- **Game Backend**: http://localhost:8000/docs
- **ML API**: http://localhost:8001/docs

---

## Run with Docker Compose

This runs the complete stack in Docker containers.

### 1. Configure Environment

```bash
cp .env.example .env
# Edit .env if needed
```

### 2. Build and Start Services

```bash
docker-compose up -d
```

### 3. View Logs

```bash
docker-compose logs -f backend
```

### 4. Stop Services

```bash
docker-compose down
```

---

## Platform Integration

### Running with Platform Integration

When integrating with the gaming platform (Keycloak + RabbitMQ):

1. **Ensure platform is running** (follow platform README)
2. **Configure environment**:
   ```bash
   # Set in .env
   PLATFORM_SYNC_ACHIEVEMENTS=true
   PLATFORM_BASE_URL=http://localhost:6969
   RABBITMQ_HOST=app_rabbitmq  # Use Docker network name
   ```
3. **Run with platform consumer**:
   ```bash
   python backend/run_with_platform.py
   ```

This starts both the FastAPI server and RabbitMQ consumer.

---

## DVC Pipeline

### Initialize DVC (First Time)

```bash
# Initialize DVC
dvc init

# Add remote storage (optional)
dvc remote add -d storage s3://my-bucket/dvc-storage
# or local remote:
dvc remote add -d storage /path/to/storage
```

### Run Training Pipeline

```bash
# Run entire pipeline
dvc repro

# Run specific difficulty training
dvc repro train_difficulty_3

# Show pipeline status
dvc status

# Show pipeline DAG
dvc dag
```

### Generate New Datasets

```bash
# Generate dataset (parallel)
python dataset_generation/generator_parallel.py --games 5000 --difficulty 3 --workers 8

# Add to DVC tracking
dvc add data/processed/selfplay_5000_3_*.parquet
```

### View Training Results

```bash
# View MLflow experiments
mlflow ui

# View TensorBoard logs
tensorboard --logdir=runs/
```

---

## Testing

```bash
# Run all tests
python -m pytest tests/

# Run specific test file
python -m pytest tests/test_api.py

# Run with coverage
python -m pytest --cov=backend tests/
```

---

## Services / URLs

### Local Development:

- **Game Backend**: http://localhost:8000
- **Game Backend Docs**: http://localhost:8000/docs
- **ML API**: http://localhost:8001
- **ML API Docs**: http://localhost:8001/docs
- **MLflow UI**: http://localhost:5000 (run `mlflow ui`)
- **TensorBoard**: http://localhost:6006 (run `tensorboard --logdir=runs/`)

### Docker Deployment:

- **Backend**: http://localhost:8000

### Platform Services (when integrated):

- **Platform API**: http://localhost:6969
- **Keycloak**: http://localhost:8180
- **RabbitMQ Management**: http://localhost:15672

---

## API Examples

### Create a Game

```bash
curl -X POST http://localhost:8000/games \
  -H "Content-Type: application/json" \
  -d '{
    "player1_id": "player-123",
    "player1_name": "Alice",
    "player2_id": "ai",
    "player2_name": "AI",
    "ai_difficulty": 5
  }'
```

### Make a Move

```bash
curl -X POST http://localhost:8000/games/{game_id}/move \
  -H "Content-Type: application/json" \
  -d '{
    "player_id": "player-123",
    "column": 3
  }'
```

### Get AI Move

```bash
curl -X POST http://localhost:8000/games/{game_id}/ai-move \
  -H "Content-Type: application/json" \
  -d '{
    "difficulty": 5
  }'
```

### ML API - Get Policy Prediction

```bash
curl -X POST http://localhost:8001/policy?difficulty=5 \
  -H "Content-Type: application/json" \
  -d '{
    "board": [[0,0,0,0,0,0,0], ...],
    "player_to_move": 1
  }'
```

---

## Development Guide

### Adding New Achievements

1. Define achievement in `backend/infrastructure/achievement_definitions.py`
2. Add check logic in `backend/services/achievement_checker.py`
3. Sync to platform via `backend/infrastructure/platform_achievement_sync.py`

### Adding New AI Strategies

1. Create strategy class in `backend/services/ai_strategies/`
2. Implement `AIStrategy` interface
3. Register in `ai_strategy_factory.py`

### Training New Models

1. Generate dataset: `python dataset_generation/generator_parallel.py`
2. Add stage to `dvc.yaml`
3. Run training: `dvc repro`
4. Evaluate: Check `reports/` directory

---

## Troubleshooting

### Models Not Found

```bash
# Ensure models directory exists
ls -la models/

# Pull models from DVC remote
dvc pull

# Or train models locally
dvc repro
```
