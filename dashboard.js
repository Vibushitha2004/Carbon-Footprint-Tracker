let emissionFactors = {};
let categoryChart, trendChart, pieChart;
let editModal;

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    editModal = new bootstrap.Modal(document.getElementById('editModal'));
    
    // Set today's date as default
    document.getElementById('date').valueAsDate = new Date();
    
    // Load emission factors
    loadEmissionFactors();
    
    // Load initial data
    refreshData();
    
    // Load AI tips
    loadAITips();
    
    // Setup form handlers
    document.getElementById('activityForm').addEventListener('submit', handleAddActivity);
    document.getElementById('category').addEventListener('change', updateSubtypes);
    document.getElementById('editCategory').addEventListener('change', () => updateSubtypes('edit'));
    
    // Theme toggle
    document.getElementById('themeToggle').addEventListener('click', toggleTheme);
    
    // Load saved theme
    const savedTheme = localStorage.getItem('theme') || 'light';
    document.documentElement.setAttribute('data-theme', savedTheme);
    updateThemeIcon(savedTheme);
});

// Load emission factors from API
async function loadEmissionFactors() {
    try {
        const response = await fetch('/api/emission_factors');
        emissionFactors = await response.json();
    } catch (error) {
        console.error('Error loading emission factors:', error);
    }
}

// Update subtypes dropdown based on category
function updateSubtypes(prefix = '') {
    let categoryId, subtypeId;
    
    if (prefix === 'edit') {
        categoryId = 'editCategory';
        subtypeId = 'editSubtype';
    } else {
        categoryId = 'category';
        subtypeId = 'subtype';
    }
    
    const categorySelect = document.getElementById(categoryId);
    const subtypeSelect = document.getElementById(subtypeId);
    
    if (!categorySelect || !subtypeSelect) {
        console.error('Category or subtype select not found');
        return;
    }
    
    const category = categorySelect.value;
    
    subtypeSelect.innerHTML = '<option value="">Select activity</option>';
    
    if (category && emissionFactors[category]) {
        Object.keys(emissionFactors[category]).forEach(key => {
            const option = document.createElement('option');
            option.value = key;
            option.textContent = key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
            subtypeSelect.appendChild(option);
        });
    }
}

