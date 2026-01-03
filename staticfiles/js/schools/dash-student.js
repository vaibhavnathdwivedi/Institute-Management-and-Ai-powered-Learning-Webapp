// Helper function for CSRF token
function getCsrfToken() {
    const name = 'csrftoken';
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// Helper function to handle API responses
function handleResponse(response) {
    if (!response.ok) {
        return response.json().then(err => {
            // If the response has a JSON body with an error message, use it
            if (err && err.error) {
                throw new Error(err.error);
            }
            // Otherwise, throw a generic error
            throw new Error('Network response was not ok');
        });
    }
    return response.json();
}

// Handle Link a Teacher form submission
function initLinkTeacherForm() {
    const form = document.getElementById('student-add-teacher-form');
    if (!form) return;

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const resultDiv = document.getElementById('student-add-teacher-result');
        const emailInput = form.querySelector('input[name="teacher_email"]');
        const teacherEmail = emailInput.value.trim();

        // Show loading state
        resultDiv.innerHTML = '<p>Linking teacher...</p>';
        resultDiv.style.color = 'inherit';

        try {
            const response = await fetch('/schools/api/student_add_teacher', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken(),
                },
                body: JSON.stringify({
                    teacher_email: teacherEmail,
                }),
            });

            const data = await handleResponse(response);
            
            // Show success message
            resultDiv.innerHTML = `
                <div class="tdb-list-item">
                    <div class="tdb-list-main">
                        <strong>${data.teacher_name || ''}</strong><br/>
                        <span>${data.teacher_email || teacherEmail}</span>
                    </div>
                    <div class="tdb-list-meta success-pill">Linked ✔</div>
                </div>
            `;
            
            // Clear the input
            emailInput.value = '';
        } catch (error) {
            console.error('Error linking teacher:', error);
            resultDiv.innerHTML = `
                <p style="color: #dc3545;">
                    ${error.message || 'Failed to link teacher. Please try again.'}
                </p>
            `;
        }
    });
}

// Helper function to render questions for preview
function renderQuestions(assessment, containerId, previewContainerId, isCompetition = false) {
    const container = document.getElementById(containerId);
    if (!container) return;

    try {
        console.log('Rendering questions for assessment:', assessment);

        // Handle different possible data structures
        let questions = [];

        if (typeof assessment.assessment === 'string') {
            try {
                questions = JSON.parse(assessment.assessment);
            } catch (parseError) {
                console.error('Failed to parse assessment JSON:', parseError);
                console.log('Assessment data:', assessment.assessment);
                container.innerHTML = '<p>Error: Invalid assessment data format.</p>';
                return;
            }
        } else if (Array.isArray(assessment.assessment)) {
            questions = assessment.assessment;
        } else if (assessment.assessment && typeof assessment.assessment === 'object') {
            questions = assessment.assessment.questions || [];
        }

        console.log('Parsed questions:', questions);

        if (!questions || questions.length === 0) {
            container.innerHTML = '<p>No questions available for preview.</p>';
            return;
        }

        container.innerHTML = '';

        questions.forEach((question, index) => {
        const questionDiv = document.createElement('article');
        questionDiv.className = 'tdb-preview-card';

        // Handle different question structures
        const questionText = question.text || question.question || 'No question text available';
        const questionImage = question.image || null;
        const options = question.options || question.choices || [];
        const questionType = question['question-type'] || question.type || question.format || null;

        let optionsHtml = '';
        if (options && options.length > 0) {
            optionsHtml = '<ul class="tdb-preview-card__options">';
            options.forEach((option, optIndex) => {
                const optionText = typeof option === 'object' ? option.text || option.option : option;
                const label = String.fromCharCode(65 + optIndex);
                optionsHtml += `<li class="tdb-preview-card__option"><span class="tdb-preview-card__option-label">${label}.</span> ${optionText}</li>`;
            });
            optionsHtml += '</ul>';
        }

        questionDiv.innerHTML = `
            <header class="tdb-preview-card__header">
                <span class="tdb-preview-card__label">Question ${index + 1}</span>
                ${questionType ? `<span class="tdb-preview-card__badge">${questionType}</span>` : ''}
            </header>
            <p class="tdb-preview-card__question">${questionText}</p>
            ${questionImage ? `<img src="${questionImage}" class="tdb-preview-card__image" alt="Question Image">` : ''}
            ${optionsHtml}
        `;

        container.appendChild(questionDiv);
        });

        console.log(`Successfully rendered ${questions.length} questions`);
    } catch (error) {
        console.error('Error rendering questions:', error);
        container.innerHTML = `<p>Error loading questions for preview: ${error.message}</p>`;
    }
}

(function () {
    function initStudentDashboard() {
        const sidebarButtons = document.querySelectorAll('.sidebar-button');
        const contentSections = document.querySelectorAll('.content-section');

        if (!sidebarButtons.length || !contentSections.length) {
            return;
        }

        const showSection = (targetClass) => {
            contentSections.forEach((section) => {
                section.style.display = section.classList.contains(targetClass) ? 'block' : 'none';
            });
            sidebarButtons.forEach((btn) => {
                if (btn.getAttribute('data-target') === targetClass) {
                    btn.classList.add('active');
                } else {
                    btn.classList.remove('active');
                }
            });
        };

        sidebarButtons.forEach((button) => {
            button.addEventListener('click', function () {
                const targetClass = this.getAttribute('data-target');
                if (targetClass) {
                    showSection(targetClass);
                }
            });
        });

        const defaultButton = document.querySelector('.sb-assessment') || sidebarButtons[0];
        if (defaultButton) {
            const targetClass = defaultButton.getAttribute('data-target');
            if (targetClass) {
                showSection(targetClass);
            }
        }
        
        // Handle hash fragment for direct navigation
        if (window.location.hash === '#assessments') {
            const assessmentButton = document.querySelector('.sb-assessment');
            if (assessmentButton) {
                assessmentButton.click();
            }
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            initStudentDashboard();
            initLinkTeacherForm();
        });
    } else {
        initStudentDashboard();
        initLinkTeacherForm();
    }
})();

