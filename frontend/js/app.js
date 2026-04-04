/* Main Application JavaScript */

const API_BASE = 'http://localhost:5000/api';

// Initialize app
document.addEventListener('DOMContentLoaded', function() {
    setupEventListeners();
    updateTimestamp();
    loadDashboard();
    setInterval(updateTimestamp, 1000);
});

// Event Listeners Setup
function setupEventListeners() {
    // Sidebar tab switching
    document.querySelectorAll('[data-tab]').forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const tabName = link.dataset.tab;
            switchTab(tabName);
        });
    });

    // Forms
    document.getElementById('registration-form').addEventListener('submit', handleRegistration);
    document.getElementById('diagnosis-form').addEventListener('submit', handleDiagnosis);
    document.getElementById('search-patient').addEventListener('input', searchHistory);

    // Symptom autocomplete
    const symptomsInput = document.getElementById('symptoms');
    if (symptomsInput) {
        symptomsInput.addEventListener('input', handleSymptomsInput);
    }
    document.addEventListener('click', closeSymptomsDropdown);

    // Mobile sidebar toggle
    const toggleBtn = document.getElementById('toggle-btn');
    const mobileToggle = document.getElementById('mobile-toggle');
    const sidebar = document.querySelector('.sidebar');

    if (toggleBtn) {
        toggleBtn.addEventListener('click', () => {
            sidebar.classList.remove('active');
        });
    }

    if (mobileToggle) {
        mobileToggle.addEventListener('click', () => {
            sidebar.classList.toggle('active');
        });
    }

    // Close sidebar when clicking outside on mobile
    document.addEventListener('click', (e) => {
        if (window.innerWidth <= 768) {
            if (!sidebar.contains(e.target) && !mobileToggle.contains(e.target)) {
                sidebar.classList.remove('active');
            }
        }
    });
}

// Tab Switching
function switchTab(tabName) {
    // Close mobile sidebar if open
    const sidebar = document.querySelector('.sidebar');
    if (window.innerWidth <= 768) {
        sidebar.classList.remove('active');
    }

    // Hide all tabs
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });
    document.querySelectorAll('.nav-item').forEach(link => {
        link.classList.remove('active');
    });

    // Show selected tab
    const selectedTab = document.getElementById(tabName);
    if (selectedTab) {
        selectedTab.classList.add('active');
    }

    // Highlight nav item
    document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');

    // Load tab-specific data
    if (tabName === 'history') {
        loadHistory();
    } else if (tabName === 'dashboard') {
        loadDashboard();
    }
}

// Update timestamp
function updateTimestamp() {
    const now = new Date();
    const formatted = now.toLocaleString('en-US', {
        weekday: 'long',
        year: 'numeric',
        month: 'long',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    });
    const el = document.getElementById('timestamp');
    if (el) el.textContent = formatted;
}

// ==================== DASHBOARD ====================
async function loadDashboard() {
    try {
        const [patients, diagnoses] = await Promise.all([
            fetch(`${API_BASE}/patients`).then(r => r.json()),
            fetch(`${API_BASE}/diagnosis`).then(r => r.json())
        ]);

        document.getElementById('total-patients').textContent = patients.total || 0;
        document.getElementById('total-diagnoses').textContent = diagnoses.total || 0;

        // Count critical cases
        const critical = diagnoses.diagnoses?.filter(d => d.risk_level === 'CRITICAL').length || 0;
        document.getElementById('critical-cases').textContent = critical;

        // Show recent diagnoses
        const recentList = document.getElementById('recent-list');
        if (diagnoses.diagnoses && diagnoses.diagnoses.length > 0) {
            recentList.innerHTML = diagnoses.diagnoses.slice(0, 5).map(d => `
                <div class="diagnosis-item">
                    <strong>${d.disease}</strong>
                    <small>${d.patient_name} - ${new Date(d.diagnosis_date).toLocaleDateString()}</small>
                    <span>Confidence: ${d.confidence}% | Risk: <strong>${d.risk_level}</strong></span>
                </div>
            `).join('');
        } else {
            recentList.innerHTML = '<p class="placeholder">No diagnoses yet</p>';
        }
    } catch (error) {
        console.error('Error loading dashboard:', error);
    }
}

