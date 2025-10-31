# Quantum-Resilient Cloud Storage - Design Document

## 1. Project Overview

A single-user web application that demonstrates post-quantum cryptography (PQC) for secure file storage using:
- **CRYSTALS-Kyber** (PQC KEM) for key encapsulation
- **AES-256-GCM** for symmetric encryption
- **MinIO** for S3-compatible object storage
- **FastAPI** for backend API
- **Pandas** for metadata management

## 2. Architecture Diagram (Textual)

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
│  │  Routes:                           │ │
│  │  - POST /generate-keys             │ │
│  │  - POST /upload                    │ │
│  │  - GET  /download/{file_id}        │ │
│  │  - GET  /list                      │ │
│  │  - POST /rotate-keys               │ │
│  └────────────────────────────────────┘ │
│  ┌────────────────────────────────────┐ │
│  │  Crypto Module:                    │ │
│  │  - Kyber KEM (liboqs/oqs-python)   │ │
│  │  - AES-GCM (cryptography)          │ │
│  └────────────────────────────────────┘ │
│  ┌────────────────────────────────────┐ │
│  │  Storage Module:                   │ │
│  │  - MinIO SDK client                │ │
│  └────────────────────────────────────┘ │
│  ┌────────────────────────────────────┐ │
│  │  Metadata Module:                  │ │
│  │  - Pandas DataFrame → CSV          │ │
│  └────────────────────────────────────┘ │
└────────┬────────────────────┬───────────┘
         │                    │
         ▼                    ▼
┌─────────────────┐  ┌─────────────────┐
│  MinIO Service  │  │  Local Files    │
│  (S3-compatible)│  │  - metadata.csv │
│  - Bucket:      │  │  - keys/        │
│    encrypted-   │  │    - kyber.pub  │
│    files        │  │    - kyber.priv │
└─────────────────┘  └─────────────────┘
```

## 3. Folder Structure

```
Quantum-Resilient-Cloud-Storage/
├── README.md                   # Main documentation
├── decisions.md                # User decisions record
├── docker-compose.yml          # MinIO + App orchestration
├── .github/
│   └── workflows/
│       └── tests.yml           # GitHub Actions CI
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application entry
│   ├── config.py               # Configuration settings
│   ├── crypto/
│   │   ├── __init__.py
│   │   ├── kyber.py            # Kyber KEM wrapper
│   │   └── encryption.py       # AES-GCM encryption
│   ├── storage/
│   │   ├── __init__.py
│   │   └── minio_client.py     # MinIO operations
│   ├── metadata/
│   │   ├── __init__.py
│   │   └── manager.py          # Pandas metadata management
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── keys.py             # Key generation/rotation
│   │   ├── files.py            # Upload/download/list
│   │   └── ui.py               # UI serving
│   └── static/
│       ├── index.html          # Web UI
│       ├── styles.css          # Minimal styling
│       └── app.js              # Client-side logic
├── tests/
│   ├── __init__.py
│   ├── test_crypto.py          # Crypto module tests
│   ├── test_storage.py         # Storage tests
│   ├── test_metadata.py        # Metadata tests
│   └── test_e2e.py             # End-to-end tests
├── demo/
│   ├── run_demo.sh             # Automated demo script
│   ├── sample_files/
│   │   ├── logs/               # Sample CSV/text files
│   │   └── images/             # Sample images
│   └── demo_walkthrough.md     # Step-by-step guide
├── keys/                       # Generated at runtime
│   ├── .gitkeep
│   └── README.md               # Key backup instructions
├── data/                       # Metadata persistence
│   ├── .gitkeep
│   └── metadata.csv            # Generated at runtime
├── docs/
│   ├── design.md               # This file
│   └── architecture.md         # Detailed architecture notes
├── Dockerfile                  # App container
├── requirements.txt            # Python dependencies
└── .gitignore
```

## 4. API Specification

### 4.1 POST /generate-keys
**Purpose:** Generate a new Kyber keypair

**Request:**
```json
{}
```

**Response:**
```json
{
  "status": "success",
  "public_key_id": "kyber_20251014_123456",
  "message": "Keypair generated successfully"
}
```

**Flow:**
1. Generate Kyber-1024 keypair using liboqs
2. Save public key to `keys/kyber.pub`
3. Save private key to `keys/kyber.priv`
4. Return public key identifier

---

### 4.2 POST /upload
**Purpose:** Upload and encrypt a file

**Request:** `multipart/form-data`
- `file`: Binary file data
- `filename`: (optional) Original filename

**Response:**
```json
{
  "status": "success",
  "file_id": "uuid-generated-id",
  "original_filename": "document.pdf",
  "size_original": 1024000,
  "size_encrypted": 1024256,
  "timestamp": "2025-10-14T12:34:56Z"
}
```

**Flow:**
1. Validate file size (max 200MB configurable)
2. Generate random AES-256 key
3. Encrypt file with AES-256-GCM
4. Encapsulate AES key with Kyber public key → get KEM ciphertext
5. Upload encrypted file to MinIO bucket
6. Store metadata row: `{file_id, filename, minio_key, size_orig, size_enc, timestamp, kem_ciphertext_path}`
7. Persist metadata to CSV
8. Return response

---

### 4.3 GET /download/{file_id}
**Purpose:** Download and decrypt a file

**Request:** Path parameter `file_id`

**Response:** Binary file stream (decrypted)

**Headers:**
- `Content-Disposition: attachment; filename="original_filename.ext"`

**Flow:**
1. Lookup file_id in metadata CSV
2. Retrieve KEM ciphertext from metadata
3. Decapsulate using Kyber private key → recover AES key
4. Download encrypted file from MinIO
5. Decrypt with AES-256-GCM
6. Stream decrypted file to client

---

### 4.4 GET /list
**Purpose:** List all uploaded files

**Request:** None

**Response:**
```json
{
  "files": [
    {
      "file_id": "uuid-1",
      "filename": "document.pdf",
      "size_original": 1024000,
      "size_encrypted": 1024256,
      "upload_timestamp": "2025-10-14T12:34:56Z"
    }
  ],
  "total_files": 1,
  "total_bytes": 1024000
}
```

**Flow:**
1. Load metadata CSV into Pandas DataFrame
2. Convert to JSON
3. Return summary statistics

---

### 4.5 POST /rotate-keys
**Purpose:** Rotate Kyber keypair (simple version)

**Request:**
```json
{}
```

**Response:**
```json
{
  "status": "success",
  "old_public_key_id": "kyber_20251014_123456",
  "new_public_key_id": "kyber_20251014_130000",
  "message": "Keys rotated. Note: Existing files remain encrypted with old keys."
}
```

**Flow:**
1. Backup old keypair to `keys/kyber_old_<timestamp>.{pub,priv}`
2. Generate new Kyber keypair
3. Save as current `kyber.{pub,priv}`
4. Log rotation event
5. **Note:** Does NOT re-encrypt existing files (document limitation)

---

### 4.6 GET /
**Purpose:** Serve web UI

**Response:** HTML page with upload/download interface

---

## 5. Cryptographic Flow

### 5.1 Upload & Encryption
```
1. User uploads file
   ↓