document.querySelector('.sb-assessment').addEventListener("click", async function () {
    try {
        const data = await fetch('/assessment/api/get_assessment?sort_by=recent', {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            }
        }).then(handleResponse);

        console.log('Assessment API response:', data);

        const container = document.querySelector('.section-assessment .see-assessment-container');

        if (data.length === 0) {
            container.innerHTML = '<p>No assignments present</p>';
            return;
        }

        container.innerHTML = '';
        data.forEach(assessment => {
            const assessmentDiv = document.createElement('div');
            assessmentDiv.className = 'assessment-card';
            assessmentDiv.innerHTML = `
                <div class="assessment-title">${assessment.name}</div>
                <p class="assessment-description">${assessment.description.length > 70 ? assessment.description.substring(0, 70) + '...' : assessment.description}</p>
                <p class="assessment-id">Assessment Id: ${assessment.id}</p>
                <p>Due Date: ${assessment.due_date}</p>
                <p>Standard: ${assessment.standard}</p>
                <p>Section: ${assessment.section}</p>
                <p>Duration: ${assessment.duration} minutes</p>
            `;
            // Add action buttons based on assessment status with defensive fallback
            const status = assessment.status || 'pending'; // Fallback to 'pending' if status is missing
            
            if (status === 'submitted') {
                assessmentDiv.innerHTML += `
                    <button class="view-assessment ${assessment.id}">📥 Download Assessment</button>
                    <button class="view-assessment-details ${assessment.id}">📋 View Assessment</button>
                    <button class="view-result ${assessment.id}">View Result</button>
                    <button class="delete-assessment-btn ${assessment.id}" style="background-color: #dc3545; color: white; border: none; padding: 6px 10px; border-radius: 5px; cursor: pointer; margin-top: 6px;">
                        🗑 Delete
                    </button>
                `;
            } else if (status === 'pending' || status === 'not_submitted') {
                assessmentDiv.innerHTML += `
                    <button class="give-assessment-btn ${assessment.id}">Give Assessment</button>
                    <button class="delete-assessment-btn ${assessment.id}" style="background-color: #dc3545; color: white; border: none; padding: 6px 10px; border-radius: 5px; cursor: pointer; margin-top: 6px;">
                        🗑 Delete
                    </button>
                `;
            } else if (status === 'missed') {
                assessmentDiv.innerHTML += `
                    <button class="view-assessment ${assessment.id}">📥 Download Assessment</button>
                    <div class="missed-assessment">Missed Assessment</div>
                    <button class="delete-assessment-btn ${assessment.id}" style="background-color: #dc3545; color: white; border: none; padding: 6px 10px; border-radius: 5px; cursor: pointer; margin-top: 6px;">
                        🗑 Delete
                    </button>
                `;
            }

            container.appendChild(assessmentDiv);
        });

        // Add click handlers for Give Assessment buttons
        document.querySelectorAll('.section-assessment .give-assessment-btn').forEach(button => {
            button.addEventListener('click', function () {
                const assessmentId = this.classList[1];
                window.location.href = `/assessment/take-assessment/${assessmentId}`;
            });
        });

        // Add click handlers for Delete buttons
        document.querySelectorAll('.section-assessment .delete-assessment-btn').forEach(button => {
            button.addEventListener('click', async function() {
                const assessmentId = this.classList[1];
                const ok = confirm('Are you sure you want to delete this assessment? This action cannot be undone.');
                if (!ok) return;

                const originalText = this.textContent;
                this.disabled = true;
                this.textContent = 'Deleting...';

                try {
                    const response = await fetch('/assessment/api/delete_assessment_student', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': getCsrfToken(),
                        },
                        body: JSON.stringify({ id: assessmentId }),
                    });

                    if (response.ok) {
                        // Remove the card from the UI
                        this.closest('.assessment-card').remove();
                        
                        // Show success message
                        const successMsg = document.createElement('div');
                        successMsg.className = 'alert alert-success';
                        successMsg.style.padding = '10px';
                        successMsg.style.margin = '10px 0';
                        successMsg.style.borderRadius = '4px';
                        successMsg.style.backgroundColor = '#d4edda';
                        successMsg.style.color = '#155724';
                        successMsg.style.border = '1px solid #c3e6cb';
                        successMsg.textContent = 'Assessment deleted successfully!';
                        
                        const container = document.querySelector('.section-assessment .see-assessment-container');
                        container.prepend(successMsg);
                        
                        // Remove the success message after 3 seconds
                        setTimeout(() => successMsg.remove(), 3000);
                    } else {
                        const errorData = await response.json();
                        throw new Error(errorData.error || 'Failed to delete assessment');
                    }
                } catch (error) {
                    console.error('Error deleting assessment:', error);
                    alert(error.message || 'An error occurred while deleting the assessment.');
                    this.disabled = false;
                    this.textContent = originalText;
                }
            });
        });

        // Add click handlers for Delete buttons
        document.querySelectorAll('.section-assessment .delete-assessment-btn').forEach(button => {
            button.addEventListener('click', async function() {
                const assessmentId = this.classList[1];
                const ok = confirm('Are you sure you want to delete this assessment? This action cannot be undone.');
                if (!ok) return;

                const originalText = this.textContent;
                this.disabled = true;
                this.textContent = 'Deleting...';

                try {
                    const response = await fetch('/assessment/api/delete_assessment_student', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': getCsrfToken(),
                        },
                        body: JSON.stringify({ id: assessmentId }),
                    });

                    if (response.ok) {
                        // Remove the card from the UI
                        this.closest('.assessment-card').remove();
                        
                        // Show success message
                        const successMsg = document.createElement('div');
                        successMsg.className = 'alert alert-success';
                        successMsg.textContent = 'Assessment deleted successfully!';
                        document.querySelector('.section-assessment .see-assessment-container').prepend(successMsg);
                        
                        // Remove the success message after 3 seconds
                        setTimeout(() => successMsg.remove(), 3000);
                    } else {
                        const errorData = await response.json();
                        throw new Error(errorData.error || 'Failed to delete assessment');
                    }
                } catch (error) {
                    console.error('Error deleting assessment:', error);
                    alert(error.message || 'An error occurred while deleting the assessment.');
                    this.disabled = false;
                    this.textContent = originalText;
                }
            });
        });

