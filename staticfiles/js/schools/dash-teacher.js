const assessmentForm = document.querySelector('.section-make-assessment form');
const generateButton = assessmentForm.querySelector('.generate-assessment-button');
const confirmButton = assessmentForm.querySelector('.confirm-assessment-button');
const assessmentFormComp = document.querySelector('.section-make-competition-assessment form');
const generateButtonComp = assessmentFormComp.querySelector('.generate-assessment-button-comp');
const confirmButtonComp = assessmentFormComp.querySelector('.confirm-assessment-button-comp');

// --- Board → Subject mapping ---
// These lists are merged per board across classes/streams.
// CBSE
const CBSE_SUBJECTS = [
	"English",
	"Hindi",
	"Mathematics",
	"Environmental Studies (EVS)",
	"Science",
	"Social Science (History, Geography, Civics)",
	"Computer Science",
	"English (Language and Literature)",
	"Hindi (Course A or B)",
	"Physics",
	"Chemistry",
	"Biology",
	"History",
	"Geography",
	"Political Science",
	"Economics",
	"Computer Applications",
	"Information Technology",
	"English (Core)",
	"Mathematics", // included above but safe duplicate
	"Biotechnology",
	"Accountancy",
	"Business Studies",
	"Informatics Practices",
	"Psychology",
	"Sociology",
	"Legal Studies"
];

// UP Board
const UP_SUBJECTS = [
	"Hindi",
	"English",
	"Mathematics",
	"Environmental Studies",
	"Science",
	"Social Science",
	"Physics",
	"Chemistry",
	"Biology",
	"Geography",
	"History",
	"Civics",
	"Sociology",
	"Psychology",
	"Education",
	"Accountancy",
	"Business Organization & Correspondence",
	"Economics",
	"Banking"
];

// CISCE
const CISCE_SUBJECTS = [
	"English",
	"Hindi",
	"Mathematics",
	"Environmental Studies",
	"Computer Studies",
	"Science (Physics, Chemistry, Biology)",
	"History & Civics",
	"Geography",
	"Computer Applications",
	"Economic Applications",
	"Commercial Applications",
	"History, Civics & Geography",
	"Physics",
	"Chemistry",
	"Biology",
	"Economics",
	"Commercial Studies",
	"Business Studies",
	"Accountancy",
	"Commerce",
	"Political Science",
	"Sociology",
	"Psychology",
	"Legal Studies",
	"Biotechnology",
	"Computer Science"
];

// Helper: unique + clean
function uniqueList(arr) {
	const seen = {};
	return arr.filter(subj => {
		if (!subj) return false;
		if (seen[subj]) return false;
		seen[subj] = true;
		return true;
	});
}

const BOARD_DATA = {
  "CBSE": {
    1: ["English", "Hindi", "Mathematics", "Environmental Studies (EVS)"],
    2: ["English", "Hindi", "Mathematics", "Environmental Studies (EVS)"],
    3: ["English", "Hindi", "Mathematics", "Environmental Studies (EVS)"],
    4: ["English", "Hindi", "Mathematics", "Environmental Studies (EVS)"],
    5: ["English", "Hindi", "Mathematics", "Environmental Studies (EVS)"],
    6: ["English", "Hindi", "Mathematics", "Science", "Social Science (History, Geography, Civics)", "Computer Science"],
    7: ["English", "Hindi", "Mathematics", "Science", "Social Science (History, Geography, Civics)", "Computer Science"],
    8: ["English", "Hindi", "Mathematics", "Science", "Social Science (History, Geography, Civics)", "Computer Science"],
    9: ["English (Language and Literature)", "Hindi (Course A or B)", "Mathematics", "Physics", "Chemistry", "Biology", "History", "Geography", "Political Science", "Economics", "Computer Applications", "Information Technology"],
    10: ["English (Language and Literature)", "Hindi (Course A or B)", "Mathematics", "Physics", "Chemistry", "Biology", "History", "Geography", "Political Science", "Economics", "Computer Applications", "Information Technology"],
    11: {
      "Science": ["English (Core)", "Physics", "Chemistry", "Mathematics", "Biology", "Computer Science", "Economics", "Biotechnology"],
      "Commerce": ["English (Core)", "Accountancy", "Business Studies", "Economics", "Mathematics", "Informatics Practices"],
      "Arts": ["English (Core)", "History", "Geography", "Political Science", "Psychology", "Sociology", "Economics", "Legal Studies"]
    },
    12: {
      "Science": ["English (Core)", "Physics", "Chemistry", "Mathematics", "Biology", "Computer Science", "Economics", "Biotechnology"],
      "Commerce": ["English (Core)", "Accountancy", "Business Studies", "Economics", "Mathematics", "Informatics Practices"],
      "Arts": ["English (Core)", "History", "Geography", "Political Science", "Psychology", "Sociology", "Economics", "Legal Studies"]
    }
  },

  "UP": {
    1: ["Hindi", "English", "Mathematics", "Environmental Studies"],
    2: ["Hindi", "English", "Mathematics", "Environmental Studies"],
    3: ["Hindi", "English", "Mathematics", "Environmental Studies"],
    4: ["Hindi", "English", "Mathematics", "Environmental Studies"],
    5: ["Hindi", "English", "Mathematics", "Environmental Studies"],
    6: ["Hindi", "English", "Mathematics", "Science", "Social Science"],
    7: ["Hindi", "English", "Mathematics", "Science", "Social Science"],
    8: ["Hindi", "English", "Mathematics", "Science", "Social Science"],
    9: ["Hindi", "English", "Mathematics", "Science", "Social Science", "Computer"],
    10: ["Hindi", "English", "Mathematics", "Science", "Social Science", "Computer"],
    11: {
      "Science": ["Hindi", "English", "Physics", "Chemistry", "Mathematics", "Biology"],
      "Arts": ["Hindi", "English", "History", "Geography", "Civics", "Economics", "Sociology", "Psychology", "Education"],
      "Commerce": ["English", "Accountancy", "Business Organization & Correspondence", "Economics", "Banking"]
    },
    12: {
      "Science": ["Hindi", "English", "Physics", "Chemistry", "Mathematics", "Biology"],
      "Arts": ["Hindi", "English", "History", "Geography", "Civics", "Economics", "Sociology", "Psychology", "Education"],
      "Commerce": ["English", "Accountancy", "Business Organization & Correspondence", "Economics", "Banking"]
    }
  },

  "CISCE": {
    1: ["English", "Hindi", "Mathematics", "Environmental Studies", "Computer Studies"],
    2: ["English", "Hindi", "Mathematics", "Environmental Studies", "Computer Studies"],
    3: ["English", "Hindi", "Mathematics", "Environmental Studies", "Computer Studies"],
    4: ["English", "Hindi", "Mathematics", "Environmental Studies", "Computer Studies"],
    5: ["English", "Hindi", "Mathematics", "Environmental Studies", "Computer Studies"],
    6: ["English", "Hindi", "Mathematics", "Science (Physics, Chemistry, Biology)", "History & Civics", "Geography", "Computer Applications"],
    7: ["English", "Hindi", "Mathematics", "Science (Physics, Chemistry, Biology)", "History & Civics", "Geography", "Computer Applications"],
    8: ["English", "Hindi", "Mathematics", "Science (Physics, Chemistry, Biology)", "History & Civics", "Geography", "Computer Applications"],
    9: ["English", "Hindi", "History, Civics & Geography", "Mathematics", "Physics", "Chemistry", "Biology", "Economics", "Commercial Studies", "Computer Applications", "Economic Applications", "Commercial Applications"],
    10: ["English", "Hindi", "History, Civics & Geography", "Mathematics", "Physics", "Chemistry", "Biology", "Economics", "Commercial Studies", "Computer Applications", "Economic Applications", "Commercial Applications"],
    11: {
      "Science": ["Physics", "Chemistry", "Biology", "Mathematics", "Computer Science", "Biotechnology"],
      "Commerce": ["Accountancy", "Commerce", "Economics", "Business Studies"],
      "Arts": ["History", "Political Science", "Sociology", "Psychology", "Economics", "Geography", "Legal Studies"]
    },
    12: {
      "Science": ["Physics", "Chemistry", "Biology", "Mathematics", "Computer Science", "Biotechnology"],
      "Commerce": ["Accountancy", "Commerce", "Economics", "Business Studies"],
      "Arts": ["History", "Political Science", "Sociology", "Psychology", "Economics", "Geography", "Legal Studies"]
    }
  }
};

// Get the new form fields
const boardSelect = assessmentForm.querySelector('#board-select');
const classSelect = assessmentForm.querySelector('#class-select');
const subjectSelect = assessmentForm.querySelector('#subject-select');
const topicInput = assessmentForm.querySelector('#topic-name-input');
const bookInput = assessmentForm.querySelector('#book-name-input');

// Populate classes 1–12
function populateClasses() {
  classSelect.innerHTML = '<option value="">Select Class</option>';
  for (let i = 1; i <= 12; i++) {
    const opt = document.createElement('option');
    opt.value = i;
    opt.textContent = `Class ${i}`;
    classSelect.appendChild(opt);
  }
  classSelect.disabled = false;
}

