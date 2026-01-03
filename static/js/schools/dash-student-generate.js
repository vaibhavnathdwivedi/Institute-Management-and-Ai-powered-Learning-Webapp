// ===== BOARD_DATA (per-class subject mapping) =====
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

// ===== Dynamic Form Logic =====
(function () {
  const studentForm = document.querySelector('.section-make-assessment form');
  if (!studentForm) return;

  const boardSelectS = studentForm.querySelector('#board-select-student');
  const classSelectS = studentForm.querySelector('#class-select-student');
  const subjectSelectS = studentForm.querySelector('#subject-select-student');
  const topicInputS = studentForm.querySelector('#topic-name-student');
  const bookInputS = studentForm.querySelector('#book-name-student');

  // --- NEW: read student class/section from template ---
  // These were injected as data-* attributes in the template
  const fixedClass = parseInt(classSelectS?.dataset.studentStandard || '', 10);
  const fixedSection = classSelectS?.dataset.studentSection || '';

  // Make sure the dropdown reflects the fixed class
  // and stays disabled (read-only to the user)
  if (fixedClass) {
    // Clear existing <option>s and set exactly one
    classSelectS.innerHTML = '';
    const opt = document.createElement('option');
    opt.value = fixedClass;
    opt.textContent = `Class ${fixedClass}`;
    classSelectS.appendChild(opt);

    classSelectS.value = fixedClass;
    classSelectS.disabled = true; // keep it locked
  } else {
    // Fallback in weird cases
    classSelectS.innerHTML = '<option value="">Class not set</option>';
    classSelectS.disabled = true;
  }

  // We REMOVE populateClassesStudent()
  // We DO NOT enable the class selector on board change anymore.

  // When Board changes:
  boardSelectS?.addEventListener('change', () => {
    subjectSelectS.innerHTML = '<option value="">Select Subject</option>';
    subjectSelectS.disabled = true;

    // Auto-populate subjects immediately based on
    // (boardSelectS.value, fixedClass)
    populateSubjectsFor(boardSelectS.value, fixedClass);
  });

  // We ALSO want subjects to refresh if, for any reason,
  // classSelectS change is triggered in code (not by user)
  classSelectS?.addEventListener('change', () => {
    subjectSelectS.innerHTML = '<option value="">Select Subject</option>';
    subjectSelectS.disabled = true;

    populateSubjectsFor(boardSelectS.value, fixedClass);
  });

  // Auto-populate subjects on initial load if board is selected
  if (boardSelectS?.value && fixedClass) {
    populateSubjectsFor(boardSelectS.value, fixedClass);
  }

  // helper: populate subjects into #subject-select-student
  function populateSubjectsFor(board, clsNumber) {
    if (!board || !clsNumber || !BOARD_DATA[board]) return;

    const classData = BOARD_DATA[board][clsNumber];
    let subjects = [];

    if (Array.isArray(classData)) {
      subjects = classData;
    } else if (typeof classData === 'object') {
      // Merge all streams (Science / Commerce / Arts)
      Object.values(classData).forEach(arr => subjects.push(...arr));
    }

    subjects = [...new Set(subjects)].sort();

    subjects.forEach(sub => {
      const opt = document.createElement('option');
      opt.value = sub;
      opt.textContent = sub;
      subjectSelectS.appendChild(opt);
    });

    subjectSelectS.disabled = false;
  }
})();