// Download normal assessment as PDF
document.querySelectorAll('.section-assessment .view-assessment').forEach(button => {
    button.addEventListener('click', function () {
        const assessmentId = this.classList[1];
        const selectedAssessment = data.find(a => a.id === parseInt(assessmentId));
        if (!selectedAssessment || !selectedAssessment.assessment) {
            alert("No assessment data found!");
            return;
        }

        const { jsPDF } = window.jspdf;
        const doc = new jsPDF();
        let y = 20;

        doc.setFontSize(14);
        doc.text(`Assessment: ${selectedAssessment.name}` , 10, y);
        y += 10;
        doc.setFontSize(11);
        doc.text(`Description: ${selectedAssessment.description || ''}` , 10, y);
        y += 10;
        doc.text(`Duration: ${selectedAssessment.duration || 0} minutes` , 10, y);
        y += 10;

        (selectedAssessment.assessment || []).forEach((q, i) => {
            if (y > 270) { doc.addPage(); y = 20; }
            doc.setFontSize(12);
            doc.text(`Q${i + 1}: ${q.question}` , 10, y);
            y += 8;
            if (q.options && Array.isArray(q.options)) {
                q.options.forEach((opt, idx) => {
                    doc.text(`   ${String.fromCharCode(65 + idx)}. ${opt}` , 15, y);
                    y += 7;
                });
            }
            y += 5;
        });

        doc.save(`${selectedAssessment.name.replace(/\s+/g, "_")}.pdf` );
    });
});

        // View Assessment Details (shows questions with student answers vs correct answers)
        document.querySelectorAll('.section-assessment .view-assessment-details').forEach(button => {
            button.addEventListener('click', async function () {
                const assessmentId = this.classList[1];
                
                try {
                    const response = await fetch(`/assessment/api/get_assessment_with_answers?assessment_id=${assessmentId}`, {
                        method: 'GET',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': getCsrfToken()
                        }
                    });
                    
                    if (!response.ok) {
                        throw new Error('Failed to fetch assessment details');
                    }
                    
                    const assessmentData = await response.json();
                    
                    // Create modal to show assessment with answers
                    const modal = document.createElement('div');
                    modal.className = 'assessment-details-modal';
                    modal.style.cssText = `
                        position: fixed;
                        top: 0;
                        left: 0;
                        width: 100%;
                        height: 100%;
                        background-color: rgba(0, 0, 0, 0.5);
                        display: flex;
                        justify-content: center;
                        align-items: center;
                        z-index: 1000;
                    `;
                    
                    let modalContent = `
                        <div style="
                            background: #ffffff;
                            color: #1f2937;
                            border-radius: 12px;
                            padding: 24px;
                            max-width: 800px;
                            width: 90%;
                            max-height: 80vh;
                            overflow-y: auto;
                            box-shadow: 0 20px 40px rgba(0,0,0,0.4);
                        ">
                            <h2 style="margin-bottom: 20px; color: #1f2937;">Assessment Review: ${assessmentData.assessment_details.name}</h2>
                    `;

                    if (!assessmentData.submission) {
                        // Missed or legacy (no submission stored). Show questions with correct answers only
                        modalContent += `
                            <div style="margin-bottom: 20px; padding: 12px; background: #fef2f2; border-radius: 8px; border-left: 4px solid #dc2626;">
                                <p><strong>⚠️ No submission found</strong></p>
                                <p>You can still review all questions and correct answers below.</p>
                            </div>
                        `;

                        (assessmentData.assessment || []).forEach((question, index) => {
                            const safeQuestion = ((question.question || question.text || '') ?? '').toString();
                            const questionType = ((question['question-type'] || question.type || '') ?? '').toString();
                            const optionsList = question.options || question.choices || [];
                            const encodedQuestion = encodeURIComponent(safeQuestion);
                            const encodedQuestionType = encodeURIComponent(questionType);
                            const encodedCorrectAnswer = encodeURIComponent(((question.answer ?? '')).toString());
                            const encodedOptions = encodeURIComponent(JSON.stringify(optionsList));

                            modalContent += `
                                <div style="margin-bottom: 24px; padding: 16px; border: 1px solid #e5e7eb; border-radius: 8px; background: #f9fafb;">
                                    <h4 style="margin-bottom: 12px; color: #1f2937;">Question ${index + 1}: ${question.question}</h4>
                            `;

                            if (question['question-type'] === 'MCQ') {
                                modalContent += `<div style=\"margin-bottom: 12px;\"><strong>Options:</strong></div>`;
                                (question.options || []).forEach((option, optIndex) => {
                                    const isCorrectChoice = parseInt(question.answer) === optIndex;
                                    let optionStyle = '';
                                    if (isCorrectChoice) optionStyle = 'background: #dcfce7; border-left: 4px solid #16a34a;';
                                    modalContent += `
                                        <div style="padding: 8px; margin: 4px 0; ${optionStyle}">
                                            ${String.fromCharCode(65 + optIndex)}. ${option}
                                            ${isCorrectChoice ? ' ✓ (Correct Answer)' : ''}
                                        </div>
                                    `;
                                });
                            } else if (question['question-type'] === 'Written') {
                                modalContent += `
                                    <div>
                                        <strong>Model Answer:</strong>
                                        <div style="padding: 8px; background: #f0fdf4; border-radius: 4px; margin-top: 4px;">${question.answer || ''}</div>
                                    </div>
                                `;
                            }

                            modalContent += `
                                <div style="margin-top: 12px;">
                                    <button
                                        class="ask-learnify-btn"
                                        data-question="${encodedQuestion}"
                                        data-question-type="${encodedQuestionType}"
                                    data-correct-answer="${encodedCorrectAnswer}"
                                    data-options="${encodedOptions}"
                                    >
                                        Ask Learnify
                                    </button>
                                </div>
                            `;

                            modalContent += `</div>`;
                        });
                    } else {
                        // We have a submission. Show header and question-by-question comparison
                        modalContent += `
                            <div style="margin-bottom: 20px; padding: 12px; background: #f3f4f6; border-radius: 8px;">
                                <p><strong>Score:</strong> ${assessmentData.submission.obtained_score}/${assessmentData.submission.max_score} (${Math.round((assessmentData.submission.obtained_score / Math.max(1, assessmentData.submission.max_score)) * 100)}%)</p>
                                <p><strong>Submitted:</strong> ${new Date(assessmentData.submission.submission_date).toLocaleDateString()}</p>
                            </div>
                        `;

                        (assessmentData.assessment || []).forEach((question, index) => {
                            const studentAnswersArr = assessmentData.student_answers || [];
                            const studentAnswer = studentAnswersArr[index] || {};
                            const stuAns = studentAnswer.answer;
                            const isCorrect = question['question-type'] === 'MCQ'
                                ? (stuAns !== undefined && stuAns !== null && String(parseInt(question.answer)) === String(parseInt(stuAns)))
                                : true;
                            const safeQuestion = ((question.question || question.text || '') ?? '').toString();
                            const questionType = ((question['question-type'] || question.type || '') ?? '').toString();
                            const optionsList = question.options || question.choices || [];
                            const encodedQuestion = encodeURIComponent(safeQuestion);
                            const encodedQuestionType = encodeURIComponent(questionType);
                            const encodedCorrectAnswer = encodeURIComponent(((question.answer ?? '')).toString());
                            const encodedStudentAnswer = encodeURIComponent(((stuAns ?? '')).toString());
                            const encodedOptions = encodeURIComponent(JSON.stringify(optionsList));

                            modalContent += `
                                <div style="margin-bottom: 24px; padding: 16px; border: 1px solid #e5e7eb; border-radius: 8px; background: ${isCorrect ? '#f0fdf4' : '#fef2f2'};">
                                    <h4 style="margin-bottom: 12px; color: #1f2937;">Question ${index + 1}: ${question.question}</h4>
                            `;

                            if (question['question-type'] === 'MCQ') {
                                modalContent += `<div style=\"margin-bottom: 12px;\"><strong>Options:</strong></div>`;
                                (question.options || []).forEach((option, optIndex) => {
                                    const isStudentChoice = String(parseInt(stuAns)) === String(optIndex);
                                    const isCorrectChoice = String(parseInt(question.answer)) === String(optIndex);
                                    let optionStyle = '';
                                    if (isCorrectChoice) optionStyle = 'background: #dcfce7; border-left: 4px solid #16a34a;';
                                    if (isStudentChoice && !isCorrectChoice) optionStyle = 'background: #fef2f2; border-left: 4px solid #dc2626;';
                                    modalContent += `
                                        <div style="padding: 8px; margin: 4px 0; ${optionStyle}">
                                            ${String.fromCharCode(65 + optIndex)}. ${option}
                                            ${isCorrectChoice ? ' ✓' : ''}
                                            ${isStudentChoice ? ' (Your Answer)' : ''}
                                        </div>
                                    `;
                                });
                            } else if (question['question-type'] === 'Written') {
                                modalContent += `
                                    <div style="margin-bottom: 12px;">
                                        <strong>Your Answer:</strong>
                                        <div style="padding: 8px; background: #f9fafb; border-radius: 4px; margin-top: 4px;">${(stuAns || '').toString() || 'No answer provided'}</div>
                                    </div>
                                    <div>
                                        <strong>Model Answer:</strong>
                                        <div style="padding: 8px; background: #f0fdf4; border-radius: 4px; margin-top: 4px;">${question.answer || ''}</div>
                                    </div>
                                `;
                            }

                            modalContent += `
                                <div style="margin-top: 12px;">
                                    <button
                                        class="ask-learnify-btn"
                                        data-question="${encodedQuestion}"
                                        data-question-type="${encodedQuestionType}"
                                        data-correct-answer="${encodedCorrectAnswer}"
                                        data-student-answer="${encodedStudentAnswer}"
                                        data-is-correct="${isCorrect ? 'true' : 'false'}"
                                        data-options="${encodedOptions}"
                                    >
                                        Ask Learnify
                                    </button>
                                </div>
                            `;

                            modalContent += `</div>`;
                        });
                    }
                    
                    modalContent += `
                            <div style="text-align: center; margin-top: 24px;">
                                <button onclick="this.closest('.assessment-details-modal').remove()" style="background: #4f46e5; color: white; border: none; padding: 12px 24px; border-radius: 6px; cursor: pointer;">Close</button>
                            </div>
                        </div>
                    `;
                    
                    modal.innerHTML = modalContent;
                    document.body.appendChild(modal);

                    modal.addEventListener('click', async (event) => {
                        const btn = event.target.closest('.ask-learnify-btn');
                        if (!btn) {
                            return;
                        }

                        event.preventDefault();

                        const question = decodeURIComponent(btn.dataset.question || '');
                        const questionType = btn.dataset.questionType ? decodeURIComponent(btn.dataset.questionType) : '';
                        const correctAnswer = btn.dataset.correctAnswer ? decodeURIComponent(btn.dataset.correctAnswer) : '';
                        const studentAnswer = btn.dataset.studentAnswer ? decodeURIComponent(btn.dataset.studentAnswer) : '';
                        const isCorrect = btn.dataset.isCorrect === 'true';
                        let optionsText = '';
                        if (btn.dataset.options) {
                            try {
                                const parsedOptions = JSON.parse(decodeURIComponent(btn.dataset.options));
                                if (Array.isArray(parsedOptions) && parsedOptions.length) {
                                    optionsText = parsedOptions.map((opt, idx) => {
                                        const optionText = typeof opt === 'object'
                                            ? (opt.text || opt.option || opt.value || '')
                                            : opt;
                                        return `${String.fromCharCode(65 + idx)}. ${optionText}`;
                                    }).join('\n');
                                }
                            } catch (optionsErr) {
                                console.warn('Failed to parse options for Learnify prompt', optionsErr);
                            }
                        }

                        let msg = 'Explain this question step by step in a concise way.\n\n';
                        msg += `Question type: ${questionType || 'Unknown'}\n`;
                        msg += `Question: ${question}\n`;
                        if (optionsText) {
                            msg += `Options:\n${optionsText}\n`;
                        }
                        if (studentAnswer) {
                            msg += `Student answer: ${studentAnswer}\n`;
                        }
                        if (correctAnswer) {
                            msg += `Correct answer: ${correctAnswer}\n`;
                        }
                        if (studentAnswer) {
                            msg += `Is student correct: ${isCorrect ? 'yes' : 'no'}\n`;
                        }
                        msg += '\nGive a clear numbered explanation in small steps (4-7 steps). Avoid extra text.';

                        try {
                            if (typeof window.ensureLearnifyUI === 'function') {
                                window.ensureLearnifyUI();
                            }
                        } catch (uiErr) {
                            console.warn('Learnify UI init failed:', uiErr);
                        }

                        const chat = document.getElementById('learnify-chat');
                        if (chat) {
                            chat.classList.add('open');
                            chat.style.display = 'flex';
                        }

                        const chatBody = document.getElementById('learnify-body');
                        let pendingBotDiv = null;
                        if (chatBody) {
                            const userDiv = document.createElement('div');
                            userDiv.className = 'learnify-msg learnify-user';
                            userDiv.textContent = `Question: ${question}`;
                            chatBody.appendChild(userDiv);

                            pendingBotDiv = document.createElement('div');
                            pendingBotDiv.className = 'learnify-msg learnify-bot';
                            pendingBotDiv.textContent = 'Asking Learnify...';
                            chatBody.appendChild(pendingBotDiv);
                            chatBody.scrollTop = chatBody.scrollHeight;
                        }

                        try {
                            const res = await fetch('/assessment/learnify/chat/', {
                                method: 'POST',
                                headers: {
                                    'Content-Type': 'application/json',
                                    'X-CSRFToken': getCsrfToken(),
                                    'X-Requested-With': 'XMLHttpRequest'
                                },
                                body: JSON.stringify({ message: msg })
                            });

                            const data = await res.json();

                            if (!res.ok) {
                                console.error('Learnify error response:', data);
                                if (pendingBotDiv) {
                                    pendingBotDiv.textContent = data.error || 'Error while contacting Learnify.';
                                } else {
                                    alert(data.error || 'Error while contacting Learnify.');
                                }
                                return;
                            }

                            if (pendingBotDiv) {
                                pendingBotDiv.innerHTML = data.reply_html || '<p>(No reply)</p>';
                            } else if (chatBody) {
                                const botDiv = document.createElement('div');
                                botDiv.className = 'learnify-msg learnify-bot';
                                botDiv.innerHTML = data.reply_html || '<p>(No reply)</p>';
                                chatBody.appendChild(botDiv);
                            }

                            if (chatBody) {
                                chatBody.scrollTop = chatBody.scrollHeight;
                            }
                        } catch (learnifyError) {
                            console.error('Learnify request failed:', learnifyError);
                            if (pendingBotDiv) {
                                pendingBotDiv.textContent = 'Failed to ask Learnify. Please try again.';
                            } else {
                                alert('Failed to ask Learnify. Please try again.');
                            }
                        }
                    });
                    
                } catch (error) {
                    console.error('Error fetching assessment details:', error);
                    alert('Failed to load assessment details. Please try again.');
                }
            });
        });

        document.querySelectorAll('.section-assessment .view-result').forEach(button => {
            button.addEventListener('click', function () {
                const assessmentId = this.classList[1];
                const selectedAssessment = data.find(a => a.id === parseInt(assessmentId));

                const assessmentResult = document.querySelector('.section-assessment .assessment-result');
                assessmentResult.style.display = 'flex';
                selectedAssessment.remark = selectedAssessment.remark.replace(/\n/g, '<br>');
                assessmentResult.innerHTML = `
                    <div class="assessment-result-content">
                        <h1>Assessment Result</h1>
                        <p><span>Total Marks:</span> ${selectedAssessment.max_score}</p>
                        <p><span>Marks Obtained:</span> ${selectedAssessment.obtained_score}</p>
                        <p><span>Percentage:</span> ${Math.round((selectedAssessment.obtained_score / selectedAssessment.max_score) * 100)}%</p>
                        <p><span>Remarks:</span></p>
                        <div style="background: #f8f9fa; padding: 10px; border-radius: 6px; margin-bottom: 15px;">
                            ${selectedAssessment.remark}
                        </div>
                        <button class="close-button">Close</button>
                    </div>
                `;

                const closeButton = document.querySelector('.section-assessment .close-button');
                closeButton.addEventListener('click', function () {
                    assessmentResult.style.display = 'none';
                });
            });
        });
    } catch (error) {
        console.error('Error:', error);
    }
});

