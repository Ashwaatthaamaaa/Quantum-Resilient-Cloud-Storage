// Quantum-Resilient Cloud Storage - Client-side JavaScript

const API_BASE = '/api';

// DOM Elements
let fileInput;
let uploadArea;
let progressContainer;
let progressFill;
let progressText;
let uploadAlert;
let keyStatus;
let keyAlert;
let fileList;
let generateKeysBtn;
let rotateKeysBtn;
let refreshListBtn;

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    initializeElements();
    setupEventListeners();
    checkKeyStatus();
    loadFileList();
});

function initializeElements() {
    fileInput = document.getElementById('file-input');
    uploadArea = document.getElementById('upload-area');
    progressContainer = document.getElementById('progress-container');
    progressFill = document.getElementById('progress-fill');
    progressText = document.getElementById('progress-text');
    uploadAlert = document.getElementById('upload-alert');
    keyStatus = document.getElementById('key-status');
    keyAlert = document.getElementById('key-alert');
    fileList = document.getElementById('file-list');
    generateKeysBtn = document.getElementById('generate-keys-btn');
    rotateKeysBtn = document.getElementById('rotate-keys-btn');
    refreshListBtn = document.getElementById('refresh-list-btn');
}

function setupEventListeners() {
    // Upload area click
    uploadArea.addEventListener('click', () => {
        fileInput.click();
    });
    
    // File input change
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileUpload(e.target.files[0]);
        }
    });
    
    // Drag and drop
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });
    
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });
    
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        if (e.dataTransfer.files.length > 0) {
            handleFileUpload(e.dataTransfer.files[0]);
        }
    });
    
    // Key management buttons
    generateKeysBtn.addEventListener('click', generateKeys);
    rotateKeysBtn.addEventListener('click', rotateKeys);
    
    // Refresh list button
    refreshListBtn.addEventListener('click', loadFileList);
}

// Key Management Functions
async function checkKeyStatus() {
    try {
        const response = await fetch(`${API_BASE}/keys/status`);
        const data = await response.json();
        
        displayKeyStatus(data);
    } catch (error) {
        console.error('Failed to check key status:', error);
        showAlert(keyAlert, 'Failed to check key status', 'error');
    }
}

function displayKeyStatus(data) {
    if (data.keys_ready) {
        keyStatus.className = 'key-status ready';
        keyStatus.innerHTML = `
            <p>✅ Keys Ready</p>
            <p>Public Key: ${data.public_key_size} bytes</p>
            <p>Private Key: ${data.private_key_size} bytes</p>
            <p>Variant: ${data.variant}</p>
            <p>LibOQS Available: ${data.liboqs_available ? 'Yes' : 'No'}</p>
        `;
    } else {
        keyStatus.className = 'key-status not-ready';
        keyStatus.innerHTML = `
            <p>⚠️ Keys Not Found</p>
            <p>Please generate keys before uploading files</p>
            <p>LibOQS Available: ${data.liboqs_available ? 'Yes' : 'No ⚠️'}</p>
        `;
        
        if (!data.liboqs_available) {
            showAlert(keyAlert, '⚠️ liboqs-python not installed! Please install with: uv pip install liboqs-python', 'error');
        }
    }
}

