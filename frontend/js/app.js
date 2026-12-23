/* ==================== CDSS Main Application JavaScript ==================== */

// Use the same origin when served by Flask (port 5000), else local Flask API
const API_BASE = (window.location.port === '5000')
    ? window.location.origin + '/api'
    : 'http://localhost:5000/api';

// Global symptom tag state
let symptomTags = [];
// Current autocomplete suggestions and highlighted index
let symSuggestions = [];
let symActiveIndex = -1;
// Store primary + differentials for PDF button
let _lastPrimaryDisease = '';
let _lastAltDiseases = '';
// Patient name search suggestions
let patientSuggestions = [];
let patientActiveIndex = -1;
let patientSearchTimer = null;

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
    initSymptomTagInput();
    updateSubmitStatus();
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

    // Retry button in the results panel
    const retryBtn = document.getElementById('results-retry-btn');
    if (retryBtn) {
        retryBtn.addEventListener('click', () => {
            document.getElementById('diagnosis-form').requestSubmit();
        });
    }

    // Retry button for the recent AI results table
    const recentRetryBtn = document.getElementById('recent-retry-btn');
    if (recentRetryBtn) {
        recentRetryBtn.addEventListener('click', loadDashboard);
    }

    // Patient field: find by registration ID or by name
    const patientIdInput = document.getElementById('patient-id');
    if (patientIdInput) {
        patientIdInput.addEventListener('keydown', (e) => {
            if (e.key === 'ArrowDown') {
                if (patientSuggestions.length > 0) {
                    e.preventDefault();
                    patientActiveIndex = (patientActiveIndex + 1) % patientSuggestions.length;
                    highlightPatientSuggestion(patientActiveIndex);
                }
                return;
            }
            if (e.key === 'ArrowUp') {
                if (patientSuggestions.length > 0) {
                    e.preventDefault();
                    patientActiveIndex = patientActiveIndex <= 0 ? patientSuggestions.length - 1 : patientActiveIndex - 1;
                    highlightPatientSuggestion(patientActiveIndex);
                }
                return;
            }
            if (e.key === 'Escape') {
                closePatientSuggestions();
                return;
            }
            if (e.key === 'Enter') {
                e.preventDefault();
                if (patientActiveIndex >= 0 && patientSuggestions[patientActiveIndex]) {
                    selectPatient(patientSuggestions[patientActiveIndex]);
                } else {
                    loadPatientInfo();
                }
            }
        });
        patientIdInput.addEventListener('input', () => {
            clearTimeout(patientSearchTimer);
            patientSearchTimer = setTimeout(searchPatientsByName, 250);
        });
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
    document.addEventListener('click', closePatientSuggestions);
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

// ==================== DATE ====================
function updateTimestamp() {
    const el = document.getElementById('timestamp');
    if (!el) return;
    el.textContent = new Date().toLocaleDateString('en-GB', {
        weekday: 'short', day: 'numeric', month: 'short', year: 'numeric'
    });
}

function formatResultDate(value) {
    if (!value) return '—';
    const date = new Date(value);
    if (isNaN(date.getTime())) return '—';
    return date.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' });
}

function sentenceCase(text) {
    const value = String(text || '').trim().toLowerCase();
    if (!value) return '';
    return value.charAt(0).toUpperCase() + value.slice(1);
}

// ==================== SUBMIT STATE ====================
function updateSubmitStatus() {
    const foundCard = document.getElementById('patient-found-card');
    const patientVerified = !!foundCard && !foundCard.hidden;
    const symCount = symptomTags.length;
    const statusText = document.getElementById('diag-status-text');
    const btn = document.getElementById('run-diagnosis-btn');

    let msg = '';
    let ready = false;

    if (patientVerified && symCount > 0) {
        ready = true;
    } else if (!patientVerified && symCount === 0) {
        msg = 'Add a patient and at least one symptom';
    } else if (!patientVerified) {
        msg = 'Add a patient to run the analysis';
    } else {
        msg = 'Add at least one symptom';
    }

    if (statusText) statusText.textContent = msg;
    if (btn) btn.disabled = !ready;
}

// ==================== DASHBOARD ====================
function setRecentState(state) {
    const loading = document.getElementById('recent-loading');
    const error = document.getElementById('recent-error');
    const empty = document.getElementById('recent-empty');
    const wrap = document.getElementById('recent-table-wrap');
    if (loading) loading.hidden = state !== 'loading';
    if (error) error.hidden = state !== 'error';
    if (empty) empty.hidden = state !== 'empty';
    if (wrap) wrap.hidden = state !== 'table';
}

// One analysis saves up to 3 diagnosis rows. Group rows from the same patient
// with the same symptoms and a close date so one analysis shows as one row.
function groupRecentAnalyses(rows) {
    const sorted = [...rows].sort(
        (a, b) => new Date(b.diagnosis_date).getTime() - new Date(a.diagnosis_date).getTime()
    );
    const groups = [];

    sorted.forEach(row => {
        const time = new Date(row.diagnosis_date).getTime();
        const group = groups.find(g =>
            g.registration_id === row.registration_id &&
            (g.symptoms || '') === (row.symptoms || '') &&
            Math.abs(g.latestTime - time) <= 10000
        );
        if (group) {
            group.items.push(row);
            group.latestTime = Math.max(group.latestTime, time);
        } else {
            groups.push({
                registration_id: row.registration_id,
                symptoms: row.symptoms,
                latestTime: time,
                items: [row]
            });
        }
    });

    return groups.map(group => {
        const top = [...group.items].sort(
            (a, b) => (Number(b.confidence) || 0) - (Number(a.confidence) || 0)
        )[0];
        return { ...top, moreCount: group.items.length - 1 };
    }).sort(
        (a, b) => new Date(b.diagnosis_date).getTime() - new Date(a.diagnosis_date).getTime()
    );
}

function openPatientHistory(patientName) {
    const input = document.getElementById('search-patient');
    if (input) input.value = patientName || '';
    switchTab('history');
}

function renderRecentResults(groups) {
    const body = document.getElementById('recent-body');
    if (!body) return;
    body.innerHTML = '';

    if (!groups.length) {
        setRecentState('empty');
        return;
    }

    groups.forEach(group => {
        const tr = document.createElement('tr');
        tr.tabIndex = 0;
        tr.addEventListener('click', (e) => {
            if (e.target.closest('a')) return;
            openPatientHistory(group.patient_name);
        });
        tr.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                openPatientHistory(group.patient_name);
            }
        });

        const tdPatient = document.createElement('td');
        tdPatient.className = 'col-patient';
        const link = document.createElement('a');
        link.href = '#';
        link.className = 'patient-link';
        link.textContent = group.patient_name || 'Unknown patient';
        link.addEventListener('click', (e) => {
            e.preventDefault();
            openPatientHistory(group.patient_name);
        });
        tdPatient.appendChild(link);

        const tdCondition = document.createElement('td');
        tdCondition.className = 'col-condition';
        tdCondition.appendChild(document.createTextNode(sentenceCase(group.disease)));
        if (group.moreCount > 0) {
            const more = document.createElement('span');
            more.className = 'more-count';
            more.textContent = `+${group.moreCount} more`;
            tdCondition.appendChild(more);
        }

        const tdConfidence = document.createElement('td');
        tdConfidence.className = 'col-confidence';
        tdConfidence.textContent = `${Math.round(Number(group.confidence) || 0)}%`;

        const tdRisk = document.createElement('td');
        tdRisk.className = 'col-risk';
        const riskLevel = (group.risk_level || 'LOW').toUpperCase();
        const risk = document.createElement('span');
        risk.className = `risk-label risk-${riskLevel.toLowerCase()}`;
        risk.textContent = riskLevel.charAt(0) + riskLevel.slice(1).toLowerCase();
        tdRisk.appendChild(risk);

        const tdDate = document.createElement('td');
        tdDate.className = 'col-date';
        tdDate.textContent = formatResultDate(group.diagnosis_date);

        tr.append(tdPatient, tdCondition, tdConfidence, tdRisk, tdDate);
        body.appendChild(tr);
    });

    setRecentState('table');
}