// ==================== PATIENT REGISTRATION ====================
async function handleRegistration(e) {
    e.preventDefault();
    const form = e.target;
    const formData = new FormData(form);
    const data = Object.fromEntries(formData);

    try {
        const response = await fetch(`${API_BASE}/patients`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });

        const result = await response.json();

        if (response.ok) {
            showMessage('registration-message', `✅ Patient registered successfully! ID: ${result.patient.registration_id}`, 'success');
            form.reset();
            setTimeout(loadDashboard, 1000);
        } else {
            showMessage('registration-message', result.error || 'Registration failed', 'error');
        }
    } catch (error) {
        showMessage('registration-message', 'Error: ' + error.message, 'error');
    }
}

// ==================== DIAGNOSIS ====================
async function loadPatientInfo() {
    const patientId = document.getElementById('patient-id').value;
    if (!patientId) {
        alert('Please enter patient ID');
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/patients/${patientId}`);
        const patient = await response.json();

        if (response.ok) {
            document.getElementById('patient-name').value = patient.name;
        } else {
            alert('Patient not found');
            document.getElementById('patient-name').value = '';
        }
    } catch (error) {
        alert('Error loading patient: ' + error.message);
    }
}

async function handleDiagnosis(e) {
    e.preventDefault();

    const registration_id = document.getElementById('patient-id').value;
    const symptoms = document.getElementById('symptoms').value;
    const clinical_notes = document.getElementById('clinical-notes').value;

    if (!registration_id || !symptoms) {
        alert('Please enter patient ID and symptoms');
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/diagnosis/predict`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                registration_id: parseInt(registration_id),
                symptoms: symptoms,
                clinical_notes: clinical_notes,
                top_k: 5  // Request top 5 predictions
            })
        });

        const result = await response.json();

        if (response.ok) {
            // Use new response format with primary_diagnosis and differential_diagnoses
            displayDiagnosisResult(result.primary_diagnosis, result.differential_diagnoses, result.treatment);
            loadDashboard();
        } else {
            alert('Error: ' + result.error);
        }
    } catch (error) {
        alert('Error: ' + error.message);
    }
}

