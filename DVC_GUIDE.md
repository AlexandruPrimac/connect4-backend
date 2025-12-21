# DVC (Data Version Control) Guide

## Overview

This project uses **DVC** to version control datasets, models, and ML pipelines. DVC allows us to:
- Track large files (data, models) without bloating Git
- Reproduce experiments and training runs
- Share data across the team
- Track metrics and pipeline dependencies

## Project Structure

```
connect-4-backend/
├── .dvc/                    # DVC configuration and cache
├── data/
│   └── processed/           # Training datasets (tracked by DVC)
│       └── *.parquet
├── models/                  # Trained models (tracked by DVC)
│   ├── policy_model_*.joblib
│   └── winprob_model_*.joblib
├── training/                # Training scripts
│   └── train_all.py
├── data/processed.dvc       # DVC metadata for data
├── dvc.yaml                 # Pipeline definition
└── params.yaml              # Pipeline parameters
```

## Key DVC Files

- **`.dvc` files**: Lightweight metadata files (tracked in Git) that point to actual data
- **`dvc.yaml`**: Defines the ML pipeline stages (dependencies, commands, outputs)
- **`params.yaml`**: Stores hyperparameters and configuration
- **`.dvc/config`**: DVC configuration (remote storage, etc.)

## Common DVC Commands

### 1. Pull Data and Models

When cloning this repo, get the data and models:

```bash
dvc pull
```

This downloads all files tracked by DVC from remote storage.

### 2. Check Pipeline Status

See which stages need to be run:

```bash
dvc status
```

### 3. Run Pipeline

Execute all or specific pipeline stages:

```bash
# Run entire pipeline
dvc repro

# Run specific stage
dvc repro train_difficulty_1
```

### 4. Track New Data

Add new datasets to DVC:

```bash
# Add a new parquet file
dvc add data/processed/new_dataset.parquet

# Commit the .dvc file to Git
git add data/processed/new_dataset.parquet.dvc data/.gitignore
git commit -m "Add new training dataset"

# Push data to remote
dvc push
```

### 5. Version Your Data

DVC works with Git to version your data:

```bash
# Make changes to data
dvc add data/processed

# Commit the updated .dvc file
git add data/processed.dvc
git commit -m "Update training data v2"

# Push new version to remote
dvc push
```

### 6. Switch Between Data Versions

```bash
# Checkout a previous commit
git checkout v1.0

# Get the data for that version
dvc checkout
```

### 7. View Pipeline DAG

Visualize the pipeline dependency graph:

```bash
dvc dag
```

### 8. Compare Experiments

Compare metrics across different runs:

```bash
dvc metrics show
dvc metrics diff
```

## Current Pipeline Stages

The pipeline in `dvc.yaml` defines training for different difficulty levels:

1. **train_difficulty_1**: Trains models on difficulty 1 data
2. **train_difficulty_3**: Trains models on difficulty 3 data
3. **train_difficulty_6**: Trains models on difficulty 6 data
4. **train_difficulty_8**: Trains models on difficulty 8 data

Each stage:
- **Dependencies**: Training script + dataset
- **Parameters**: From `params.yaml`
- **Outputs**: Policy and WinProb models
- **Metrics**: Classification reports

## Remote Storage Configuration

### Current Setup (Local)

Currently using a local directory for development:

```bash
dvc remote list
# local  C:\Users\Tanguy\PycharmProjects\dvc-storage (default)
```

### Configuring Cloud Storage

For production/team collaboration, configure cloud storage:

#### AWS S3

```bash
dvc remote add -d myremote s3://mybucket/dvcstore
dvc remote modify myremote access_key_id YOUR_KEY
dvc remote modify myremote secret_access_key YOUR_SECRET --local
```

#### Google Cloud Storage

```bash
dvc remote add -d myremote gs://mybucket/dvcstore
dvc remote modify myremote credentialpath /path/to/credentials.json
```

#### Azure Blob Storage

