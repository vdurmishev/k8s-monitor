# Kubernetes Monitor

A collection of Python scripts to monitor Kubernetes clusters.

## Prerequisites

- Python 3.x
- Access to a Kubernetes cluster (local `~/.kube/config` or running inside the cluster)

## Installation

```bash
pip install .
```

## Usage

### Web Dashboard (Streamlit)
To run the interactive web dashboard:
```bash
streamlit run app.py
```

### List Pods (CLI)
To list all pods in all namespaces:
```bash
python main.py
```

### Monitor Events (CLI)
To monitor cluster events in real-time:
```bash
python monitor_events.py
```

## Docker & Docker Compose

### Using Docker Compose (Recommended)
This is the easiest way to run the dashboard as it automatically mounts your local Kubernetes configuration.
```bash
docker-compose up --build
```
The dashboard will be available at `http://localhost:8501`.

### Troubleshooting Docker Connectivity
If you see a `ConnectionRefusedError` in the logs or a "Failed to establish a new connection" message in the UI:
- **Local Clusters (k3d, kind, Minikube)**: These clusters often use `127.0.0.1` or `localhost` in your `~/.kube/config`. Inside a Docker container, `localhost` refers to the container itself, not your host.
- **The Fix**: 
    1. Check your `~/.kube/config` for the `server` field.
    2. If it's `https://127.0.0.1:XXXXX`, try changing it to `https://host.docker.internal:XXXXX` (we've already added `host.docker.internal` mapping in `docker-compose.yml`).
    3. Alternatively, you can run the container with host networking by adding `network_mode: "host"` to your `docker-compose.yml` (Note: this works best on Linux).

## Structure

- `app.py`: Streamlit-based web dashboard with pod listing, event monitoring, and file upload.
- `main.py`: CLI tool to list pods and their IPs across all namespaces.
- `monitor_events.py`: CLI tool to stream real-time events from the cluster.
- `utils.py`: Common utilities, including Kubernetes configuration loading.
