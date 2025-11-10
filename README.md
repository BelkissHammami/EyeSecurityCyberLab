# AIsecops

AI-powered Web Security Operations Platform - A comprehensive security monitoring and response system that combines traditional security controls with machine learning and AI-driven insights.

## Overview

AIsecops is an open-source platform that provides real-time web security monitoring, automated threat detection, and AI-assisted incident response. It integrates Web Application Firewall (WAF), brute force protection, anomaly detection, and Retrieval-Augmented Generation (RAG) based security playbooks to create a complete security operations center for web applications.

## Features

### 🔒 Security Controls
- **Web Application Firewall (WAF)**: Blocks common attacks like XSS, SQL injection
- **Brute Force Protection**: Automatic IP locking after failed login attempts
- **Honeypot Detection**: Monitors access to hidden endpoints
- **Payload Entropy Analysis**: Measures randomness in request payloads

### 🤖 AI/ML Capabilities
- **Anomaly Detection**: Isolation Forest model for detecting suspicious IP behavior
- **Security Playbooks**: RAG-powered retrieval of incident response procedures
- **Automated Scoring**: Real-time threat scoring for IPs

### 📊 Monitoring & Observability
- **Prometheus Metrics**: Comprehensive security telemetry
- **Grafana Dashboards**: Visual monitoring and alerting
- **Structured Logging**: JSON-formatted logs with DuckDB storage
- **Real-time Alerts**: Configurable thresholds and notifications

### 🛠️ Operational Tools
- **Attack Simulation**: Generate test traffic for validation
- **Log Processing**: Convert logs to analytical database
- **Deployment Scripts**: Automated VPS deployment
- **Containerized**: Docker-based deployment with docker-compose

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   FastAPI App   │    │   Model Service │    │   RAG Service   │
│                 │    │                 │    │                 │
│ • WAF Middleware│    │ • Anomaly Model │    │ • Playbook RAG  │
│ • Brute Force   │    │ • Scoring API   │    │ • HF/Ollama LLM │
│ • Telemetry     │    │ • DuckDB Query  │    │ • FAISS Index   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌─────────────────┐
                    │   Monitoring    │
                    │                 │
                    │ • Prometheus    │
                    │ • Grafana       │
                    │ • DuckDB Logs   │
                    └─────────────────┘
```

## Quick Start

### Prerequisites
- Docker and Docker Compose
- Python 3.10+ (for local development)
- Git

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd aIsecops
   ```

2. **Start the stack**
   ```bash
   docker-compose up -d --build
   ```

3. **Verify services are running**
   ```bash
   docker ps
   ```

   You should see containers for:
   - websec_app (FastAPI application)
   - websec_prometheus (Metrics collection)
   - websec_grafana (Visualization)

### Generate Test Data

Run the attack simulation script to populate metrics:

```bash
# On Windows PowerShell
.\generate_attacks.ps1

# Or manually via curl
curl -X POST http://localhost:8000/login -H "Content-Type: application/json" -d '{"username":"alice","password":"wrong"}'
```

### Access Interfaces

- **Application**: http://localhost:8000
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000 (admin/admin)
- **Metrics Endpoint**: http://localhost:8000/metrics

## API Endpoints

### Main Application (`app/main.py`)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/login` | POST | User authentication with security monitoring |
| `/data` | GET | Public data endpoint |
| `/admin-panel` | GET | Honeypot endpoint (returns 403) |
| `/metrics` | GET | Prometheus metrics export |

### Model Service (`model_service/model_server.py`)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/score_ip/{ip}` | GET | Get anomaly score for IP address |

### RAG Service (`rag/rag_server.py`)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/assistant` | POST | AI assistant with playbook retrieval |

**Example RAG Query:**
```bash
curl -X POST http://localhost:8000/assistant \
  -H "Content-Type: application/json" \
  -d '{"question": "How to respond to brute force attack?", "k": 3}'
```

## Usage

### Security Monitoring

1. **View Real-time Metrics**
   ```bash
   curl http://localhost:8000/metrics
   ```

2. **Check Security Events**
   ```bash
   python check.py
   ```

3. **Query Logs in DuckDB**
   ```bash
   ./duckdb.exe websec.duckdb
   SELECT * FROM logs WHERE event IS NOT NULL LIMIT 10;
   ```

### ML Model Training

1. **Process Logs to Database**
   ```bash
   python tools/logs_to_duckdb.py
   ```

2. **Train Anomaly Model**
   ```bash
   cd model_service
   python train_detector.py
   ```

3. **Score IP Addresses**
   ```bash
   curl http://localhost:8000/score_ip/192.168.1.1
   ```

### RAG Playbooks

1. **Ingest Playbooks**
   ```bash
   cd rag
   python ingest_doc.py
   ```

2. **Query Security Knowledge**
   ```bash
   curl -X POST http://localhost:8000/assistant \
     -H "Content-Type: application/json" \
     -d '{"question": "WAF bypass techniques"}'
   ```

## Configuration

### Environment Variables

Create a `.env` file for sensitive configuration:

```env
# Hugging Face for RAG (optional)
HUGGINGFACE_API_TOKEN=your_token_here

# Ollama for local LLM (optional)
OLLAMA_URL=http://localhost:11434

# Database paths
DUCKDB_PATH=websec.duckdb
```

### Security Thresholds

Modify thresholds in middleware files:

- `app/bruteforce_mw.py`: MAX_FAIL, WINDOW, LOCK_TIME
- `app/waf_mw.py`: WAF patterns and blocking rules

### Monitoring Setup

Grafana dashboards can be imported from the monitoring directory. Prometheus configuration is in `monitoring/prometheus.yml`.

## Deployment

### Local Development

```bash
# Install dependencies
pip install -r app/requirements.txt

# Run services individually
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Production Deployment

Use the VPS deployment script:

```bash
# Set repository URL
export REPO=https://github.com/your/repo.git

# Run deployment
bash infra/deploy_vps.sh
```

### Docker Deployment

```bash
# Build and run
docker-compose up -d --build

# View logs
docker-compose logs -f
```

## Security Playbooks

The system includes markdown-based security playbooks in `rag/playbooks/`:

- **Brute Force Response**: Detection and mitigation steps
- **WAF Incident Handling**: Post-attack analysis and signature updates

Playbooks are automatically indexed and made available through the RAG assistant.

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines

- Follow PEP 8 style guidelines
- Add tests for new features
- Update documentation for API changes
- Use type hints in Python code

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

- **Issues**: GitHub Issues
- **Documentation**: This README and inline code comments
- **Community**: GitHub Discussions

## Roadmap

- [ ] Multi-tenant support
- [ ] Advanced ML models (LSTM for time-series analysis)
- [ ] Integration with threat intelligence feeds
- [ ] Automated incident response workflows
- [ ] Kubernetes deployment manifests
- [ ] REST API for external integrations

---

**AIsecops** - Making web security intelligent and automated.