```bash
dvc remote add -d myremote azure://mycontainer/dvcstore
dvc remote modify myremote account_name YOUR_ACCOUNT
dvc remote modify myremote account_key YOUR_KEY --local
```

#### SSH/Network Storage

```bash
dvc remote add -d myremote ssh://user@server/path/to/storage
```

After configuring remote:

```bash
# Commit remote config
git add .dvc/config
git commit -m "Configure DVC remote storage"

# Push data to remote
dvc push
```

## Workflow Examples

### Example 1: Adding New Training Data

```bash
# 1. Generate new selfplay data
python scripts/generate_selfplay.py --games 10000 --difficulty 5

# 2. Add to DVC
dvc add data/processed/selfplay_10000_5_*.parquet

# 3. Update pipeline (edit dvc.yaml to add new stage)
# 4. Commit changes
git add data/processed.dvc dvc.yaml .gitignore
git commit -m "Add difficulty 5 training data"

# 5. Push to DVC remote
dvc push

# 6. Push to Git
git push
```

### Example 2: Reproducing Training

```bash
# 1. Clone repository
git clone <repo-url>
cd connect-4-backend

# 2. Install dependencies
pip install -r requirements.txt

# 3. Pull DVC-tracked files
dvc pull

# 4. Run specific training stage
dvc repro train_difficulty_1

# Models are now generated in models/
```

### Example 3: Experiment Tracking

```bash
# 1. Modify parameters
# Edit params.yaml to change hyperparameters

# 2. Run pipeline with new params
dvc repro

# 3. Compare with previous version
dvc params diff
dvc metrics diff

# 4. If satisfied, commit
git add params.yaml dvc.lock
git commit -m "Experiment: increased max_depth to 20"
```

### Example 4: Team Collaboration

**Developer A**: Adds new data
```bash
dvc add data/processed/new_data.parquet
git add data/processed.dvc
git commit -m "Add new data"
dvc push
git push
```

**Developer B**: Gets the new data
```bash
git pull
dvc pull
# Now has the new data automatically
```

## DVC + MLflow Integration

This project uses both DVC and MLflow:
- **DVC**: Tracks data, models, and pipeline reproducibility
- **MLflow**: Tracks experiments, metrics, and model registry

They complement each other:
- DVC ensures data versioning and pipeline reproducibility
- MLflow provides experiment tracking UI and model serving

## Best Practices

1. **Always `dvc push` after training**: Ensure models are backed up
2. **Commit .dvc files with Git**: Keep data versions in sync with code
3. **Use `params.yaml`**: Store hyperparameters for reproducibility
4. **Document experiments**: Add meaningful commit messages
5. **Don't commit large files to Git**: Let DVC handle them
6. **Use `.dvcignore`**: Exclude unnecessary files from DVC tracking
7. **Regular `dvc pull`**: Keep your local data in sync with team

## Troubleshooting

### Issue: "Output is already tracked by SCM"

```bash
# Remove from Git, then add to DVC
git rm --cached <file>
dvc add <file>
git add <file>.dvc
```

### Issue: "Failed to push to remote"

```bash
# Check remote configuration
dvc remote list -v

# Verify credentials
dvc remote modify myremote --local access_key_id YOUR_KEY
```

### Issue: "Stage is not up to date"

```bash
# Run the pipeline to update outputs
dvc repro

# Or force run a specific stage
dvc repro --force train_difficulty_1
```

### Issue: "Cache is corrupt"

```bash
# Clear cache and re-download
dvc cache clean
dvc pull
```

## Resources

- [DVC Documentation](https://dvc.org/doc)
- [DVC Get Started](https://dvc.org/doc/start)
- [DVC with Git](https://dvc.org/doc/use-cases/versioning-data-and-models)
- [DVC Pipelines](https://dvc.org/doc/user-guide/pipelines)
- [DVC Remote Storage](https://dvc.org/doc/user-guide/data-management/remote-storage)
