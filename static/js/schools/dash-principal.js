document.addEventListener('DOMContentLoaded', function () {
    // Teacher email field functionality
    const addTeacherButton = document.getElementById('add-teacher-field');
    const container = document.getElementById('teacher-email-container');

    // Check existence before adding event listener
    if (addTeacherButton && container) {
        addTeacherButton.addEventListener('click', function () {
            const input = document.createElement('input');
            input.type = 'email';
            input.name = 'teacher_emails[]';
            input.className = 'tdb-input';
            input.placeholder = 'another_teacher@school.com';
            input.required = true;
            input.style.marginTop = '4px';
            container.appendChild(input);
        });
    } else {
        console.warn('Teacher add button or container not found in DOM');
    }

    function getCsrfToken() {
        return document.querySelector('[name=csrfmiddlewaretoken]').value;
    }

    // Utility function to handle API responses
    const handleResponse = async (response) => {
        if (response.ok) {
            return await response.json();
        }
        const error = await response.json();
        alert(error.message || 'An error occurred');
        throw new Error(error.message);
    };

    // Setup file upload preview functionality
    function setupFileUploadPreview(uploadLabelSelector, imageUploadSelector) {
        const uploadLabel = document.querySelector(uploadLabelSelector);
        const imageUpload = document.querySelector(imageUploadSelector);

        if (uploadLabel && imageUpload) {
            uploadLabel.addEventListener('click', () => {
                imageUpload.click();
            });

            imageUpload.addEventListener('change', (e) => {
                const file = e.target.files[0];
                if (file) {
                    const reader = new FileReader();
                    reader.onload = (ev) => {
                        const img = document.createElement('img');
                        img.src = ev.target.result;
                        img.style.width = '150px';
                        uploadLabel.innerHTML = '';
                        uploadLabel.appendChild(img);
                    };
                    reader.readAsDataURL(file);
                }
            });
        }
    }

    // Setup file upload previews for all forms
    setupFileUploadPreview('.upload-label', '#imageUpload');

    // Add Teacher Form Handler
    document.querySelector('.section-add-teacher form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const formData = new FormData(e.target);

        const teacherData = {
            name: formData.get('name'),
            email: formData.get('email'),
            phoneno: parseInt(formData.get('phone')),
            gender: formData.get('gender'),
            dob: formData.get('dob')
        };

        try {
            const response = await fetch('/schools/api/add_teacher', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken()
                },
                credentials: 'include',
                body: JSON.stringify(teacherData)
            });
            await handleResponse(response);
            e.target.reset();
        } catch (error) {
            console.error('Error:', error);
        }
    });

    // Allow multiple teacher inputs
    document.addEventListener('DOMContentLoaded', function () {
      const addTeacherButton = document.getElementById('add-teacher-field');
      const container = document.getElementById('teacher-email-container');
    
      if (addTeacherButton && container) {
        addTeacherButton.addEventListener('click', () => {
          const input = document.createElement('input');
          input.type = 'email';
          input.name = 'teacher_emails[]';
          input.className = 'tdb-input';
          input.placeholder = 'another_teacher@school.com';
          input.required = true;
          container.appendChild(input);
        });
      }
    });

    // Add Student Form Handler
    document.querySelector('.section-add-student form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const formData = new FormData(e.target);
        
        // Get all teacher emails from the form
        const teacherInputs = document.querySelectorAll('input[name="teacher_emails[]"]');
        const teacher_emails = Array.from(teacherInputs)
            .map(input => input.value.trim())
            .filter(Boolean);
            
        if (teacher_emails.length === 0) {
            alert('Please add at least one teacher email');
            return;
        }
        
        // Get the selected gender
        const selectedGender = document.querySelector('input[name="gender"]:checked');
        
        // Validate gender
        if (!selectedGender) {
            alert('Please select a gender');
            return;
        }

        // Map the gender value to the full string
        const genderMap = {
            'm': 'male',
            'f': 'female',
            'o': 'other'
        };

        const studentData = {
            name: formData.get('name'),
            email: formData.get('email'),
            phoneno: parseInt(formData.get('phone')),
            gender: genderMap[selectedGender.value] || selectedGender.value, // Use mapped value or fallback
            standard: parseInt(formData.get('class')),
            dob: formData.get('dob'),
            teacher_emails  // Send all teacher emails as an array
        };

        try {
            const response = await fetch('/schools/api/add_student', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken()
                },
                credentials: 'include',
                body: JSON.stringify(studentData)
            });
            
            const result = await handleResponse(response);
            if (result && result.success) {
                e.target.reset();
                // Reset teacher email fields to just one empty field
                const container = document.getElementById('teacher-email-container');
                if (container) {
                    container.innerHTML = `
                        <input type="email" name="teacher_emails[]" class="tdb-input" 
                               placeholder="teacher1@school.com" required>
                    `;
                }
            }
        } catch (error) {
            console.error('Error:', error);
        }
    });

    // Bulk Add Student Form Handler
    document.querySelector('.section-bulk-add-student form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const formData = new FormData(e.target);

        try {
            const response = await fetch('/schools/api/bulk_add_student', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': getCsrfToken()
                },
                credentials: 'include',
                body: formData
            });
            await handleResponse(response);
            e.target.reset();
        } catch (error) {
            console.error('Error:', error);
        }
    });

    // Remove Student Form Handler
    document.querySelector('.section-remove-student form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const formData = new FormData(e.target);

        const studentData = {
            name: formData.get('name'),
            email: formData.get('email')
        };

        try {
            const response = await fetch('/schools/api/delete_student', {
                method: 'DELETE',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken()
                },
                credentials: 'include',
                body: JSON.stringify(studentData)
            });
            await handleResponse(response);
            e.target.reset();
        } catch (error) {
            console.error('Error:', error);
        }
    });

    // Remove Teacher Form Handler
    document.querySelector('.section-remove-teacher form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const formData = new FormData(e.target);

        const teacherData = {
            name: formData.get('name'),
            email: formData.get('email')
        };

        try {
            const response = await fetch('/schools/api/delete_teacher', {
                method: 'DELETE',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken()
                },
                credentials: 'include',
                body: JSON.stringify(teacherData)
            });
            await handleResponse(response);
            e.target.reset();
        } catch (error) {
            console.error('Error:', error);
        }
    });

    // Update Student Form Handler
    document.querySelector('.section-update-student form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const formData = new FormData(e.target);

        const updateData = {
            email: formData.get('email'),
            updates: {}
        };

        const username = formData.get('username')?.trim();
        if (username) {
            updateData.updates.username = username;
        }

        const standard = formData.get('standard')?.trim();
        if (standard) {
            updateData.updates.standard = parseInt(standard);
        }

        const teacher_email = formData.get('teacher_email')?.trim();
        if (teacher_email) {
            updateData.updates.teacher_email = teacher_email;
        }

        const gender = formData.get('gender')?.trim();
        if (gender) {
            updateData.updates.gender = gender;
        }

        const dobRaw = formData.get('dob')?.trim();
        if (dobRaw) {
            const dob = new Date(dobRaw);
            updateData.updates.dob = dob.toISOString().split('T')[0];
        }

        const phoneno = formData.get('phoneno')?.trim();
        if (phoneno) {
            updateData.updates.phoneno = parseInt(phoneno);
        }

        try {
            const response = await fetch('/schools/api/update_student', {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken()
                },
                credentials: 'include',
                body: JSON.stringify(updateData)
            });
            await handleResponse(response);
            e.target.reset();
        } catch (error) {
            console.error('Error:', error);
        }
    });

    // Update Teacher Form Handler
    document.querySelector('.section-update-teacher form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const formData = new FormData(e.target);

        const updateData = {
            email: formData.get('email'),
            updates: {}
        };

        const username = formData.get('username')?.trim();
        if (username) {
            updateData.updates.username = username;
        }

        const gender = formData.get('gender')?.trim();
        if (gender) {
            updateData.updates.gender = gender;
        }

        const dobRaw = formData.get('dob')?.trim();
        if (dobRaw) {
            const dob = new Date(dobRaw);
            updateData.updates.dob = dob.toISOString().split('T')[0];
        }

        const phoneno = formData.get('phoneno')?.trim();
        if (phoneno) {
            updateData.updates.phoneno = parseInt(phoneno);
        }

        try {
            const response = await fetch('/schools/api/update_teacher', {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken()
                },
                credentials: 'include',
                body: JSON.stringify(updateData)
            });
            await handleResponse(response);
            e.target.reset();
        } catch (error) {
            console.error('Error:', error);
        }
    });

    // Event dropdown population
    document.querySelector('.sb-event')?.addEventListener('click', async (e) => {
        try {
            const response = await fetch('/schools/api/event', {
                method: 'GET'
            });
            const data = await response.json();

            const eventSelect = document.querySelector('.event-select');
            if (eventSelect) {
                eventSelect.innerHTML = '';
                data.data?.forEach((event) => {
                    const option = document.createElement('option');
                    option.value = event.id;
                    option.textContent = event.eventName;
                    eventSelect.appendChild(option);
                });
            }
        } catch (error) {
            console.error('Error:', error);
        }
    });

    // Delete Event Form Handler
    document.querySelector('.section-delete-event form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const formData = new FormData(e.target);

        const deleteData = {
            event_id: formData.get('event')
        };

        try {
            const response = await fetch('/schools/api/delete_event', {
                method: 'DELETE',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken()
                },
                credentials: 'include',
                body: JSON.stringify(deleteData)
            });
            await handleResponse(response);
            e.target.reset();
        } catch (error) {
            console.error('Error:', error);
        }
    });

    // Fee Status Form Handler
    document.querySelector('.section-fee-status form')?.addEventListener('submit', async function (event) {
        event.preventDefault();
        const form = event.target;
        const standard = form.querySelector('[name="class"]')?.value;

        try {
            const requestBody = {};
            if (standard) {
                requestBody.standard = standard;
            }

            const response = await fetch('/schools/api/get_fee_status/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken()
                },
                body: JSON.stringify(requestBody)
            });
            const data = await handleResponse(response);

            const feeSection = document.querySelector('.section-fee-status');
            const existingTable = feeSection?.querySelector('table');
            if (existingTable) {
                existingTable.remove();
            }

            const studentsListDiv = feeSection?.querySelector('.students-list');
            if (studentsListDiv) {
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
                data.data?.forEach(item => {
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
            }
        } catch (error) {
            console.error('Error:', error);
        }
    });

    // Attendance Summary Form Handler
    document.querySelector('.section-attendance-summary form')?.addEventListener('submit', async function (event) {
        event.preventDefault();
        const form = event.target;
        const standard = form.querySelector('[name="class"]')?.value;
        const currentDate = new Date();
        const currentMonth = currentDate.getMonth() + 1;

        const queryParams = `month=${currentMonth}`;
        const standardParam = standard ? `&standard=${standard}` : '';

        try {
            const response = await fetch(`/schools/api/get_attendance?${queryParams}${standardParam}`, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken()
                }
            });
            const data = await handleResponse(response);

            const summarySection = document.querySelector('.attendance-summary');
            const existingTable = summarySection?.querySelector('table');
            if (existingTable) {
                existingTable.remove();
            }

            const table = document.createElement('table');
            const thead = document.createElement('thead');
            const headerRow = document.createElement('tr');
            const headers = ['Student Name', 'Email', 'Present Days', 'Absent Days'];

            headers.forEach(headerText => {
                const th = document.createElement('th');
                th.textContent = headerText;
                headerRow.appendChild(th);
            });
            thead.appendChild(headerRow);
            table.appendChild(thead);

            const tbody = document.createElement('tbody');
            data.data?.forEach(item => {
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

                tbody.appendChild(row);
            });
            table.appendChild(tbody);

            if (summarySection) {
                summarySection.appendChild(table);
            }
        } catch (error) {
            console.error('Error:', error);
        }
    });

    // View All Form Handler
    // Global variables to track current view state
    let currentViewType = '';
    let currentStandard = '';
    let currentSearchQuery = '';
    
    // Show/hide search section based on view type
    function toggleSearchSection(show) {
        const searchSection = document.getElementById('searchSection');
        if (searchSection) {
            searchSection.style.display = show ? 'block' : 'none';
        }
    }

    // Load directory data with optional search query
    async function loadDirectoryData(searchQuery = '') {
        const form = document.querySelector('.section-view-all form');
        if (!form) return;
        
        const viewType = currentViewType || form.querySelector('[name="view_type"]')?.value;
        const standard = currentStandard || form.querySelector('[name="standard"]')?.value || '';
        const resultsSection = document.getElementById('resultsSection');
        
        if (!resultsSection) {
            console.error('Results section not found');
            return;
        }

        try {
            // Show loading state
            resultsSection.innerHTML = '<div class="loading">Loading...</div>';

            // Build URL with query parameters
            let url = viewType === 'students'
                ? `/schools/api/get_all_students?standard=${standard}`
                : '/schools/api/get_all_teachers';

            // Add search query if provided
            if (searchQuery) {
                url += `&search=${encodeURIComponent(searchQuery)}`;
            }

            const response = await fetch(url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken()
                }
            });

            const data = await handleResponse(response);

            // Render the table with the fetched data
            renderDirectoryTable(data, viewType);
        } catch (error) {
            console.error('Error:', error);
            resultsSection.innerHTML = `<p class="error">Error loading data: ${error.message}</p>`;
        }
    }

    // Render directory table with data
    function renderDirectoryTable(data, viewType) {
        const resultsSection = document.getElementById('resultsSection');
        if (!resultsSection) return;

        if (!data || !data.data || data.data.length === 0) {
            resultsSection.innerHTML = '<p>No records found.</p>';
            return;
        }

        const table = document.createElement('table');
        table.className = 'tdb-table';
        
        // Create table header
        const thead = document.createElement('thead');
        const headerRow = document.createElement('tr');
        
        // Define table headers based on view type
        const headers = viewType === 'students'
            ? ['ID', 'Name', 'Email', 'Class', 'Section', 'Teachers', 'Actions']
            : ['ID', 'Name', 'Email', 'Phone', 'Actions'];
        
        headers.forEach(headerText => {
            const th = document.createElement('th');
            th.textContent = headerText;
            headerRow.appendChild(th);
        });
        
        thead.appendChild(headerRow);
        table.appendChild(thead);
        
        // Create table body
        const tbody = document.createElement('tbody');
        
        data.data.forEach(item => {
            const row = document.createElement('tr');
            
            if (viewType === 'students') {
                // For students
                row.innerHTML = `
                    <td>${item.id}</td>
                    <td>${item.username}</td>
                    <td>${item.email}</td>
                    <td>${item.standard || ''}</td>
                    <td>${item.section || ''}</td>
                    <td>${item.teacher_emails ? item.teacher_emails.join(', ') : ''}</td>
                    <td>
                        <button class="view-record-btn tdb-button tdb-button--small" data-id="${item.id}" data-type="students">
                            <i class="fa-solid fa-eye"></i> View
                        </button>
                    </td>
                `;
            } else {
                // For teachers
                row.innerHTML = `
                    <td>${item.id}</td>
                    <td>${item.username}</td>
                    <td>${item.email}</td>
                    <td>${item.phoneno || ''}</td>
                    <td>
                        <button class="view-record-btn tdb-button tdb-button--small" data-id="${item.id}" data-type="teachers">
                            <i class="fa-solid fa-eye"></i> View
                        </button>
                    </td>
                `;
            }
            
            tbody.appendChild(row);
        });
        
        table.appendChild(tbody);
        
        // Clear previous results and append the new table
        resultsSection.innerHTML = '';
        resultsSection.appendChild(table);
        
        // Add event listeners to the view buttons
        table.addEventListener('click', function(e) {
            const viewBtn = e.target.closest('.view-record-btn');
            if (viewBtn) {
                const id = viewBtn.getAttribute('data-id');
                const type = viewBtn.getAttribute('data-type');
                handleViewRecord(id, type);
            }
        });
    }

    // Search functionality
    document.getElementById('studentSearchBtn')?.addEventListener('click', () => {
        const query = document.getElementById('studentSearchInput')?.value.trim() || '';
        currentSearchQuery = query;
        loadDirectoryData(query);
    });

    // Clear search functionality
    document.getElementById('clearSearchBtn')?.addEventListener('click', () => {
        const searchInput = document.getElementById('studentSearchInput');
        if (searchInput) {
            searchInput.value = '';
        }
        currentSearchQuery = '';
        loadDirectoryData('');
    });

    // Handle Enter key in search input
    document.getElementById('studentSearchInput')?.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            e.preventDefault();
            const query = e.target.value.trim();
            currentSearchQuery = query;
            loadDirectoryData(query);
        }
    });

    // View type change handler
    document.querySelector('[name="view_type"]')?.addEventListener('change', function() {
        currentViewType = this.value;
        // Show search section only for students view
        toggleSearchSection(currentViewType === 'students');
        // Clear search when switching view types
        const searchInput = document.getElementById('studentSearchInput');
        if (searchInput) {
            searchInput.value = '';
        }
        currentSearchQuery = '';
        // Don't load data here, wait for form submission
    });

    // Form submission handler for directory view
    document.querySelector('.section-view-all form')?.addEventListener('submit', async function (event) {
        event.preventDefault();
        const form = event.target;
        currentViewType = form.querySelector('[name="view_type"]')?.value;
        currentStandard = form.querySelector('[name="standard"]')?.value || '';
        
        // Show/hide search section based on view type
        toggleSearchSection(currentViewType === 'students');
        
        // Load data with current search query (if any)
        loadDirectoryData(currentSearchQuery);

        try {
            let url = viewType === 'students'
                ? `/schools/api/get_all_students?standard=${standard}`
                : '/schools/api/get_all_teachers';

            const response = await fetch(url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken()
                }
            });
            const data = await handleResponse(response);

            const resultsSection = document.querySelector('.students-list');
            if (!resultsSection) return;
            
            // Show loading state
            resultsSection.innerHTML = '<p>Loading records...</p>';
            
            try {
                const response = await fetch(url, {
                    method: 'GET',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCsrfToken()
                    }
                });
                const data = await handleResponse(response);
                
                // Clear previous results
                resultsSection.innerHTML = '';
                
                // Handle empty results
                if (!data?.data?.length) {
                    resultsSection.innerHTML = '<p>No records found.</p>';
                    return;
                }

                const table = document.createElement('table');
                table.className = 'directory-table';
                
                // Create table header
                const thead = document.createElement('thead');
                const headerRow = document.createElement('tr');

                const headers = viewType === 'students'
                    ? ['Username', 'Email', 'Phone', 'Gender', 'DOB', 'Class', 'Teacher Emails', 'Actions']
                    : ['Username', 'Email', 'Phone', 'Gender', 'DOB', 'Students Count', 'Standards', 'Actions'];

                headers.forEach(headerText => {
                    const th = document.createElement('th');
                    th.textContent = headerText;
                    headerRow.appendChild(th);
                });
                thead.appendChild(headerRow);
                table.appendChild(thead);

                // Create table body
                const tbody = document.createElement('tbody');
                
                data.data.forEach(item => {
                    const row = document.createElement('tr');
                    
                    // Get all teacher emails, with fallback to legacy teacher_email
                    const teacherEmailsJoined = 
                        (Array.isArray(item.teacher_emails) && item.teacher_emails.length)
                            ? item.teacher_emails.join(', ')
                            : (item.teacher_email || '-');
                    
                    // Create cells based on view type
                    const cells = viewType === 'students'
                        ? [
                            item.username,
                            item.email,
                            item.phoneno,
                            item.gender,
                            item.dob,
                            item.standard,
                            teacherEmailsJoined
                        ]
                        : [
                            item.username,
                            item.email,
                            item.phoneno,
                            item.gender,
                            item.dob,
                            item.assigned_students_count || '0',
                            (item.assigned_standards || []).join(', ')
                        ];
                    
                    // Add data cells
                    cells.forEach(cellText => {
                        const td = document.createElement('td');
                        td.textContent = cellText || '-';
                        row.appendChild(td);
                    });
                    
                    // Add action buttons cell
                    const actionCell = document.createElement('td');
                    actionCell.className = 'actions';
                    
                    // View Record button
                    const viewBtn = document.createElement('button');
                    viewBtn.className = 'view-record-btn';
                    viewBtn.textContent = 'View Record';
                    viewBtn.dataset.id = item.id;
                    viewBtn.dataset.type = viewType;
                    
                    // Non-view action button
                    const actionBtn = document.createElement('button');
                    actionBtn.className = 'action-btn';
                    actionBtn.dataset.id = item.id;
                    actionBtn.dataset.type = viewType;
                    
                    if (viewType === 'students') {
                        actionBtn.textContent = 'Assign Teacher';
                        actionBtn.className = 'assign-teacher-btn';
                    } else {
                        actionBtn.textContent = 'View Students';
                        actionBtn.className = 'view-students-btn';
                    }
                    
                    actionCell.appendChild(viewBtn);
                    actionCell.appendChild(document.createTextNode(' '));
                    actionCell.appendChild(actionBtn);
                    row.appendChild(actionCell);
                    
                    tbody.appendChild(row);
                });
                
                table.appendChild(tbody);
                
                // Add event listeners to the buttons
                table.addEventListener('click', function(e) {
                    const viewBtn = e.target.closest('.view-record-btn');
                    const actionBtn = e.target.closest('.action-btn');
                    
                    if (viewBtn) {
                        e.preventDefault();
                        const id = viewBtn.dataset.id;
                        const type = viewBtn.dataset.type;
                        handleViewRecord(id, type);
                    } else if (actionBtn) {
                        e.preventDefault();
                        const id = actionBtn.dataset.id;
                        const type = actionBtn.dataset.type;
                        handleNonViewAction(id, type);
                    }
                });
                resultsSection.appendChild(table);
                
            } catch (error) {
                console.error('Error:', error);
                resultsSection.innerHTML = `<p class="error">Error loading data: ${error.message}</p>`;
            }
        } catch (error) {
            console.error('Error:', error);
        }
    });

    // Show/hide student filters based on view type selection
    document.querySelector('[name="view_type"]')?.addEventListener('change', function () {
        const studentFilters = document.querySelector('.student-filters');
        if (studentFilters) {
            studentFilters.style.display = this.value === 'students' ? 'flex' : 'none';
        }
    });

    /**
     * Handles the view record button click
     * @param {string} id - The ID of the record to view
     * @param {string} type - The type of record ('students' or 'teachers')
     */
    function handleViewRecord(id, type) {
        console.log(`View ${type.slice(0, -1)} record:`, id);
        // TODO: Implement view record functionality
        // This could open a modal or navigate to a detail page
        alert(`View ${type.slice(0, -1)} record with ID: ${id}`);
    }

    /**
     * Handles non-view action button clicks (e.g., Assign Teacher, View Students)
     * @param {string} id - The ID of the record
     * @param {string} type - The type of record ('students' or 'teachers')
     */
    function handleNonViewAction(id, type) {
        console.log(`Non-view action for ${type.slice(0, -1)}:`, id);
        
        if (type === 'students') {
            // Handle Assign Teacher action
            const teacherEmail = prompt('Enter teacher email to assign:');
            if (teacherEmail) {
                // Call API to assign teacher
                assignTeacherToStudent(id, teacherEmail);
            }
        } else {
            // Handle View Students action for teachers
            // This could filter the student list to show only this teacher's students
            alert(`Viewing students for teacher ID: ${id}`);
            // TODO: Implement filtering logic or navigation
        }
    }

    /**
     * Assigns a teacher to a student
     * @param {string} studentId - The ID of the student
     * @param {string} teacherEmail - The email of the teacher to assign
     */
    async function assignTeacherToStudent(studentId, teacherEmail) {
        try {
            const response = await fetch('/schools/api/assign_teacher/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken()
                },
                body: JSON.stringify({
                    student_id: studentId,
                    teacher_email: teacherEmail
                })
            });
            
            const result = await response.json();
            
            if (response.ok) {
                alert('Teacher assigned successfully!');
                // Refresh the view to show updated data
                document.querySelector('.section-view-all form')?.dispatchEvent(new Event('submit'));
            } else {
                throw new Error(result.message || 'Failed to assign teacher');
            }
        } catch (error) {
            console.error('Error assigning teacher:', error);
            alert(`Error: ${error.message}`);
        }
    }

    // Add Event Form Handler
    const eventForm = document.getElementById('eventForm');
    if (eventForm) {
        eventForm.addEventListener('submit', async function (e) {
            e.preventDefault(); // stop normal form POST to /schools/dashboard

            const formData = new FormData(eventForm); 
            // This automatically collects eventName, description, date, image, and csrf

            try {
                const response = await fetch('/schools/api/add_event', {
                    method: 'POST',
                    headers: {
                        'X-CSRFToken': getCsrfToken()
                        // DO NOT set Content-Type manually here.
                        // Let the browser set multipart/form-data with boundary.
                    },
                    body: formData,
                    credentials: 'include'
                });

                const result = await response.json();

                if (response.ok && result.status === 200) {
                    alert('Event added successfully ✅');

                    // optional UI reset
                    eventForm.reset();

                    // OPTIONAL BONUS:
                    // immediately refresh the event dropdown used in "Delete Event"
                    try {
                        const eventsResp = await fetch('/schools/api/event', { method: 'GET' });
                        const eventsJson = await eventsResp.json();
                        const eventSelect = document.querySelector('.event-select');
                        if (eventSelect && eventsJson.data) {
                            eventSelect.innerHTML = '';
                            eventsJson.data.forEach(evt => {
                                const opt = document.createElement('option');
                                opt.value = evt.id;
                                opt.textContent = evt.eventName;
                                eventSelect.appendChild(opt);
                            });
                        }
                    } catch (innerErr) {
                        console.error('Could not refresh event dropdown:', innerErr);
                    }

                } else {
                    alert(result.message || 'Failed to add event ❌');
                }

            } catch (err) {
                console.error('Error creating event:', err);
                alert('Network or server error while adding event ❌');
            }
        });
    }

    // Send Monthly Attendance Email Handler
    document.querySelector('.sb-send-attendance-mail')?.addEventListener('click', async () => {
        try {
            const response = await fetch('/schools/api/send_montly_attendance_mail', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken()
                },
                credentials: 'include'
            });
            await handleResponse(response);
            alert('Monthly attendance email sent successfully');
        } catch (error) {
            console.error('Error:', error);
        }
    });

    // Bulk Upload Teachers
    const bulkTeacherForm = document.getElementById('bulk-teacher-form');
    if (bulkTeacherForm) {
        bulkTeacherForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            const fileInput = bulkTeacherForm.querySelector('input[name=file]');
            const resultEl = document.getElementById('bulk-teacher-result');
            const file = fileInput?.files[0];
            if (!file) {
                alert('Please select a CSV file');
                return;
            }

            const formData = new FormData();
            formData.append('file', file);

            if (resultEl) {
                resultEl.innerHTML = '<p>Uploading and processing...</p>';
            }

            try {
                const response = await fetch('/schools/api/bulk_upload_teachers', {
                    method: 'POST',
                    headers: { 'X-CSRFToken': getCsrfToken() },
                    body: formData,
                });
                const data = await response.json();

                if (response.ok && resultEl) {
                    let html = `<p><strong>${data.created_count}</strong> teachers added successfully.</p>`;
                    if (data.errors?.length) {
                        html += '<ul class="tdb-error-list">';
                        html += data.errors.map(e => `<li>${e}</li>`).join('');
                        html += '</ul>';
                    }
                    resultEl.innerHTML = html;
                } else if (resultEl) {
                    resultEl.innerHTML = `<p class="tdb-error">${data.error || 'Upload failed.'}</p>`;
                }
            } catch (err) {
                console.error(err);
                if (resultEl) {
                    resultEl.innerHTML = '<p class="tdb-error">Error uploading file.</p>';
                }
            }
        });
    }
});
