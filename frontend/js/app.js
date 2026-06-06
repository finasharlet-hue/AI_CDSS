/* ==================== CDSS Main Application JavaScript ==================== */

const API_BASE = 'http://localhost:5000/api';

// Global symptom tag state
let symptomTags = [];
// Store primary + differentials for PDF button
let _lastPrimaryDisease = '';
let _lastAltDiseases = '';

// ==================== AUTHENTICATION ====================
function getToken() {
    return localStorage.getItem('token');
}

function getUser() {
    const user = localStorage.getItem('user');
    return user ? JSON.parse(user) : null;
}

function setAuthHeaders() {
    const token = getToken();
    return {
        'Content-Type': 'application/json',
        'Authorization': token ? `Bearer ${token}` : ''
    };
}

function checkAuth() {
    const token = getToken();
    if (!token) {
        window.location.href = '/';
        return false;
    }
    return true;
}

function updateUserDisplay() {
    const user = getUser();
    if (user) {
        document.getElementById('user-name').textContent = user.full_name || user.username;
        document.getElementById('user-role').textContent = user.role === 'admin' ? 'Administrator' : 'Clinical Staff';
    }
}

function logout() {
    // Clear localStorage
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    
    // Call backend logout
    fetch(`${API_BASE}/auth/logout`, {
        method: 'POST',
        headers: setAuthHeaders()
    }).catch(e => console.log('Logout notification sent'));
    
    // Redirect to login (home page)
    window.location.href = '/';
}

// Initialize app
document.addEventListener('DOMContentLoaded', function () {
    // Check authentication first
    if (!checkAuth()) return;
    
    updateUserDisplay();
    setupEventListeners();
    updateTimestamp();
    loadDashboard();
    setInterval(updateTimestamp, 1000);
    initSymptomTagInput();
    updateStepIndicator(1);
});

// ==================== EVENT LISTENERS ====================
function setupEventListeners() {
    document.querySelectorAll('[data-tab]').forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            switchTab(link.dataset.tab);
        });
    });

    document.getElementById('registration-form').addEventListener('submit', handleRegistration);
    document.getElementById('diagnosis-form').addEventListener('submit', handleDiagnosis);
    document.getElementById('search-patient').addEventListener('input', searchHistory);
    
    // Logout button
    const logoutBtn = document.getElementById('logout-btn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', logout);
    }

    // Mobile sidebar
    const toggleBtn = document.getElementById('toggle-btn');
    const mobileToggle = document.getElementById('mobile-toggle');
    const sidebar = document.querySelector('.sidebar');

    if (toggleBtn) toggleBtn.addEventListener('click', () => sidebar.classList.remove('active'));
    if (mobileToggle) mobileToggle.addEventListener('click', () => sidebar.classList.toggle('active'));

    document.addEventListener('click', (e) => {
        if (window.innerWidth <= 768) {
            if (!sidebar.contains(e.target) && mobileToggle && !mobileToggle.contains(e.target)) {
                sidebar.classList.remove('active');
            }
        }
    });

    document.addEventListener('click', closeSymptomsDropdown);
}

// ==================== TAB SWITCHING ====================
function switchTab(tabName) {
    const sidebar = document.querySelector('.sidebar');
    if (window.innerWidth <= 768) sidebar.classList.remove('active');

    document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.nav-item').forEach(l => l.classList.remove('active'));

    const tab = document.getElementById(tabName);
    if (tab) tab.classList.add('active');

    const navLink = document.querySelector(`[data-tab="${tabName}"]`);
    if (navLink) navLink.classList.add('active');

    if (tabName === 'history') loadHistory();
    else if (tabName === 'dashboard') loadDashboard();
}

// ==================== TIMESTAMP ====================
function updateTimestamp() {
    const el = document.getElementById('timestamp');
    if (el) el.textContent = new Date().toLocaleString('en-US', {
        weekday: 'long', year: 'numeric', month: 'long',
        day: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit'
    });
}

