#!/bin/bash
# Quantum-Resilient Cloud Storage - Automated Demo Script

set -e  # Exit on error

echo "========================================"
echo "Quantum-Resilient Cloud Storage - Demo"
echo "========================================"
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Base URL
API_URL="http://localhost:8000"

# Function to print colored messages
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if services are running
check_services() {
    print_info "Checking if services are running..."
    
    if ! curl -s "${API_URL}/health" > /dev/null 2>&1; then
        print_error "API service not reachable at ${API_URL}"
        print_info "Please run: docker-compose up -d"
        exit 1
    fi
    
    print_success "Services are running"
    echo ""
}

# Step 1: Check key status
check_keys() {
    print_info "Step 1: Checking key status..."
    
    response=$(curl -s "${API_URL}/api/keys/status")
    keys_ready=$(echo "$response" | grep -o '"keys_ready":[^,}]*' | cut -d':' -f2 | tr -d ' ')
    
    if [ "$keys_ready" = "true" ]; then
        print_success "Keys already exist"
    else
        print_warning "Keys not found, will generate new ones"
    fi
    echo ""
}

# Step 2: Generate keys
generate_keys() {
    print_info "Step 2: Generating Kyber keypair..."
    
    response=$(curl -s -X POST "${API_URL}/api/keys/generate")
    status=$(echo "$response" | grep -o '"status":"[^"]*"' | cut -d'"' -f4)
    
    if [ "$status" = "success" ]; then
        public_key_id=$(echo "$response" | grep -o '"public_key_id":"[^"]*"' | cut -d'"' -f4)
        print_success "Keypair generated: $public_key_id"
    else
        print_error "Key generation failed"
        echo "$response"
        exit 1
    fi
    echo ""
}

# Step 3: Upload sample files
upload_files() {
    print_info "Step 3: Uploading sample files..."
    
    # Find sample files
    if [ -d "demo/sample_files" ]; then
        SAMPLE_DIR="demo/sample_files"
    elif [ -d "sample_files" ]; then
        SAMPLE_DIR="sample_files"
    else
        print_warning "Sample files directory not found, skipping uploads"
        return
    fi
    
    file_ids=()
    
    # Upload text files
    for file in "$SAMPLE_DIR"/logs/*.{txt,log,csv}; do
        if [ -f "$file" ]; then
            filename=$(basename "$file")
            print_info "  Uploading: $filename"
            
            response=$(curl -s -X POST "${API_URL}/api/files/upload" \
                -F "file=@${file}" \
                -F "filename=${filename}")
            
            status=$(echo "$response" | grep -o '"status":"[^"]*"' | cut -d'"' -f4)
            if [ "$status" = "success" ]; then
                file_id=$(echo "$response" | grep -o '"file_id":"[^"]*"' | cut -d'"' -f4)
                file_ids+=("$file_id")
                print_success "    Uploaded: $file_id"
            else
                print_error "    Upload failed: $filename"
            fi
        fi
    done
    
    # Upload images
    for file in "$SAMPLE_DIR"/images/*.{svg,png,jpg}; do
        if [ -f "$file" ]; then
            filename=$(basename "$file")
            print_info "  Uploading: $filename"
            
            response=$(curl -s -X POST "${API_URL}/api/files/upload" \
                -F "file=@${file}" \
                -F "filename=${filename}")
            
            status=$(echo "$response" | grep -o '"status":"[^"]*"' | cut -d'"' -f4)
            if [ "$status" = "success" ]; then
                file_id=$(echo "$response" | grep -o '"file_id":"[^"]*"' | cut -d'"' -f4)
                file_ids+=("$file_id")
                print_success "    Uploaded: $file_id"
            else
                print_error "    Upload failed: $filename"
            fi
        fi
    done
    
    print_success "Uploaded ${#file_ids[@]} files"
    echo ""
    
    # Store first file ID for download test
    if [ ${#file_ids[@]} -gt 0 ]; then
        FIRST_FILE_ID="${file_ids[0]}"
    fi
}

# Step 4: List files
list_files() {
    print_info "Step 4: Listing uploaded files..."
    
    response=$(curl -s "${API_URL}/api/files/list")
    
    # Parse and display
    echo "$response" | python3 -m json.tool 2>/dev/null || echo "$response"
    echo ""
}

# Step 5: Download and verify a file
download_file() {
    if [ -z "$FIRST_FILE_ID" ]; then
        print_warning "No file ID available for download test"
        return
    fi
    
    print_info "Step 5: Downloading and verifying file..."
    print_info "  File ID: $FIRST_FILE_ID"
    
    # Download file
    output_file="/tmp/qrcs_download_test_${FIRST_FILE_ID}.bin"
    http_code=$(curl -s -o "$output_file" -w "%{http_code}" \
        "${API_URL}/api/files/download/${FIRST_FILE_ID}")
    
    if [ "$http_code" = "200" ]; then
        file_size=$(wc -c < "$output_file")
        print_success "  Downloaded successfully: $file_size bytes"
        
        # Show first few bytes/lines
        if file "$output_file" | grep -q "text"; then
            print_info "  Content preview:"
            head -n 5 "$output_file" | sed 's/^/    /'
        fi
        
        # Cleanup
        rm -f "$output_file"
    else
        print_error "  Download failed: HTTP $http_code"
    fi
    echo ""
}

# Step 6: Show statistics
show_statistics() {
    print_info "Step 6: Storage statistics..."
    
    response=$(curl -s "${API_URL}/api/files/list")
    
    total_files=$(echo "$response" | grep -o '"total_files":[0-9]*' | cut -d':' -f2)
    total_bytes=$(echo "$response" | grep -o '"total_bytes_original":[0-9]*' | cut -d':' -f2)
    
    print_success "Total files: $total_files"
    print_success "Total size: $total_bytes bytes"
    echo ""
}

# Main execution
main() {
    check_services
    check_keys
    
    # Ask if user wants to generate new keys
    read -p "Generate new Kyber keypair? (y/n, default: n): " generate_new
    if [ "$generate_new" = "y" ] || [ "$generate_new" = "Y" ]; then
        generate_keys
    else
        print_info "Skipping key generation"
        echo ""
    fi
    
    upload_files
    list_files
    download_file
    show_statistics
    
    echo "========================================"
    print_success "Demo completed successfully!"
    echo "========================================"
    echo ""
    print_info "To access the web UI, visit: ${API_URL}"
    print_info "To view MinIO console, visit: http://localhost:9001"
    print_info "  (Login: minioadmin / minioadmin123)"
    echo ""
}

# Run main function
main