// When Board changes → reset and repopulate classes
boardSelect.addEventListener('change', () => {
  populateClasses();
  subjectSelect.innerHTML = '<option value="">Select Subject</option>';
  subjectSelect.disabled = true;
});

// When Class changes → populate subjects
classSelect.addEventListener('change', () => {
  const board = boardSelect.value;
  const cls = parseInt(classSelect.value);

  subjectSelect.innerHTML = '<option value="">Select Subject</option>';
  subjectSelect.disabled = true;

  if (!board || !cls || !BOARD_DATA[board]) return;

  const classData = BOARD_DATA[board][cls];
  let subjects = [];

  if (Array.isArray(classData)) {
    // Simple list (classes 1–10)
    subjects = classData;
  } else if (typeof classData === 'object') {
    // Merge all subjects from all streams (classes 11–12)
    Object.values(classData).forEach(arr => {
      subjects.push(...arr);
    });
  }

  // Remove duplicates
  subjects = [...new Set(subjects)];

  subjects.forEach(sub => {
    const opt = document.createElement('option');
    opt.value = sub;
    opt.textContent = sub;
    subjectSelect.appendChild(opt);
  });

  subjectSelect.disabled = false;
});

// Populate student dropdown when page loads
document.addEventListener('DOMContentLoaded', async function() {
	try {
		console.log('Fetching student data...');
		const data = await fetch('/schools/api/fetch_class_data/', {
			method: 'POST',
			headers: {
				'Content-Type': 'application/json',
				'X-CSRFToken': getCsrfToken()
			},
			body: JSON.stringify({})
		}).then(handleResponse);

		console.log('Received student data:', data);

		const studentSelect = document.getElementById('student-select');
		const ptStudentSelect = document.getElementById('pt-student-select');
		const list = Array.isArray(data) ? data : (data && data.data ? data.data : []);
		console.log('Students returned:', list.length, list);

		if (studentSelect) {
			studentSelect.innerHTML = '<option value="">Select Student</option>';
		}
		if (ptStudentSelect) {
			ptStudentSelect.innerHTML = '<option value="">Select Student</option>';
		}

		list.forEach(student => {
			const value = student.id || student.account_id;
			const label = student.username || student.account__username || student.email || ('Student ' + (value || ''));
			if (studentSelect) {
				const option = document.createElement('option');
				option.value = value ?? '';
				option.textContent = label;
				studentSelect.appendChild(option);
			}
			if (ptStudentSelect) {
				const option2 = document.createElement('option');
				option2.value = value ?? '';
				option2.textContent = label;
				ptStudentSelect.appendChild(option2);
			}
		});
	} catch (error) {
		console.error('Error loading students:', error);
		// Don't break the page if this fails
	}
});

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        initTeacherDashboard();
        initLinkStudentForm();
    });
} else {
    initTeacherDashboard();
    initLinkStudentForm();
}

function getCsrfToken() {
	return document.querySelector('[name=csrfmiddlewaretoken]').value;
}

const handleResponse = async (response) => {
	console.log('Response:', response);
	console.log('Response status:', response.status);
	console.log('Response headers:', response.headers);

	if (response.ok) {
		const data = await response.json();
		return data;
	}

	// Get the error message from the response
	let errorMessage = 'Unknown error';
	try {
		const errorData = await response.json();
		console.log('Error data:', errorData);
		errorMessage = errorData.error || errorData.message || `HTTP ${response.status}: ${response.statusText}`;
	} catch (e) {
		console.log('Could not parse error response:', e);
		errorMessage = `HTTP ${response.status}: ${response.statusText}`;
	}

	throw new Error(errorMessage);
}

function renderEditableQuestions(assessmentData, containerId, assessmentDetails, infoContainerId = '.assessment-info') {
	const container = document.getElementById(containerId);
	// Clear previous questions
	container.innerHTML = '';

	if (assessmentDetails) {
		const assessmentInfo = document.querySelector(infoContainerId);
		assessmentInfo.style.display = 'block';
		// Clear previous assessment details
		assessmentInfo.innerHTML = '';
		// Display assessment details
		assessmentInfo.innerHTML = `
        <h1>Assessment Preview</h1>
        <h2>${assessmentDetails.assessment_name}</h2>
        <p><strong>Description:</strong> ${assessmentDetails.assessment_description}</p>
        <p><strong>Question Types:</strong> ${assessmentDetails.question_types}</p>
        <p><strong>Duration:</strong> ${assessmentDetails.duration} minutes</p>
        <p><strong>Standard:</strong> ${assessmentDetails.standard}</p>
        <p><strong>Number of Questions:</strong> ${assessmentDetails.num_questions}</p>
        `;
	}

	// Create the editable questions container with class for styling
	const editableContainer = document.createElement('div');
	editableContainer.className = 'editable-assessment-container';

	assessmentData.forEach((question, index) => {
		const questionElement = document.createElement('div');
		questionElement.className = `question-card editable-question ${question['question-type'].toLowerCase()}-question`;
		questionElement.dataset.questionIndex = index;
		questionElement.dataset.questionType = question['question-type'];

		// Create the question content structure
		let questionHTML = `
        <div class="question-header">
            <span class="question-number">Question ${index + 1}</span>
            <span class="question-type-label">${question['question-type']}</span>
        </div>
        <div class="question-content">
            <div class="question-text-container">
                <label>Question:</label>
                <div class="editable-field question-text" contenteditable="true" data-field="question">${question.question}</div>
            </div>
        `;

		if (question['question-type'] === 'MCQ') {
			questionHTML += `<div class="options-container">
                <label>Options:</label>
                <ul class="editable-options">`;

			question.options.forEach((option, optIndex) => {
				questionHTML += `
                <li class="option-item">
                    <span class="option-label">${String.fromCharCode(65 + optIndex)}.</span>
                    <div class="editable-field option-text" contenteditable="true" data-option-index="${optIndex}">${option}</div>
                </li>`;
			});

			// Add more options if less than 4
			for (let i = question.options.length; i < 4; i++) {
				questionHTML += `
                <li class="option-item">
                    <span class="option-label">${String.fromCharCode(65 + i)}.</span>
                    <div class="editable-field option-text" contenteditable="true" data-option-index="${i}">Option ${i + 1}</div>
                </li>`;
			}

			questionHTML += `</ul>
                <div class="answer-selection">
                    <label>Correct Answer:</label>
                    <select class="mcq-answer-select">`;

			for (let i = 0; i < 4; i++) {
				const selected = question.answer === i ? 'selected' : '';
				questionHTML += `<option value="${i}" ${selected}>${String.fromCharCode(65 + i)}</option>`;
			}

			questionHTML += `</select>
                </div>
            </div>`;
		} else if (question['question-type'] === 'Written') {
			questionHTML += `<div class="answer-container">
                <label>Answer:</label>
                <div class="editable-field answer-text" contenteditable="true" data-field="answer">${question.answer || ''}</div>
            </div>`;
		}

		// Add question control buttons
		questionHTML += `
        <div class="question-controls">
            <button type="button" class="question-control-btn delete-question-btn">Delete Question</button>
        </div>
        </div>`;

		questionElement.innerHTML = questionHTML;
		editableContainer.appendChild(questionElement);
	});

	// Add button to add a new question
	const addQuestionContainer = document.createElement('div');
	addQuestionContainer.className = 'add-question-container';
	addQuestionContainer.innerHTML = `
        <button type="button" class="add-question-btn">+ Add New Question</button>
        <div class="add-question-type-selector" style="display: none;">
            <button type="button" class="add-mcq-btn">Multiple Choice</button>
            <button type="button" class="add-written-btn">Written Answer</button>
        </div>
    `;
	editableContainer.appendChild(addQuestionContainer);

	// Append the editable container to the main container
	container.appendChild(editableContainer);

	// Attach event listeners for editable assessment
	attachEditableAssessmentListeners(container);
}

function renderQuestions(assessmentData, containerId, assessmentDetails, infoContainerId = '.assessment-info') {
	const container = document.getElementById(containerId);
	// Clear previous questions
	container.innerHTML = '';
	if (assessmentDetails) {
		const assessmentInfo = document.querySelector(infoContainerId);
		assessmentInfo.style.display = 'block';
		// Clear previous assessment details
		assessmentInfo.innerHTML = '';
		// Display assessment details
		assessmentInfo.innerHTML = `
		<h1>Assessment Preview</h1>
		<h2>${assessmentDetails.assessment_name}</h2>
		<p><strong>Description:</strong> ${assessmentDetails.assessment_description}</p>
		<p><strong>Question Types:</strong> ${assessmentDetails.question_types}</p>
		<p><strong>Duration:</strong> ${assessmentDetails.duration} minutes</p>
		<p><strong>Standard:</strong> ${assessmentDetails.standard}</p>
		<p><strong>Number of Questions:</strong> ${assessmentDetails.num_questions}</p>
		`;
	}

	console.log(assessmentData)

	assessmentData.forEach((question, index) => {
		const questionElement = document.createElement('div');
		questionElement.className = `question-card ${question['question-type'].toLowerCase()}-question`;

		let questionHTML = `
            <div class="question-header">
                <span>Question ${index + 1}</span>
                <span class="question-type">${question['question-type']}</span>
            </div>
            <div class="question-text">${question.question}</div>
        `;

		if (question['question-type'] === 'MCQ') {
			questionHTML += `<ul class="options">`;
			question.options.forEach((option, optIndex) => {
				if (optIndex + 1 == question.answer) {
					questionHTML += `<li class="option correct">${String.fromCharCode(65 + optIndex)}. ${option}</li>`;
				}
				else {
					questionHTML += `<li class="option">${String.fromCharCode(65 + optIndex)}. ${option}</li>`;
				}
			});
			questionHTML += `</ul>`;
		} else if (question['question-type'] === 'Written') {
			questionHTML += `<div class="answer-area">${question.answer}</div>`;
		}

		questionElement.innerHTML = questionHTML;
		container.appendChild(questionElement);
	});
}