// ==================== STEP INDICATOR ====================
function updateStepIndicator(activeStep) {
    for (let i = 1; i <= 4; i++) {
        const el = document.getElementById(`dstep-${i}`);
        if (!el) continue;
        el.classList.remove('active', 'done');
        if (i < activeStep) el.classList.add('done');
        else if (i === activeStep) el.classList.add('active');
    }
}

function updateSubmitStatus() {
    const patientVerified = document.getElementById('patient-found-card').style.display !== 'none';
    const symCount = symptomTags.length;
    const statusText = document.getElementById('diag-status-text');
    const statusIcon = document.querySelector('.diag-submit-status i');

    let step = 1;
    let msg = 'Complete steps above to run diagnosis';
    let iconColor = '#A8A29E';

    if (patientVerified && symCount > 0) {
        step = 4;
        msg = `Patient verified · ${symCount} symptom${symCount !== 1 ? 's' : ''} added — ready to diagnose`;
        iconColor = '#059669';
    } else if (patientVerified) {
        step = 2;
        msg = 'Patient verified · Add at least one symptom';
        iconColor = '#D97706';
    } else if (symCount > 0) {
        step = 2;
        msg = `${symCount} symptom${symCount !== 1 ? 's' : ''} added · Verify a patient first`;
        iconColor = '#D97706';
    }

    if (statusText) statusText.textContent = msg;
    if (statusIcon) statusIcon.style.color = iconColor;
    updateStepIndicator(step);
}