function displayDiagnosisResult(primaryDiagnosis, differentialDiagnoses, treatment) {
    const resultDiv = document.getElementById('diagnosis-result');
    const risk = primaryDiagnosis.risk_level.toLowerCase();

    document.getElementById('result-disease').textContent = primaryDiagnosis.disease;
    document.getElementById('result-confidence').textContent = primaryDiagnosis.confidence + '%';
    document.getElementById('result-risk').textContent = primaryDiagnosis.risk_level;
    document.getElementById('result-treatment').textContent = treatment.treatment || 'Consult specialist';
    document.getElementById('result-medication').textContent = treatment.medication || 'As prescribed';

    const badge = document.getElementById('risk-badge');
    badge.textContent = primaryDiagnosis.risk_level;
    badge.className = `risk-badge ${risk}`;

    // Display differential diagnoses (top 3 alternatives)
    const alternativesDiv = document.getElementById('differential-diagnoses');
    if (alternativesDiv && differentialDiagnoses && differentialDiagnoses.length > 0) {
        const alternativesHTML = `
            <h4>Differential Diagnoses (Top Alternatives):</h4>
            <ul>
                ${differentialDiagnoses.slice(0, 3).map((d, i) => `
                    <li>${i + 2}. <strong>${d.disease}</strong> - Confidence: ${d.confidence}% | Risk: <span class="risk-badge ${d.risk_level.toLowerCase()}">${d.risk_level}</span></li>
                `).join('')}
            </ul>
        `;
        alternativesDiv.innerHTML = alternativesHTML;
        alternativesDiv.style.display = 'block';
    }

    resultDiv.style.display = 'block';
    resultDiv.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// ==================== HISTORY ====================
async function loadHistory() {
    try {
        const response = await fetch(`${API_BASE}/diagnosis?per_page=50`);
        const data = await response.json();

        const tbody = document.getElementById('history-body');
        if (data.diagnoses && data.diagnoses.length > 0) {
            tbody.innerHTML = data.diagnoses.map(d => `
                <tr>
                    <td>${new Date(d.diagnosis_date).toLocaleString()}</td>
                    <td>${d.patient_name}</td>
                    <td>${d.disease}</td>
                    <td>${d.confidence}%</td>
                    <td><span class="risk-badge ${d.risk_level.toLowerCase()}">${d.risk_level}</span></td>
                    <td>${d.treatment_recommendation || 'N/A'}</td>
                </tr>
            `).join('');
        } else {
            tbody.innerHTML = '<tr><td colspan="6" class="placeholder">No diagnosis history</td></tr>';
        }
    } catch (error) {
        console.error('Error loading history:', error);
    }
}

function searchHistory() {
    const query = document.getElementById('search-patient').value.toLowerCase();
    document.querySelectorAll('#history-body tr').forEach(row => {
        const text = row.textContent.toLowerCase();
        row.style.display = text.includes(query) ? '' : 'none';
    });
}

// ==================== ORDERS ====================
function showOrderForm() {
    alert('Orders feature coming soon!');
}

// ==================== REPORTS ====================
function generateReport(type) {
    const reportNames = {
        demographics: 'Patient Demographics Report',
        diseases: 'Disease Distribution Report',
        monthly: 'Monthly Statistics Report',
        risk: 'Risk Analysis Report'
    };

    alert(`Generating ${reportNames[type]}...`);
    // TODO: Implement report generation
}

// ==================== ADMIN ====================
function backupDatabase() {
    alert('Backup initiated. This may take a few minutes...');
    // TODO: Call backend backup endpoint
}

function optimizeDatabase() {
    alert('Database optimization started...');
    // TODO: Call backend optimize endpoint
}

function trainModel() {
    alert('Model retraining started. This may take 5-10 minutes...');
    // TODO: Call backend model training endpoint
}

function viewModelStats() {
    alert('Model Statistics:\n\n' +
          'Algorithm: RandomForest\n' +
          'Accuracy: 65%\n' +
          'Features: 378 symptoms\n' +
          'Classes: 726 diseases\n' +
          'Training Samples: 50,000');
}

function manageUsers() {
    alert('User management interface coming soon!');
}

function viewLogs() {
    alert('Activity logs and audit trail coming soon!');
}

function resetPasswords() {
    alert('Password reset: Coming soon!');
}

function viewAuditLog() {
    alert('Audit trail: Coming soon!');
}

// ==================== SYMPTOM AUTOCOMPLETE ====================
async function handleSymptomsInput(e) {
    const input = e.target;
    const suggestionsDiv = document.getElementById('symptoms-suggestions');
    
    // Get the last symptom being typed
    const text = input.value;
    const lastComma = text.lastIndexOf(',');
    const currentText = text.substring(lastComma + 1).trim();
    
    // Don't search if less than 2 characters
    if (currentText.length < 2) {
        suggestionsDiv.classList.remove('active');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/diagnosis/symptoms/search?q=${encodeURIComponent(currentText)}`);
        const data = await response.json();
        
        if (data.symptoms && data.symptoms.length > 0) {
            displaySymptomSuggestions(data.symptoms, input, currentText);
        } else {
            suggestionsDiv.classList.remove('active');
        }
    } catch (error) {
        console.error('Error fetching symptoms:', error);
        suggestionsDiv.classList.remove('active');
    }
}

function displaySymptomSuggestions(symptoms, input, currentText) {
    const suggestionsDiv = document.getElementById('symptoms-suggestions');
    
    suggestionsDiv.innerHTML = '';
    
    symptoms.forEach(symptom => {
        const suggestionEl = document.createElement('div');
        suggestionEl.textContent = symptom;
        suggestionEl.onclick = () => selectSymptom(symptom, input);
        suggestionsDiv.appendChild(suggestionEl);
    });
    
    suggestionsDiv.classList.add('active');
}

function selectSymptom(symptom, input) {
    const text = input.value;
    const lastComma = text.lastIndexOf(',');
    
    // Replace the current text being typed with the selected symptom
    let newText;
    if (lastComma === -1) {
        newText = symptom + ', ';
    } else {
        newText = text.substring(0, lastComma + 1) + ' ' + symptom + ', ';
    }
    
    input.value = newText;
    
    // Close suggestions
    document.getElementById('symptoms-suggestions').classList.remove('active');
    
    // Focus back on input
    input.focus();
}

function closeSymptomsDropdown(e) {
    const suggestionsDiv = document.getElementById('symptoms-suggestions');
    const symptomsInput = document.getElementById('symptoms');
    
    if (symptomsInput && !symptomsInput.contains(e.target) && !suggestionsDiv.contains(e.target)) {
        suggestionsDiv.classList.remove('active');
    }
}

// ==================== UTILITY FUNCTIONS ====================
function showMessage(elementId, text, type) {
    const el = document.getElementById(elementId);
    el.textContent = text;
    el.className = `message ${type}`;
    setTimeout(() => {
        el.className = 'message';
    }, 5000);
}
