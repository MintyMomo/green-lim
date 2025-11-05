// Main JavaScript file for Lab Test Ordering System

// Global variables
let currentSampleId = null;
let currentOrderId = null;

// Utility functions
function showLoading(element) {
    if (element) {
        element.disabled = true;
        element.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Loading...';
    }
}

function hideLoading(element, originalText) {
    if (element) {
        element.disabled = false;
        element.innerHTML = originalText;
    }
}

function showAlert(message, type = 'info') {
    const alertHtml = `
        <div class="alert alert-${type} alert-dismissible fade show" role="alert">
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;
    
    // Insert at the top of the main content
    const mainContent = document.querySelector('main');
    mainContent.insertAdjacentHTML('afterbegin', alertHtml);
    
    // Auto-dismiss after 5 seconds
    setTimeout(() => {
        const alert = mainContent.querySelector('.alert');
        if (alert) {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }
    }, 5000);
}

function confirmAction(message, callback) {
    if (confirm(message)) {
        callback();
    }
}

// API helper functions
async function apiRequest(url, options = {}) {
    const defaultOptions = {
        headers: {
            'Content-Type': 'application/json',
            'X-Requested-With': 'XMLHttpRequest'
        }
    };
    
    const finalOptions = { ...defaultOptions, ...options };
    
    try {
        const response = await fetch(url, finalOptions);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        return data;
    } catch (error) {
        console.error('API request failed:', error);
        showAlert('An error occurred. Please try again.', 'danger');
        throw error;
    }
}

// Form utilities
function validateForm(formId) {
    const form = document.getElementById(formId);
    if (!form) return false;
    
    const inputs = form.querySelectorAll('input[required], select[required], textarea[required]');
    let isValid = true;
    
    inputs.forEach(input => {
        if (!input.value.trim()) {
            input.classList.add('is-invalid');
            isValid = false;
        } else {
            input.classList.remove('is-invalid');
        }
    });
    
    return isValid;
}

function resetForm(formId) {
    const form = document.getElementById(formId);
    if (form) {
        form.reset();
        form.querySelectorAll('.is-invalid, .is-valid').forEach(input => {
            input.classList.remove('is-invalid', 'is-valid');
        });
    }
}

// Download functions
function downloadFile(url, filename = '') {
    const link = document.createElement('a');
    link.href = url;
    if (filename) {
        link.download = filename;
    }
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

async function downloadSampleJson(sampleId) {
    try {
        showLoading(event.target);
        const response = await apiRequest(`/samples/${sampleId}/download/json`);
        
        if (response.download_url) {
            window.location.href = response.download_url;
        } else {
            showAlert('Download failed', 'danger');
        }
    } catch (error) {
        console.error('Download failed:', error);
    } finally {
        hideLoading(event.target, '<i class="fas fa-file-code"></i> JSON');
    }
}

async function downloadSampleCsv(sampleId) {
    try {
        showLoading(event.target);
        const response = await apiRequest(`/samples/${sampleId}/download/csv`);
        
        if (response.download_url) {
            window.location.href = response.download_url;
        } else {
            showAlert('Download failed', 'danger');
        }
    } catch (error) {
        console.error('Download failed:', error);
    } finally {
        hideLoading(event.target, '<i class="fas fa-file-csv"></i> CSV');
    }
}

async function downloadSampleCoa(sampleId) {
    try {
        showLoading(event.target);
        const response = await apiRequest(`/samples/${sampleId}/download/coa`);
        
        if (response.download_url) {
            window.location.href = response.download_url;
        } else {
            showAlert('Download failed', 'danger');
        }
    } catch (error) {
        console.error('Download failed:', error);
    } finally {
        hideLoading(event.target, '<i class="fas fa-file-pdf"></i> COA');
    }
}

// Sample management functions
function selectTestsForSample(sampleId) {
    currentSampleId = sampleId;
    
    // Load test selection modal
    fetch(`/samples/${sampleId}/set_tests`)
        .then(response => response.text())
        .then(html => {
            // Create modal content
            const modal = document.createElement('div');
            modal.innerHTML = html;
            document.body.appendChild(modal);
            
            // Show modal
            const bsModal = new bootstrap.Modal(modal.querySelector('.modal'));
            bsModal.show();
            
            // Clean up when modal is hidden
            modal.querySelector('.modal').addEventListener('hidden.bs.modal', () => {
                document.body.removeChild(modal);
            });
        })
        .catch(error => {
            console.error('Error loading test selection:', error);
            showAlert('Failed to load test selection', 'danger');
        });
}

function editSampleResults(sampleId) {
    window.location.href = `/samples/${sampleId}/edit_results`;
}

// Order management functions
function createNewOrder(clientId = null) {
    const url = clientId ? `/orders/new?client_id=${clientId}` : '/orders/new';
    window.location.href = url;
}

function viewOrderDetails(orderId) {
    window.location.href = `/orders/${orderId}/edit`;
}

// Client management functions
function viewClientDetails(clientId) {
    fetch(`/clients/${clientId}/details`)
        .then(response => response.json())
        .then(data => {
            // Show client details in modal
            showClientDetailsModal(data);
        })
        .catch(error => {
            console.error('Error loading client details:', error);
            showAlert('Failed to load client details', 'danger');
        });
}

function showClientDetailsModal(client) {
    const modalHtml = `
        <div class="modal fade" id="clientDetailsModal" tabindex="-1">
            <div class="modal-dialog modal-lg">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">Client Details: ${client.farm_name}</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <div class="row">
                            <div class="col-md-6">
                                <h6>Basic Information</h6>
                                <p><strong>Farm Name:</strong> ${client.farm_name}</p>
                                <p><strong>License Number:</strong> ${client.license_number}</p>
                                <p><strong>Phone:</strong> ${client.phone}</p>
                                <p><strong>Created:</strong> ${new Date(client.created_at).toLocaleDateString()}</p>
                            </div>
                            <div class="col-md-6">
                                <h6>Address</h6>
                                <p>${client.address}</p>
                                <h6>Statistics</h6>
                                <p><strong>Total Orders:</strong> ${client.order_count || 0}</p>
                                <p><strong>Total Samples:</strong> ${client.sample_count || 0}</p>
                            </div>
                        </div>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Close</button>
                        <button type="button" class="btn btn-primary" onclick="createOrderForClient(${client.id})">
                            <i class="fas fa-plus"></i> Create Order
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // Remove existing modal if present
    const existingModal = document.getElementById('clientDetailsModal');
    if (existingModal) {
        existingModal.remove();
    }
    
    // Add new modal
    document.body.insertAdjacentHTML('beforeend', modalHtml);
    
    // Show modal
    const modal = new bootstrap.Modal(document.getElementById('clientDetailsModal'));
    modal.show();
}