async function loadDashboard() {
    setRecentState('loading');
    try {
        const headers = setAuthHeaders();
        const [patientsRes, diagnosesRes] = await Promise.all([
            fetch(`${API_BASE}/patients`, { headers }),
            fetch(`${API_BASE}/diagnosis?per_page=50`, { headers })
        ]);

        if (!patientsRes.ok || !diagnosesRes.ok) {
            throw new Error('Could not load dashboard data');
        }

        const patients = await patientsRes.json();
        const diagnoses = await diagnosesRes.json();

        document.getElementById('total-patients').textContent = patients.total || 0;

        const rows = Array.isArray(diagnoses.diagnoses) ? diagnoses.diagnoses : [];
        const groups = groupRecentAnalyses(rows);

        // Only show the latest 8 analyses
        renderRecentResults(groups.slice(0, 8));

        // analysis_total counts grouped analyses across the full history.
        const analysesTotal = (typeof diagnoses.analysis_total === 'number')
            ? diagnoses.analysis_total
            : groups.length;
        document.getElementById('total-diagnoses').textContent = analysesTotal;

        const critical = (typeof diagnoses.critical_total === 'number')
            ? diagnoses.critical_total
            : rows.filter(d => (d.risk_level || '').toUpperCase() === 'CRITICAL').length;
        const criticalEl = document.getElementById('critical-cases');
        criticalEl.textContent = critical;
        criticalEl.classList.toggle('is-critical', critical > 0);
    } catch (error) {
        console.error('Error loading dashboard:', error);
        setRecentState('error');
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
            showMessage('registration-message', `Patient registered. ID: ${result.patient.registration_id}`, 'success');
            form.reset();
            setTimeout(loadDashboard, 1000);
        } else {
            showMessage('registration-message', result.error || 'Registration failed', 'error');
        }
    } catch (error) {
        showMessage('registration-message', 'Error: ' + error.message, 'error');
    }
}