// Render charts on student results
document.addEventListener('DOMContentLoaded', function() {
    const root = document.querySelector('.section-results .tdb-card-content[data-student-ctx="true"]');
    if (!root || !window.THTCharts) return;
    try {
        const parseJSONScript = (id, fallback) => {
            try {
                const el = document.getElementById(id);
                if (!el || !el.textContent) return fallback;
                return JSON.parse(el.textContent);
            } catch (e) {
                console.warn('Failed parsing JSON for', id, e);
                return fallback;
            }
        };

        const trend = parseJSONScript('sdb-trend-data', []);
        const subject = parseJSONScript('sdb-subject-data', {});
        const qtype = parseJSONScript('sdb-qtype-data', {});
        window.THTCharts.renderStudentCharts({
            trend_data: trend,
            subject_breakdown: subject,
            question_type_breakdown: qtype
        });
        // Ensure charts lay out after fonts/styles settle
        setTimeout(() => window.dispatchEvent(new Event('resize')), 100);
    } catch (e) {
        console.error('Chart render error:', e);
    }
});

document.querySelector('.sb-assessment-comp').addEventListener("click", async function () {
    try {
        const data = await fetch("/assessment/api/get_assessment?competition=ALL_COMPETITIONS", {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            }
        }).then(handleResponse);

        console.log('Competition Assessment API response:', data);

        const container = document.querySelector('.section-assessment-comp .see-assessment-container');

        if (data.length === 0) {
            container.innerHTML = '<p>No assignments present</p>';
            return;
        }

        container.innerHTML = '';
        data.forEach(assessment => {
            const assessmentDiv = document.createElement('div');
            assessmentDiv.className = 'assessment-card';
            assessmentDiv.innerHTML = `
                <div class="assessment-title">${assessment.name}</div>
                <p>${(() => {
                    const desc = assessment.description;
                    const matches = desc.match(/exam (.*?) in (.*?) on the topic (.*?)\. The difficulty level.*?(easy|medium|hard)/i);
                    if (!matches) return assessment.description.length > 70 ?
                        assessment.description.substring(0, 70) + '...' :
                        assessment.description;

                    return `Competition: ${matches[1]}<br>
                                Subject: ${matches[2]}<br>
                                Topic: ${matches[3]}<br>
                                Difficulty: ${matches[4].charAt(0).toUpperCase() + matches[4].slice(1)}`;
                })()
                }</p>
                <p class="assessment-id">Assessment Id: ${assessment.id}</p>
                <p>Due Date: ${assessment.due_date}</p>
                <p>Standard: ${assessment.standard}</p>
                <p>Section: ${assessment.section}</p>
                <p>Duration: ${assessment.duration} minutes</p>
            `;

            console.log(assessment);
            
            // Add defensive fallback for status
            const status = assessment.status || 'pending';

            if (status === 'submitted') {
                assessmentDiv.innerHTML += `<button class="view-assessment ${assessment.id}">📥 Download Assessment</button>`;
                assessmentDiv.innerHTML += `<button class="view-assessment-details ${assessment.id}">📋 View Assessment</button>`;
                assessmentDiv.innerHTML += `<button class="view-result ${assessment.id}">View Result</button>`;
            } else if (status === 'pending' || status === 'not_submitted') {
                assessmentDiv.innerHTML += `<button class="give-assessment-btn ${assessment.id}">Give Assessment</button>`;
            } else if (status === 'missed') {
                assessmentDiv.innerHTML += `<button class="view-assessment ${assessment.id}">📥 Download Assessment</button>`;
                assessmentDiv.innerHTML += `<div class="missed-assessment">Missed Assessment</div>`;
            }

            container.appendChild(assessmentDiv);
        });

        // Add click handlers for Give Assessment buttons (Competition)
        document.querySelectorAll('.section-assessment-comp .give-assessment-btn').forEach(button => {
            button.addEventListener('click', function () {
                const assessmentId = this.classList[1];
                window.location.href = `/assessment/take-assessment/${assessmentId}`;
            });
        });

// Download competition assessment as PDF
document.querySelectorAll('.section-assessment-comp .view-assessment').forEach(button => {
    button.addEventListener('click', function () {
        const assessmentId = this.classList[1];
        const selectedAssessment = data.find(a => a.id === parseInt(assessmentId));
        if (!selectedAssessment || !selectedAssessment.assessment) {
            alert("No competition assessment data found!");
            return;
        }

        const { jsPDF } = window.jspdf;
        const doc = new jsPDF();
        let y = 20;

        doc.setFontSize(14);
        doc.text(`Competition Assessment: ${selectedAssessment.name}` , 10, y);
        y += 10;
        doc.setFontSize(11);
        doc.text(`Description: ${selectedAssessment.description || ''}` , 10, y);
        y += 10;
        doc.text(`Duration: ${selectedAssessment.duration || 0} minutes` , 10, y);
        y += 10;

        (selectedAssessment.assessment || []).forEach((q, i) => {
            if (y > 270) { doc.addPage(); y = 20; }
            doc.setFontSize(12);
            doc.text(`Q${i + 1}: ${q.question}` , 10, y);
            y += 8;
            if (q.options && Array.isArray(q.options)) {
                q.options.forEach((opt, idx) => {
                    doc.text(`   ${String.fromCharCode(65 + idx)}. ${opt}` , 15, y);
                    y += 7;
                });
            }
            y += 5;
        });

        doc.save(`${selectedAssessment.name.replace(/\s+/g, "_")}_Competition.pdf` );
    });
});

        // View Competition Assessment Details (shows questions with student answers vs correct answers)
        document.querySelectorAll('.section-assessment-comp .view-assessment-details').forEach(button => {
            button.addEventListener('click', async function () {
                const assessmentId = this.classList[1];
                
                try {
                    const response = await fetch(`/assessment/api/get_assessment_with_answers?assessment_id=${assessmentId}`, {
                        method: 'GET',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': getCsrfToken()
                        }
                    });
                    
                    if (!response.ok) {
                        throw new Error('Failed to fetch assessment details');
                    }
                    
                    const assessmentData = await response.json();
                    
                    // Create modal to show assessment with answers
                    const modal = document.createElement('div');
                    modal.className = 'assessment-details-modal';
                    modal.style.cssText = `
                        position: fixed;
                        top: 0;
                        left: 0;
                        width: 100%;
                        height: 100%;
                        background-color: rgba(0, 0, 0, 0.5);
                        display: flex;
                        justify-content: center;
                        align-items: center;
                        z-index: 1000;
                    `;
                    
                    let modalContent = `
                        <div style="
                            background: #ffffff;
                            color: #1f2937;
                            border-radius: 12px;
                            padding: 24px;
                            max-width: 800px;
                            width: 90%;
                            max-height: 80vh;
                            overflow-y: auto;
                            box-shadow: 0 20px 40px rgba(0,0,0,0.4);
                        ">
                            <h2 style="margin-bottom: 20px; color: #1f2937;">Competition Assessment Review: ${assessmentData.assessment_details.name}</h2>
                    `;

                    if (!assessmentData.submission) {
                        modalContent += `
                            <div style="margin-bottom: 20px; padding: 12px; background: #fef2f2; border-radius: 8px; border-left: 4px solid #dc2626;">
                                <p><strong>⚠️ No submission found</strong></p>
                                <p>You can still review all questions and correct answers below.</p>
                            </div>
                        `;

                        (assessmentData.assessment || []).forEach((question, index) => {
                            modalContent += `
                                <div style="margin-bottom: 24px; padding: 16px; border: 1px solid #e5e7eb; border-radius: 8px; background: #f9fafb;">
                                    <h4 style="margin-bottom: 12px; color: #1f2937;">Question ${index + 1}: ${question.question}</h4>
                            `;

                            if (question['question-type'] === 'MCQ') {
                                modalContent += `<div style=\"margin-bottom: 12px;\"><strong>Options:</strong></div>`;
                                (question.options || []).forEach((option, optIndex) => {
                                    const isCorrectChoice = String(parseInt(question.answer)) === String(optIndex);
                                    let optionStyle = '';
                                    if (isCorrectChoice) optionStyle = 'background: #dcfce7; border-left: 4px solid #16a34a;';
                                    modalContent += `
                                        <div style="padding: 8px; margin: 4px 0; ${optionStyle}">
                                            ${String.fromCharCode(65 + optIndex)}. ${option}
                                            ${isCorrectChoice ? ' ✓ (Correct Answer)' : ''}
                                        </div>
                                    `;
                                });
                            } else if (question['question-type'] === 'Written') {
                                modalContent += `
                                    <div>
                                        <strong>Model Answer:</strong>
                                        <div style="padding: 8px; background: #f0fdf4; border-radius: 4px; margin-top: 4px;">${question.answer || ''}</div>
                                    </div>
                                `;
                            }

                            modalContent += `</div>`;
                        });
                    } else {
                        modalContent += `
                            <div style="margin-bottom: 20px; padding: 12px; background: #f3f4f6; border-radius: 8px;">
                                <p><strong>Score:</strong> ${assessmentData.submission.obtained_score}/${assessmentData.submission.max_score} (${Math.round((assessmentData.submission.obtained_score / Math.max(1, assessmentData.submission.max_score)) * 100)}%)</p>
                                <p><strong>Submitted:</strong> ${new Date(assessmentData.submission.submission_date).toLocaleDateString()}</p>
                            </div>
                        `;

                        (assessmentData.assessment || []).forEach((question, index) => {
                            const studentAnswersArr = assessmentData.student_answers || [];
                            const studentAnswer = studentAnswersArr[index] || {};
                            const stuAns = studentAnswer.answer;
                            const isCorrect = question['question-type'] === 'MCQ'
                                ? (stuAns !== undefined && stuAns !== null && String(parseInt(question.answer)) === String(parseInt(stuAns)))
                                : true;

                            modalContent += `
                                <div style="margin-bottom: 24px; padding: 16px; border: 1px solid #e5e7eb; border-radius: 8px; background: ${isCorrect ? '#f0fdf4' : '#fef2f2'};">
                                    <h4 style="margin-bottom: 12px; color: #1f2937;">Question ${index + 1}: ${question.question}</h4>
                            `;

                            if (question['question-type'] === 'MCQ') {
                                modalContent += `<div style=\"margin-bottom: 12px;\"><strong>Options:</strong></div>`;
                                (question.options || []).forEach((option, optIndex) => {
                                    const isStudentChoice = String(parseInt(stuAns)) === String(optIndex);
                                    const isCorrectChoice = String(parseInt(question.answer)) === String(optIndex);
                                    let optionStyle = '';
                                    if (isCorrectChoice) optionStyle = 'background: #dcfce7; border-left: 4px solid #16a34a;';
                                    if (isStudentChoice && !isCorrectChoice) optionStyle = 'background: #fef2f2; border-left: 4px solid #dc2626;';
                                    modalContent += `
                                        <div style="padding: 8px; margin: 4px 0; ${optionStyle}">
                                            ${String.fromCharCode(65 + optIndex)}. ${option}
                                            ${isCorrectChoice ? ' ✓' : ''}
                                            ${isStudentChoice ? ' (Your Answer)' : ''}
                                        </div>
                                    `;
                                });
                            } else if (question['question-type'] === 'Written') {
                                modalContent += `
                                    <div style="margin-bottom: 12px;">
                                        <strong>Your Answer:</strong>
                                        <div style="padding: 8px; background: #f9fafb; border-radius: 4px; margin-top: 4px;">${(stuAns || '').toString() || 'No answer provided'}</div>
                                    </div>
                                    <div>
                                        <strong>Model Answer:</strong>
                                        <div style="padding: 8px; background: #f0fdf4; border-radius: 4px; margin-top: 4px;">${question.answer || ''}</div>
                                    </div>
                                `;
                            }

                            modalContent += `</div>`;
                        });
                    }

                    modalContent += `
                            <div style="text-align: center; margin-top: 24px;">
                                <button onclick="this.closest('.assessment-details-modal').remove()" style="background: #4f46e5; color: white; border: none; padding: 12px 24px; border-radius: 6px; cursor: pointer;">Close</button>
                            </div>
                        </div>
                    `;
                    
                    modal.innerHTML = modalContent;
                    document.body.appendChild(modal);
                    
                } catch (error) {
                    console.error('Error fetching assessment details:', error);
                    alert('Failed to load assessment details. Please try again.');
                }
            });
        });

        document.querySelectorAll('.section-assessment-comp .view-result').forEach(button => {
            button.addEventListener('click', function () {
                const assessmentId = this.classList[1];
                const selectedAssessment = data.find(a => a.id === parseInt(assessmentId));

                const assessmentResult = document.querySelector('.section-assessment-comp .assessment-result');
                assessmentResult.style.display = 'flex';
                selectedAssessment.remark = selectedAssessment.remark.replace(/\n/g, '<br>');
                assessmentResult.innerHTML = `
                    <div class="assessment-result-content">
                        <h1>Competition Assessment Result</h1>
                        <p><span>Total Marks:</span> ${selectedAssessment.max_score}</p>
                        <p><span>Marks Obtained:</span> ${selectedAssessment.obtained_score}</p>
                        <p><span>Percentage:</span> ${Math.round((selectedAssessment.obtained_score / selectedAssessment.max_score) * 100)}%</p>
                        <p><span>Remarks:</span></p>
                        <div style="background: #f8f9fa; padding: 10px; border-radius: 6px; margin-bottom: 15px;">
                            ${selectedAssessment.remark}
                        </div>
                        <button class="close-button">Close</button>
                    </div>
                `;

                const closeButton = document.querySelector('.section-assessment-comp .close-button');
                closeButton.addEventListener('click', function () {
                    assessmentResult.style.display = 'none';
                });
            });
        });
    } catch (error) {
        console.error('Error:', error);
    }
});