// Search and filter functions
function setupSearch(searchInputId, tableBodyId) {
    const searchInput = document.getElementById(searchInputId);
    const tableBody = document.getElementById(tableBodyId);
    
    if (!searchInput || !tableBody) return;
    
    searchInput.addEventListener('input', function() {
        const searchTerm = this.value.toLowerCase();
        const rows = tableBody.querySelectorAll('tr');
        
        rows.forEach(row => {
            const text = row.textContent.toLowerCase();
            row.style.display = text.includes(searchTerm) ? '' : 'none';
        });
    });
}

function setupSort(selectId, tableId) {
    const sortSelect = document.getElementById(selectId);
    const table = document.getElementById(tableId);
    
    if (!sortSelect || !table) return;
    
    sortSelect.addEventListener('change', function() {
        const sortBy = this.value;
        const tbody = table.querySelector('tbody');
        const rows = Array.from(tbody.querySelectorAll('tr'));
        
        rows.sort((a, b) => {
            let aValue, bValue;
            
            switch(sortBy) {
                case 'name':
                    aValue = a.cells[0].textContent.trim();
                    bValue = b.cells[0].textContent.trim();
                    break;
                case 'date':
                    aValue = a.cells[4].textContent.trim();
                    bValue = b.cells[4].textContent.trim();
                    break;
                case 'status':
                    aValue = a.cells[3].textContent.trim();
                    bValue = b.cells[3].textContent.trim();
                    break;
                default:
                    return 0;
            }
            
            return aValue.localeCompare(bValue);
        });
        
        // Re-append sorted rows
        rows.forEach(row => tbody.appendChild(row));
    });
}

// Auto-save functionality
function setupAutoSave(formId, saveUrl, interval = 30000) {
    const form = document.getElementById(formId);
    if (!form) return;
    
    let autoSaveTimer;
    let hasChanges = false;
    
    function startAutoSave() {
        clearTimeout(autoSaveTimer);
        autoSaveTimer = setTimeout(performAutoSave, interval);
    }
    
    function performAutoSave() {
        if (!hasChanges) return;
        
        const formData = new FormData(form);
        
        fetch(saveUrl, {
            method: 'POST',
            body: formData,
            headers: {
                'X-Requested-With': 'XMLHttpRequest'
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showAlert('Auto-saved', 'info');
                hasChanges = false;
            }
        })
        .catch(error => {
            console.error('Auto-save failed:', error);
        });
    }
    
    // Add change listeners to form inputs
    form.querySelectorAll('input, select, textarea').forEach(element => {
        element.addEventListener('change', function() {
            hasChanges = true;
            startAutoSave();
        });
    });
    
    // Warn before leaving if there are unsaved changes
    window.addEventListener('beforeunload', function(e) {
        if (hasChanges) {
            e.preventDefault();
            e.returnValue = '';
        }
    });
}