// Render preview: matches the generator's JSON (question-type: MCQ/Written)
function renderQuestions(assessmentData, containerId, assessmentDetails, infoSelector = '.assessment-info') {
  const container = document.getElementById(containerId);
  if (!container) return;

  container.innerHTML = '';
  if (assessmentDetails) {
    const infoEl = document.querySelector(infoSelector);
    if (infoEl) {
      infoEl.style.display = 'block';
      infoEl.innerHTML = `
        <h1>Assessment Preview</h1>
        <h2>${assessmentDetails.assessment_name}</h2>
        <p><strong>Description:</strong> ${assessmentDetails.assessment_description}</p>
        <p><strong>Question Types:</strong> ${assessmentDetails.question_types}</p>
        <p><strong>Duration:</strong> ${assessmentDetails.duration} minutes</p>
        ${assessmentDetails.standard ? `<p><strong>Class:</strong> ${assessmentDetails.standard}${assessmentDetails.section ? '-' + assessmentDetails.section : ''}</p>`  : ''}
      `;
    }
  }

  (assessmentData || []).forEach((question, idx) => {
    const card = document.createElement('div');
    card.className = 'question-card';

    let html = `<div class="question-index">Q${idx + 1}</div>` ;
    html += `<div class="question-text">${question['question'] || ''}</div>` ;

    if (question['question-type'] === 'MCQ' && Array.isArray(question.options)) {
      html += `<ul class="options">`  + question.options.map((opt, i) =>
        `<li><label><input type="radio" disabled> ${String.fromCharCode(65+i)}. ${opt}</label></li>`
      ).join('') + `</ul>` ;
    } else if (question['question-type'] === 'Written') {
      html += `<div class="answer-area">Answer area will be available in test mode</div>` ;
    }

    card.innerHTML = html;
    container.appendChild(card);
  });
}

// ===== State =====
let s_assessmentData = null;
let s_assessmentDetails = null;
let s_compAssessmentData = null;
let s_compAssessmentDetails = null;

// ===== Generate (regular) =====
(function () {
  const form = document.querySelector('.section-make-assessment form');
  if (!form) return;
  const btnGen = form.querySelector('.generate-assessment-button');
  const btnConfirm = form.querySelector('.confirm-assessment-button');

  btnGen?.addEventListener('click', async (e) => {
    e.preventDefault();
    e.stopPropagation();  // <---- add this line
    btnGen.disabled = true;
    let dots = 0;
    const t = setInterval(() => { btnGen.textContent = 'Generating' + '.'.repeat((++dots)%4); }, 400);

    const payload = {
      assessment_name: form.querySelector('[name="assessment_name"]').value?.trim(),
      question_types: form.querySelector('[name="question_types"]').value,
      num_questions: parseInt(form.querySelector('[name="num_questions"]').value || '0', 10),
      duration: parseInt(form.querySelector('[name="max_time"]').value || '0', 10),
    };

    // NEW: grab structured fields
    const boardVal = form.querySelector('#board-select-student')?.value || "";
    const classSelectEl = form.querySelector('#class-select-student');
    const fixedClassNumber = parseInt(
      classSelectEl?.dataset.studentStandard ||
      classSelectEl?.value ||
      '',
      10
    );
    const subjectVal = form.querySelector('#subject-select-student')?.value || "";
    const topicVal = (form.querySelector('#topic-name-student')?.value || "").trim();
    const bookVal = (form.querySelector('#book-name-student')?.value || "").trim();

    // Build the context string the way you described
    // Examples:
    // [CBSE , Class 10 , Physics , Light , S. Chand]
    // [CBSE , Class 11 , Physics , Mechanics]
    let parts = [];
    if (boardVal) parts.push(boardVal);
    const classVal = fixedClassNumber ? `Class ${fixedClassNumber}` : "";
    if (classVal) parts.push(classVal);
    if (subjectVal) parts.push(subjectVal);
    if (topicVal) parts.push(topicVal);
    if (bookVal) parts.push(bookVal);

    payload.assessment_description = `[${parts.join(' , ')}]`;
    payload.assessment_description += "\nThe difficulty level of the questions should be " + (form.querySelector('[name="difficulty"]')?.value || 'moderate');

    try {
      const data = await fetch('/assessment/api/generate_assessment_student', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrfToken() },
        body: JSON.stringify(payload),
      }).then(handleResponse);

      s_assessmentData = data.assessment;
      s_assessmentDetails = data.details;
      renderQuestions(s_assessmentData, 'questions-container', s_assessmentDetails, '.assessment-info');
      btnConfirm.style.display = 'inline-block';
      btnGen.textContent = 'Regenerate';
    } catch (err) {
      console.error(err);
      alert('Error generating assessment');
      btnGen.textContent = 'Generate';
    } finally {
      clearInterval(t);
      btnGen.disabled = false;
    }
  });

  btnConfirm?.addEventListener('click', async (e) => {
    e.preventDefault();
    if (!s_assessmentData?.length) { alert('Please generate an assessment first'); return; }

    btnConfirm.disabled = true;
    let dots = 0;
    const t = setInterval(() => { btnConfirm.textContent = 'Saving' + '.'.repeat((++dots)%4); }, 400);

    const dueDate = form.querySelector('[name="due_date"]').value || null;

    try {
      await fetch('/assessment/api/save_assessment_student', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrfToken() },
        body: JSON.stringify({
          assessment_name: s_assessmentDetails?.assessment_name,
          assessment_description: s_assessmentDetails?.assessment_description,
          assessment: s_assessmentData,
          due_date: dueDate,
          duration: s_assessmentDetails?.duration,
          competition: 'SCHOOL',
        }),
      }).then(handleResponse);

      alert('Assessment saved!');
      await refreshMyLists();
    } catch (err) {
      console.error(err);
      alert('Error saving assessment');
    } finally {
      clearInterval(t);
      btnConfirm.disabled = false;
      btnConfirm.textContent = 'Confirm';
    }
  });
})();

