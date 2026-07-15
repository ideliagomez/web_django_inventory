// script.js //

$(document).ready(function() {
    function removeOverlay() {
        $('.modal-backdrop').remove();
        $('body').removeClass('modal-open');
        $('body').css({
            'overflow': 'auto',
            'padding-right': '0',
            'position': 'relative'
        });
        $('.modal.show').modal('hide');
    }
    removeOverlay();
    setInterval(removeOverlay, 1000);
    $('[data-bs-toggle="tooltip"]').tooltip();
    
    // ===== DELETE CONFIRMATION =====
    $('.btn-eliminar, .btn-danger[href*="delete"]').on('click', function(e) {
        if (!confirm('Are you sure you want to delete this record?')) {
            e.preventDefault();
            return false;
        }
    });
    
    // ===== AUTO-CLOSE ALERTS =====
    setTimeout(function() {
        $('.alert').alert('close');
    }, 5000);
    
    // ===== REAL-TIME SEARCH =====
    $('.search-input').on('keyup', function() {
        const searchText = $(this).val().toLowerCase();
        const tableId = $(this).data('table');
        
        if (tableId) {
            $(`#${tableId} tbody tr`).each(function() {
                const rowText = $(this).text().toLowerCase();
                $(this).toggle(rowText.includes(searchText));
            });
        }
    });
    
    // ===== CALCULATE AUTOMATIC TOTALS =====
    $('.calculate-total').on('input', function() {
        const price = parseFloat($('#id_price').val()) || 0;
        const quantity = parseInt($('#id_quantity').val()) || 0;
        const total = price * quantity;
        
        if ($('#totalSale').length) {
            $('#totalSale').val(total.toFixed(2));
        }
    });
    
    // ===== TOGGLE FILTERS =====
    $('.filter-toggle').on('click', function() {
        const target = $(this).data('target');
        $(target).toggleClass('d-none');
    });
    
    // ===== EXPORT TO EXCEL =====
    $('.export-excel').on('click', function() {
        const tableId = $(this).data('table');
        exportTableToExcel(tableId);
    });
    
    // ===== TAB HANDLING WITH LOCALSTORAGE =====
    $('a[data-bs-toggle="tab"]').on('shown.bs.tab', function(e) {
        const tabId = $(e.target).attr('href');
        localStorage.setItem('activeTab', tabId);
    });
    
    const activeTab = localStorage.getItem('activeTab');
    if (activeTab) {
        $(`a[href="${activeTab}"]`).tab('show');
    }
    
    // ===== FORM VALIDATION =====
    $('.needs-validation').on('submit', function(e) {
        if (!this.checkValidity()) {
            e.preventDefault();
            e.stopPropagation();
        }
        $(this).addClass('was-validated');
    });
    
    // ===== AUTO-REFRESH TOGGLE =====
    $('#autoRefreshToggle').on('change', function() {
        if ($(this).is(':checked')) {
            autoRefreshInterval = setInterval(function() {
                location.reload();
            }, 30000);
            showToast('info', 'Auto-refresh activated', 'The page will refresh every 30 seconds');
        } else {
            clearInterval(autoRefreshInterval);
            showToast('info', 'Auto-refresh', 'Deactivated');
        }
    });
});

// ===== GLOBAL FUNCTIONS =====
function exportTableToExcel(tableId, filename = '') {
    const table = document.getElementById(tableId);
    if (!table) return;
    
    let csv = [];
    const rows = table.querySelectorAll('tr');
    
    rows.forEach(row => {
        const cells = row.querySelectorAll('th, td');
        const rowData = [];
        
        cells.forEach(cell => {
            if (!cell.classList.contains('actions-col')) {
                rowData.push(`"${cell.textContent.trim().replace(/"/g, '""')}"`);
            }
        });
        
        csv.push(rowData.join(','));
    });
    
    const csvContent = csv.join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    
    a.href = url;
    a.download = filename || `${tableId}_${new Date().toISOString().slice(0,10)}.csv`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(url);
}

function showToast(type, title, message) {
    const toastId = 'toast-' + Date.now();
    const toastHtml = `
        <div id="${toastId}" class="toast align-items-center text-white bg-${type} border-0" role="alert">
            <div class="d-flex">
                <div class="toast-body">
                    <strong>${title}</strong><br>${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        </div>
    `;
    
    let toastContainer = $('.toast-container');
    if (!toastContainer.length) {
        $('body').append('<div class="toast-container position-fixed bottom-0 end-0 p-3"></div>');
        toastContainer = $('.toast-container');
    }
    
    toastContainer.append(toastHtml);
    const toastElement = $(`#${toastId}`);
    const toast = new bootstrap.Toast(toastElement[0], { delay: 3000 });
    toast.show();
    
    toastElement.on('hidden.bs.toast', function() {
        $(this).remove();
    });
}

// Function to format numbers as currency
function formatCurrency(value) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD'
    }).format(value);
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US');
}

// Initialize when page loads
window.addEventListener('load', function() {
    setTimeout(removeOverlay, 100);
});