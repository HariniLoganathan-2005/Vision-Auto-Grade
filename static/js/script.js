/**
 * VisionGrade — Frontend JavaScript
 * Handles form submissions, image preview, loading states, and results rendering.
 */

// =================== HELPERS ===================

function showAlert(containerId, type, message) {
    const container = document.getElementById(containerId);
    if (!container) return;
    const icons = { success: '✓', error: '✕', warning: '⚠', info: 'ℹ' };
    container.innerHTML = `
        <div class="alert alert-${type}">
            <span>${icons[type] || ''}</span>
            <span>${message}</span>
        </div>`;
}

function clearAlert(containerId) {
    const el = document.getElementById(containerId);
    if (el) el.innerHTML = '';
}

function setLoading(show, text = 'Processing...', step = '') {
    const overlay = document.getElementById('loadingOverlay');
    if (!overlay) return;
    if (show) {
        overlay.classList.add('active');
        const loadingText = overlay.querySelector('.loading-text');
        const loadingStep = overlay.querySelector('.loading-step');
        if (loadingText) loadingText.textContent = text;
        if (loadingStep) loadingStep.textContent = step;
    } else {
        overlay.classList.remove('active');
    }
}

function updateProgress(percent) {
    const fill = document.querySelector('.progress-fill');
    if (fill) fill.style.width = percent + '%';
}

// =================== IMAGE PREVIEW ===================

function setupImagePreview() {
    const fileInput = document.getElementById('imageInput');
    const preview = document.getElementById('imagePreview');
    const uploadArea = document.getElementById('uploadArea');

    if (!fileInput || !preview) return;

    fileInput.addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (file) {
            const reader = new FileReader();
            reader.onload = (ev) => {
                preview.src = ev.target.result;
                preview.classList.add('visible');
            };
            reader.readAsDataURL(file);
        }
    });

    // Drag and drop
    if (uploadArea) {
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
            if (e.dataTransfer.files.length) {
                fileInput.files = e.dataTransfer.files;
                fileInput.dispatchEvent(new Event('change'));
            }
        });
    }
}

// =================== TEACHER PORTAL ===================

let stepCount = 0;

function addStep() {
    stepCount++;
    const container = document.getElementById('stepsContainer');
    if (!container) return;

    const row = document.createElement('div');
    row.className = 'step-row';
    row.id = `step-${stepCount}`;
    row.innerHTML = `
        <span class="step-number">${stepCount}</span>
        <input type="text" placeholder="Step description" class="step-desc" required />
        <input type="number" placeholder="Marks" class="step-marks" min="1" max="50" required />
        <button type="button" class="btn-remove" onclick="removeStep('step-${stepCount}')">×</button>
    `;
    container.appendChild(row);
}

function removeStep(id) {
    const el = document.getElementById(id);
    if (el) {
        el.style.animation = 'fadeIn 0.2s ease-out reverse';
        setTimeout(() => {
            el.remove();
            renumberSteps();
        }, 200);
    }
}

function renumberSteps() {
    const rows = document.querySelectorAll('#stepsContainer .step-row');
    rows.forEach((row, i) => {
        const num = row.querySelector('.step-number');
        if (num) num.textContent = i + 1;
    });
}

function submitTeacherForm(e) {
    e.preventDefault();
    clearAlert('alertBox');

    const question = document.getElementById('question').value.trim();
    const answerKey = document.getElementById('answerKey').value.trim();
    const totalMarks = parseInt(document.getElementById('totalMarks').value);
    const subject = document.getElementById('subject').value;

    if (!question || !answerKey || !totalMarks) {
        showAlert('alertBox', 'error', 'Please fill in all required fields.');
        return;
    }

    // Collect steps
    const steps = [];
    document.querySelectorAll('#stepsContainer .step-row').forEach(row => {
        const desc = row.querySelector('.step-desc').value.trim();
        const marks = parseInt(row.querySelector('.step-marks').value) || 0;
        if (desc && marks > 0) {
            steps.push({ description: desc, marks: marks });
        }
    });

    const data = { question, answer_key: answerKey, total_marks: totalMarks, subject, steps };

    setLoading(true, 'Saving rubric...');

    fetch('/teacher/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    })
    .then(res => res.json())
    .then(result => {
        setLoading(false);
        if (result.error) {
            showAlert('alertBox', 'error', result.error);
        } else {
            // Show rubric ID
            document.getElementById('teacherForm').style.display = 'none';
            document.getElementById('rubricResult').innerHTML = `
                <div class="rubric-id-display">
                    <div class="id-label">📋 Rubric ID</div>
                    <div class="id-value">${result.rubric_id}</div>
                    <p class="text-muted mt-1">Share this ID with your students</p>
                    <button class="btn btn-secondary mt-2" onclick="copyToClipboard('${result.rubric_id}')">
                        📋 Copy ID
                    </button>
                    <button class="btn btn-primary mt-2" onclick="location.reload()">
                        + Create Another
                    </button>
                </div>`;
        }
    })
    .catch(err => {
        setLoading(false);
        showAlert('alertBox', 'error', 'Network error. Please try again.');
    });
}

function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
        showAlert('alertBox', 'success', 'Rubric ID copied to clipboard!');
    });
}

// =================== STUDENT PORTAL ===================

