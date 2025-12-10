# Docker Guide for OCR KTP API

Complete guide for building and running the OCR KTP API using Docker.

## Quick Start

### Using Docker Compose (Recommended)

```bash
# Build and start the container
docker-compose up -d

# View logs
docker-compose logs -f

# Stop the container
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

### Using Docker Directly

```bash
# Build the image
docker build -t ocr-ktp-api .

# Run the container
docker run -d \
  --name ocr-ktp-api \
  -p 8000:8000 \
  ocr-ktp-api

# View logs
docker logs -f ocr-ktp-api

# Stop the container
docker stop ocr-ktp-api

# Remove the container
docker rm ocr-ktp-api
```

## Configuration

### Environment Variables

- `PYTHONUNBUFFERED=1` - Enables unbuffered Python output
- `TRANSFORMERS_CACHE` - Directory for caching Hugging Face models

### Ports

- `8000` - API server port

### Volumes

The Docker setup uses a named volume `model-cache` to persist downloaded Hugging Face models between container restarts. This significantly reduces startup time after the first run.

```yaml
volumes:
  model-cache:/root/.cache/huggingface
```

## GPU Support

To enable GPU support (CUDA), you need:

1. **nvidia-docker** installed on your host
2. Uncomment GPU configuration in `docker-compose.yml`:

```yaml
deploy:
  resources:
    reservations:
      devices:
        - driver: nvidia
          count: 1
          capabilities: [gpu]
```

3. Restart the container:

```bash
docker-compose down
docker-compose up -d
```

## Development Mode

For development with hot-reload, uncomment the volume mount in `docker-compose.yml`:

```yaml
volumes:
  - ./app.py:/app/app.py
```

Then restart:

```bash
docker-compose restart
```

## Health Checks

The container includes built-in health checks that verify the API is responding:

- **Interval**: 30 seconds
- **Timeout**: 10 seconds
- **Start Period**: 60 seconds (allows time for model download)
- **Retries**: 3

Check health status:

```bash
docker-compose ps
# or
docker inspect --format='{{json .State.Health}}' ocr-ktp-api
```

## Building for Production

### Build Arguments

You can customize the build with build arguments:

```bash
docker build \
  --build-arg PYTHON_VERSION=3.13 \
  -t ocr-ktp-api:latest \
  .
```

### Multi-stage Build (Optional)

For smaller production images, you can modify the Dockerfile to use multi-stage builds.

### Image Size Optimization

Current image size is optimized by:
- Using `python:3.13-slim` base image
- Installing only necessary system dependencies
- Using `--no-cache-dir` for pip installs
- Cleaning up apt cache after installation

## Accessing the API

Once the container is running:

- **API Base URL**: http://localhost:8000
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

## Troubleshooting

### Container won't start

Check logs:
```bash
docker-compose logs
```

### Model download issues

The first startup takes longer as Hugging Face models are downloaded. Check progress:
```bash
docker-compose logs -f
```

### Memory issues

If you encounter memory issues, increase Docker's memory allocation in Docker Desktop settings (minimum 4GB recommended, 8GB for GPU).

### Port already in use

If port 8000 is already in use, modify the port mapping in `docker-compose.yml`:

```yaml
ports:
  - "8080:8000"  # Changed from 8000:8000
```

## Deployment

### Docker Hub

```bash
# Tag the image
docker tag ocr-ktp-api your-dockerhub-username/ocr-ktp-api:latest

# Push to Docker Hub
docker push your-dockerhub-username/ocr-ktp-api:latest
```

### Production Deployment

For production deployment, consider:

1. **Use environment-specific compose files**:
   ```bash
   docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
   ```

2. **Enable resource limits**:
   ```yaml
   deploy:
     resources:
       limits:
         cpus: '2'
         memory: 4G
   ```

3. **Use reverse proxy** (nginx, traefik) for SSL/TLS termination

4. **Enable logging driver**:
   ```yaml
   logging:
     driver: "json-file"
     options:
       max-size: "10m"
       max-file: "3"
   ```

## Monitoring

View resource usage:

```bash
docker stats ocr-ktp-api
```

View container info:

```bash
docker inspect ocr-ktp-api
```

## Cleanup

Remove all containers, images, and volumes:

```bash
# Stop and remove containers
docker-compose down -v

# Remove image
docker rmi ocr-ktp-api

# Prune unused resources
docker system prune -a
```