function renderTeacherAssessmentPreview(assessmentObj) {
	const overlay = getTeacherPreviewOverlay();
	const questions = Array.isArray(assessmentObj.assessment) ? assessmentObj.assessment : [];
	const standardText = assessmentObj.standard ? `Standard ${assessmentObj.standard}` : '';
	const sectionText = assessmentObj.section ? ` · Section ${assessmentObj.section}` : '';

	const metaItems = [
		{ label: 'Due date', value: formatDateDisplay(assessmentObj.due_date) },
		{ label: 'Duration', value: assessmentObj.duration ? `${assessmentObj.duration} mins` : 'Not set' },
		{ label: 'Competition', value: assessmentObj.competition || 'SCHOOL' },
		{ label: 'Questions', value: questions.length || 0 },
	];

	const metaGrid = metaItems.map(item => `
		<div class="tdb-preview-meta-item">
			<span class="tdb-preview-meta-label">${item.label}</span>
			<span class="tdb-preview-meta-value">${escapeHtml(item.value)}</span>
		</div>
	`).join('');

	const heroCard = `
		<article class="tdb-preview-card tdb-preview-card--hero">
			<div class="tdb-preview-card__header">
				<div>
					<span class="tdb-preview-card__label">Assessment Preview</span>
					<h3 class="tdb-preview-card__title">${escapeHtml(assessmentObj.name || 'Assessment')}</h3>
					<p class="tdb-preview-card__meta">${escapeHtml(`${standardText}${sectionText}`)}</p>
				</div>
				<span class="tdb-preview-card__badge">${escapeHtml((assessmentObj.status || 'Assigned').replace(/_/g, ' '))}</span>
			</div>
			${assessmentObj.description ? `<p class="tdb-preview-card__question">${escapeHtml(assessmentObj.description)}</p>` : ''}
			<div class="tdb-preview-meta-grid">
				${metaGrid}
			</div>
		</article>
	`;

	const questionCards = questions.length
		? questions.map((question, index) => buildTeacherPreviewQuestion(question, index)).join('')
		: `<div class="tdb-preview-empty">Questions will appear here once added to this assessment.</div>`;

	overlay.innerHTML = `
		<div class="tdb-preview-overlay__content">
			<button type="button" class="tdb-preview-overlay__close" aria-label="Close preview">&times;</button>
			${heroCard + questionCards}
		</div>
	`;

	const closeOverlay = () => {
		overlay.setAttribute('hidden', 'hidden');
		overlay.classList.remove('tdb-preview-overlay--visible');
		overlay.innerHTML = '';
		overlay.removeEventListener('click', onOverlayClick);
		document.removeEventListener('keydown', escHandler);
	};

	const onOverlayClick = (event) => {
		if (event.target === overlay) {
			closeOverlay();
		}
	};

	const escHandler = (event) => {
		if (event.key === 'Escape') {
			closeOverlay();
		}
	};

	const closeBtn = overlay.querySelector('.tdb-preview-overlay__close');
	if (closeBtn) {
		closeBtn.addEventListener('click', closeOverlay, { once: true });
	}

	overlay.addEventListener('click', onOverlayClick);
	document.addEventListener('keydown', escHandler);

	overlay.removeAttribute('hidden');
	requestAnimationFrame(() => overlay.classList.add('tdb-preview-overlay--visible'));
}

function buildTeacherPreviewQuestion(question, index) {
	const questionTypeRaw = (question['question-type'] || question.question_type || question.type || 'Question').toString();
	const questionType = questionTypeRaw.toUpperCase();
	const questionText = escapeHtml(question.question || question.prompt || 'Question text not provided.');

	let bodyMarkup = '';
	if (questionType === 'MCQ') {
		const options = question.options || question.choices || [];
		let answerIndex = Number(question.answer);
		if (!Number.isNaN(answerIndex)) {
			if (answerIndex < 1) {
				answerIndex = answerIndex + 1;
			}
		} else {
			answerIndex = null;
		}

		const listItems = options.map((option, optIndex) => {
			const isCorrect = answerIndex === optIndex + 1;
			return `
				<li class="tdb-preview-card__option ${isCorrect ? 'correct' : ''}">
					<span class="tdb-preview-card__option-label">${String.fromCharCode(65 + optIndex)}.</span>
					<span>${escapeHtml(option)}</span>
				</li>
			`;
		}).join('');

		bodyMarkup = `<ul class="tdb-preview-card__options">${listItems}</ul>`;
	} else {
		bodyMarkup = `
			<div class="tdb-preview-card__written">
				<span class="tdb-preview-card__written-label">Model Answer</span>
				<p class="tdb-preview-card__written-answer">${escapeHtml(question.answer || 'No answer provided.')}</p>
			</div>
		`;
	}

	return `
		<article class="tdb-preview-card">
			<div class="tdb-preview-card__header">
				<span class="tdb-preview-card__label">Question ${index + 1}</span>
				<span class="tdb-preview-card__badge">${escapeHtml(questionType)}</span>
			</div>
			<p class="tdb-preview-card__question">${questionText}</p>
			${bodyMarkup}
		</article>
	`;
}

function getTeacherPreviewOverlay() {
	let overlay = document.getElementById('teacherPreviewOverlay');
	if (!overlay) {
		overlay = document.createElement('div');
		overlay.id = 'teacherPreviewOverlay';
		overlay.className = 'tdb-preview-overlay tdb-v2';
		overlay.setAttribute('hidden', 'hidden');
		overlay.setAttribute('role', 'dialog');
		overlay.setAttribute('aria-modal', 'true');
		overlay.setAttribute('aria-label', 'Assessment preview');
		document.body.appendChild(overlay);
	}
	return overlay;
}

function escapeHtml(value) {
	const div = document.createElement('div');
	div.textContent = value == null ? '' : value;
	return div.innerHTML;
}

function formatDateDisplay(rawValue) {
	if (!rawValue) return 'Not set';
	const dateObj = new Date(rawValue);
	if (Number.isNaN(dateObj.getTime())) {
		return rawValue;
	}
	return dateObj.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
}

// --- helper to read CSRF cookie (you already have this earlier in the same file) ---
function getCookie(name) {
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

// Handle teacher add student form submission
(function () {
    const addStudentForm = document.getElementById('teacher-add-student-form');
    const resultDiv = document.getElementById('teacher-add-student-result');

    function showResultMessage(message, type = 'info') {
        if (!resultDiv) return;
        
        const messageDiv = document.createElement('div');
        messageDiv.className = `alert alert-${type} fade-in`;
        messageDiv.textContent = message;
        
        // Clear previous and insert new
        resultDiv.innerHTML = '';
        resultDiv.appendChild(messageDiv);

        // Auto-hide after 5s
        setTimeout(() => {
            messageDiv.classList.add('fade-out');
            setTimeout(() => messageDiv.remove(), 300);
        }, 5000);
    }

    if (addStudentForm) {
        addStudentForm.addEventListener('submit', async function (e) {
            e.preventDefault();

            const formData = new FormData(addStudentForm);
            const studentEmail = (formData.get('student_email') || '').trim();

            if (!studentEmail) {
                showResultMessage('Please enter a student email', 'error');
                return;
            }

            const submitButton = addStudentForm.querySelector('button[type="submit"]');
            const originalButtonText = submitButton.innerHTML;
            // Add your form submission logic here
        });
    }
});

// --- Teacher Events View (mirrors student dashboard) ---
document.querySelector('.sb-events')?.addEventListener("click", async function () {
    try {
        const response = await fetch('/schools/api/event', {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            }
        }).then(handleResponse);

        const container = document.querySelector('.see-events-container');

        if (!container) {
            console.warn('No .see-events-container found in DOM');
            return;
        }

        // If API gave nothing
        if (!response || !response.data || response.data.length === 0) {
            container.innerHTML = '<p>No events present</p>';
            return;
        }

        container.innerHTML = '';
        const data = response.data;

        data.forEach(event => {
            const card = document.createElement('article');
            card.className = 'tdb-event-card';

            // handle image gracefully
            const hasImage = event.image && event.image !== 'None' && event.image !== null && event.image !== '';
            const media = hasImage
                ? `<div class="tdb-event-card__media" style="background-image:url('${event.image}')"></div>` 
                : `<div class="tdb-event-card__media tdb-event-card__media--placeholder">
                     <i class="fa-solid fa-calendar-star"></i>
                   </div>`;

            const description = event.description || 'No description provided.';

            card.innerHTML = `
                ${media}
                <div class="tdb-event-card__body">
                    <div class="tdb-event-card__header">
                        <h3 class="tdb-event-card__title">${event.eventName}</h3>
                        <div class="tdb-event-card__date">
                            <i class="fa-regular fa-calendar"></i>
                            <span>${event.date}</span>
                        </div>
                    </div>
                    <p class="tdb-event-card__desc">${description}</p>
                </div>
            `;

            container.appendChild(card);
        });

    } catch (error) {
        console.error('Error loading events for teacher:', error);
    }
});