const loadingSteps = [
    { text: 'Checking image quality...', step: 'Module 1: Quality Verification', pct: 10 },
    { text: 'Reading your handwriting...', step: 'Module 2: VLM Extraction (Gemini)', pct: 30 },
    { text: 'Routing by confidence...', step: 'Module 3: Confidence Router', pct: 40 },
    { text: 'Decomposing rubric...', step: 'Module 4: Rubric Decomposition', pct: 50 },
    { text: 'Evaluating your answer...', step: 'Module 5: Semantic Evaluation', pct: 65 },
    { text: 'Generating explanations...', step: 'Module 6: XAI Generation', pct: 75 },
    { text: 'Analysing cognitive gaps...', step: 'Module 7: Cognitive Analysis', pct: 85 },
    { text: 'Preparing your report...', step: 'Module 8: PDF Generation', pct: 95 },
];

function submitStudentForm(e) {
    e.preventDefault();
    clearAlert('alertBox');

    const form = document.getElementById('studentForm');
    const formData = new FormData(form);

    if (!formData.get('image') || !formData.get('image').name) {
        showAlert('alertBox', 'error', 'Please upload your answer sheet image.');
        return;
    }

    setLoading(true, loadingSteps[0].text, loadingSteps[0].step);
    updateProgress(loadingSteps[0].pct);

    // Animate through loading steps
    let stepIdx = 1;
    const stepInterval = setInterval(() => {
        if (stepIdx < loadingSteps.length) {
            setLoading(true, loadingSteps[stepIdx].text, loadingSteps[stepIdx].step);
            updateProgress(loadingSteps[stepIdx].pct);
            stepIdx++;
        }
    }, 3000);

    fetch('/student/submit', {
        method: 'POST',
        body: formData
    })
    .then(res => res.json())
    .then(result => {
        clearInterval(stepInterval);
        setLoading(false);

        if (result.error) {
            showAlert('alertBox', 'error', result.error);
        } else if (result.status === 'verify') {
            // Redirect to verification page
            window.location.href = `/verify/${result.eval_id}`;
        } else if (result.status === 'completed') {
            updateProgress(100);
            // Redirect to results page
            window.location.href = `/results/${result.eval_id}`;
        }
    })
    .catch(err => {
        clearInterval(stepInterval);
        setLoading(false);
        showAlert('alertBox', 'error', 'Network error. Please try again.');
    });
}

// =================== VERIFY PAGE ===================

function submitVerification() {
    const textArea = document.getElementById('correctedText');
    const evalId = document.getElementById('evalId').value;

    if (!textArea || !evalId) return;

    setLoading(true, 'Evaluating corrected text...');

    fetch('/verify/confirm', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            eval_id: evalId,
            corrected_text: textArea.value.trim()
        })
    })
    .then(res => res.json())
    .then(result => {
        setLoading(false);
        if (result.error) {
            showAlert('alertBox', 'error', result.error);
        } else {
            window.location.href = `/results/${result.eval_id}`;
        }
    })
    .catch(err => {
        setLoading(false);
        showAlert('alertBox', 'error', 'Network error. Please try again.');
    });
}

// =================== RESULTS PAGE ===================

function initScoreCircle(percentage) {
    const circle = document.querySelector('.circle-fill');
    if (!circle) return;

    const circumference = 2 * Math.PI * 80; // radius = 80
    const offset = circumference - (percentage / 100) * circumference;

    setTimeout(() => {
        circle.style.strokeDashoffset = offset;
    }, 300);
}

function initScoreChart(results) {
    const ctx = document.getElementById('scoreChart');
    if (!ctx || !results) return;

    const labels = results.map(r => `Step ${r.step_no}`);
    const awarded = results.map(r => r.marks_awarded);
    const missed = results.map(r => r.max_marks - r.marks_awarded);

    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Awarded',
                    data: awarded,
                    backgroundColor: 'rgba(99, 102, 241, 0.7)',
                    borderColor: 'rgba(99, 102, 241, 1)',
                    borderWidth: 1,
                    borderRadius: 6,
                },
                {
                    label: 'Missed',
                    data: missed,
                    backgroundColor: 'rgba(239, 68, 68, 0.3)',
                    borderColor: 'rgba(239, 68, 68, 0.6)',
                    borderWidth: 1,
                    borderRadius: 6,
                }
            ]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: { color: '#94a3b8', font: { family: 'Inter' } }
                }
            },
            scales: {
                x: {
                    stacked: true,
                    grid: { color: 'rgba(255,255,255,0.05)' },
                    ticks: { color: '#94a3b8', font: { family: 'Inter' } }
                },
                y: {
                    stacked: true,
                    grid: { display: false },
                    ticks: { color: '#94a3b8', font: { family: 'Inter' } }
                }
            }
        }
    });
}

function toggleAccordion(el) {
    const item = el.closest('.accordion-item');
    if (item) item.classList.toggle('open');
}

// =================== INIT ===================

document.addEventListener('DOMContentLoaded', () => {
    setupImagePreview();

    // Teacher form
    const teacherForm = document.getElementById('teacherForm');
    if (teacherForm) {
        teacherForm.addEventListener('submit', submitTeacherForm);
    }

    // Student form
    const studentForm = document.getElementById('studentForm');
    if (studentForm) {
        studentForm.addEventListener('submit', submitStudentForm);
    }
});