// Handle add activity form submission
async function handleAddActivity(e) {
    e.preventDefault();
    
    const data = {
        category: document.getElementById('category').value,
        subtype: document.getElementById('subtype').value,
        value: parseFloat(document.getElementById('value').value),
        date: document.getElementById('date').value
    };
    
    try {
        const response = await fetch('/api/add_activity', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (result.success) {
            showToast('Activity added successfully!', 'success');
            document.getElementById('activityForm').reset();
            document.getElementById('date').valueAsDate = new Date();
            refreshData();
        } else {
            showToast(result.message, 'danger');
        }
    } catch (error) {
        showToast('Error adding activity', 'danger');
        console.error('Error:', error);
    }
}

// Refresh all dashboard data
async function refreshData() {
    await Promise.all([
        loadDashboardData(),
        loadActivities(),
        loadAITips()
    ]);
}

// Load dashboard summary and charts
async function loadDashboardData() {
    try {
        const response = await fetch('/api/dashboard_data');
        const data = await response.json();
        
        // Update summary cards
        document.getElementById('weekTotal').textContent = data.week_total + ' kg';
        document.getElementById('totalCO2').textContent = data.total_co2 + ' kg';
        document.getElementById('biggestSource').textContent = data.biggest_source;
        
        const improvementEl = document.getElementById('improvement');
        if (data.improvement > 0) {
            improvementEl.textContent = `↓ ${data.improvement}% from last week`;
            improvementEl.className = 'text-success';
        } else if (data.improvement < 0) {
            improvementEl.textContent = `↑ ${Math.abs(data.improvement)}% from last week`;
            improvementEl.className = 'text-danger';
        } else {
            improvementEl.textContent = 'No change';
            improvementEl.className = 'text-muted';
        }
        
        // Update charts
        updateCharts(data);
    } catch (error) {
        console.error('Error loading dashboard data:', error);
    }
}

// Update all charts
function updateCharts(data) {
    // Get category data or use defaults
    const categoryLabels = Object.keys(data.category_totals || {});
    const categoryValues = Object.values(data.category_totals || {});
    
    // If no data, show placeholder data
    const hasData = categoryLabels.length > 0;
    const displayLabels = hasData ? categoryLabels : ['No Data'];
    const displayValues = hasData ? categoryValues : [0];
    
    // Category Chart
    if (categoryChart) {
        categoryChart.destroy();
    }
    
    const ctxCategory = document.getElementById('categoryChart');
    if (ctxCategory) {
        categoryChart = new Chart(ctxCategory.getContext('2d'), {
            type: 'bar',
            data: {
                labels: displayLabels,
                datasets: [{
                    label: 'CO₂ Emissions (kg)',
                    data: displayValues,
                    backgroundColor: hasData ? displayValues.map(v => 
                        v < 10 ? '#2ecc71' : v < 30 ? '#f39c12' : '#e74c3c'
                    ) : ['#e0e0e0'],
                    borderRadius: 8
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    y: { beginAtZero: true }
                }
            }
        });
    }
    
    // Trend Chart
    const trendLabels = Object.keys(data.daily_totals || {});
    const trendValues = Object.values(data.daily_totals || {});
    const hasTrendData = trendLabels.length > 0;
    const trendDisplayLabels = hasTrendData 
        ? trendLabels.map(d => new Date(d).toLocaleDateString('en-US', {month: 'short', day: 'numeric'}))
        : ['No Data'];
    const trendDisplayValues = hasTrendData ? trendValues : [0];
    
    if (trendChart) {
        trendChart.destroy();
    }
    
    const ctxTrend = document.getElementById('trendChart');
    if (ctxTrend) {
        trendChart = new Chart(ctxTrend.getContext('2d'), {
            type: 'line',
            data: {
                labels: trendDisplayLabels,
                datasets: [{
                    label: 'Daily CO₂',
                    data: trendDisplayValues,
                    borderColor: hasTrendData ? '#3498db' : '#e0e0e0',
                    backgroundColor: hasTrendData ? 'rgba(52, 152, 219, 0.1)' : 'rgba(224, 224, 224, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    y: { beginAtZero: true }
                }
            }
        });
    }
    
    // Pie Chart
    if (pieChart) {
        pieChart.destroy();
    }
    
    const ctxPie = document.getElementById('pieChart');
    if (ctxPie) {
        pieChart = new Chart(ctxPie.getContext('2d'), {
            type: 'pie',
            data: {
                labels: displayLabels,
                datasets: [{
                    data: displayValues,
                    backgroundColor: hasData ? [
                        '#2ecc71', '#3498db', '#f39c12', '#e74c3c', '#9b59b6'
                    ] : ['#e0e0e0']
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                plugins: {
                    legend: { position: 'bottom' }
                }
            }
        });
    }
}

// Load activities table
async function loadActivities() {
    try {
        const response = await fetch('/api/activities');
        const data = await response.json();
        
        const tbody = document.getElementById('activitiesTable');
        
        if (data.activities.length === 0) {
            tbody.innerHTML = '<tr><td colspan="6" class="text-center">No activities yet. Add your first one!</td></tr>';
            return;
        }
        
        tbody.innerHTML = data.activities.map(activity => `
            <tr class="fade-in">
                <td>${activity.date}</td>
                <td><span class="badge bg-secondary">${activity.category}</span></td>
                <td>${activity.subtype.replace(/_/g, ' ')}</td>
                <td>${activity.value}</td>
                <td><strong>${activity.co2} kg</strong></td>
                <td>
                    <button class="btn btn-sm btn-outline-primary action-btn" onclick="editActivity(${activity.id})">
                        <i class="bi bi-pencil"></i>
                    </button>
                    <button class="btn btn-sm btn-outline-danger action-btn" onclick="deleteActivity(${activity.id})">
                        <i class="bi bi-trash"></i>
                    </button>
                </td>
            </tr>
        `).join('');
    } catch (error) {
        console.error('Error loading activities:', error);
    }
}

// Edit activity
async function editActivity(id) {
    try {
        const response = await fetch('/api/activities');
        const data = await response.json();
        const activity = data.activities.find(a => a.id === id);
        
        if (activity) {
            document.getElementById('editId').value = activity.id;
            document.getElementById('editCategory').value = activity.category;
            updateSubtypes('edit');
            setTimeout(() => {
                document.getElementById('editSubtype').value = activity.subtype;
            }, 100);
            document.getElementById('editValue').value = activity.value;
            document.getElementById('editDate').value = activity.date;
            
            editModal.show();
        }
    } catch (error) {
        console.error('Error loading activity:', error);
    }
}

// Save edited activity
async function saveEdit() {
    const id = document.getElementById('editId').value;
    const data = {
        category: document.getElementById('editCategory').value,
        subtype: document.getElementById('editSubtype').value,
        value: parseFloat(document.getElementById('editValue').value),
        date: document.getElementById('editDate').value
    };
    
    try {
        const response = await fetch(`/api/update_activity/${id}`, {
            method: 'PUT',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (result.success) {
            showToast('Activity updated successfully!', 'success');
            editModal.hide();
            refreshData();
        } else {
            showToast(result.message, 'danger');
        }
    } catch (error) {
        showToast('Error updating activity', 'danger');
        console.error('Error:', error);
    }
}

// Delete activity
async function deleteActivity(id) {
    if (!confirm('Are you sure you want to delete this activity?')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/delete_activity/${id}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showToast('Activity deleted successfully!', 'success');
            refreshData();
        } else {
            showToast(result.message, 'danger');
        }
    } catch (error) {
        showToast('Error deleting activity', 'danger');
        console.error('Error:', error);
    }
}

// Load AI tips
async function loadAITips() {
    try {
        const response = await fetch('/api/ai_tips');
        const data = await response.json();
        
        const tipsContainer = document.getElementById('aiTips');
        tipsContainer.innerHTML = data.tips.map((tip, index) => `
            <div class="alert alert-info mb-2 fade-in" style="animation-delay: ${index * 0.1}s">
                <i class="bi bi-lightbulb-fill"></i> ${tip}
            </div>
        `).join('');
    } catch (error) {
        console.error('Error loading AI tips:', error);
        document.getElementById('aiTips').innerHTML = '<p class="text-muted">Unable to load tips</p>';
    }
}

// Download PDF report
function downloadReport() {
    window.location.href = '/api/report';
    showToast('Generating PDF report...', 'info');
}

// Toggle theme
function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    
    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme);
    updateThemeIcon(newTheme);
    
    // Refresh charts to apply new theme colors
    setTimeout(() => {
        if (categoryChart) {
            const data = categoryChart.data;
            loadDashboardData();
        }
    }, 100);
}

// Update theme icon
function updateThemeIcon(theme) {
    const icon = document.querySelector('#themeToggle i');
    if (theme === 'dark') {
        icon.className = 'bi bi-sun-fill';
    } else {
        icon.className = 'bi bi-moon-fill';
    }
}

// Show toast notification
function showToast(message, type = 'info') {
    const toast = document.getElementById('toast');
    const toastBody = toast.querySelector('.toast-body');
    
    toastBody.textContent = message;
    
    // Set color based on type
    toast.classList.remove('bg-success', 'bg-danger', 'bg-info', 'bg-warning');
    if (type !== 'info') {
        toast.classList.add('bg-' + type, 'text-white');
    }
    
    const bsToast = new bootstrap.Toast(toast, { autohide: true, delay: 3000 });
    bsToast.show();
}