// ==================== PATIENT LOOKUP ====================
function showPatientError(html) {
    const errorEl = document.getElementById('patient-error');
    if (!errorEl) return;
    errorEl.innerHTML = html;
    errorEl.hidden = false;
}

function hidePatientError() {
    const errorEl = document.getElementById('patient-error');
    if (errorEl) errorEl.hidden = true;
}

function showPatientNotFound(message) {
    showPatientError(
        `<span>${message} <button type="button" class="link-btn" onclick="switchTab('registration')">Register a new patient</button></span>`
    );
    document.getElementById('patient-found-card').hidden = true;
    document.getElementById('patient-search-row').hidden = false;
    document.getElementById('patient-name').value = '';
    updateSubmitStatus();
}

function selectPatient(patient) {
    hidePatientError();
    closePatientSuggestions();

    const input = document.getElementById('patient-id');
    if (input) input.value = patient.registration_id;

    document.getElementById('pf-name').textContent = patient.name || '—';
    document.getElementById('pf-age').textContent = (patient.age !== null && patient.age !== undefined && patient.age !== '') ? patient.age : '—';
    document.getElementById('pf-sex').textContent = patient.gender || 'Not recorded';
    document.getElementById('pf-id').textContent = patient.registration_id;
    document.getElementById('pf-allergies').textContent = patient.allergies || 'None recorded';

    document.getElementById('patient-found-card').hidden = false;
    document.getElementById('patient-search-row').hidden = true;

    // Keep hidden field in sync (app.js uses this for form submit)
    document.getElementById('patient-name').value = patient.name || '';

    updateSubmitStatus();
}