// ==================== DASHBOARD ====================
async function loadDashboard() {
    try {
        const headers = setAuthHeaders();
        const [patients, diagnoses] = await Promise.all([
            fetch(`${API_BASE}/patients`, { headers }).then(r => r.json()),
            fetch(`${API_BASE}/diagnosis`, { headers }).then(r => r.json())
        ]);

        document.getElementById('total-patients').textContent = patients.total || 0;
        document.getElementById('total-diagnoses').textContent = diagnoses.total || 0;

        const critical = diagnoses.diagnoses?.filter(d => d.risk_level === 'CRITICAL').length || 0;
        document.getElementById('critical-cases').textContent = critical;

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
    const data = Object.fromEntries(new FormData(form));

    try {
        const response = await fetch(`${API_BASE}/patients`, {
            method: 'POST',
            headers: setAuthHeaders(),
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

// ==================== PATIENT LOOKUP (REDESIGNED) ====================
async function loadPatientInfo() {
    const patientId = document.getElementById('patient-id').value.trim();
    const errorEl = document.getElementById('patient-error');
    const foundCard = document.getElementById('patient-found-card');

    if (!patientId) {
        errorEl.innerHTML = '<i class="fas fa-circle-xmark"></i><span>Please enter a patient registration ID first.</span>';
        errorEl.style.display = 'flex';
        foundCard.style.display = 'none';
        return;
    }

    // Loading state on button
    const btn = document.querySelector('.patient-lookup-row .btn-dark');
    const originalHTML = btn.innerHTML;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Searching...';
    btn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/patients/${patientId}`, {
            headers: setAuthHeaders()
        });
        const patient = await response.json();

        if (response.ok) {
            // Hide error, show found card
            errorEl.style.display = 'none';

            // Build initials avatar
            const names = (patient.name || 'P P').split(' ');
            const initials = (names[0]?.[0] || '') + (names[1]?.[0] || '');
            document.getElementById('pf-avatar').textContent = initials.toUpperCase();
            document.getElementById('pf-name').textContent = patient.name;

            // Build meta line
            const dob = patient.date_of_birth ? new Date(patient.date_of_birth).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }) : '—';
            const gender = patient.gender || '—';
            const blood = patient.blood_type || '—';
            document.getElementById('pf-meta').textContent = `DOB: ${dob} · ${gender} · ${blood}`;

            foundCard.style.display = 'flex';

            // Keep hidden field in sync (app.js uses this for form submit)
            document.getElementById('patient-name').value = patient.name;

            // Mark step 1 done
            const step1 = document.getElementById('dstep-1');
            if (step1) { step1.classList.remove('active'); step1.classList.add('done'); }

            updateSubmitStatus();
        } else {
            errorEl.innerHTML = '<i class="fas fa-circle-xmark"></i><span>No patient found with that ID. Please check and try again.</span>';
            errorEl.style.display = 'flex';
            foundCard.style.display = 'none';
            document.getElementById('patient-name').value = '';
            updateSubmitStatus();
        }
    } catch (error) {
        errorEl.innerHTML = `<i class="fas fa-circle-xmark"></i><span>Error: ${error.message}</span>`;
        errorEl.style.display = 'flex';
        foundCard.style.display = 'none';
    } finally {
        btn.innerHTML = originalHTML;
        btn.disabled = false;
    }
}

function clearPatient() {
    document.getElementById('patient-id').value = '';
    document.getElementById('patient-name').value = '';
    document.getElementById('patient-found-card').style.display = 'none';
    document.getElementById('patient-error').style.display = 'none';
    updateStepIndicator(1);
    updateSubmitStatus();
}

// ==================== SYMPTOM TAG INPUT ====================
function initSymptomTagInput() {
    const input = document.getElementById('sym-input');
    if (!input) return;

    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            e.preventDefault();
            addSymptomTag(input.value);
            input.value = '';
            closeSymptomsDropdown();
        }
        if (e.key === ',' || e.key === ';') {
            e.preventDefault();
            addSymptomTag(input.value.replace(/,|;/g, ''));
            input.value = '';
            closeSymptomsDropdown();
        }
        // Backspace removes last tag when input empty
        if (e.key === 'Backspace' && input.value === '' && symptomTags.length > 0) {
            removeSymptomTag(symptomTags[symptomTags.length - 1]);
        }
    });

    input.addEventListener('input', handleSymptomsInput);
}

function addSymptomTag(text) {
    const clean = text.trim().toLowerCase();
    if (!clean || symptomTags.includes(clean)) return;

    symptomTags.push(clean);
    renderSymptomTags();
    syncSymptomsTextarea();
    updateSubmitStatus();

    // Update step 2
    if (symptomTags.length === 1) {
        const step2 = document.getElementById('dstep-2');
        if (step2) { step2.classList.remove('active'); step2.classList.add('done'); }
    }
}

function removeSymptomTag(tag) {
    symptomTags = symptomTags.filter(t => t !== tag);
    renderSymptomTags();
    syncSymptomsTextarea();
    updateSubmitStatus();

    if (symptomTags.length === 0) {
        const step2 = document.getElementById('dstep-2');
        if (step2) { step2.classList.remove('done'); step2.classList.add('active'); }
    }
}

function renderSymptomTags() {
    const area = document.getElementById('sym-tag-area');
    const placeholder = document.getElementById('sym-placeholder');
    const countText = document.getElementById('sym-count-text');

    if (!area) return;

    // Remove existing tags (keep placeholder)
    area.querySelectorAll('.sym-tag').forEach(t => t.remove());

    if (symptomTags.length === 0) {
        if (placeholder) placeholder.style.display = '';
    } else {
        if (placeholder) placeholder.style.display = 'none';
        symptomTags.forEach(tag => {
            const el = document.createElement('span');
            el.className = 'sym-tag';
            el.innerHTML = `${tag} <button type="button" class="sym-tag-remove" onclick="removeSymptomTag('${tag.replace(/'/g, "\\'")}')">×</button>`;
            area.appendChild(el);
        });
    }

    if (countText) countText.textContent = `${symptomTags.length} symptom${symptomTags.length !== 1 ? 's' : ''} added`;
}

function syncSymptomsTextarea() {
    const textarea = document.getElementById('symptoms');
    if (textarea) textarea.value = symptomTags.join(', ');
}

// ==================== AUTOCOMPLETE (wired to sym-input) ====================
async function handleSymptomsInput(e) {
    const input = e.target;
    const suggestionsDiv = document.getElementById('symptoms-suggestions');
    const currentText = input.value.trim();

    if (currentText.length < 2) {
        suggestionsDiv.classList.remove('active');
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/diagnosis/symptoms/search?q=${encodeURIComponent(currentText)}`, {
            headers: setAuthHeaders()
        });
        const data = await response.json();

        if (data.symptoms && data.symptoms.length > 0) {
            suggestionsDiv.innerHTML = '';
            data.symptoms.forEach(symptom => {
                const div = document.createElement('div');
                div.textContent = symptom;
                div.onclick = () => {
                    addSymptomTag(symptom);
                    input.value = '';
                    suggestionsDiv.classList.remove('active');
                    input.focus();
                };
                suggestionsDiv.appendChild(div);
            });
            suggestionsDiv.classList.add('active');
        } else {
            suggestionsDiv.classList.remove('active');
        }
    } catch (error) {
        suggestionsDiv.classList.remove('active');
    }
}

function closeSymptomsDropdown(e) {
    const suggestionsDiv = document.getElementById('symptoms-suggestions');
    const symInput = document.getElementById('sym-input');
    if (!suggestionsDiv) return;
    if (e && symInput && symInput.contains(e.target)) return;
    if (e && suggestionsDiv.contains(e.target)) return;
    suggestionsDiv.classList.remove('active');
}

// ==================== DIAGNOSIS ====================
async function handleDiagnosis(e) {
    e.preventDefault();

    const registration_id = document.getElementById('patient-id').value;
    const symptoms = document.getElementById('symptoms').value;
    const clinical_notes = document.getElementById('clinical-notes').value;

    if (!registration_id) {
        showInlineError('Please search for and verify a patient first.');
        return;
    }
    if (!symptoms || symptomTags.length === 0) {
        showInlineError('Please add at least one symptom before running diagnosis.');
        return;
    }

    const btn = document.getElementById('run-diagnosis-btn');
    const originalHTML = btn.innerHTML;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Analysing symptoms...';
    btn.disabled = true;
    btn.classList.add('btn-loading');

    try {
        const response = await fetch(`${API_BASE}/diagnosis/predict`, {
            method: 'POST',
            headers: setAuthHeaders(),
            body: JSON.stringify({
                registration_id: parseInt(registration_id),
                symptoms: symptoms,
                clinical_notes: clinical_notes,
                top_k: 5
            })
        });

        const result = await response.json();

        if (response.ok) {
            displayDiagnosisResult(result.primary_diagnosis, result.differential_diagnoses, result.treatment);
            loadDashboard();
            updateStepIndicator(4);
        } else {
            showInlineError('Error: ' + (result.error || 'Diagnosis failed. Please try again.'));
        }
    } catch (error) {
        showInlineError('Network error: ' + error.message);
    } finally {
        btn.innerHTML = originalHTML;
        btn.disabled = false;
        btn.classList.remove('btn-loading');
    }
}

function showInlineError(message) {
    const errorEl = document.getElementById('patient-error');
    if (errorEl) {
        errorEl.innerHTML = `<i class="fas fa-circle-xmark"></i><span>${message}</span>`;
        errorEl.style.display = 'flex';
        errorEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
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

    // Store for PDF trigger
    _lastPrimaryDisease = primaryDiagnosis.disease;

    const alternativesDiv = document.getElementById('differential-diagnoses');
    if (alternativesDiv && differentialDiagnoses && differentialDiagnoses.length > 0) {
        const top3 = differentialDiagnoses.slice(0, 3);
        _lastAltDiseases = top3.map(d => d.disease).join('|');

        alternativesDiv.innerHTML = `
            <h4>Differential Diagnoses — Top Alternatives</h4>
            <ul>
                ${top3.map((d, i) => `
                    <li>
                        <span style="font-weight:600;color:#78716C;min-width:20px;">${i + 2}.</span>
                        <span style="flex:1;font-weight:500;">${d.disease}</span>
                        <span style="color:#A8A29E;font-size:12px;">Confidence: ${d.confidence}%</span>
                        <span class="risk-badge ${d.risk_level.toLowerCase()}" style="font-size:10px;padding:2px 8px;">${d.risk_level}</span>
                    </li>
                `).join('')}
            </ul>
        `;
        alternativesDiv.style.display = 'block';
    }

    resultDiv.style.display = 'block';
    resultDiv.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// ==================== PDF REPORT ====================
function triggerPDFReport() {
    if (!_lastPrimaryDisease) {
        alert('Please run a diagnosis first.');
        return;
    }
    generateClinicalPDFReport(_lastPrimaryDisease, _lastAltDiseases);
}

async function generateClinicalPDFReport(primaryDisease, altDiseases) {
    const registration_id = document.getElementById('patient-id').value;
    const symptoms = document.getElementById('symptoms').value;
    const clinical_notes = document.getElementById('clinical-notes').value;

    const diseases = [primaryDisease, ...altDiseases.split('|').filter(d => d)].slice(0, 3);

    if (!registration_id) {
        alert('Patient ID is missing.');
        return;
    }

    const btn = document.getElementById('pdf-report-btn');
    const originalHTML = btn.innerHTML;
    btn.disabled = true;
    btn.classList.add('btn-loading');
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Generating PDF (5–10 mins)...';

    try {
        const response = await fetch(`${API_BASE}/diagnosis/generate-report`, {
            method: 'POST',
            headers: setAuthHeaders(),
            body: JSON.stringify({
                registration_id: parseInt(registration_id),
                predicted_diseases: diseases,
                symptoms: symptoms,
                clinical_notes: clinical_notes
            })
        });

        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.href = url;
            link.download = `CDSS_Report_${diseases[0].replace(/\s+/g, '_')}_${new Date().getTime()}.pdf`;
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            setTimeout(() => window.URL.revokeObjectURL(url), 1000);
            showMessage('result-message', 'PDF downloaded successfully!', 'success');
        } else {
            const error = await response.json();
            alert('Failed to generate report: ' + error.error);
        }
    } catch (error) {
        alert('Error: ' + error.message);
    } finally {
        btn.disabled = false;
        btn.classList.remove('btn-loading');
        btn.innerHTML = originalHTML;
    }
}

// ==================== HISTORY ====================
async function loadHistory() {
    try {
        const response = await fetch(`${API_BASE}/diagnosis?per_page=50`, {
            headers: setAuthHeaders()
        });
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
        row.style.display = row.textContent.toLowerCase().includes(query) ? '' : 'none';
    });
}

// ==================== ORDERS ====================
function showOrderForm() {
    alert('Orders feature coming soon!');
}

// ==================== REPORTS ====================
function generateReport(type) {
    const names = {
        demographics: 'Patient Demographics Report',
        diseases: 'Disease Distribution Report',
        monthly: 'Monthly Statistics Report',
        risk: 'Risk Analysis Report'
    };
    alert(`Generating ${names[type]}...`);
}

// ==================== ADMIN ====================
function backupDatabase() { alert('Backup initiated. This may take a few minutes...'); }
function optimizeDatabase() { alert('Database optimization started...'); }
function trainModel() { alert('Model retraining started. This may take 5–10 minutes...'); }
function viewModelStats() {
    alert('Model Statistics:\n\nAlgorithm: RandomForest\nAccuracy: 65%\nFeatures: 378 symptoms\nClasses: 726 diseases\nTraining Samples: 50,000');
}
function manageUsers() { alert('User management interface coming soon!'); }
function viewLogs() { alert('Activity logs and audit trail coming soon!'); }
function resetPasswords() { alert('Password reset: Coming soon!'); }
function viewAuditLog() { alert('Audit trail: Coming soon!'); }

// ==================== UTILITY ====================
function showMessage(elementId, text, type) {
    const el = document.getElementById(elementId);
    if (!el) return;
    el.textContent = text;
    el.className = `message ${type}`;
    el.style.display = 'flex';
    setTimeout(() => { el.className = 'message'; el.style.display = 'none'; }, 5000);
}