document.querySelector('.sb-events').addEventListener("click", async function () {
    try {
        const response = await fetch('/schools/api/event', {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            }
        }).then(handleResponse);

        const container = document.querySelector('.see-events-container');

        if (response.length === 0) {
            container.innerHTML = '<p>No events present</p>';
            return;
        }

        container.innerHTML = '';
        const data = response.data;
        data.forEach(event => {
            const card = document.createElement('article');
            card.className = 'tdb-event-card';

            const hasImage = event.image && event.image !== 'None' && event.image !== null && event.image !== '';
            const media = hasImage
                ? `<div class="tdb-event-card__media" style="background-image:url('${event.image}')"></div>`
                : `<div class="tdb-event-card__media tdb-event-card__media--placeholder"><i class="fa-solid fa-calendar-star"></i></div>`;

            const description = event.description ? event.description : 'No description provided.';

            card.innerHTML = `
                ${media}
                <div class="tdb-event-card__body">
                    <h3 class="tdb-event-card__title">${event.eventName}</h3>
                    <p class="tdb-event-card__copy">${description}</p>
                    <div class="tdb-event-card__meta">
                        <span><i class="fa-regular fa-calendar"></i>${event.date}</span>
                        ${event.standard ? `<span><i class="fa-solid fa-graduation-cap"></i>Class ${event.standard}</span>` : ''}
                        ${event.section ? `<span><i class="fa-solid fa-layer-group"></i>Section ${event.section}</span>` : ''}
                    </div>
                </div>
            `;

            container.appendChild(card);
        });
    } catch (error) {
        console.error('Error:', error);
    }
});