// ===== Generate (competition) =====
(function () {
  const form = document.querySelector('.section-make-competition-assessment form');
  if (!form) return;
  const btnGen = form.querySelector('.generate-assessment-button-comp');
  const btnConfirm = form.querySelector('.confirm-assessment-button-comp');

  btnGen?.addEventListener('click', async (e) => {
    e.preventDefault();
    e.stopPropagation();  // <---- add
    btnGen.disabled = true;
    let dots = 0;
    const t = setInterval(() => { btnGen.textContent = 'Generating' + '.'.repeat((++dots)%4); }, 400);

    const comp = form.querySelector('[name="competition_type"]').value;
    const subject = form.querySelector('[name="subject"]').value?.trim();
    const full = form.querySelector('input[name="fullSyllabus"]:checked')?.value || 'n';
    const topic = form.querySelector('[name="topic"]').value?.trim();

    const desc = (full === 'y')
      ? `Generate a ${comp} ${subject} assessment covering the full syllabus.`
      : `Generate a ${comp} ${subject} assessment focused on: ${topic}.` ;

    const payload = {
      assessment_name: form.querySelector('[name="assessment_name"]').value?.trim(),
      assessment_description: desc + ' Keep questions unambiguous and exam-style.',
      question_types: form.querySelector('[name="question_types"]').value,
      num_questions: parseInt(form.querySelector('[name="num_questions"]').value || '0', 10),
      duration: parseInt(form.querySelector('[name="max_time"]').value || '0', 10),
    };

    try {
      const data = await fetch('/assessment/api/generate_assessment_student', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrfToken() },
        body: JSON.stringify(payload),
      }).then(handleResponse);

      s_compAssessmentData = data.assessment;
      s_compAssessmentDetails = data.details;
      renderQuestions(s_compAssessmentData, 'questions-container-comp', s_compAssessmentDetails, '.assessment-info-comp');
      btnConfirm.style.display = 'inline-block';
      btnGen.textContent = 'Regenerate';
    } catch (err) {
      console.error(err);
      alert('Error generating competition assessment');
      btnGen.textContent = 'Generate';
    } finally {
      clearInterval(t);
      btnGen.disabled = false;
    }
  });

  btnConfirm?.addEventListener('click', async (e) => {
    e.preventDefault();
    if (!s_compAssessmentData?.length) { alert('Please generate an assessment first'); return; }

    btnConfirm.disabled = true;
    let dots = 0;
    const t = setInterval(() => { btnConfirm.textContent = 'Saving' + '.'.repeat((++dots)%4); }, 400);

    const dueDate = form.querySelector('[name="due_date"]').value || null;
    const comp = form.querySelector('[name="competition_type"]').value;

    try {
      await fetch('/assessment/api/save_assessment_student', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrfToken() },
        body: JSON.stringify({
          assessment_name: s_compAssessmentDetails?.assessment_name,
          assessment_description: s_compAssessmentDetails?.assessment_description,
          competition: comp,
          assessment: s_compAssessmentData,
          due_date: dueDate,
          duration: s_compAssessmentDetails?.duration,
        }),
      }).then(handleResponse);

      alert('Competition assessment saved!');
      await refreshMyLists();
    } catch (err) {
      console.error(err);
      alert('Error saving competition assessment');
    } finally {
      clearInterval(t);
      btnConfirm.disabled = false;
      btnConfirm.textContent = 'Confirm';
    }
  });
})();