async function loadPatientInfo() {
    const patientQuery = document.getElementById('patient-id').value.trim();
    const foundCard = document.getElementById('patient-found-card');
    const searchRow = document.getElementById('patient-search-row');

    closePatientSuggestions();

    if (!patientQuery) {
        showPatientError('<span>Enter a patient name or registration ID first.</span>');
        foundCard.hidden = true;
        searchRow.hidden = false;
        document.getElementById('patient-name').value = '';
        updateSubmitStatus();
        return;
    }

    // Loading state on button
    const btn = document.getElementById('find-patient-btn');
    const originalHTML = btn.innerHTML;
    btn.textContent = 'Searching...';
    btn.disabled = true;

    try {
        if (/^\d+$/.test(patientQuery)) {
            const response = await fetch(`${API_BASE}/patients/${patientQuery}`, {
                headers: setAuthHeaders()
            });
            const patient = await response.json();

            if (response.ok) {
                selectPatient(patient);
            } else {
                const message = response.status === 404
                    ? 'No patient found with that ID.'
                    : (patient.error || 'Could not load the patient.');
                showPatientNotFound(message);
            }
        } else {
            const response = await fetch(`${API_BASE}/patients/search/by-name?q=${encodeURIComponent(patientQuery)}`, {
                headers: setAuthHeaders()
            });
            const data = await response.json();

            if (!response.ok) {
                showPatientNotFound(data.error || 'Could not search patients.');
            } else {
                const patients = data.patients || [];
                if (patients.length === 0) {
                    showPatientNotFound('No patient found with that name.');
                } else if (patients.length === 1) {
                    selectPatient(patients[0]);
                } else {
                    renderPatientSuggestions(patients);
                    showPatientError(`<span>${patients.length} patients match that name. Select one from the list.</span>`);
                    foundCard.hidden = true;
                    searchRow.hidden = false;
                    document.getElementById('patient-name').value = '';
                    updateSubmitStatus();
                }
            }
        }
    } catch (error) {
        showPatientError('<span>Connection error. Check the server and try again.</span>');
        foundCard.hidden = true;
        searchRow.hidden = false;
        document.getElementById('patient-name').value = '';
        updateSubmitStatus();
    } finally {
        btn.innerHTML = originalHTML;
        btn.disabled = false;
    }
}