async function generateKeys() {
    generateKeysBtn.disabled = true;
    generateKeysBtn.textContent = 'Generating...';
    
    try {
        const response = await fetch(`${API_BASE}/keys/generate`, {
            method: 'POST'
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showAlert(keyAlert, `✅ ${data.message} (ID: ${data.public_key_id})`, 'success');
            await checkKeyStatus();
        } else {
            showAlert(keyAlert, `❌ Error: ${data.detail}`, 'error');
        }
    } catch (error) {
        console.error('Key generation failed:', error);
        showAlert(keyAlert, '❌ Key generation failed. Check console for details.', 'error');
    } finally {
        generateKeysBtn.disabled = false;
        generateKeysBtn.textContent = 'Generate New Keys';
    }
}

async function rotateKeys() {
    if (!confirm('Are you sure you want to rotate keys? Existing files will require the old private key for decryption.')) {
        return;
    }
    
    rotateKeysBtn.disabled = true;
    rotateKeysBtn.textContent = 'Rotating...';
    
    try {
        const response = await fetch(`${API_BASE}/keys/rotate`, {
            method: 'POST'
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showAlert(keyAlert, `✅ ${data.message}\n⚠️ ${data.warning}`, 'info');
            await checkKeyStatus();
        } else {
            showAlert(keyAlert, `❌ Error: ${data.detail}`, 'error');
        }
    } catch (error) {
        console.error('Key rotation failed:', error);
        showAlert(keyAlert, '❌ Key rotation failed. Check console for details.', 'error');
    } finally {
        rotateKeysBtn.disabled = false;
        rotateKeysBtn.textContent = 'Rotate Keys';
    }
}

// File Upload Functions
async function handleFileUpload(file) {
    // Validate file size (200 MB)
    const maxSize = 200 * 1024 * 1024;
    if (file.size > maxSize) {
        showAlert(uploadAlert, '❌ File too large. Maximum size is 200 MB.', 'error');
        return;
    }
    
    // Show progress
    progressContainer.style.display = 'block';
    uploadAlert.style.display = 'none';
    setProgress(0, 'Preparing upload...');
    
    try {
        // Create form data
        const formData = new FormData();
        formData.append('file', file);
        formData.append('filename', file.name);
        
        setProgress(25, 'Encrypting with Kyber + AES-GCM...');
        
        // Upload file
        const response = await fetch(`${API_BASE}/files/upload`, {
            method: 'POST',
            body: formData
        });
        
        setProgress(75, 'Storing encrypted file...');
        
        const data = await response.json();
        
        if (response.ok) {
            setProgress(100, 'Upload complete!');
            showAlert(uploadAlert, `✅ File uploaded successfully!\nFile ID: ${data.file_id}\nOriginal: ${formatBytes(data.size_original)}\nEncrypted: ${formatBytes(data.size_encrypted)}`, 'success');
            
            // Reload file list
            await loadFileList();
            
            // Reset file input
            fileInput.value = '';
        } else {
            showAlert(uploadAlert, `❌ Upload failed: ${data.detail}`, 'error');
        }
    } catch (error) {
        console.error('Upload failed:', error);
        showAlert(uploadAlert, '❌ Upload failed. Check console for details.', 'error');
    } finally {
        setTimeout(() => {
            progressContainer.style.display = 'none';
            setProgress(0, '');
        }, 2000);
    }
}

function setProgress(percent, text) {
    progressFill.style.width = `${percent}%`;
    progressText.textContent = text;
}

// File List Functions
async function loadFileList() {
    try {
        const response = await fetch(`${API_BASE}/files/list`);
        const data = await response.json();
        
        if (response.ok) {
            displayFileList(data.files);
            displayStats(data.statistics);
        } else {
            console.error('Failed to load file list:', data);
        }
    } catch (error) {
        console.error('Failed to load file list:', error);
    }
}

function displayFileList(files) {
    if (files.length === 0) {
        fileList.innerHTML = '<p class="empty-state">No files uploaded yet</p>';
        return;
    }
    
    fileList.innerHTML = files.map(file => `
        <div class="file-item">
            <div class="file-info">
                <div class="file-name">${escapeHtml(file.original_filename)}</div>
                <div class="file-meta">
                    Size: ${formatBytes(file.size_original)} 
                    (Encrypted: ${formatBytes(file.size_encrypted)}) | 
                    Uploaded: ${formatDate(file.upload_timestamp)} |
                    Hash: ${file.file_hash_sha256.substring(0, 16)}...
                </div>
            </div>
            <div class="file-actions">
                <button class="btn btn-download" onclick="downloadFile('${file.file_id}', '${escapeHtml(file.original_filename)}')">
                    ⬇️ Download
                </button>
                <button class="btn btn-danger" onclick="deleteFile('${file.file_id}')">
                    🗑️ Delete
                </button>
            </div>
        </div>
    `).join('');
}

function displayStats(stats) {
    document.getElementById('total-files').textContent = stats.total_files;
    document.getElementById('total-size').textContent = formatBytes(stats.total_bytes_original);
}

async function downloadFile(fileId, filename) {
    try {
        const response = await fetch(`${API_BASE}/files/download/${fileId}`);
        
        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = filename;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
        } else {
            alert('Download failed. Please try again.');
        }
    } catch (error) {
        console.error('Download failed:', error);
        alert('Download failed. Check console for details.');
    }
}

async function deleteFile(fileId) {
    if (!confirm('Are you sure you want to delete this file?')) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/files/delete/${fileId}`, {
            method: 'DELETE'
        });
        
        const data = await response.json();
        
        if (response.ok) {
            alert('✅ File deleted successfully');
            await loadFileList();
        } else {
            alert(`❌ Delete failed: ${data.detail}`);
        }
    } catch (error) {
        console.error('Delete failed:', error);
        alert('Delete failed. Check console for details.');
    }
}

// Utility Functions
function showAlert(element, message, type) {
    element.textContent = message;
    element.className = `alert ${type}`;
    element.style.display = 'block';
}

function formatBytes(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
}

function formatDate(isoString) {
    const date = new Date(isoString);
    return date.toLocaleString();
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}



