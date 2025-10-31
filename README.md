# 🔐 Quantum-Resilient Cloud Storage

A single-user web application demonstrating **post-quantum cryptography** for secure file storage using CRYSTALS-Kyber KEM (Key Encapsulation Mechanism) and AES-256-GCM encryption.

[![Tests](https://github.com/your-username/Quantum-Resilient-Cloud-Storage/workflows/Tests/badge.svg)](https://github.com/your-username/Quantum-Resilient-Cloud-Storage/actions)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Quick Start](#quick-start)
- [Installation](#installation)
- [Usage](#usage)
- [Security Model](#security-model)
- [API Documentation](#api-documentation)
- [Development](#development)
- [Testing](#testing)
- [Limitations](#limitations)
- [Future Enhancements](#future-enhancements)
- [Contributing](#contributing)
- [License](#license)

---

## 🎯 Overview

This project demonstrates how to protect cloud-stored files against future quantum computer attacks by using **CRYSTALS-Kyber**, a NIST-selected post-quantum cryptographic algorithm. The system combines:

- **Kyber-1024 KEM** for quantum-resistant key encapsulation
- **AES-256-GCM** for fast, authenticated symmetric encryption
- **MinIO** for S3-compatible object storage
- **FastAPI** for a modern REST API
- **Pandas** for simple metadata management

**Use Case**: Protect sensitive files (documents, logs, images) that need to remain secure for decades, even against quantum computers that may exist in the future.

---

## ✨ Features

- 🔒 **Post-Quantum Cryptography**: Uses CRYSTALS-Kyber (NIST PQC standard)
- 🚀 **Fast Hybrid Encryption**: Kyber for keys + AES-GCM for data
- 💾 **S3-Compatible Storage**: MinIO for encrypted object storage
- 🌐 **Web UI**: Simple, intuitive file upload/download interface
- 🔑 **Key Management**: Generate, rotate, and backup Kyber keypairs
- 📊 **Metadata Tracking**: File sizes, hashes, timestamps via Pandas
- 🐳 **Containerized**: Docker Compose for easy deployment
- ✅ **Comprehensive Tests**: Unit, integration, and E2E tests
- 📖 **Full Documentation**: API docs, security notes, demo walkthrough

---

## 🏗 Architecture

```
┌─────────────────┐
│   Web Browser   │
│   (HTML/JS UI)  │
└────────┬────────┘
         │ HTTP
         ▼
┌─────────────────────────────────────────┐
│         FastAPI Application              │
│  ┌────────────────────────────────────┐ │
│  │  Routes: /upload /download /list   │ │
│  └────────────────────────────────────┘ │
│  ┌────────────────────────────────────┐ │
│  │  Crypto: Kyber KEM + AES-256-GCM   │ │
│  └────────────────────────────────────┘ │
└────────┬────────────────────┬───────────┘
         │                    │
         ▼                    ▼
┌─────────────────┐  ┌─────────────────┐
│  MinIO (S3)     │  │  Local Files    │
│  Encrypted      │  │  - metadata.csv │
│  Objects        │  │  - keys/        │
└─────────────────┘  └─────────────────┘
```

### Encryption Flow

**Upload (Encryption):**
1. Generate random AES-256 key
2. Encrypt file with AES-256-GCM → ciphertext
3. Encapsulate AES key with Kyber public key → KEM ciphertext
4. Store encrypted file in MinIO
5. Store KEM ciphertext + nonce in metadata

**Download (Decryption):**
1. Retrieve KEM ciphertext from metadata
2. Decapsulate with Kyber private key → recover AES key
3. Download encrypted file from MinIO
4. Decrypt with AES-256-GCM → original file

---

## 🛠 Tech Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Language** | Python 3.10+ | Application logic |
| **Web Framework** | FastAPI | REST API and UI serving |
| **PQC Library** | liboqs-python | CRYSTALS-Kyber implementation |
| **Symmetric Crypto** | cryptography | AES-256-GCM encryption |
| **Storage** | MinIO | S3-compatible object storage |
| **Metadata** | Pandas | CSV-based metadata management |
| **Package Manager** | uv | Fast Python package installation |
| **Containerization** | Docker & Docker Compose | Deployment orchestration |
| **Testing** | pytest | Unit and integration tests |
| **CI/CD** | GitHub Actions | Automated testing |

---

## 🚀 Quick Start

### Prerequisites

- Docker and Docker Compose
- Git
- 2GB free disk space

### One-Command Demo

```bash
# Clone the repository
git clone https://github.com/your-username/Quantum-Resilient-Cloud-Storage.git
cd Quantum-Resilient-Cloud-Storage

# Start everything
docker-compose up --build -d

# Run the automated demo
chmod +x demo/run_demo.sh
./demo/run_demo.sh
```

**Access the UI**: http://localhost:8000

**MinIO Console**: http://localhost:9001 (login: minioadmin / minioadmin123)

---

## 💿 Installation

### Option 1: Docker (Recommended)

```bash
# Build and start services
docker-compose up --build -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f app
```

### Option 2: Local Development

```bash
# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv pip install -r requirements.txt

# Install liboqs-python
uv pip install liboqs-python

# Start MinIO (in a separate terminal)
docker run -p 9000:9000 -p 9001:9001 \
  -e MINIO_ROOT_USER=minioadmin \
  -e MINIO_ROOT_PASSWORD=minioadmin123 \
  minio/minio server /data --console-address ":9001"

# Run the application
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## 📖 Usage

### Web UI

1. **Open** http://localhost:8000
2. **Generate Keys**: Click "Generate New Keys" in the Key Management section
3. **Upload File**: Drag and drop or click to select a file
4. **View Files**: Scroll to see uploaded files with metadata
5. **Download File**: Click the download button next to any file
6. **Delete File**: Click the delete button (⚠️ permanent)

### API Usage

#### Generate Keys
```bash
curl -X POST http://localhost:8000/api/keys/generate
```

#### Upload File
```bash
curl -X POST http://localhost:8000/api/files/upload \
  -F "file=@/path/to/file.pdf" \
  -F "filename=document.pdf"
```

#### List Files
```bash
curl http://localhost:8000/api/files/list | jq
```

#### Download File
```bash
curl http://localhost:8000/api/files/download/FILE_ID -o downloaded_file.pdf
```

#### Check Key Status
```bash
curl http://localhost:8000/api/keys/status
```

#### Rotate Keys
```bash
curl -X POST http://localhost:8000/api/keys/rotate
```

**Full API documentation**: http://localhost:8000/docs (interactive Swagger UI)

---

## 🔒 Security Model

### Threat Model

#### ✅ Protected Against

- **Quantum Computer Attacks**: Kyber protects key exchange from Shor's algorithm
- **Classical Crypto Attacks**: AES-256 with 256-bit keys
- **Data-at-Rest Compromise**: All files encrypted in MinIO
- **Ciphertext Tampering**: AES-GCM provides authentication

#### ❌ NOT Protected Against

- **Memory Dumps**: Keys exist in RAM during encryption/decryption
- **Side-Channel Attacks**: No constant-time guarantees
- **Physical Access**: Server compromise gives access to private keys
- **Malicious Insiders**: No access control in single-user demo

### Key Management

**Demo Configuration** (Current):
- Keys stored **unencrypted** in `keys/` directory
- Suitable for **local development and testing only**
- **NEVER use this in production**

**Production Recommendations**:
1. Use Hardware Security Module (HSM) or KMS
2. Encrypt private keys with strong passphrases
3. Implement multi-factor authentication
4. Enable audit logging
5. Regular key rotation with re-encryption
6. Secure backup procedures

See `keys/README.md` for detailed recommendations.

### Cryptographic Parameters

| Parameter | Value | Security Level |
|-----------|-------|----------------|
| PQC Algorithm | Kyber-1024 | NIST Level 5 (256-bit) |
| Symmetric Cipher | AES-256-GCM | 256-bit security |
| Hash Function | SHA-256 | 128-bit collision resistance |
| Nonce Size | 96 bits | NIST recommended for GCM |

---

## 📡 API Documentation

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Serve web UI |
| `GET` | `/health` | Health check |
| `GET` | `/api/keys/status` | Check if keys exist |
| `POST` | `/api/keys/generate` | Generate new Kyber keypair |
| `POST` | `/api/keys/rotate` | Rotate to new keypair |
| `POST` | `/api/files/upload` | Upload and encrypt file |
| `GET` | `/api/files/download/{file_id}` | Download and decrypt file |
| `GET` | `/api/files/list` | List all files with metadata |
| `DELETE` | `/api/files/delete/{file_id}` | Delete file |

**Interactive Documentation**: Visit http://localhost:8000/docs for Swagger UI

---

## 🔧 Development

### Project Structure

```
Quantum-Resilient-Cloud-Storage/
├── app/                    # Application code
│   ├── crypto/            # Kyber + AES implementations
│   ├── storage/           # MinIO client
│   ├── metadata/          # Pandas metadata manager
│   ├── routes/            # FastAPI routes
│   ├── static/            # Web UI (HTML/CSS/JS)
│   └── main.py            # FastAPI app
├── tests/                 # Unit and E2E tests
├── demo/                  # Demo files and scripts
├── docs/                  # Documentation
├── keys/                  # Cryptographic keys (generated)
├── data/                  # Metadata CSV (generated)
├── docker-compose.yml     # Service orchestration
├── Dockerfile             # App container
├── pyproject.toml         # Project config (uv)
└── requirements.txt       # Python dependencies
```

### Local Development Setup

```bash
# Clone and enter directory
git clone <repo-url>
cd Quantum-Resilient-Cloud-Storage

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install with uv
uv pip install -r requirements.txt
uv pip install -e .

# Install development tools
uv pip install pytest pytest-cov ruff black isort mypy

# Run in development mode
uvicorn app.main:app --reload
```

### Code Quality

```bash
# Format code
black app/ tests/
isort app/ tests/

# Lint
ruff check app/ tests/

# Type check
mypy app/

# Run all quality checks
black --check app/ && isort --check app/ && ruff check app/
```

---

## 🧪 Testing

### Run All Tests

```bash
# Using Docker
docker exec -it qrcs-app pytest -v

# Local
pytest -v
```

### Test Coverage

```bash
pytest --cov=app --cov-report=html
open htmlcov/index.html
```

### Test Categories

```bash
# Unit tests only
pytest tests/test_crypto.py tests/test_metadata.py -v

# Integration tests
pytest tests/test_e2e.py -v

# Specific test
pytest tests/test_crypto.py::TestKyberKEM::test_generate_keypair -v
```

### Manual Testing

```bash
# Run the demo script
./demo/run_demo.sh

# Follow the demo walkthrough
cat demo/demo_walkthrough.md
```

---

## ⚠️ Limitations

1. **Single-User System**: No authentication or multi-tenancy
2. **Unencrypted Key Storage**: Private keys stored in plaintext (demo only)
3. **No Key Rotation for Existing Files**: Rotation creates new keys but doesn't re-encrypt old files
4. **CSV Metadata**: Not suitable for thousands of files (use SQLite/PostgreSQL for production)
5. **No Secure Key Deletion**: Standard file deletion doesn't guarantee key erasure
6. **No Audit Logging**: Limited logging for security events
7. **HTTP Only**: No TLS/HTTPS (use reverse proxy in production)
8. **File Size Limit**: 200MB default (configurable)

---

## 🚧 Future Enhancements

### Planned Features

- [ ] Multi-user support with JWT authentication
- [ ] SQLite/PostgreSQL metadata backend
- [ ] Key Management Service (KMS) integration
- [ ] Encrypted key storage with passphrase
- [ ] HTTPS/TLS support with Let's Encrypt
- [ ] File deduplication
- [ ] Compression before encryption
- [ ] File versioning
- [ ] Shared file links with expiration
- [ ] Admin dashboard
- [ ] Prometheus metrics
- [ ] S3 backend (AWS/GCS/Azure) support
- [ ] Client-side encryption option

### Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Make your changes
4. Add tests
5. Run tests and linting: `pytest && black . && ruff check .`
6. Commit: `git commit -m 'Add amazing feature'`
7. Push: `git push origin feature/amazing-feature`
8. Open a Pull Request

---

## 📚 Additional Documentation

- **Design Document**: [`docs/design.md`](docs/design.md) - Architecture and implementation details
- **Key Management**: [`keys/README.md`](keys/README.md) - Key backup and security best practices
- **Demo Walkthrough**: [`demo/demo_walkthrough.md`](demo/demo_walkthrough.md) - Step-by-step demo guide
- **Decisions**: [`decisions.md`](decisions.md) - Project decisions and rationale

---

## 🙏 Acknowledgments

- [Open Quantum Safe](https://openquantsafe.org/) for liboqs library
- [NIST PQC Project](https://csrc.nist.gov/projects/post-quantum-cryptography) for standardizing Kyber
- [CRYSTALS-Kyber](https://pq-crystals.org/kyber/) team for the algorithm
- [MinIO](https://min.io/) for S3-compatible storage
- [FastAPI](https://fastapi.tiangolo.com/) for the excellent web framework

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🔗 Links

- **NIST PQC Standards**: https://csrc.nist.gov/projects/post-quantum-cryptography
- **CRYSTALS-Kyber Specification**: https://pq-crystals.org/kyber/
- **liboqs Documentation**: https://github.com/open-quantum-safe/liboqs
- **liboqs-python**: https://github.com/open-quantum-safe/liboqs-python

---

## 📞 Support

For questions, issues, or suggestions:

- **Open an issue**: [GitHub Issues](https://github.com/your-username/Quantum-Resilient-Cloud-Storage/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-username/Quantum-Resilient-Cloud-Storage/discussions)

---

## ⚡ Quick Reference

```bash
# Start system
docker-compose up -d

# Run demo
./demo/run_demo.sh

# Run tests
docker exec -it qrcs-app pytest

# View logs
docker-compose logs -f app

# Stop system
docker-compose down

# Clean everything
docker-compose down -v
rm -rf keys/* data/* minio_data/
```

---

**Built with ❤️ to demonstrate post-quantum cryptography for secure cloud storage**

**⚠️ DEMO SYSTEM - Not for production use without proper security hardening**