// ==================== PATIENT NAME SUGGESTIONS ====================
async function searchPatientsByName() {
    const input = document.getElementById('patient-id');
    if (!input) return;
    const value = input.value.trim();

    if (!value || /^\d+$/.test(value) || value.length < 2) {
        closePatientSuggestions();
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/patients/search/by-name?q=${encodeURIComponent(value)}`, {
            headers: setAuthHeaders()
        });
        const data = await response.json();

        // Ignore stale responses when the user typed more
        if (input.value.trim() !== value) return;

        if (response.ok && data.patients && data.patients.length > 0) {
            renderPatientSuggestions(data.patients);
        } else {
            closePatientSuggestions();
        }
    } catch (error) {
        closePatientSuggestions();
    }
}

function renderPatientSuggestions(patients) {
    const box = document.getElementById('patient-suggestions');
    const input = document.getElementById('patient-id');
    if (!box || !input) return;

    patientSuggestions = patients;
    patientActiveIndex = -1;
    box.innerHTML = '';

    patients.forEach((patient, index) => {
        const div = document.createElement('div');
        div.id = `patient-option-${index}`;
        div.className = 'patient-suggestion';
        div.setAttribute('role', 'option');
        div.setAttribute('aria-selected', 'false');

        const name = document.createElement('span');
        name.textContent = patient.name || 'Unnamed patient';

        const meta = document.createElement('span');
        meta.className = 'patient-suggestion-id';
        const age = (patient.age !== null && patient.age !== undefined && patient.age !== '') ? ` · ${patient.age} yrs` : '';
        const sex = patient.gender ? ` · ${patient.gender}` : '';
        meta.textContent = `ID ${patient.registration_id}${age}${sex}`;

        div.appendChild(name);
        div.appendChild(meta);
        div.addEventListener('mousedown', (ev) => ev.preventDefault());
        div.addEventListener('click', () => selectPatient(patient));
        box.appendChild(div);
    });

    box.classList.add('active');
    input.setAttribute('aria-expanded', 'true');
}

function highlightPatientSuggestion(index) {
    const box = document.getElementById('patient-suggestions');
    const input = document.getElementById('patient-id');
    if (!box) return;

    box.querySelectorAll('[role="option"]').forEach((el, i) => {
        const active = i === index;
        el.classList.toggle('selected', active);
        el.setAttribute('aria-selected', active ? 'true' : 'false');
        if (active) el.scrollIntoView({ block: 'nearest' });
    });

    if (input) {
        if (index >= 0) input.setAttribute('aria-activedescendant', `patient-option-${index}`);
        else input.removeAttribute('aria-activedescendant');
    }
}

function closePatientSuggestions(e) {
    const box = document.getElementById('patient-suggestions');
    const input = document.getElementById('patient-id');
    if (!box) return;
    if (e && input && input.contains(e.target)) return;
    if (e && box.contains(e.target)) return;
    box.classList.remove('active');
    box.innerHTML = '';
    patientSuggestions = [];
    patientActiveIndex = -1;
    if (input) {
        input.setAttribute('aria-expanded', 'false');
        input.removeAttribute('aria-activedescendant');
    }
}

function clearPatient() {
    document.getElementById('patient-id').value = '';
    document.getElementById('patient-name').value = '';
    document.getElementById('patient-found-card').hidden = true;
    hidePatientError();
    closePatientSuggestions();
    document.getElementById('patient-search-row').hidden = false;
    updateSubmitStatus();
    const input = document.getElementById('patient-id');
    if (input) input.focus();
}

// ==================== SYMPTOM TAG INPUT ====================
function initSymptomTagInput() {
    const input = document.getElementById('sym-input');
    const combobox = document.getElementById('sym-combobox');
    if (!input) return;

    if (combobox) {
        combobox.addEventListener('click', (e) => {
            if (e.target.closest('.sym-tag-remove')) return;
            input.focus();
        });
    }

    input.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowDown') {
            if (symSuggestions.length > 0) {
                e.preventDefault();
                symActiveIndex = (symActiveIndex + 1) % symSuggestions.length;
                highlightSuggestion(symActiveIndex);
            }
            return;
        }
        if (e.key === 'ArrowUp') {
            if (symSuggestions.length > 0) {
                e.preventDefault();
                symActiveIndex = symActiveIndex <= 0 ? symSuggestions.length - 1 : symActiveIndex - 1;
                highlightSuggestion(symActiveIndex);
            }
            return;
        }
        if (e.key === 'Escape') {
            closeSymptomsDropdown();
            return;
        }
        if (e.key === 'Enter') {
            e.preventDefault();
            if (symActiveIndex >= 0 && symSuggestions[symActiveIndex]) {
                addSymptomTag(symSuggestions[symActiveIndex]);
            } else if (input.value.trim()) {
                addSymptomTag(input.value);
            }
            input.value = '';
            closeSymptomsDropdown();
            return;
        }
        if (e.key === ',' || e.key === ';') {
            e.preventDefault();
            if (input.value.trim()) {
                addSymptomTag(input.value.replace(/[,;]/g, ''));
            }
            input.value = '';
            closeSymptomsDropdown();
            return;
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
}

function removeSymptomTag(tag) {
    symptomTags = symptomTags.filter(t => t !== tag);
    renderSymptomTags();
    syncSymptomsTextarea();
    updateSubmitStatus();
}

function renderSymptomTags() {
    const area = document.getElementById('sym-tag-area');
    if (!area) return;

    area.innerHTML = '';

    symptomTags.forEach(tag => {
        const el = document.createElement('span');
        el.className = 'sym-tag';

        const label = document.createElement('span');
        label.textContent = tag;

        const removeBtn = document.createElement('button');
        removeBtn.type = 'button';
        removeBtn.className = 'sym-tag-remove';
        removeBtn.setAttribute('aria-label', `Remove ${tag}`);
        removeBtn.textContent = '×';
        removeBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            removeSymptomTag(tag);
            const input = document.getElementById('sym-input');
            if (input) input.focus();
        });

        el.appendChild(label);
        el.appendChild(removeBtn);
        area.appendChild(el);
    });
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

    symActiveIndex = -1;

    if (currentText.length < 2) {
        symSuggestions = [];
        closeSymptomsDropdown();
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/diagnosis/symptoms/search?q=${encodeURIComponent(currentText)}`, {
            headers: setAuthHeaders()
        });
        const data = await response.json();

        // Ignore stale responses when the user typed more
        if (input.value.trim() !== currentText) return;

        if (data.symptoms && data.symptoms.length > 0) {
            symSuggestions = data.symptoms;
            suggestionsDiv.innerHTML = '';
            symSuggestions.forEach((symptom, index) => {
                const div = document.createElement('div');
                div.textContent = symptom;
                div.id = `sym-option-${index}`;
                div.setAttribute('role', 'option');
                div.setAttribute('aria-selected', 'false');
                div.addEventListener('mousedown', (ev) => ev.preventDefault());
                div.addEventListener('click', () => {
                    addSymptomTag(symptom);
                    input.value = '';
                    closeSymptomsDropdown();
                    input.focus();
                });
                suggestionsDiv.appendChild(div);
            });
            suggestionsDiv.classList.add('active');
            input.setAttribute('aria-expanded', 'true');
        } else {
            symSuggestions = [];
            closeSymptomsDropdown();
        }
    } catch (error) {
        symSuggestions = [];
        closeSymptomsDropdown();
    }
}

