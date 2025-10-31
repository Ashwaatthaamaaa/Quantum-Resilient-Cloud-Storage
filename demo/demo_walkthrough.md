# Quantum-Resilient Cloud Storage - Demo Walkthrough

This guide walks you through a complete demonstration of the Quantum-Resilient Cloud Storage system.

## Prerequisites

- Docker and Docker Compose installed
- Terminal/command line access
- Web browser

## Quick Start

### Option 1: Automated Demo Script

```bash
# Make the demo script executable
chmod +x demo/run_demo.sh

# Run the demo
./demo/run_demo.sh
```

The automated script will:
1. Check if services are running
2. Generate Kyber keypair (if needed)
3. Upload all sample files
4. List uploaded files
5. Download and verify a file
6. Show storage statistics

### Option 2: Manual Demo

Follow the steps below for a hands-on demonstration.

---

## Step-by-Step Manual Demo

### 1. Start the Services

```bash
# Start MinIO and the application
docker-compose up --build -d

# Check that services are running
docker-compose ps
```

Expected output:
```
NAME            STATE      PORTS
qrcs-app        Up         0.0.0.0:8000->8000/tcp
qrcs-minio      Up         0.0.0.0:9000->9000/tcp, 0.0.0.0:9001->9001/tcp
```

### 2. Access the Web UI

Open your browser and navigate to:
- **Application UI**: http://localhost:8000
- **MinIO Console**: http://localhost:9001 (login: minioadmin / minioadmin123)

### 3. Generate Kyber Keypair

**Via Web UI:**
1. Look at the "Key Management" section
2. Click "Generate New Keys"
3. Wait for confirmation (usually < 1 second)
4. Key status should show "✅ Keys Ready"

**Via API:**
```bash
curl -X POST http://localhost:8000/api/keys/generate | python3 -m json.tool
```

Expected response:
```json
{
  "status": "success",
  "public_key_id": "kyber_20251014_123456",
  "variant": "Kyber1024",
  "message": "Keypair generated successfully"
}
```

### 4. Upload Files

**Via Web UI:**
1. Click the upload area or drag and drop a file
2. Select any file (text, CSV, image, etc.)
3. Watch the progress bar
4. See confirmation with file ID and sizes

**Via API:**
```bash
# Upload a text file
curl -X POST http://localhost:8000/api/files/upload \
  -F "file=@demo/sample_files/logs/confidential_document.txt" \
  -F "filename=confidential_document.txt" \
  | python3 -m json.tool
```

Expected response:
```json
{
  "status": "success",
  "file_id": "123e4567-e89b-12d3-a456-426614174000",
  "original_filename": "confidential_document.txt",
  "size_original": 2345,
  "size_encrypted": 2377,
  "file_hash_sha256": "abc123...",
  "message": "File uploaded and encrypted successfully"
}
```

### 5. List Uploaded Files

**Via Web UI:**
- Scroll to "Uploaded Files" section
- See list of all files with metadata
- View total files and total size statistics

**Via API:**
```bash
curl http://localhost:8000/api/files/list | python3 -m json.tool
```

### 6. Download and Decrypt Files

**Via Web UI:**
1. Find your file in the list
2. Click "⬇️ Download" button
3. File is automatically decrypted and downloaded

**Via API:**
```bash
# Download file (replace FILE_ID with actual ID)
curl http://localhost:8000/api/files/download/FILE_ID \
  -o downloaded_file.txt

# Verify content
cat downloaded_file.txt
```

### 7. Verify Encryption in MinIO

**Via MinIO Console:**
1. Go to http://localhost:9001
2. Login with minioadmin / minioadmin123
3. Navigate to "Buckets" → "encrypted-files"
4. View the encrypted objects (they will have `.enc` extension)
5. Try to preview one - you'll see it's encrypted gibberish!

**Via API:**
```bash
# Using MinIO client (if installed)
mc alias set local http://localhost:9000 minioadmin minioadmin123
mc ls local/encrypted-files
```

### 8. Test Key Rotation

**Warning:** This creates new keys. Existing files will need old keys to decrypt.

```bash
curl -X POST http://localhost:8000/api/keys/rotate | python3 -m json.tool
```

Old keys are automatically backed up with timestamp suffix.

---

## Understanding the Crypto Flow

### Upload (Encryption)

```
Original File
    ↓
Generate random AES-256 key
    ↓
Encrypt file with AES-256-GCM → Encrypted File
    ↓
Encapsulate AES key with Kyber Public Key → KEM Ciphertext
    ↓
Store Encrypted File in MinIO
    ↓
Store KEM Ciphertext + Nonce in Metadata (CSV)
```