2. Server generates random AES-256 key (32 bytes)
   ↓
3. Server encrypts file:
   AES-256-GCM(file_data, aes_key) → encrypted_file + auth_tag
   ↓
4. Server encapsulates AES key with Kyber:
   Kyber.Encapsulate(public_key) → (kem_ciphertext, shared_secret)
   AES key is encrypted: kem_ciphertext
   ↓
5. Store encrypted_file in MinIO
   ↓
6. Store kem_ciphertext in metadata CSV (or separate file)
   ↓
7. AES key is discarded (ephemeral)
```

### 5.2 Download & Decryption
```
1. User requests file_id
   ↓
2. Server retrieves kem_ciphertext from metadata
   ↓
3. Server decapsulates using Kyber private key:
   Kyber.Decapsulate(kem_ciphertext, private_key) → shared_secret (AES key)
   ↓
4. Server downloads encrypted_file from MinIO
   ↓
5. Server decrypts file:
   AES-256-GCM.Decrypt(encrypted_file, aes_key, auth_tag) → original_file
   ↓
6. Return original_file to user
```

### 5.3 Security Properties
- **Quantum-resistant:** Kyber KEM protects AES key against quantum attacks
- **Authenticated encryption:** AES-GCM ensures integrity and authenticity
- **Ephemeral symmetric keys:** Each file has unique AES key
- **No plaintext key storage:** Only KEM ciphertext is stored

---

## 6. Docker Compose Plan

### Services

**1. MinIO Service**
- Image: `minio/minio:latest`
- Ports: `9000` (API), `9001` (Console)
- Environment:
  - `MINIO_ROOT_USER=minioadmin`
  - `MINIO_ROOT_PASSWORD=minioadmin123`
- Volumes: `minio_data:/data`
- Health check: `curl http://localhost:9000/minio/health/live`

**2. App Service**
- Build: `./Dockerfile`
- Ports: `8000` (FastAPI)
- Depends on: `minio`
- Environment:
  - `MINIO_ENDPOINT=minio:9000`
  - `MINIO_ACCESS_KEY=minioadmin`
  - `MINIO_SECRET_KEY=minioadmin123`
  - `MINIO_BUCKET=encrypted-files`
- Volumes:
  - `./keys:/app/keys`
  - `./data:/app/data`

### Volumes
- `minio_data`: Persistent MinIO storage