document.querySelector('.sb-attendance').addEventListener("click", async function () {
    try {
        const currentMonth = new Date().getMonth() + 1;  // getMonth() returns 0-11

        const response = await fetch(`/schools/api/get_attendance?month=${currentMonth}`, {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            }
        }).then(handleResponse);

        console.log(response);
        if (response.status === 200) {
            const attendanceData = response.data;
            const attendanceSection = document.querySelector('.section-attendance');

            const attendanceCard = document.createElement('div');
            attendanceCard.className = 'attendance-card';

            const monthNames = ["January", "February", "March", "April", "May", "June",
                "July", "August", "September", "October", "November", "December"];

            const lastMarkedText = attendanceData.last_marked_at ?
                `Last Updated: ${attendanceData.last_marked_at}` :
                'Attendance not yet marked';

            attendanceCard.innerHTML = `
                <div class="attendance-stats">
                    <h2>${monthNames[attendanceData.month - 1]} Attendance</h2>
                    <div class="stats-container">
                        <div class="stat-item present">
                            <span class="stat-value">${attendanceData.present_days}</span>
                            <span class="stat-label">Present Days</span>
                        </div>
                        <div class="stat-item absent">
                            <span class="stat-value">${attendanceData.absent_days}</span>
                            <span class="stat-label">Absent Days</span>
                        </div>
                        <div class="stat-item percentage">
                            <span class="stat-value">${Math.round((attendanceData.present_days / (attendanceData.present_days + attendanceData.absent_days)) * 100)}%</span>
                            <span class="stat-label">Attendance Rate</span>
                        </div>
                    </div>
                    <div class="last-updated">
                        <small>${lastMarkedText}</small>
                    </div>
                </div>
            `;

            // Clear previous content and add new card
            let contentArea = attendanceSection.querySelector('.attendance-card-slot');
            if (!contentArea) {
                const titleEl = attendanceSection.querySelector('.content-section-title');
                contentArea = titleEl ? titleEl.nextElementSibling : null;
            }
            if (contentArea) {
                contentArea.innerHTML = '';
                contentArea.appendChild(attendanceCard);
            } else {
                attendanceSection.appendChild(attendanceCard);
            }
        }
    } catch (error) {
        console.error('Error:', error);
    }
});