### Download (Decryption)

```
Retrieve KEM Ciphertext from Metadata
    ↓
Decapsulate with Kyber Private Key → Recover AES Key
    ↓
Download Encrypted File from MinIO
    ↓
Decrypt with AES-256-GCM → Original File
    ↓
Verify SHA-256 Hash
    ↓
Return to User
```

---

## Verification Tests

### Test 1: File Integrity

```bash
# Upload a file
echo "Test content for verification" > /tmp/test.txt
FILE_ID=$(curl -s -X POST http://localhost:8000/api/files/upload \
  -F "file=@/tmp/test.txt" \
  | grep -o '"file_id":"[^"]*"' | cut -d'"' -f4)

# Download it
curl -s http://localhost:8000/api/files/download/$FILE_ID -o /tmp/test_downloaded.txt

# Compare
diff /tmp/test.txt /tmp/test_downloaded.txt
echo "If no output above, files match perfectly!"
```

### Test 2: Encryption Verification

```bash
# Verify files are actually encrypted in MinIO
docker exec -it qrcs-minio sh -c "cat /data/encrypted-files/*.enc | head -c 100"
# You should see binary/encrypted data, not plaintext
```

### Test 3: Key Dependency

```bash
# This demonstrates that without the private key, decryption is impossible

# 1. Upload a file
FILE_ID=$(curl -s -X POST http://localhost:8000/api/files/upload \
  -F "file=@demo/sample_files/logs/access.log" \
  | grep -o '"file_id":"[^"]*"' | cut -d'"' -f4)

# 2. Backup and remove private key
cp keys/kyber.priv keys/kyber.priv.backup
rm keys/kyber.priv

# 3. Try to download - should fail
curl http://localhost:8000/api/files/download/$FILE_ID
# Expected: Error message

# 4. Restore key
mv keys/kyber.priv.backup keys/kyber.priv

# 5. Try again - should succeed
curl http://localhost:8000/api/files/download/$FILE_ID -o /tmp/recovered.log
echo "File recovered successfully!"
```

---

## Troubleshooting

### Services won't start

```bash
# Check logs
docker-compose logs app
docker-compose logs minio

# Restart services
docker-compose down
docker-compose up --build
```

### "liboqs-python not available" error

```bash
# Rebuild with liboqs from source
docker-compose down
docker-compose build --no-cache app
docker-compose up -d
```

### MinIO connection refused

```bash
# Wait for MinIO to be ready
docker-compose logs minio | grep "API:"

# Test MinIO directly
curl http://localhost:9000/minio/health/live
```

### Can't generate keys

Check that liboqs is installed:
```bash
docker exec -it qrcs-app python3 -c "import oqs; print('OQS available')"
```

---

## Performance Benchmarks

Run these to test performance on your system:

```bash
# Small file (1 KB)
dd if=/dev/urandom of=/tmp/test_1kb.bin bs=1024 count=1
time curl -X POST http://localhost:8000/api/files/upload -F "file=@/tmp/test_1kb.bin"

# Medium file (1 MB)
dd if=/dev/urandom of=/tmp/test_1mb.bin bs=1024 count=1024
time curl -X POST http://localhost:8000/api/files/upload -F "file=@/tmp/test_1mb.bin"

# Large file (10 MB)
dd if=/dev/urandom of=/tmp/test_10mb.bin bs=1024 count=10240
time curl -X POST http://localhost:8000/api/files/upload -F "file=@/tmp/test_10mb.bin"
```

---

## Next Steps

After completing the demo:

1. **Explore the code**: Check out `app/crypto/` for the cryptographic implementations
2. **Run tests**: `docker exec -it qrcs-app pytest -v`
3. **Review security**: Read `keys/README.md` for production recommendations
4. **Experiment**: Try uploading different file types, rotating keys, etc.

---

## Demo Cleanup

When you're done:

```bash
# Stop services
docker-compose down

# Remove all data (optional)
docker-compose down -v
rm -rf keys/*.pub keys/*.priv data/metadata.csv

# Remove test files
rm -f /tmp/test*.txt /tmp/test*.bin
```

---

## Questions & Issues

- Review the main README.md for architecture details
- Check `docs/design.md` for implementation specifics
- See `keys/README.md` for key management best practices

**Enjoy exploring post-quantum cryptography!** 🔐