### Networks
- Default bridge network for service communication

---

## 7. Metadata Schema (CSV)

File: `data/metadata.csv`

| Column              | Type     | Description                          |
|---------------------|----------|--------------------------------------|
| file_id             | string   | UUID v4                              |
| original_filename   | string   | User-provided filename               |
| minio_object_key    | string   | MinIO object key                     |
| size_original       | int      | Original file size (bytes)           |
| size_encrypted      | int      | Encrypted file size (bytes)          |
| upload_timestamp    | datetime | ISO 8601 format                      |
| kem_ciphertext_b64  | string   | Base64-encoded KEM ciphertext        |
| file_hash_sha256    | string   | SHA256 hash of original (optional)   |

---

## 8. Technology Stack Details

### 8.1 Python Dependencies
```
fastapi>=0.104.0
uvicorn[standard]>=0.24.0
python-multipart>=0.0.6
pandas>=2.1.0
minio>=7.2.0
cryptography>=41.0.0
liboqs-python>=0.8.0  # or python-oqs
pydantic>=2.4.0
pytest>=7.4.0
httpx>=0.25.0  # for testing
```

### 8.2 Kyber Implementation
- **Primary:** `liboqs-python` (oqs-python bindings)
- **Fallback 1:** `pqcrypto` package
- **Fallback 2:** Subprocess calls to liboqs CLI (if installed)
- **Algorithm:** Kyber-1024 (NIST Level 5 security)

### 8.3 AES-GCM Implementation
- Library: `cryptography` (Fernet or AES-GCM primitives)
- Key size: 256 bits
- Authentication: GCM mode provides built-in auth tag

---

## 9. Testing Strategy

### 9.1 Unit Tests
- `test_crypto.py`: Kyber keygen, encapsulation, decapsulation, AES encryption
- `test_storage.py`: MinIO upload/download operations
- `test_metadata.py`: Pandas CSV operations, data integrity

### 9.2 Integration Tests
- `test_e2e.py`: Full upload → download → verify cycle

### 9.3 Test Data
- Small text file (< 1KB)
- CSV log file (~100KB)
- Image file (JPEG, ~500KB)

### 9.4 CI/CD
- GitHub Actions workflow triggers on push/PR
- Runs pytest with coverage report
- Tests MinIO via Docker service container

---

## 10. Security Considerations

### 10.1 Threat Model
- **Protected against:** Quantum computer attacks on key exchange
- **Protected against:** Data at rest compromise (encrypted storage)
- **NOT protected against:** Memory dumps during operation, side-channel attacks

### 10.2 Key Management
- Private keys stored unencrypted in `/keys/` (demo only)
- **Production warning:** Use HSM or KMS for production
- Backup instructions provided in `keys/README.md`

### 10.3 Limitations (to document)
- Single-user system (no authentication/authorization)
- No key rotation for existing files (would require re-encryption)
- No secure key deletion (OS-dependent)
- No audit logging (basic logs only)

---

## 11. Performance Estimates

| Operation          | Expected Time | Notes                          |
|--------------------|---------------|--------------------------------|
| Keygen             | < 1s          | Kyber-1024 keygen              |
| Upload (1MB)       | < 2s          | Encrypt + upload               |
| Download (1MB)     | < 2s          | Download + decrypt             |
| List (100 files)   | < 100ms       | CSV read + JSON serialize      |

---

## 12. Future Enhancements (Out of Scope)

1. **Multi-user support:** Add authentication (OAuth2, JWT)
2. **SQLite metadata:** Enable complex queries
3. **Key Management Service:** Encrypted key storage with passphrase or HSM
4. **HTTPS/TLS:** Self-signed certs for local HTTPS
5. **File versioning:** Track multiple versions of same file
6. **Deduplication:** Avoid storing identical files
7. **Compression:** Pre-encryption compression
8. **Sharing:** Generate time-limited download links

---

## 13. Open Questions / Clarifications Needed

None at this time. All pre-implementation questions have been answered.

---

## 14. Implementation Phases

### Phase 1: Foundation
- Docker Compose setup (MinIO + placeholder app)
- Project structure scaffolding
- Crypto module with Kyber + AES

### Phase 2: Core API
- FastAPI routes: generate-keys, upload, download, list
- MinIO integration
- Pandas metadata management

### Phase 3: UI
- Minimal HTML/CSS/JS interface
- File upload with progress
- File list and download

### Phase 4: Testing & Demo
- Unit tests
- E2E demo script
- Sample files

### Phase 5: Documentation & CI
- README with setup instructions
- GitHub Actions workflow
- Code cleanup and final review

---

## Approval Required

Please review this design document and confirm:
1. Architecture meets requirements
2. API endpoints are complete
3. Crypto flow is correct
4. Any changes or additions needed

Once approved, implementation will begin following this design.