// Handle sidebar button clicks to show/hide content sections
document.addEventListener('DOMContentLoaded', function() {
	// Hide all content sections initially
	document.querySelectorAll('.content-section').forEach(section => {
		section.style.display = 'none';
	});

	// Add click handlers to sidebar buttons
	document.querySelectorAll('.sidebar-button').forEach(button => {
		button.addEventListener('click', function() {
			// Remove active class from all buttons
			document.querySelectorAll('.sidebar-button').forEach(btn => {
				btn.classList.remove('active');
			});

			// Add active class to clicked button
			this.classList.add('active');

			// Hide all content sections
			document.querySelectorAll('.content-section').forEach(section => {
				section.style.display = 'none';
			});

			// Show the target section
			const targetClass = this.getAttribute('data-target');
			const targetSection = document.querySelector(`.${targetClass}`);
			if (targetSection) {
				targetSection.style.display = 'block';
			}
		});
	});

	// Show the first section by default or the one that was active
	const activeButton = document.querySelector('.sidebar-button.active');
	if (activeButton) {
		const targetClass = activeButton.getAttribute('data-target');
		const targetSection = document.querySelector(`.${targetClass}`);
		if (targetSection) {
			targetSection.style.display = 'block';
		}
	} else {
		// Show the first section by default
		const firstSection = document.querySelector('.content-section');
		if (firstSection) {
			firstSection.style.display = 'block';
		}
	}
});

// Progress Tracking: submit handler
document.addEventListener('DOMContentLoaded', function() {
	const form = document.getElementById('progress-tracking-form');
	if (!form) return;

	form.addEventListener('submit', async function(e) {
		e.preventDefault();
		const select = document.getElementById('pt-student-select');
		const studentId = select ? select.value : '';
		if (!studentId) return;

		try {
			const data = await fetch('/schools/api/get_student_progress?student_id=' + encodeURIComponent(studentId), {
				method: 'GET',
				headers: { 'X-CSRFToken': getCsrfToken(), 'Accept': 'application/json' }
			}).then(handleResponse);

			if (!data || data.error) {
				console.error('Progress API error:', data && data.error);
				return;
			}

			// Render charts
			if (window.THTCharts && typeof window.THTCharts.renderTeacherCharts === 'function') {
				window.THTCharts.renderTeacherCharts(data);
			}

			// Update summary cards
			document.getElementById('pt-total-sessions').textContent = data.total_sessions ?? 0;
			document.getElementById('pt-overall-accuracy').textContent = (data.overall_accuracy ?? 0) + '%';
			document.getElementById('pt-avg-time').textContent = (data.avg_time_per_question ?? 0) + 's';
			document.getElementById('pt-improvement').textContent = ((data.improvement >= 0 ? '+' : '') + (data.improvement ?? 0) + '%');

			// Populate recent table
			const tbody = document.querySelector('#pt-recent-table tbody');
			tbody.innerHTML = '';
			(data.recent_sessions || []).forEach(s => {
				const tr = document.createElement('tr');
				const dateCell = document.createElement('td');
				dateCell.textContent = s.date || '-';
				const typeCell = document.createElement('td');
				typeCell.innerHTML = `<span class="sdb-session-badge ${s.hub === 'Competition' ? 'sdb-badge-competitive' : 'sdb-badge-practice'}"><i class="fa-solid ${s.hub === 'Competition' ? 'fa-trophy' : 'fa-pen-ruler'}"></i> ${s.hub}</span>`;
				const subjCell = document.createElement('td');
				subjCell.innerHTML = s.hub === 'Competition' ? `<span class="sdb-subject-badge sdb-badge-exam">${s.competition_name || 'Unknown Exam'}</span>` : `<span class="sdb-subject-badge sdb-badge-subject">${s.subject || 'General'}</span>`;
				const topicCell = document.createElement('td');
				topicCell.textContent = s.topic || '';
				const scoreCell = document.createElement('td');
				scoreCell.innerHTML = `<div class="sdb-score-indicator"><div class="sdb-score-bar"><div class="sdb-score-fill ${s.score >= 80 ? 'sdb-score-excellent' : (s.score >= 60 ? 'sdb-score-good' : 'sdb-score-needs-work')}" style="width:${s.score || 0}%"></div></div><span class="sdb-score-text">${s.score || 0}%</span></div>`;
				const durCell = document.createElement('td');
				durCell.textContent = (s.time_sec || 0) + 's';
				const actCell = document.createElement('td');
				const href = s.hub === 'Competition' ? `/competitionhub/practice_summary/${s.id}` : `/practicehub/practice_summary/${s.id}`;
				actCell.innerHTML = `<a href="${href}" class="sdb-action-btn"><i class="fa-solid fa-eye"></i><span>View Details</span></a>`;
				tr.append(dateCell, typeCell, subjCell, topicCell, scoreCell, durCell, actCell);
				tbody.appendChild(tr);
			});
		} catch (err) {
			console.error('Failed to load progress:', err);
		}
	});
});

assessmentForm.addEventListener('submit', function (event) {
	event.preventDefault();
});

assessmentFormComp.addEventListener('submit', function (event) {
	event.preventDefault();
});

document.querySelector('.section-fee-status-update form').addEventListener('submit', async function (event) {
	event.preventDefault();
	const form = event.target;
	const studentId = form.querySelector('[name="student_id"]').value;
	const feeAmount = form.querySelector('[name="fee_amount"]').value;
	const dueDate = form.querySelector('[name="due_date"]').value;
	const paymentDate = form.querySelector('[name="payment_date"]').value;
	const status = form.querySelector('[name="status"]').value;

	try {
		const data = await fetch('/schools/api/update_fee_status', {
			method: 'POST',
			headers: {
				'Content-Type': 'application/json',
				'X-CSRFToken': getCsrfToken()
			},
			body: JSON.stringify({
				student_id: studentId,
				fee_amount: feeAmount,
				due_date: dueDate,
				payment_date: paymentDate,
				status: status
			})
		}).then(handleResponse);
	} catch (error) {
		console.error('Error:', error);
	}
});

document.querySelector('.section-fee-status-check form').addEventListener('submit', async function (event) {
	event.preventDefault();
	const form = event.target;
	// Get inputs; map 'class' input to standard parameter.
	const standard = form.querySelector('[name="class"]').value;

	try {
		const requestBody = {};
		if (standard) {
			requestBody.standard = standard;
		}

		const data = await fetch('api/get_fee_status/', {
			method: 'POST',
			headers: {
				'Content-Type': 'application/json',
				'X-CSRFToken': getCsrfToken()
			},
			body: JSON.stringify(requestBody)
		}).then(handleResponse);

		// Locate the fee status check section.
		const feeSection = document.querySelector('.section-fee-status-check');
		// Remove any existing table.
		const existingTable = feeSection.querySelector('table');
		if (existingTable) {
			existingTable.remove();
		}

		// Create table elements.
		const studentsListDiv = feeSection.querySelector('.students-list');
		studentsListDiv.innerHTML = '';

		const table = document.createElement('table');
		const thead = document.createElement('thead');
		const headerRow = document.createElement('tr');
		const headers = ['Student', 'Email', 'Fee Amount', 'Due Date', 'Payment Date', 'Status', 'Message'];
		headers.forEach(headerText => {
			const th = document.createElement('th');
			th.textContent = headerText;
			headerRow.appendChild(th);
		});
		thead.appendChild(headerRow);
		table.appendChild(thead);

		const tbody = document.createElement('tbody');
		// Iterate over the result data
		data.data.forEach(item => {
			const row = document.createElement('tr');

			const studentCell = document.createElement('td');
			studentCell.textContent = item.student || '';
			row.appendChild(studentCell);

			const emailCell = document.createElement('td');
			emailCell.textContent = item.email || '';
			row.appendChild(emailCell);

			const feeAmountCell = document.createElement('td');
			feeAmountCell.textContent = item.fee_amount || '';
			row.appendChild(feeAmountCell);

			const dueDateCell = document.createElement('td');
			dueDateCell.textContent = item.due_date || '';
			row.appendChild(dueDateCell);

			const paymentDateCell = document.createElement('td');
			paymentDateCell.textContent = item.payment_date || '';
			row.appendChild(paymentDateCell);

			const statusCell = document.createElement('td');
			statusCell.textContent = item.status || '';
			row.appendChild(statusCell);

			const messageCell = document.createElement('td');
			messageCell.textContent = item.message || '';
			row.appendChild(messageCell);

			tbody.appendChild(row);
		});
		table.appendChild(tbody);
		studentsListDiv.appendChild(table);
	} catch (error) {
		console.error('Error:', error);
	}
});