const assessmentDefaultBtn = document.querySelector('.sb-assessment');
if (assessmentDefaultBtn) {
    setTimeout(() => {
        assessmentDefaultBtn.dispatchEvent(new MouseEvent('click', { bubbles: true }));
    }, 0);
}

// Load competition assessments when section is shown
document.addEventListener('DOMContentLoaded', function () {
  const compSection = document.querySelector(".section-assessment-comp");
  if (compSection) {
    compSection.addEventListener("section-shown", function () {
      if (typeof loadCompetitionAssessments === "function") {
        loadCompetitionAssessments();
      }
    });
  }
});
document.addEventListener('DOMContentLoaded', function () {
  const notifyBtn = document.getElementById('sdbNotifyBtn');
  const clearBtn = document.getElementById('sdbClearNotifyBtn');
  const messageEl = document.getElementById('sdbNotificationMessage');

  if (!notifyBtn || !clearBtn || !messageEl) {
    return;
  }

  notifyBtn.addEventListener('click', () => {
    const now = new Date();
    const formatted = now.toLocaleDateString(undefined, {
      year: 'numeric',
      month: 'long',
      day: 'numeric'
    });
    messageEl.textContent = 'You are marked present at ' + formatted + '.';
    messageEl.classList.add('active');
    clearBtn.disabled = false;
  });

  clearBtn.addEventListener('click', () => {
    messageEl.textContent = '';
    messageEl.classList.remove('active');
    clearBtn.disabled = true;
  });
});