// ===== "My ..." lists =====
async function refreshMyLists() {
  try {
    // Regular: my generated
    const mine = await fetch('/assessment/api/get_assessments_student', {
      method: 'GET',
      headers: { 'X-CSRFToken': getCsrfToken() }
    }).then(handleResponse);
    renderMyList('.see-assessment-container-my', mine);

    // Competition: my generated across competitions
    const mineComp = await fetch('/assessment/api/get_assessments_student?competition=ALL_COMPETITIONS', {
      method: 'GET',
      headers: { 'X-CSRFToken': getCsrfToken() }
    }).then(handleResponse);
    renderMyList('.see-assessment-container-comp-my', mineComp);
  } catch (err) {
    console.error('Failed loading my assessments', err);
  }
}

function renderMyList(selector, list) {
  const el = document.querySelector(selector);
  if (!el) return;
  el.innerHTML = '';

  if (!list?.length) {
    el.innerHTML = `<div class="tdb-empty">No assessments yet</div>`;
    return;
  }

  list.forEach(a => {
    const row = document.createElement('div');
    row.className = 'tdb-list-item';

    // We'll render Start only if assessment.status is not "submitted" or "missed"
    // (optional UX rule; you can keep Start for all if you want)
    const canStart = true; // keep simple for now

    row.innerHTML = `
      <div class="tdb-list-item__title">${a.name}</div>

      <div class="tdb-list-item__meta">
        <span>${a.duration} min</span>
        <span>${a.competition}</span>
        <span>Due: ${a.due_date || '-'}</span>
      </div>

      <div class="tdb-list-item__actions">
        ${canStart
          ? `<a class="tdb-btn tdb-btn-small give-assessment-btn" data-id="${a.id}">Start</a>` 
          : ''
        }
        <button
          class="tdb-btn tdb-btn-small tdb-btn-danger delete-assessment-btn"
          data-id="${a.id}"
        >
          Delete
        </button>
      </div>
    `;

    el.appendChild(row);
  });

  // Hook "Start" buttons
  el.querySelectorAll('.give-assessment-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const id = btn.getAttribute('data-id');
      window.location.href = `/assessment/take-assessment/${id}`;
    });
  });

  // Hook "Delete" buttons
  el.querySelectorAll('.delete-assessment-btn').forEach(btn => {
    btn.addEventListener('click', async () => {
      const id = btn.getAttribute('data-id');

      // basic confirm prompt
      const ok = confirm('Delete this assessment? This cannot be undone.');
      if (!ok) return;

      try {
        // disable button to avoid double-click
        btn.disabled = true;
        btn.textContent = 'Deleting...';

        await fetch('/assessment/api/delete_assessment_student', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCsrfToken(),
          },
          body: JSON.stringify({ id }),
        }).then(handleResponse);

        // re-render lists after successful delete
        await refreshMyLists();
      } catch (err) {
        console.error(err);
        alert('Could not delete assessment.');
      }
    });
  });
}

// Initial load
document.addEventListener('DOMContentLoaded', refreshMyLists);