document.querySelector('.section-add-attendance form').addEventListener('submit', async function (event) {
	event.preventDefault();
	const form = event.target;

	try {
		// For teachers, fetch their directly assigned students
		const data = await fetch('api/fetch_class_data/', {
			method: 'POST',
			headers: {
				'Content-Type': 'application/json',
				'X-CSRFToken': getCsrfToken()
			},
			body: JSON.stringify({})
		}).then(handleResponse);

		const studentsListDiv = form.querySelector('.students-list');
		studentsListDiv.innerHTML = '';

		// Build a clean attendance table with separate Absent and Present columns.
		const table = document.createElement('table');
		table.classList.add('attendance-table');
		const thead = document.createElement('thead');
		const headerRow = document.createElement('tr');
		['Email', 'Username', 'Absent', 'Present'].forEach(text => {
			const th = document.createElement('th');
			th.textContent = text;
			headerRow.appendChild(th);
		});
		thead.appendChild(headerRow);
		table.appendChild(thead);

		const tbody = document.createElement('tbody');
		data.data.forEach(student => {
			const row = document.createElement('tr');

			// Email cell
			const emailCell = document.createElement('td');
			emailCell.textContent = student.account_id || '';
			row.appendChild(emailCell);

			// Username cell
			const usernameCell = document.createElement('td');
			usernameCell.textContent = student.username || '';
			row.appendChild(usernameCell);

			// Absent cell with radio button
			const absentCell = document.createElement('td');
			const absentRadio = document.createElement('input');
			absentRadio.type = 'radio';
			absentRadio.name = student.account_id;
			absentRadio.value = 'A';
			absentCell.appendChild(absentRadio);
			row.appendChild(absentCell);

			// Present cell with radio button
			const presentCell = document.createElement('td');
			const presentRadio = document.createElement('input');
			presentRadio.type = 'radio';
			presentRadio.name = student.account_id;
			presentRadio.value = 'P';
			presentCell.appendChild(presentRadio);
			row.appendChild(presentCell);

			tbody.appendChild(row);
		});
		table.appendChild(tbody);
		studentsListDiv.appendChild(table);

		// Add a Submit Attendance button if not already present.
		let submitBtn = form.querySelector('#submit-attendance-btn');
		if (!submitBtn) {
			submitBtn = document.createElement('button');
			submitBtn.type = 'button';
			submitBtn.id = 'submit-attendance-btn';
			submitBtn.textContent = 'Submit Attendance';
			form.appendChild(submitBtn);

			submitBtn.addEventListener('click', async function () {
				const attendanceData = {};
				data.data.forEach(student => {
					const radios = form.querySelectorAll(`input[name="${student.account_id}"]`);
					let status = '';
					radios.forEach(radio => {
						if (radio.checked) {
							status = radio.value;
						}
					});
					// Collect attendance only for marked students
					if (status) {
						// Use student email instead of account_id for the backend
						attendanceData[student.email] = status;
					}
				});

				// Allow submitting even if only one student is marked
				if (Object.keys(attendanceData).length === 0) {
					alert('Please mark attendance for at least one student.');
					return;
				}

				console.log('Attendance Data:', attendanceData);

				try {
					const responseData = await fetch('api/add_attendance', {
						method: 'POST',
						headers: {
							'Content-Type': 'application/json',
							'X-CSRFToken': getCsrfToken()
						},
						body: JSON.stringify(attendanceData)
					}).then(handleResponse);

					console.log('Attendance added successfully:', responseData);
					alert('Attendance submitted successfully');
				} catch (error) {
					console.error('Error:', error);
				}
			});
		}
	} catch (error) {
		console.error('Error:', error);
	}
});

document.querySelector('.section-attendance-summary form').addEventListener('submit', async function (event) {
	event.preventDefault();
	const form = event.target;
	const standard = form.querySelector('[name="class"]').value;
	const currentDate = new Date();
	const currentMonth = currentDate.getMonth() + 1;

	const queryParams = `month=${currentMonth}`;
	const standardParam = standard ? `&standard=${standard}` : '';

	try {
		const data = await fetch(`/schools/api/get_attendance?${queryParams}${standardParam}`, {
			method: 'GET',
			headers: {
				'Content-Type': 'application/json',
				'X-CSRFToken': getCsrfToken()
			}
		}).then(handleResponse);

		console.log('DEBUG: Attendance API Response:', data);
		console.log('DEBUG: Attendance data structure:', data.data);

		const summarySection = document.querySelector('.attendance-summary');
		const existingTable = summarySection.querySelector('table');
		if (existingTable) {
			existingTable.remove();
		}

		const table = document.createElement('table');
		const thead = document.createElement('thead');
		const headerRow = document.createElement('tr');
		const headers = ['Student Name', 'Email', 'Present Days', 'Absent Days', 'Last Marked At'];

		headers.forEach(headerText => {
			const th = document.createElement('th');
			th.textContent = headerText;
			headerRow.appendChild(th);
		});
		thead.appendChild(headerRow);
		table.appendChild(thead);

		const tbody = document.createElement('tbody');

		// Debug: Log each item to see if last_marked_at is present
		data.data.forEach((item, index) => {
			console.log(`DEBUG: Item ${index}:`, item);
		});

		data.data.forEach(item => {
			const row = document.createElement('tr');

			const nameCell = document.createElement('td');
			nameCell.textContent = item.student_name;
			row.appendChild(nameCell);

			const emailCell = document.createElement('td');
			emailCell.textContent = item.email;
			row.appendChild(emailCell);

			const presentCell = document.createElement('td');
			presentCell.textContent = item.present_days;
			row.appendChild(presentCell);

			const absentCell = document.createElement('td');
			absentCell.textContent = item.absent_days;
			row.appendChild(absentCell);

			const timeCell = document.createElement('td');
			timeCell.textContent = item.last_marked_at || 'Never';
			console.log(`DEBUG: Setting time cell to: "${item.last_marked_at || 'Never'}"`);
			row.appendChild(timeCell);

			tbody.appendChild(row);
		});
		table.appendChild(tbody);
		summarySection.appendChild(table);
	} catch (error) {
		console.error('Error:', error);
	}
});

document.querySelector('.sb-see-assessment').addEventListener("click", async function () {
	try {
		const data = await fetch('/assessment/api/get_assessment', {
			method: 'GET',
			headers: {
				'Content-Type': 'application/json',
				'X-CSRFToken': getCsrfToken()
			}
		}).then(handleResponse);

		teacherAssessmentsCache = Array.isArray(data) ? data : [];
		attachTeacherAssessmentFilter();
		applyTeacherAssessmentFilter();
	} catch (error) {
		console.error('Error:', error);
	}
})
let teacherAssessmentsCache = [];

function attachTeacherAssessmentFilter() {
	const filterInput = document.getElementById('assessment-standard-filter');
	if (filterInput && !filterInput.dataset.bound) {
		filterInput.addEventListener('input', () => {
			applyTeacherAssessmentFilter();
		});
		filterInput.dataset.bound = 'true';
	}
}

function applyTeacherAssessmentFilter() {
	const container = document.querySelector('.see-assessment-container');
	if (!container) return;

	const filterInput = document.getElementById('assessment-standard-filter');
	const filter = filterInput ? filterInput.value.trim().toLowerCase() : '';
	const filtered = filter
		? teacherAssessmentsCache.filter(item =>
			String(item.standard || '')
				.toLowerCase()
				.includes(filter))
		: teacherAssessmentsCache;

	renderTeacherAssessmentList(filtered, container);
}