function highlightSuggestion(index) {
    const suggestionsDiv = document.getElementById('symptoms-suggestions');
    const input = document.getElementById('sym-input');
    if (!suggestionsDiv) return;

    suggestionsDiv.querySelectorAll('[role="option"]').forEach((el, i) => {
        const active = i === index;
        el.classList.toggle('selected', active);
        el.setAttribute('aria-selected', active ? 'true' : 'false');
        if (active) el.scrollIntoView({ block: 'nearest' });
    });

    if (input) {
        if (index >= 0) input.setAttribute('aria-activedescendant', `sym-option-${index}`);
        else input.removeAttribute('aria-activedescendant');
    }
}

function closeSymptomsDropdown(e) {
    const suggestionsDiv = document.getElementById('symptoms-suggestions');
    const symInput = document.getElementById('sym-input');
    if (!suggestionsDiv) return;
    if (e && symInput && symInput.contains(e.target)) return;
    if (e && suggestionsDiv.contains(e.target)) return;
    suggestionsDiv.classList.remove('active');
    suggestionsDiv.innerHTML = '';
    symSuggestions = [];
    symActiveIndex = -1;
    if (symInput) {
        symInput.setAttribute('aria-expanded', 'false');
        symInput.removeAttribute('aria-activedescendant');
    }
}

// ==================== RESULTS STATES ====================
function setResultsState(state) {
    const empty = document.getElementById('results-empty');
    const loading = document.getElementById('results-loading');
    const error = document.getElementById('results-error');
    const content = document.getElementById('diagnosis-result');

    if (empty) empty.hidden = state !== 'empty';
    if (loading) loading.hidden = state !== 'loading';
    if (error) error.hidden = state !== 'error';
    if (content) content.hidden = state !== 'content';

    // Primary condition panel below the form: shows the analysis animation,
    // then the primary condition details and the PDF button.
    const panel = document.getElementById('primary-panel');
    const panelLoading = document.getElementById('primary-loading');
    const panelContent = document.getElementById('primary-content');
    const showPanel = state === 'loading' || state === 'content';

    if (panel) panel.hidden = !showPanel;
    if (panelLoading) panelLoading.hidden = state !== 'loading';
    if (panelContent) panelContent.hidden = state !== 'content';
}

function showResultsError(message) {
    const text = document.getElementById('results-error-text');
    if (text) text.textContent = message;
    const retry = document.getElementById('results-retry-btn');
    if (retry) retry.hidden = false;
    setResultsState('error');
}

// ==================== DIAGNOSIS ====================
async function handleDiagnosis(e) {
    if (e) e.preventDefault();

    const registration_id = document.getElementById('patient-id').value;
    const symptoms = document.getElementById('symptoms').value;
    const clinical_notes = document.getElementById('clinical-notes').value;

    if (!registration_id || document.getElementById('patient-found-card').hidden) {
        showPatientError('<span>Find and confirm a patient first.</span>');
        return;
    }
    if (!symptoms || symptomTags.length === 0) {
        showPatientError('<span>Add at least one symptom before running the analysis.</span>');
        return;
    }

    const btn = document.getElementById('run-diagnosis-btn');
    const originalText = btn.textContent;
    btn.textContent = 'Analysing...';
    btn.disabled = true;
    setResultsState('loading');

    // Bring the analysis animation into view on every screen size.
    const loadingPanel = document.getElementById('primary-panel');
    if (loadingPanel) {
        loadingPanel.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }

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
            displayDiagnosisResult(
                result.primary_diagnosis,
                result.differential_diagnoses || [],
                result.treatment,
                result.all_predictions
            );
            loadDashboard();
        } else {
            showResultsError(result.error || 'Analysis failed. Please try again.');
        }
    } catch (error) {
        showResultsError('Connection error. Check the server and try again.');
    } finally {
        btn.textContent = originalText;
        updateSubmitStatus();
    }
}

