/**
 * PDF OCR API - Frontend Integration Examples
 *
 * Copy and paste these examples into your frontend application.
 * Update the API_BASE_URL to match your deployment.
 */

// ============================================
// Configuration
// ============================================

const API_BASE_URL = 'http://localhost:8000';

// ============================================
// 1. VANILLA JAVASCRIPT EXAMPLES
// ============================================

/**
 * Basic example: Upload and process a single PDF
 */
async function uploadSinglePDF(fileInput) {
  try {
    const file = fileInput.files[0];

    if (!file) {
      alert('Please select a file');
      return;
    }

    if (!file.name.endsWith('.pdf')) {
      alert('Please select a PDF file');
      return;
    }

    const formData = new FormData();
    formData.append('files', file);

    const response = await fetch(`${API_BASE_URL}/process`, {
      method: 'POST',
      body: formData
    });

    const results = await response.json();
    const result = results[0];

    if (result.status === 'success') {
      console.log(`✓ Success! Processed ${result.successful_pages} pages`);
      console.log(`Output file: ${result.output_file}`);

      // Get the OCR text
      const ocrText = await downloadOCRText(result.output_file);
      console.log('OCR Text:', ocrText);

      return { success: true, result, ocrText };
    } else {
      console.error(`✗ Error: ${result.message}`);
      return { success: false, error: result.message };
    }

  } catch (error) {
    console.error('Upload failed:', error);
    alert(`Error: ${error.message}`);
    return { success: false, error: error.message };
  }
}

/**
 * Upload and process multiple PDFs
 */
async function uploadMultiplePDFs(fileInput) {
  try {
    const files = Array.from(fileInput.files);

    if (files.length === 0) {
      alert('Please select files');
      return;
    }

    // Validate all files are PDFs
    for (const file of files) {
      if (!file.name.endsWith('.pdf')) {
        alert(`${file.name} is not a PDF file`);
        return;
      }
    }

    const formData = new FormData();
    files.forEach(file => {
      formData.append('files', file);
    });

    console.log(`Uploading ${files.length} files...`);

    const response = await fetch(`${API_BASE_URL}/process`, {
      method: 'POST',
      body: formData
    });

    const results = await response.json();

    // Process results
    const successful = results.filter(r => r.status === 'success');
    const failed = results.filter(r => r.status === 'error');

    console.log(`✓ Success: ${successful.length}/${results.length}`);
    if (failed.length > 0) {
      console.warn(`✗ Failed: ${failed.length}`, failed);
    }

    return { successful, failed, results };

  } catch (error) {
    console.error('Upload failed:', error);
    alert(`Error: ${error.message}`);
    return { successful: [], failed: [], error: error.message };
  }
}

/**
 * Download OCR text result
 */
async function downloadOCRText(filename) {
  try {
    const response = await fetch(`${API_BASE_URL}/download/${filename}`);

    if (!response.ok) {
      throw new Error(`Failed to download: ${response.status}`);
    }

    const text = await response.text();
    return text;

  } catch (error) {
    console.error('Download failed:', error);
    throw error;
  }
}

/**
 * List all processed OCR files
 */
async function listOCRFiles() {
  try {
    const response = await fetch(`${API_BASE_URL}/files`);
    const files = await response.json();

    console.log(`Found ${files.length} OCR files`);
    return files;

  } catch (error) {
    console.error('Failed to list files:', error);
    throw error;
  }
}

/**
 * Check API health
 */
async function checkAPIHealth() {
  try {
    const response = await fetch(`${API_BASE_URL}/health`);
    const health = await response.json();

    const isHealthy = health.status === 'healthy';
    console.log(`API Status: ${isHealthy ? '✓ Healthy' : '✗ Unhealthy'}`);

    return health;

  } catch (error) {
    console.error('Health check failed:', error);
    return { status: 'error', error: error.message };
  }
}

/**
 * Delete an OCR file
 */