function renderTeacherAssessmentList(data, container) {
	if (!container) return;

	if (!data || data.length === 0) {
		container.innerHTML = '<p class="tdb-empty-state">No assessments match that standard.</p>';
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
			<button class="delete-assessment ${assessment.id}">Delete Assessment</button>
			<button class="view-assessment ${assessment.id}">View Assessment</button>
		`;
		container.appendChild(assessmentDiv);

		const deleteButton = assessmentDiv.querySelector('.delete-assessment');
		const viewButton = assessmentDiv.querySelector('.view-assessment');

		if (deleteButton) {
			deleteButton.addEventListener('click', async function () {
				const assessmentId = this.classList[1];

				if (this.disabled) {
					return;
				}

				if (!confirm('Are you sure you want to delete this assessment? This action cannot be undone.')) {
					return;
				}

				this.disabled = true;
				const originalText = this.textContent;
				this.textContent = 'Deleting...';
				this.style.opacity = '0.6';

				try {
					await fetch('/assessment/api/delete_assessment', {
						method: 'POST',
						headers: {
							'Content-Type': 'application/json',
							'X-CSRFToken': getCsrfToken()
						},
						body: JSON.stringify({ id: assessmentId })
					}).then(handleResponse);

					alert('Assessment deleted successfully');
					window.location.reload();
				} catch (error) {
					console.error('Error:', error);
					alert('Error deleting assessment: ' + (error.message || 'Unknown error'));
				} finally {
					this.disabled = false;
					this.textContent = originalText;
					this.style.opacity = '1';
				}
			});
		}

		if (viewButton) {
			viewButton.addEventListener('click', function () {
				const assessmentId = this.classList[1];
				const assessmentObj = teacherAssessmentsCache.find(obj => String(obj.id) === assessmentId);
				if (assessmentObj) {
					renderTeacherAssessmentPreview(assessmentObj);
				} else {
					alert('Assessment not found');
				}
			});
		}
	});
}

document.querySelector('.sb-see-assessment-comp').addEventListener("click", async function () {
	try {
		const data = await fetch('/assessment/api/get_assessment?competition=ALL_COMPETITIONS', {
			method: 'GET',
			headers: {
				'Content-Type': 'application/json',
				'X-CSRFToken': getCsrfToken()
			}
		}).then(handleResponse);

		if (data.length === 0) {
			const container = document.querySelector('.see-assessment-container-comp');
			container.innerHTML = '<p>No assignments present</p>';
			return;
		}
		const container = document.querySelector('.see-assessment-container-comp');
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
				<button class="delete-assessment ${assessment.id}">Delete Assessment</button>
				<button class="view-assessment ${assessment.id}">View Assessment</button>
			`;
			container.appendChild(assessmentDiv);

			document.querySelectorAll('.see-assessment-container-comp .delete-assessment').forEach(button => {
				button.addEventListener('click', async function () {
					const assessmentId = this.classList[1];

					// Prevent multiple clicks
					if (this.disabled) {
						return; // Already processing a delete request
					}

					// Confirm deletion
					if (!confirm('Are you sure you want to delete this competition assessment? This action cannot be undone.')) {
						return;
					}

					// Disable button and show loading state
					this.disabled = true;
					const originalText = this.textContent;
					this.textContent = 'Deleting...';
					this.style.opacity = '0.6';

					try {
						const responseData = await fetch('/assessment/api/delete_assessment', {
							method: 'POST',
							headers: {
								'Content-Type': 'application/json',
								'X-CSRFToken': getCsrfToken()
							},
							body: JSON.stringify({ id: assessmentId })
						}).then(handleResponse);

						// Show success message
						alert('Assessment deleted successfully');

						// Reload the page to refresh the assessment list
						window.location.reload();
					} catch (error) {
						console.error('Error:', error);
						// Show error message
						alert('Error deleting assessment: ' + (error.message || 'Unknown error'));
					} finally {
						// Restore button state in case of error
						this.disabled = false;
						this.textContent = originalText;
						this.style.opacity = '1';
					}
				});
			});

			document.querySelectorAll('.see-assessment-container-comp .view-assessment').forEach(button => {
				button.addEventListener('click', function () {
					const assessmentId = this.classList[1];
					const assessmentObj = data.find(obj => String(obj.id) === assessmentId);
					if (assessmentObj) {
						renderTeacherAssessmentPreview(assessmentObj);
					} else {
						alert('Assessment not found');
					}
				});
			});
		});
	} catch (error) {
		console.error('Error:', error);
	}
})

document.querySelectorAll('input[name="fullSyllabus"]').forEach(radio => {
	radio.addEventListener('change', function () {
		const topicInput = document.querySelector('input[name="topic"]');
		if (this.value === 'y') {
			topicInput.style.display = 'none';
			topicInput.value = 'Full Syllabus';
		} else {
			topicInput.style.display = 'block';
			topicInput.value = '';
		}
	});
});

document.querySelector('.sb-see-assessment-results').addEventListener('click', async function () {
	try {
		const data = await fetch('/assessment/api/get_assessment_list', {
			method: 'GET',
			headers: {
				'Content-Type': 'application/json',
				'X-CSRFToken': getCsrfToken()
			}
		}).then(handleResponse);

		const select = document.querySelector('select[name="assessment-id"]');
		data.forEach(assessment => {
			const option = document.createElement('option');
			option.value = assessment.id;
			option.textContent = assessment.name;
			select.appendChild(option);
		});
	} catch (error) {
		console.error('Error:', error);
	}
});

document.querySelector('.section-see-assessment-results form').addEventListener('submit', async function (event) {
	event.preventDefault();
	const assessmentId = this.querySelector('select[name="assessment-id"]').value;

	if (!assessmentId) {
		alert('Please select an assessment');
		return;
	}

	try {
		const data = await fetch(`/assessment/api/get_assessment_submissions?assessment_id=${assessmentId}`, {
			method: 'GET',
			headers: {
				'Content-Type': 'application/json',
				'X-CSRFToken': getCsrfToken()
			}
		}).then(handleResponse);

		const container = document.querySelector('.section-see-assessment-results .students-list');
		container.innerHTML = '';

		const table = document.createElement('table');
		const thead = document.createElement('thead');
		const headerRow = document.createElement('tr');
		['Student Name', 'Email', 'Status', 'Score', 'Maximum Score', 'Remarks'].forEach(header => {
			const th = document.createElement('th');
			th.textContent = header;
			headerRow.appendChild(th);
		});
		thead.appendChild(headerRow);
		table.appendChild(thead);

		const tbody = document.createElement('tbody');
		data.forEach(result => {
			const row = document.createElement('tr');

			const cells = [
				result.student_name,
				result.student_email,
				result.status,
				result.score || '-',
				result.max_score || '-',
				result.remark || '-'
			];

			// Add styles to each cell, with special handling for remarks
			row.childNodes.forEach((td, index) => {
				if (index === 5) { // Remarks column
					td.style.width = '300px';
					td.style.fontSize = '0.9em';
				}
			});

			cells.forEach(cellText => {
				const td = document.createElement('td');
				td.textContent = cellText;
				row.appendChild(td);
			});

			tbody.appendChild(row);
		});

		table.appendChild(tbody);
		container.appendChild(table);
	} catch (error) {
		console.error('Error:', error);
	}
});

generateButton.addEventListener('click', async function (event) {
	event.preventDefault();
	console.log("hua bhai kuch to")
	// Disable button and show loading animation
	generateButton.disabled = true;
	let loadingText = "Generating";
	let dotCount = 0;
	const loadingInterval = setInterval(() => {
		dotCount = (dotCount + 1) % 4;
		generateButton.innerHTML = loadingText + ".".repeat(dotCount);
	}, 400);

	const assessmentName = assessmentForm.querySelector('[name="assessment_name"]').value;

	// NEW: grab structured fields
	const boardVal = boardSelect.value || "";
	const classVal = classSelect.value ? "Class " + classSelect.value : "";
	const subjectVal = subjectSelect.value || "";
	const topicVal = (topicInput.value || "").trim();
	const bookVal = (bookInput.value || "").trim(); // optional

	// Build the context string the way you described
	// Examples:
	// [CBSE , Class 10 , Physics , Light , S. Chand]
	// [CBSE , Class 11 , Physics , Mechanics]
	let parts = [];
	if (boardVal) parts.push(boardVal);
	if (classVal) parts.push(classVal);
	if (subjectVal) parts.push(subjectVal);
	if (topicVal) parts.push(topicVal);
	if (bookVal) parts.push(bookVal);

	let description = `[${parts.join(' , ')}]`;

	const standard = assessmentForm.querySelector('[name="standard"]').value;
	const dueDate = assessmentForm.querySelector('[name="due_date"]').value;
	const maxTime = assessmentForm.querySelector('[name="max_time"]').value;

	const difficulty = assessmentForm.querySelector('[name="difficulty"]').value;
	const questionTypes = assessmentForm.querySelector('[name="question_types"]').value;
	const numQuestions = assessmentForm.querySelector('[name="num_questions"]').value;

	// Keep your difficulty hint so generator respects it
	description += "\n" + "The difficulty level of the questions should be " + difficulty;

	try {
		const data = await fetch('/assessment/api/generate', {
			method: 'POST',
			headers: {
				'Content-Type': 'application/json',
				'X-CSRFToken': getCsrfToken()
			},
			body: JSON.stringify({
				assessment_name: assessmentName,
				assessment_description: description,
				question_types: questionTypes,
				standard: standard,
				num_questions: numQuestions,
				duration: maxTime,
			})
		}).then(handleResponse);

		// Clear loading animation
		clearInterval(loadingInterval);
		generateButton.disabled = false;

		assessmentData = data.assessment;
		assessmentDetails = data.details;
		renderEditableQuestions(assessmentData, 'questions-container', assessmentDetails);
		confirmButton.style.display = 'block';
		generateButton.innerHTML = 'Regenerate';
	} catch (error) {
		// Clear loading animation on error too
		clearInterval(loadingInterval);
		generateButton.disabled = false;
		generateButton.innerHTML = 'Generate';
		console.error('Error:', error);
		alert('Error generating assessment: ' + (error.message || 'Unknown error'));
	}
});