// File upload utilities
function setupFileUpload(dropZoneId, fileInputId) {
    const dropZone = document.getElementById(dropZoneId);
    const fileInput = document.getElementById(fileInputId);
    
    if (!dropZone || !fileInput) return;
    
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, preventDefaults, false);
    });
    
    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }
    
    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, highlight, false);
    });
    
    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, unhighlight, false);
    });
    
    function highlight() {
        dropZone.classList.add('dragover');
    }
    
    function unhighlight() {
        dropZone.classList.remove('dragover');
    }
    
    dropZone.addEventListener('drop', handleDrop, false);
    
    function handleDrop(e) {
        const files = e.dataTransfer.files;
        handleFiles(files);
    }
    
    fileInput.addEventListener('change', function() {
        handleFiles(this.files);
    });
    
    function handleFiles(files) {
        ([...files]).forEach(uploadFile);
    }
    
    function uploadFile(file) {
        // File upload logic would go here
        console.log('Uploading file:', file.name);
    }
}

// Initialize tooltips
function initializeTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

// Initialize everything when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    initializeTooltips();
    
    // Auto-focus on first input when possible
    const firstInput = document.querySelector('input[type="text"]:not([readonly]), select:not([disabled])');
    if (firstInput) {
        firstInput.focus();
    }
    
    // Setup auto-formatting for common inputs
    setupPhoneFormatting();
    setupLicenseNumberFormatting();
    setupDateInputDefaults();
});

// Phone number formatting
function setupPhoneFormatting() {
    const phoneInputs = document.querySelectorAll('input[type="tel"]');
    
    phoneInputs.forEach(input => {
        input.addEventListener('input', function(e) {
            let value = e.target.value.replace(/\D/g, '');
            if (value.length > 0) {
                if (value.length <= 3) {
                    value = `(${value}`;
                } else if (value.length <= 6) {
                    value = `(${value.slice(0, 3)}) ${value.slice(3)}`;
                } else {
                    value = `(${value.slice(0, 3)}) ${value.slice(3, 6)}-${value.slice(6, 10)}`;
                }
            }
            e.target.value = value;
        });
    });
}

// License number formatting
function setupLicenseNumberFormatting() {
    const licenseInputs = document.querySelectorAll('input[name*="license"]');
    
    licenseInputs.forEach(input => {
        input.addEventListener('input', function(e) {
            e.target.value = e.target.value.toUpperCase().replace(/[^A-Z0-9]/g, '');
        });
    });
}

// Date input defaults
function setupDateInputDefaults() {
    const dateInputs = document.querySelectorAll('input[type="date"]');
    
    dateInputs.forEach(input => {
        if (!input.value) {
            input.value = new Date().toISOString().split('T')[0];
        }
    });
}

// Export utilities
function exportToCsv(data, filename) {
    const csv = convertToCsv(data);
    downloadBlob(csv, filename, 'text/csv');
}

function convertToCsv(data) {
    if (!data.length) return '';
    
    const headers = Object.keys(data[0]);
    const csvHeaders = headers.join(',');
    
    const csvRows = data.map(row => {
        return headers.map(header => {
            const value = row[header];
            return typeof value === 'string' && value.includes(',') 
                ? `"${value}"` 
                : value;
        }).join(',');
    });
    
    return [csvHeaders, ...csvRows].join('\n');
}

function downloadBlob(content, filename, contentType) {
    const blob = new Blob([content], { type: contentType });
    const url = URL.createObjectURL(blob);
    
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    URL.revokeObjectURL(url);
}

// Chart utilities (if using Chart.js or similar)
function createChart(canvasId, type, data, options = {}) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return null;
    
    const ctx = canvas.getContext('2d');
    return new Chart(ctx, {
        type: type,
        data: data,
        options: options
    });
}

// Print functionality
function printElement(elementId) {
    const element = document.getElementById(elementId);
    if (!element) return;
    
    const printWindow = window.open('', '_blank');
    printWindow.document.write(`
        <html>
            <head>
                <title>Print</title>
                <style>
                    body { font-family: Arial, sans-serif; }
                    @media print { .no-print { display: none; } }
                </style>
            </head>
            <body>
                ${element.outerHTML}
            </body>
        </html>
    `);
    printWindow.document.close();
    printWindow.print();
}

// Global error handler
window.addEventListener('error', function(e) {
    console.error('Global error:', e.error);
    showAlert('An unexpected error occurred. Please refresh the page.', 'danger');
});

// Keyboard shortcuts
document.addEventListener('keydown', function(e) {
    // Ctrl+S to save
    if (e.ctrlKey && e.key === 's') {
        e.preventDefault();
        const saveButton = document.querySelector('button[type="submit"]');
        if (saveButton) {
            saveButton.click();
        }
    }
    
    // Escape to close modals
    if (e.key === 'Escape') {
        const openModal = document.querySelector('.modal.show');
        if (openModal) {
            const modal = bootstrap.Modal.getInstance(openModal);
            if (modal) modal.hide();
        }
    }
});

// Export for use in other scripts
window.LabTestSystem = {
    apiRequest,
    showAlert,
    confirmAction,
    downloadSampleJson,
    downloadSampleCsv,
    downloadSampleCoa,
    setupSearch,
    setupSort,
    setupAutoSave,
    exportToCsv,
    printElement
};