function showInlineError(message) {
    showPatientError(`<span>${message}</span>`);
}

// Render clinical text as clean paragraphs and bullet lists.
function renderClinicalText(container, text) {
    if (!container) return;
    container.innerHTML = '';

    const clean = String(text || '')
        .replace(/\r\n?/g, '\n')
        .replace(/\*\*|__|`/g, '')
        .replace(/^[#\s>]+/gm, '');

    let list = null;
    const flushList = () => {
        if (list && list.children.length) container.appendChild(list);
        list = null;
    };

    clean.split('\n').forEach(line => {
        const trimmed = line.trim();
        if (!trimmed) {
            flushList();
            return;
        }
        // Skip markdown table rules such as |---|---|
        if (/^[\s\-|:]+$/.test(trimmed)) return;

        const bullet = trimmed.match(/^(?:[-*\u2022]\s+|\d+[.)]\s+)(.*)$/);
        if (bullet) {
            if (!list) {
                list = document.createElement('ul');
                container.appendChild(list);
            }
            const li = document.createElement('li');
            li.textContent = bullet[1].trim();
            list.appendChild(li);
        } else {
            flushList();
            const p = document.createElement('p');
            p.textContent = trimmed;
            container.appendChild(p);
        }
    });
    flushList();
}

function displayDiagnosisResult(primaryDiagnosis, differentialDiagnoses, treatment, allPredictions) {
    const risk = (primaryDiagnosis.risk_level || 'LOW').toLowerCase();

    document.getElementById('result-disease').textContent = primaryDiagnosis.disease;
    document.getElementById('result-confidence').textContent = primaryDiagnosis.confidence + '%';
    document.getElementById('result-risk').textContent = primaryDiagnosis.risk_level;
    renderClinicalText(document.getElementById('result-treatment'), (treatment && treatment.treatment) || 'Consult specialist');
    renderClinicalText(document.getElementById('result-medication'), (treatment && treatment.medication) || 'As prescribed');

    const badge = document.getElementById('risk-badge');
    badge.textContent = primaryDiagnosis.risk_level;
    badge.className = `risk-badge ${risk}`;

    // Store for PDF trigger
    _lastPrimaryDisease = primaryDiagnosis.disease;

    const ranked = Array.isArray(allPredictions) && allPredictions.length > 0
        ? allPredictions.slice(0, 5)
        : [primaryDiagnosis, ...(differentialDiagnoses || [])].slice(0, 5);

    _lastAltDiseases = ranked.slice(1).map(d => d.disease).join('|');

    const list = document.getElementById('differential-diagnoses');
    if (list) {
        list.innerHTML = '';
        ranked.forEach((item, index) => {
            const li = document.createElement('li');
            li.className = 'result-item';

            const score = Math.max(0, Math.min(100, Number(item.confidence) || 0));

            const name = document.createElement('span');
            name.className = 'result-item-name';
            name.textContent = item.disease;

            const scoreWrap = document.createElement('span');
            scoreWrap.className = 'result-item-score';

            const scoreNum = document.createElement('span');
            scoreNum.className = 'score-number';
            scoreNum.textContent = `${item.confidence}%`;

            const bar = document.createElement('span');
            bar.className = 'score-bar';
            bar.setAttribute('aria-hidden', 'true');
            const fill = document.createElement('span');
            fill.className = 'score-bar-fill';
            fill.style.width = score + '%';
            bar.appendChild(fill);

            scoreWrap.appendChild(scoreNum);
            scoreWrap.appendChild(bar);

            const row = document.createElement('div');
            row.className = 'result-item-row';
            row.appendChild(name);
            row.appendChild(scoreWrap);
            li.appendChild(row);

            if (Array.isArray(item.matching_symptoms) && item.matching_symptoms.length > 0) {
                const match = document.createElement('p');
                match.className = 'result-item-match';
                match.textContent = `Matching symptoms: ${item.matching_symptoms.join(', ')}`;
                li.appendChild(match);
            }

            list.appendChild(li);
        });
    }

    setResultsState('content');

    // Keep the primary condition in view after the result replaces the animation.
    const contentPanel = document.getElementById('primary-panel');
    if (contentPanel) {
        contentPanel.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
}

// ==================== PDF REPORT ====================
function triggerPDFReport() {
    if (!_lastPrimaryDisease) {
        alert('Please run an analysis first.');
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
    const overlay = document.getElementById('pdf-overlay');
    const originalHTML = btn ? btn.innerHTML : '';
    const hideOverlay = () => { if (overlay) overlay.hidden = true; };

    if (btn) {
        btn.disabled = true;
        btn.classList.add('btn-loading');
        btn.textContent = 'Generating PDF...';
    }
    if (overlay) overlay.hidden = false;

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
            hideOverlay();
            showMessage('result-message', 'PDF downloaded successfully.', 'success');
        } else {
            let message = 'Failed to generate the report.';
            try {
                const error = await response.json();
                if (error && error.error) message = 'Failed to generate report: ' + error.error;
            } catch (e) { /* response was not JSON */ }
            hideOverlay();
            showMessage('result-message', message, 'error');
        }
    } catch (error) {
        hideOverlay();
        showMessage('result-message', 'Error: ' + error.message, 'error');
    } finally {
        hideOverlay();
        if (btn) {
            btn.disabled = false;
            btn.classList.remove('btn-loading');
            btn.innerHTML = originalHTML;
        }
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
        applyHistorySearch();
    } catch (error) {
        console.error('Error loading history:', error);
    }
}

function applyHistorySearch() {
    const input = document.getElementById('search-patient');
    const query = input ? input.value.toLowerCase() : '';
    document.querySelectorAll('#history-body tr').forEach(row => {
        row.style.display = row.textContent.toLowerCase().includes(query) ? '' : 'none';
    });
}

function searchHistory() {
    applyHistorySearch();
}

// ==================== ORDERS ====================
function showOrderForm() {
    alert('Orders feature coming soon!');
}

// ==================== REPORTS ====================
const REPORT_NAMES = {
    demographics: 'Patient demographics report',
    diseases: 'Disease distribution report',
    monthly: 'Monthly statistics report',
    risk: 'Risk analysis report'
};

async function generateReport(type) {
    const name = REPORT_NAMES[type];
    if (!name) return;

    try {
        const response = await fetch(`${API_BASE}/reports/${type}`, {
            headers: setAuthHeaders()
        });

        if (!response.ok) {
            let message = 'Could not generate the report.';
            try {
                const error = await response.json();
                if (error && error.error) message = 'Could not generate the report: ' + error.error;
            } catch (e) { /* response was not JSON */ }
            showMessage('reports-message', message, 'error');
            return;
        }

        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `${name.replace(/\s+/g, '_').toLowerCase()}_${new Date().toISOString().slice(0, 10)}.csv`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        setTimeout(() => window.URL.revokeObjectURL(url), 1000);
        showMessage('reports-message', `${name} downloaded successfully.`, 'success');
    } catch (error) {
        showMessage('reports-message', 'Could not generate the report. Check the connection and try again.', 'error');
    }
}

// ==================== ADMIN ====================
function backupDatabase() { alert('Backup initiated. This may take a few minutes...'); }
function optimizeDatabase() { alert('Database optimization started...'); }
function trainModel() { alert('Model retraining started. This may take 5–10 minutes...'); }
function viewModelStats() {
    alert('Model statistics:\n\nAlgorithm: MLP (scikit-learn)\nAccuracy: 82.8%\nFeatures: 377 symptoms\nClasses: 727 diseases\nTraining rows: 189,601');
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
    el.hidden = false;
    setTimeout(() => { el.className = 'message'; el.hidden = true; }, 5000);
}