generateButtonComp.addEventListener('click', async function (event) {
	event.preventDefault();

	// Disable button and show loading animation
	generateButtonComp.disabled = true;
	let loadingText = "Generating";
	let dotCount = 0;
	const loadingInterval = setInterval(() => {
		dotCount = (dotCount + 1) % 4;
		generateButtonComp.innerHTML = loadingText + ".".repeat(dotCount);
	}, 400);

	const assessmentName = assessmentFormComp.querySelector('[name="assessment_name"]').value;
	const competitionType = assessmentFormComp.querySelector('[name="competition_type"]').value;
	const subject = assessmentFormComp.querySelector('[name="subject"]').value;
	const fullSyllabus = assessmentFormComp.querySelector('input[name="fullSyllabus"]:checked').value;
	const topic = assessmentFormComp.querySelector('[name="topic"]').value;
	const standard = assessmentFormComp.querySelector('[name="standard"]').value;
	const dueDate = assessmentFormComp.querySelector('[name="due_date"]').value;
	const maxTime = assessmentFormComp.querySelector('[name="max_time"]').value;
	const difficulty = assessmentFormComp.querySelector('[name="difficulty"]').value;
	const questionTypes = assessmentFormComp.querySelector('[name="question_types"]').value;
	const numQuestions = assessmentFormComp.querySelector('[name="num_questions"]').value;
	let description = ""
	if (fullSyllabus === 'n') {
		description = `The assessment is for Indian competitive exam ${competitionType} for subject ${subject} on the topic ${topic}. The difficulty level of the questions should be ${difficulty}.`;
		description += "\n" + "Please create good and correct assessment, only add questions you are sure of and those which you yourself can answer.";
	} else {
		description = `The assessment is for Indian competitive exam ${competitionType} for subject ${subject} consisting of full syllabus (having most of the topics from whole general syllabus). The difficulty level of the questions should be ${difficulty}.`;
		description += "\n" + "Please create good and correct assessment, only add questions you are sure of and those which you yourself can answer.";
	}

	try {
		const data = await fetch('/assessment/api/generate', {
			method: 'POST',
			headers: {
				'Content-Type': 'application/json',
				'X-CSRFToken': getCsrfToken()
			},
			body: JSON.stringify({
				assessment_name: assessmentName,
				assessment_description: description,
				question_types: questionTypes,
				standard: standard,
				num_questions: numQuestions,
				duration: maxTime,
			})
		}).then(handleResponse);

		// Clear loading animation
		clearInterval(loadingInterval);
		generateButtonComp.disabled = false;

		assessmentDataComp = data.assessment;
		assessmentDetails = data.details;
		assessmentDetails.assessment_description = assessmentDetails.assessment_description.split('Please create good and correct assessment, only add questions you')[0];
		renderEditableQuestions(assessmentDataComp, 'questions-container-comp', assessmentDetails, ".assessment-info-comp");
		confirmButtonComp.style.display = 'block';
		generateButtonComp.innerHTML = 'Regenerate';
	} catch (error) {
		// Clear loading animation on error too
		clearInterval(loadingInterval);
		generateButtonComp.disabled = false;
		generateButtonComp.innerHTML = 'Generate';
		console.error('Error:', error);
		alert('Error generating assessment: ' + (error.message || 'Unknown error'));
	}
});


function attachEditableAssessmentListeners(container) {
	// Delete question button
	container.querySelectorAll('.delete-question-btn').forEach(button => {
		button.addEventListener('click', function () {
			if (confirm('Are you sure you want to delete this question?')) {
				const questionCard = this.closest('.question-card');
				questionCard.remove();
				updateQuestionNumbers(container);
			}
		});
	});

	// Add new question button
	const addQuestionBtn = container.querySelector('.add-question-btn');
	const typeSelectorDiv = container.querySelector('.add-question-type-selector');

	addQuestionBtn.addEventListener('click', function () {
		typeSelectorDiv.style.display = typeSelectorDiv.style.display === 'none' ? 'flex' : 'none';
	});

	// Add MCQ question button
	container.querySelector('.add-mcq-btn').addEventListener('click', function () {
		addNewQuestion(container, 'MCQ');
		typeSelectorDiv.style.display = 'none';
	});

	// Add Written question button
	container.querySelector('.add-written-btn').addEventListener('click', function () {
		addNewQuestion(container, 'Written');
		typeSelectorDiv.style.display = 'none';
	});
}

function updateQuestionNumbers(container) {
	container.querySelectorAll('.question-card').forEach((card, index) => {
		card.querySelector('.question-number').textContent = `Question ${index + 1}`;
		card.dataset.questionIndex = index;
	});
}

function addNewQuestion(container, questionType) {
	// Important fix: Get the editable container, not the outer container
	const editableContainer = container.querySelector('.editable-assessment-container');
	const questions = editableContainer.querySelectorAll('.question-card');
	const newIndex = questions.length;

	const newQuestion = document.createElement('div');
	newQuestion.className = `question-card editable-question ${questionType.toLowerCase()}-question`;
	newQuestion.dataset.questionIndex = newIndex;
	newQuestion.dataset.questionType = questionType;

	let questionHTML = `
    <div class="question-header">
        <span class="question-number">Question ${newIndex + 1}</span>
        <span class="question-type-label">${questionType}</span>
    </div>
    <div class="question-content">
        <div class="question-text-container">
            <label>Question:</label>
            <div class="editable-field question-text" contenteditable="true" data-field="question">Enter your question here</div>
        </div>
    `;

	if (questionType === 'MCQ') {
		questionHTML += `<div class="options-container">
            <label>Options:</label>
            <ul class="editable-options">
                <li class="option-item">
                    <span class="option-label">A.</span>
                    <div class="editable-field option-text" contenteditable="true" data-option-index="0">Option 1</div>
                </li>
                <li class="option-item">
                    <span class="option-label">B.</span>
                    <div class="editable-field option-text" contenteditable="true" data-option-index="1">Option 2</div>
                </li>
                <li class="option-item">
                    <span class="option-label">C.</span>
                    <div class="editable-field option-text" contenteditable="true" data-option-index="2">Option 3</div>
                </li>
                <li class="option-item">
                    <span class="option-label">D.</span>
                    <div class="editable-field option-text" contenteditable="true" data-option-index="3">Option 4</div>
                </li>
            </ul>
            <div class="answer-selection">
                <label>Correct Answer:</label>
                <select class="mcq-answer-select">
                    <option value="0">A</option>
                    <option value="1">B</option>
                    <option value="2">C</option>
                    <option value="3">D</option>
                </select>
            </div>
        </div>`;
	} else if (questionType === 'Written') {
		questionHTML += `<div class="answer-container">
            <label>Answer:</label>
            <div class="editable-field answer-text" contenteditable="true" data-field="answer"></div>
        </div>`;
	}

	// Add question control buttons
	questionHTML += `
    <div class="question-controls">
        <button type="button" class="question-control-btn delete-question-btn">Delete Question</button>
    </div>
    </div>`;

	newQuestion.innerHTML = questionHTML;

	// Insert the new question before the add-question container
	const addQuestionContainer = editableContainer.querySelector('.add-question-container');
	editableContainer.insertBefore(newQuestion, addQuestionContainer);

	// We no longer need to update move buttons

	// Attach event listeners to the new question
	attachEditableQuestionListeners(newQuestion);
}

function attachEditableQuestionListeners(questionElement) {
	// Delete question button
	questionElement.querySelector('.delete-question-btn').addEventListener('click', function () {
		if (confirm('Are you sure you want to delete this question?')) {
			const container = questionElement.closest('.editable-assessment-container');
			questionElement.remove();
			updateQuestionNumbers(container.closest('[id^="questions-container"]'));
		}
	});
}

function collectAssessmentDataFromDOM(containerId) {
	const container = document.getElementById(containerId);
	const questionCards = container.querySelectorAll('.question-card');

	const assessmentData = [];

	questionCards.forEach((card) => {
		const questionType = card.dataset.questionType;
		const questionText = card.querySelector('.question-text').textContent.trim();

		const questionData = {
			'question-type': questionType,
			'question': questionText
		};

		if (questionType === 'MCQ') {
			const options = [];
			card.querySelectorAll('.option-text').forEach(option => {
				options.push(option.textContent.trim());
			});
			questionData.options = options;

			// Get selected answer
			const answerSelect = card.querySelector('.mcq-answer-select');
			questionData.answer = parseInt(answerSelect.value) + 1;
		} else if (questionType === 'Written') {
			const answerText = card.querySelector('.answer-text');
			if (answerText && answerText.textContent.trim()) {
				questionData.answer = answerText.textContent.trim();
			}
		}

		assessmentData.push(questionData);
	});

	return assessmentData;
}