async function deleteOCRFile(filename) {
  try {
    const response = await fetch(`${API_BASE_URL}/files/${filename}`, {
      method: 'DELETE'
    });

    if (response.ok) {
      console.log(`✓ Deleted: ${filename}`);
      return true;
    } else {
      console.error(`✗ Failed to delete: ${filename}`);
      return false;
    }

  } catch (error) {
    console.error('Delete failed:', error);
    throw error;
  }
}

// ============================================
// 2. COMPLETE IMPLEMENTATION WITH UI UPDATES
// ============================================

/**
 * Complete implementation with progress and error handling
 */
class PDFOCRClient {
  constructor(apiBaseUrl = 'http://localhost:8000') {
    this.apiBaseUrl = apiBaseUrl;
  }

  /**
   * Upload and process PDFs with progress callback
   */
  async processPDFs(files, options = {}) {
    const {
      onProgress = null,
      onComplete = null,
      onError = null,
      dpi = 150,
      maxWorkers = 4
    } = options;

    try {
      // Validate files
      for (const file of files) {
        if (!file.name.endsWith('.pdf')) {
          throw new Error(`${file.name} is not a PDF file`);
        }
      }

      // Check health first
      const health = await this.checkHealth();
      if (health.status !== 'healthy') {
        throw new Error('OCR service is not available');
      }

      // Prepare form data
      const formData = new FormData();
      files.forEach(file => formData.append('files', file));
      formData.append('dpi', dpi.toString());
      formData.append('max_workers', maxWorkers.toString());

      // Upload
      if (onProgress) onProgress('uploading', 0);

      const response = await fetch(`${this.apiBaseUrl}/process`, {
        method: 'POST',
        body: formData
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      if (onProgress) onProgress('processing', 50);

      const results = await response.json();

      if (onProgress) onProgress('complete', 100);

      // Download OCR text for successful results
      for (const result of results) {
        if (result.status === 'success') {
          result.ocrText = await this.downloadOCRText(result.output_file);
        }
      }

      if (onComplete) onComplete(results);

      return results;

    } catch (error) {
      if (onError) onError(error);
      throw error;
    }
  }

  /**
   * Download OCR text
   */
  async downloadOCRText(filename) {
    const response = await fetch(`${this.apiBaseUrl}/download/${filename}`);
    if (!response.ok) {
      throw new Error(`Failed to download ${filename}`);
    }
    return await response.text();
  }

  /**
   * List all OCR files
   */
  async listFiles() {
    const response = await fetch(`${this.apiBaseUrl}/files`);
    return await response.json();
  }

  /**
   * Delete file
   */
  async deleteFile(filename) {
    const response = await fetch(`${this.apiBaseUrl}/files/${filename}`, {
      method: 'DELETE'
    });
    return response.ok;
  }

  /**
   * Check health
   */
  async checkHealth() {
    const response = await fetch(`${this.apiBaseUrl}/health`);
    return await response.json();
  }
}

// Usage example:
/*
const client = new PDFOCRClient();

const results = await client.processPDFs(files, {
  onProgress: (stage, percent) => {
    console.log(`${stage}: ${percent}%`);
  },
  onComplete: (results) => {
    console.log('Processing complete:', results);
  },
  onError: (error) => {
    console.error('Error:', error);
  }
});
*/

// ============================================
// 3. REACT HOOKS EXAMPLE
// ============================================

/**
 * Custom React hook for PDF OCR
 *
 * Usage:
 * const { upload, processing, results, error } = usePDFOCR();
 */
function usePDFOCR() {
  const [processing, setProcessing] = React.useState(false);
  const [results, setResults] = React.useState([]);
  const [error, setError] = React.useState(null);
  const [ocrText, setOcrText] = React.useState('');

  const upload = async (files) => {
    setProcessing(true);
    setError(null);
    setResults([]);
    setOcrText('');

    try {
      const formData = new FormData();
      files.forEach(file => formData.append('files', file));

      const response = await fetch(`${API_BASE_URL}/process`, {
        method: 'POST',
        body: formData
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const data = await response.json();
      setResults(data);

      // Get OCR text for first successful result
      const successResult = data.find(r => r.status === 'success');
      if (successResult) {
        const textResponse = await fetch(
          `${API_BASE_URL}/download/${successResult.output_file}`
        );
        const text = await textResponse.text();
        setOcrText(text);
      }

    } catch (err) {
      setError(err.message);
    } finally {
      setProcessing(false);
    }
  };

  return { upload, processing, results, error, ocrText };
}

// ============================================
// 4. AXIOS EXAMPLE
// ============================================

/**
 * Upload PDFs using Axios with progress tracking
 */
async function uploadWithAxios(files, onProgress = null) {
  // Note: Requires axios library
  // npm install axios

  const formData = new FormData();
  files.forEach(file => formData.append('files', file));

  try {
    const response = await axios.post(
      `${API_BASE_URL}/process`,
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data'
        },
        onUploadProgress: (progressEvent) => {
          if (onProgress) {
            const percent = Math.round(
              (progressEvent.loaded * 100) / progressEvent.total
            );
            onProgress(percent);
          }
        }
      }
    );

    return response.data;

  } catch (error) {
    if (error.response) {
      // Server responded with error
      console.error('Server error:', error.response.status);
      console.error('Error data:', error.response.data);
    } else if (error.request) {
      // No response received
      console.error('No response from server');
    } else {
      // Request setup error
      console.error('Error:', error.message);
    }
    throw error;
  }
}

// ============================================
// 5. JQUERY EXAMPLE
// ============================================

/**
 * Upload PDFs using jQuery
 */
function uploadWithJQuery(fileInputId, onSuccess, onError) {
  const files = $(`#${fileInputId}`)[0].files;
  const formData = new FormData();

  for (let i = 0; i < files.length; i++) {
    formData.append('files', files[i]);
  }

  $.ajax({
    url: `${API_BASE_URL}/process`,
    type: 'POST',
    data: formData,
    processData: false,
    contentType: false,
    success: function(results) {
      console.log('Upload successful:', results);
      if (onSuccess) onSuccess(results);
    },
    error: function(xhr, status, error) {
      console.error('Upload failed:', error);
      if (onError) onError(error);
    }
  });
}

// ============================================
// 6. COMPLETE HTML + JAVASCRIPT EXAMPLE
// ============================================

/**
 * Complete working example - Copy this into an HTML file
 */
const completeExample = `
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>PDF OCR Processor</title>
  <style>
    body {
      font-family: Arial, sans-serif;
      max-width: 800px;
      margin: 50px auto;
      padding: 20px;
    }
    .container {
      border: 2px solid #ddd;
      border-radius: 8px;
      padding: 20px;
    }
    input[type="file"] {
      margin: 20px 0;
    }
    button {
      padding: 10px 20px;
      background: #007bff;
      color: white;
      border: none;
      border-radius: 5px;
      cursor: pointer;
    }
    button:hover {
      background: #0056b3;
    }
    button:disabled {
      background: #ccc;
      cursor: not-allowed;
    }
    .status {
      margin: 20px 0;
      padding: 15px;
      border-radius: 5px;
    }
    .status.success {
      background: #d4edda;
      color: #155724;
    }
    .status.error {
      background: #f8d7da;
      color: #721c24;
    }
    .status.processing {
      background: #fff3cd;
      color: #856404;
    }
    .ocr-output {
      background: #f5f5f5;
      padding: 20px;
      border-radius: 5px;
      white-space: pre-wrap;
      max-height: 400px;
      overflow-y: auto;
    }
  </style>
</head>
<body>
  <div class="container">
    <h1>PDF OCR Processor</h1>
    <p>Upload PDF files to extract text using AI-powered OCR</p>

    <input type="file" id="pdfInput" accept=".pdf" multiple>
    <button id="processBtn" onclick="processPDFs()">Process PDFs</button>

    <div id="status"></div>
    <div id="output"></div>
  </div>

  <script>
    const API_URL = 'http://localhost:8000';

    async function processPDFs() {
      const fileInput = document.getElementById('pdfInput');
      const statusDiv = document.getElementById('status');
      const outputDiv = document.getElementById('output');
      const processBtn = document.getElementById('processBtn');

      const files = Array.from(fileInput.files);

      if (files.length === 0) {
        alert('Please select PDF files');
        return;
      }

      // Disable button and show processing status
      processBtn.disabled = true;
      statusDiv.className = 'status processing';
      statusDiv.textContent = 'Processing PDFs...';
      outputDiv.innerHTML = '';

      try {
        // Create form data
        const formData = new FormData();
        files.forEach(file => formData.append('files', file));

        // Upload and process
        const response = await fetch(\`\${API_URL}/process\`, {
          method: 'POST',
          body: formData
        });

        if (!response.ok) {
          throw new Error(\`HTTP error! status: \${response.status}\`);
        }

        const results = await response.json();

        // Display results
        let allSuccess = true;
        let outputHTML = '<h2>Results:</h2>';

        for (const result of results) {
          if (result.status === 'success') {
            outputHTML += \`
              <div class="status success">
                ✓ <strong>\${result.filename}</strong><br>
                Pages: \${result.successful_pages}/\${result.total_pages} |
                Time: \${result.total_time.toFixed(1)}s
              </div>
            \`;

            // Download and display OCR text
            const textResponse = await fetch(
              \`\${API_URL}/download/\${result.output_file}\`
            );
            const ocrText = await textResponse.text();

            outputHTML += \`
              <div class="ocr-output">
                <strong>OCR Text for \${result.filename}:</strong><br><br>
                \${ocrText}
              </div>
            \`;
          } else {
            allSuccess = false;
            outputHTML += \`
              <div class="status error">
                ✗ <strong>\${result.filename}</strong><br>
                Error: \${result.message}
              </div>
            \`;
          }
        }

        outputDiv.innerHTML = outputHTML;

        // Update status
        if (allSuccess) {
          statusDiv.className = 'status success';
          statusDiv.textContent = \`✓ Successfully processed \${results.length} file(s)\`;
        } else {
          statusDiv.className = 'status error';
          statusDiv.textContent = '⚠ Some files failed to process';
        }

      } catch (error) {
        statusDiv.className = 'status error';
        statusDiv.textContent = \`✗ Error: \${error.message}\`;
        console.error('Processing failed:', error);
      } finally {
        processBtn.disabled = false;
      }
    }
  </script>
</body>
</html>
`;

// To use the complete example, save it to an HTML file and open in browser

// ============================================
// 7. ERROR HANDLING UTILITIES
// ============================================

/**
 * Validate file before upload
 */
function validatePDFFile(file, maxSizeMB = 50) {
  const errors = [];

  if (!file.name.endsWith('.pdf')) {
    errors.push('File must be a PDF');
  }

  const sizeMB = file.size / (1024 * 1024);
  if (sizeMB > maxSizeMB) {
    errors.push(`File size (${sizeMB.toFixed(1)}MB) exceeds limit (${maxSizeMB}MB)`);
  }

  return {
    valid: errors.length === 0,
    errors
  };
}

/**
 * Robust upload with retry logic
 */
async function uploadWithRetry(files, maxRetries = 3) {
  let attempt = 0;

  while (attempt < maxRetries) {
    try {
      const formData = new FormData();
      files.forEach(file => formData.append('files', file));

      const response = await fetch(`${API_BASE_URL}/process`, {
        method: 'POST',
        body: formData
      });

      if (response.ok) {
        return await response.json();
      }

      throw new Error(`HTTP ${response.status}`);

    } catch (error) {
      attempt++;
      console.warn(`Attempt ${attempt} failed:`, error.message);

      if (attempt >= maxRetries) {
        throw new Error(`Failed after ${maxRetries} attempts: ${error.message}`);
      }

      // Wait before retry (exponential backoff)
      await new Promise(resolve => setTimeout(resolve, 1000 * Math.pow(2, attempt)));
    }
  }
}

// ============================================
// 8. EXPORT FOR MODULE USAGE
// ============================================

// If using as a module:
if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    uploadSinglePDF,
    uploadMultiplePDFs,
    downloadOCRText,
    listOCRFiles,
    checkAPIHealth,
    deleteOCRFile,
    PDFOCRClient,
    uploadWithAxios,
    validatePDFFile,
    uploadWithRetry
  };
}
