/**
 * VisionGrade — Frontend JavaScript
 * Handles form submissions, image/PDF preview, loading states, and results rendering.
 * Supports multi-question teacher rubrics and PDF/image student uploads.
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

// =================== FILE PREVIEW (Image + PDF) ===================

function setupFilePreview() {
    const fileInput = document.getElementById('fileInput');
    const imgPreview = document.getElementById('imagePreview');
    const pdfPreview = document.getElementById('pdfPreview');
    const uploadArea = document.getElementById('uploadArea');

    if (!fileInput) return;

    fileInput.addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (!file) return;

        // Hide both previews first
        if (imgPreview) imgPreview.classList.remove('visible');
        if (pdfPreview) pdfPreview.style.display = 'none';

        if (file.type === 'application/pdf') {
            // PDF preview
            if (pdfPreview) {
                pdfPreview.style.display = 'flex';
                const nameEl = document.getElementById('pdfFileName');
                const infoEl = document.getElementById('pdfPageInfo');
                if (nameEl) nameEl.textContent = file.name;
                if (infoEl) infoEl.textContent = `${(file.size / 1024 / 1024).toFixed(1)} MB`;
            }
        } else {
            // Image preview
            if (imgPreview) {
                const reader = new FileReader();
                reader.onload = (ev) => {
                    imgPreview.src = ev.target.result;
                    imgPreview.classList.add('visible');
                };
                reader.readAsDataURL(file);
            }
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

// =================== TEACHER PORTAL — MULTI-QUESTION ===================

let questionCount = 0;

function addQuestion() {
    questionCount++;
    const container = document.getElementById('questionsContainer');
    if (!container) return;

    const qBlock = document.createElement('div');
    qBlock.className = 'question-block';
    qBlock.id = `question-block-${questionCount}`;
    qBlock.dataset.qid = questionCount;
    qBlock.innerHTML = `
        <div class="question-block-header">
            <span class="question-block-title">Question <span class="q-index">${questionCount}</span></span>
            <button type="button" class="btn-remove" onclick="removeQuestion('question-block-${questionCount}')" title="Remove question">×</button>
        </div>
        <div class="grid-2" style="gap: 0.8rem;">
            <div class="form-group" style="margin-bottom: 0.5rem;">
                <label>🔢 Question Number</label>
                <input type="text" class="q-number" placeholder="e.g., 1a, 1b, 2a, Q1" required />
                <p class="hint">Label used to match student answers</p>
            </div>
            <div class="form-group" style="margin-bottom: 0.5rem;">
                <label>🏆 Marks</label>
                <input type="number" class="q-marks" min="1" max="100" placeholder="e.g., 5" required onchange="updateTotalMarks()" oninput="updateTotalMarks()" />
            </div>
        </div>
        <div class="form-group" style="margin-bottom: 0.5rem;">
            <label>❓ Question Text</label>
            <textarea class="q-text" rows="2" placeholder="Enter the exam question here..." required></textarea>
        </div>
        <div class="form-group" style="margin-bottom: 0.5rem;">
            <label>✅ Answer Key / Model Answer</label>
            <textarea class="q-answer" rows="3" placeholder="Enter the complete model answer..." required></textarea>
        </div>
        <div class="form-group" style="margin-bottom: 0;">
            <div class="flex-between">
                <label style="font-size: 0.85rem;">📋 Marking Steps (Optional)</label>
                <button type="button" class="btn btn-secondary" onclick="addStepToQuestion(${questionCount})" style="padding: 0.3rem 0.8rem; font-size: 0.8rem;">+ Step</button>
            </div>
            <div class="steps-container" id="steps-q${questionCount}"></div>
        </div>
    `;
    container.appendChild(qBlock);
    updateTotalMarks();
    updateSubmitBtnState();

    // Animate in
    qBlock.style.animation = 'fadeIn 0.3s ease-out';
}

function removeQuestion(id) {
    const el = document.getElementById(id);
    if (!el) return;
    el.style.animation = 'fadeIn 0.2s ease-out reverse';
    setTimeout(() => {
        el.remove();
        renumberQuestions();
        updateTotalMarks();
        updateSubmitBtnState();
    }, 200);
}

function renumberQuestions() {
    const blocks = document.querySelectorAll('#questionsContainer .question-block');
    blocks.forEach((block, i) => {
        const idx = block.querySelector('.q-index');
        if (idx) idx.textContent = i + 1;
    });
}

function updateTotalMarks() {
    let total = 0;
    document.querySelectorAll('#questionsContainer .q-marks').forEach(input => {
        total += parseInt(input.value) || 0;
    });
    const badge = document.getElementById('totalMarksBadge');
    if (badge) badge.textContent = total;
}

function updateSubmitBtnState() {
    const btn = document.getElementById('submitRubricBtn');
    const count = document.querySelectorAll('#questionsContainer .question-block').length;
    if (btn) btn.disabled = count === 0;
}

// Steps within a question
let stepCounters = {};
function addStepToQuestion(qid) {
    if (!stepCounters[qid]) stepCounters[qid] = 0;
    stepCounters[qid]++;
    const container = document.getElementById(`steps-q${qid}`);
    if (!container) return;

    const row = document.createElement('div');
    row.className = 'step-row';
    row.id = `step-q${qid}-${stepCounters[qid]}`;
    row.innerHTML = `
        <span class="step-number">${container.children.length + 1}</span>
        <input type="text" placeholder="Step description" class="step-desc" />
        <input type="number" placeholder="Marks" class="step-marks" min="1" max="50" />
        <button type="button" class="btn-remove" onclick="removeStepFromQuestion('step-q${qid}-${stepCounters[qid]}', ${qid})">×</button>
    `;
    container.appendChild(row);
}

function removeStepFromQuestion(stepId, qid) {
    const el = document.getElementById(stepId);
    if (el) {
        el.style.animation = 'fadeIn 0.2s ease-out reverse';
        setTimeout(() => {
            el.remove();
            // Renumber steps in this question
            const container = document.getElementById(`steps-q${qid}`);
            if (container) {
                container.querySelectorAll('.step-row').forEach((row, i) => {
                    const num = row.querySelector('.step-number');
                    if (num) num.textContent = i + 1;
                });
            }
        }, 200);
    }
}

function submitTeacherForm(e) {
    e.preventDefault();
    clearAlert('alertBox');

    const subject = document.getElementById('subject').value;
    if (!subject) {
        showAlert('alertBox', 'error', 'Please select a subject.');
        return;
    }

    // Collect all questions
    const questions = [];
    let valid = true;
    document.querySelectorAll('#questionsContainer .question-block').forEach(block => {
        const qNo = block.querySelector('.q-number').value.trim();
        const qText = block.querySelector('.q-text').value.trim();
        const qAnswer = block.querySelector('.q-answer').value.trim();
        const qMarks = parseInt(block.querySelector('.q-marks').value) || 0;

        if (!qNo || !qText || !qAnswer || qMarks <= 0) {
            valid = false;
            return;
        }

        // Collect steps for this question
        const steps = [];
        const qid = block.dataset.qid;
        const stepsContainer = document.getElementById(`steps-q${qid}`);
        if (stepsContainer) {
            stepsContainer.querySelectorAll('.step-row').forEach(row => {
                const desc = row.querySelector('.step-desc').value.trim();
                const marks = parseInt(row.querySelector('.step-marks').value) || 0;
                if (desc && marks > 0) {
                    steps.push({ description: desc, marks: marks });
                }
            });
        }

        questions.push({
            question_no: qNo,
            question: qText,
            answer_key: qAnswer,
            marks: qMarks,
            steps: steps
        });
    });

    if (!valid || questions.length === 0) {
        showAlert('alertBox', 'error', 'Please fill in all required fields for every question.');
        return;
    }

    // Check for duplicate question numbers
    const qNos = questions.map(q => q.question_no.toLowerCase());
    if (new Set(qNos).size !== qNos.length) {
        showAlert('alertBox', 'error', 'Duplicate question numbers found. Each question must have a unique number.');
        return;
    }

    const data = { subject, questions };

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
            // Show rubric ID with summary
            document.getElementById('teacherForm').style.display = 'none';
            let qSummary = result.questions_summary || [];
            let summaryHtml = '';
            if (qSummary.length > 0) {
                summaryHtml = `<div style="margin-top: 1rem; text-align: left;">
                    <p style="font-size: 0.9rem; color: var(--text-muted); margin-bottom: 0.5rem;">Questions saved:</p>
                    <div style="display: flex; flex-wrap: wrap; gap: 0.5rem;">
                        ${qSummary.map(q => `<span class="tag tag-blue">${q.question_no} — ${q.marks} marks</span>`).join('')}
                    </div>
                    <p style="font-size: 0.85rem; color: var(--text-muted); margin-top: 0.5rem;">Total: <strong>${result.total_marks} marks</strong></p>
                </div>`;
            }
            document.getElementById('rubricResult').innerHTML = `
                <div class="rubric-id-display">
                    <div class="id-label">📋 Rubric ID</div>
                    <div class="id-value">${result.rubric_id}</div>
                    <p class="text-muted mt-1">Share this ID with your students</p>
                    ${summaryHtml}
                    <div style="margin-top: 1.2rem; display: flex; gap: 0.8rem; justify-content: center;">
                        <button class="btn btn-secondary" onclick="copyToClipboard('${result.rubric_id}')">📋 Copy ID</button>
                        <button class="btn btn-primary" onclick="location.reload()">+ Create Another</button>
                    </div>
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
    { text: 'Reading your handwriting...', step: 'Module 2: VLM Extraction', pct: 25 },
    { text: 'Routing by confidence...', step: 'Module 3: Confidence Router', pct: 35 },
    { text: 'Matching answers to questions...', step: 'Question Matching', pct: 45 },
    { text: 'Decomposing rubric...', step: 'Module 4: Rubric Decomposition', pct: 55 },
    { text: 'Evaluating your answers...', step: 'Module 5: Semantic Evaluation', pct: 65 },
    { text: 'Generating explanations...', step: 'Module 6: XAI Generation', pct: 75 },
    { text: 'Analysing cognitive gaps...', step: 'Module 7: Cognitive Analysis', pct: 85 },
    { text: 'Preparing your report...', step: 'Module 8: PDF Generation', pct: 95 },
];

function submitStudentForm(e) {
    e.preventDefault();
    clearAlert('alertBox');

    const form = document.getElementById('studentForm');
    const formData = new FormData(form);

    const file = formData.get('answersheet');
    if (!file || !file.name) {
        showAlert('alertBox', 'error', 'Please upload your answer sheet (image or PDF).');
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
    }, 4000);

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

    const labels = results.map(r => `Q${r.question_no || r.step_no}`);
    const awarded = results.map(r => r.marks_awarded || r.total_awarded || 0);
    const missed = results.map(r => (r.max_marks || r.total_max || 0) - (r.marks_awarded || r.total_awarded || 0));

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
    setupFilePreview();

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