document.querySelector('.confirm-assessment-button').addEventListener('click', async function (event) {
	event.preventDefault();

	// Check if there are questions in the assessment
	const questionsContainer = document.getElementById('questions-container');
	if (!questionsContainer.querySelector('.question-card')) {
		alert('Please generate an assessment first');
		return;
	}

	// Disable button and show loading animation
	this.disabled = true;
	let loadingText = "Saving";
	let dotCount = 0;
	const loadingInterval = setInterval(() => {
		dotCount = (dotCount + 1) % 4;
		this.innerHTML = loadingText + ".".repeat(dotCount);
	}, 400);

	// Gather form data
	const assessmentForm = document.querySelector('.section-make-assessment form');
	console.log('DEBUG: Assessment form found:', !!assessmentForm);

	const assessmentName = assessmentForm.querySelector('[name="assessment_name"]');

	// NEW: grab structured fields (same logic as generate button)
	const boardVal = boardSelect.value || "";
	const classVal = classSelect.value ? "Class " + classSelect.value : "";
	const subjectVal = subjectSelect.value || "";
	const topicVal = (topicInput.value || "").trim();
	const bookVal = (bookInput.value || "").trim(); // optional

	// Build the context string the way you described
	let parts = [];
	if (boardVal) parts.push(boardVal);
	if (classVal) parts.push(classVal);
	if (subjectVal) parts.push(subjectVal);
	if (topicVal) parts.push(topicVal);
	if (bookVal) parts.push(bookVal);

	const descriptionValue = `[${parts.join(' , ')}]`;

	const standard = assessmentForm.querySelector('[name="standard"]');
	const dueDate = assessmentForm.querySelector('[name="due_date"]');
	const maxTime = assessmentForm.querySelector('[name="max_time"]');

	console.log('DEBUG: Form elements found:', {
		assessmentName: !!assessmentName,
		description: descriptionValue,
		standard: !!standard,
		dueDate: !!dueDate,
		maxTime: !!maxTime
	});

	if (!assessmentName || !standard || !dueDate || !maxTime) {
		alert('Form elements not found. Please refresh the page and try again.');
		return;
	}

	const assessmentNameValue = assessmentName.value;
	const standardValue = standard.value;
	const dueDateValue = dueDate.value;
	const maxTimeValue = maxTime.value;

	// Collect assessment data from the DOM
	const assessmentData = collectAssessmentDataFromDOM('questions-container');

	try {
		const requestData = {
			assessment_name: assessmentNameValue,
			assessment_description: descriptionValue,
			standard: standardValue,
			section: standardValue, // Use standard as section for now
			assessment: assessmentData,
			due_date: dueDateValue,
			duration: maxTimeValue
		};

		console.log('DEBUG: Sending assessment data:', requestData);
		console.log('DEBUG: Assessment data type:', typeof assessmentData);
		console.log('DEBUG: Assessment data length:', assessmentData ? assessmentData.length : 'null');

		const data = await fetch('/assessment/api/save', {
			method: 'POST',
			headers: {
				'Content-Type': 'application/json',
				'X-CSRFToken': getCsrfToken()
			},
			body: JSON.stringify(requestData)
		}).then(handleResponse);

		clearInterval(loadingInterval);
		this.disabled = false;
		this.innerHTML = 'Confirm';
		alert('Assessment created successfully');
		window.location.reload();
	} catch (error) {
		clearInterval(loadingInterval);
		this.disabled = false;
		this.innerHTML = 'Confirm';
		console.error('Error:', error);
		alert('Error saving assessment: ' + (error.message || 'Unknown error'));
	}
});

document.querySelector('.confirm-create-assessment-button').addEventListener('click', async function (event) {
	event.preventDefault();

	// Check if there are questions in the assessment
	const questionsContainer = document.getElementById('questions-container-create');
	if (!questionsContainer.querySelector('.question-card')) {
		alert('Please generate an assessment first');
		return;
	}

	// Disable button and show loading animation
	this.disabled = true;
	let loadingText = "Saving";
	let dotCount = 0;
	const loadingInterval = setInterval(() => {
		dotCount = (dotCount + 1) % 4;
		this.innerHTML = loadingText + ".".repeat(dotCount);
	}, 400);

	// Gather form data
	const assessmentForm = document.querySelector('.section-create-assessment form');
	const assessmentName = assessmentForm.querySelector('[name="assessment_name"]').value;
	const description = assessmentForm.querySelector('[name="description"]').value;
	const standard = assessmentForm.querySelector('[name="standard"]').value;
	const dueDate = assessmentForm.querySelector('[name="due_date"]').value;
	const maxTime = assessmentForm.querySelector('[name="max_time"]').value;

	// Collect assessment data from the DOM
	const assessmentData = collectAssessmentDataFromDOM('questions-container-create');

	try {
		const requestData = {
			assessment_name: assessmentName,
			assessment_description: description,
			standard: standard,
			section: standard, // Use standard as section for now
			assessment: assessmentData,
			due_date: dueDate,
			duration: maxTime
		};

		console.log('DEBUG: Sending assessment data:', requestData);
		console.log('DEBUG: Assessment data type:', typeof assessmentData);
		console.log('DEBUG: Assessment data length:', assessmentData ? assessmentData.length : 'null');

		const data = await fetch('/assessment/api/save', {
			method: 'POST',
			headers: {
				'Content-Type': 'application/json',
				'X-CSRFToken': getCsrfToken()
			},
			body: JSON.stringify(requestData)
		}).then(handleResponse);

		clearInterval(loadingInterval);
		this.disabled = false;
		this.innerHTML = 'Confirm';
		alert('Assessment created successfully');
		window.location.reload();
	} catch (error) {
		clearInterval(loadingInterval);
		this.disabled = false;
		this.innerHTML = 'Confirm';
		console.error('Error:', error);
		alert('Error saving assessment: ' + (error.message || 'Unknown error'));
	}
});

document.querySelector('.confirm-assessment-button-comp').addEventListener('click', async function (event) {
	event.preventDefault();

	// Check if there are questions in the assessment
	const questionsContainer = document.getElementById('questions-container-comp');
	if (!questionsContainer.querySelector('.question-card')) {
		alert('Please generate an assessment first');
		return;
	}

	// Disable button and show loading animation
	this.disabled = true;
	let loadingText = "Saving";
	let dotCount = 0;
	const loadingInterval = setInterval(() => {
		dotCount = (dotCount + 1) % 4;
		this.innerHTML = loadingText + ".".repeat(dotCount);
	}, 400);

	// Gather form data
	const assessmentFormComp = document.querySelector('.section-make-competition-assessment form');
	const assessmentName = assessmentFormComp.querySelector('[name="assessment_name"]').value;
	const competitionType = assessmentFormComp.querySelector('[name="competition_type"]').value;
	const subject = assessmentFormComp.querySelector('[name="subject"]').value;
	const fullSyllabus = assessmentFormComp.querySelector('input[name="fullSyllabus"]:checked').value;
	const topic = assessmentFormComp.querySelector('[name="topic"]').value;
	const standard = assessmentFormComp.querySelector('[name="standard"]').value;
	const dueDate = assessmentFormComp.querySelector('[name="due_date"]').value;
	const maxTime = assessmentFormComp.querySelector('[name="max_time"]').value;
	const difficulty = assessmentFormComp.querySelector('[name="difficulty"]').value;

	// Prepare description
	let description = "";
	if (fullSyllabus === 'n') {
		description = `The assessment is for Indian competitive exam ${competitionType} for subject ${subject} on the topic ${topic}. The difficulty level of the questions should be ${difficulty}.`;
		description += "\n" + "Please create good and correct assessment, only add questions you are sure of and those which you yourself can answer.";
	} else {
		description = `The assessment is for Indian competitive exam ${competitionType} for subject ${subject} consisting of full syllabus (having most of the topics from whole general syllabus). The difficulty level of the questions should be ${difficulty}.`;
		description += "\n" + "Please create good and correct assessment, only add questions you are sure of and those which you yourself can answer.";
	}

	// Collect assessment data from the DOM
	const assessmentData = collectAssessmentDataFromDOM('questions-container-comp');

	try {
		const requestData = {
			assessment_name: assessmentName,
			assessment_description: description,
			standard: standard,
			section: standard, // Use standard as section for now
			assessment: assessmentData,
			due_date: dueDate,
			duration: maxTime,
			competition: competitionType // Add competition for the database
		};

		console.log('DEBUG: Sending assessment data:', requestData);
		console.log('DEBUG: Assessment data type:', typeof assessmentData);
		console.log('DEBUG: Assessment data length:', assessmentData ? assessmentData.length : 'null');

		const data = await fetch('/assessment/api/save', {
			method: 'POST',
			headers: {
				'Content-Type': 'application/json',
				'X-CSRFToken': getCsrfToken()
			},
			body: JSON.stringify(requestData)
		}).then(handleResponse);

		clearInterval(loadingInterval);
		this.disabled = false;
		this.innerHTML = 'Confirm';
		alert('Assessment created successfully');
		window.location.reload();
	} catch (error) {
		clearInterval(loadingInterval);
		this.disabled = false;
		this.innerHTML = 'Confirm';
		console.error('Error:', error);
		console.error('Error details:', error.message, error.stack);
		alert('Error saving assessment: ' + (error.message || 'Unknown error - Check console for details'));
	}
});

document.querySelector('.create-assessment-button').addEventListener('click', async function (event) {
	event.preventDefault()
	document.querySelector('.create-assessment-button').style.display = "none";
	document.querySelector('.confirm-create-assessment-button').style.display = "block";
	assessmentData = [];
	renderEditableQuestions(assessmentData, 'questions-container-create', assessmentDetails);
});
