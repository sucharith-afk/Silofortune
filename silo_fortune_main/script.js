const API_BASE_URL = window.location.origin.includes('localhost') || window.location.origin.includes('127.0.0.1')
    ? 'http://localhost:8001'
    : window.location.origin;

// Admin panel URL — port 8003 locally, admin subdomain in production
const ADMIN_URL = window.location.origin.includes('localhost') || window.location.origin.includes('127.0.0.1')
    ? 'http://127.0.0.1:8003'
    : 'https://admin.silofortune.com';

// Careers site URL — port 8002 locally, careers subdomain in production
const CAREERS_SITE_URL = window.location.origin.includes('localhost') || window.location.origin.includes('127.0.0.1')
    ? 'http://127.0.0.1:8002'
    : 'https://careers.silofortune.com';

// ── Navbar: transparent over hero, white once past it ──
(function () {
    const navbar = document.querySelector('.navbar');
    if (!navbar) return;

    function updateNav() {
        const hero = document.querySelector('.hero, .hero-section, section:first-of-type');
        const threshold = hero ? hero.offsetTop + hero.offsetHeight - navbar.offsetHeight : 80;
        if (window.scrollY >= threshold) {
            navbar.classList.add('scrolled');
        } else {
            navbar.classList.remove('scrolled');
        }
    }

    window.addEventListener('scroll', updateNav, { passive: true });
    updateNav(); // run once on load
})();

if ('serviceWorker' in navigator) {
    navigator.serviceWorker.getRegistrations().then(function (registrations) {
        for (let registration of registrations) {
            registration.unregister();
        }
    });
}


document.addEventListener('DOMContentLoaded', () => {

    // Rewrite all careers links to the correct URL for this environment
    // (local: http://127.0.0.1:8002 | production: https://careers.silofortune.com)
    document.querySelectorAll('a[href*="careers.silofortune.com"]').forEach(link => {
        link.href = link.href.replace('https://careers.silofortune.com', CAREERS_SITE_URL);
    });

    // Product Slider Logic
    const slider = document.getElementById('productsSlider');
    const prevBtn = document.querySelector('.slider-btn.prev');
    const nextBtn = document.querySelector('.slider-btn.next');

    if (slider && prevBtn && nextBtn) {
        nextBtn.addEventListener('click', () => {
            slider.scrollBy({
                left: 340, // width of card + gap
                behavior: 'smooth'
            });
        });

        prevBtn.addEventListener('click', () => {
            slider.scrollBy({
                left: -340,
                behavior: 'smooth'
            });
        });
    }

    // Toggle Mobile Navigation
    const navToggle = document.getElementById('navToggle');
    const navMenu = document.getElementById('navMenu');

    if (navToggle && navMenu) {
        navToggle.addEventListener('click', () => {
            navMenu.classList.toggle('active');
        });
    }


    // Inject WhatsApp Button
    const whatsappBtn = document.createElement('a');
    whatsappBtn.href = "https://wa.me/919535339311?text=Hi, I would like to know more about Silo Fortune products.";
    whatsappBtn.target = "_blank";
    whatsappBtn.className = "whatsapp-float";
    whatsappBtn.innerHTML = '<img src="assets/whatsapp_logo.png" alt="WhatsApp Chat">';
    if (!document.querySelector('.whatsapp-float')) {
        document.body.appendChild(whatsappBtn);
    }

    // Check Authentication
    checkAuth();

    // Setup Event Listeners for Login Page
    const loginForm = document.getElementById('loginForm');
    const registerForm = document.getElementById('registerForm');

    if (loginForm) {
        loginForm.addEventListener('submit', handleLogin);
    }
    if (registerForm) {
        registerForm.addEventListener('submit', handleRegister);
    }

    // Careers / Hiring Page Initialization
    if (document.getElementById('public-jobs-container')) {
        loadPublicJobs();
        const searchInput = document.getElementById('publicJobSearch');
        const typeSelect = document.getElementById('publicJobType');
        if (searchInput) searchInput.addEventListener('input', loadPublicJobs);
        if (typeSelect) typeSelect.addEventListener('change', loadPublicJobs);
    }

    // Apply Page Initialization
    const jobIdInput = document.getElementById('jobIdInput');
    if (jobIdInput) {
        const urlParams = new URLSearchParams(window.location.search);
        jobIdInput.value = urlParams.get('job_id') || '';
    }
});

function toggleAuth(view) {
    if (view === 'register') {
        document.getElementById('loginSection').style.display = 'none';
        document.getElementById('registerSection').style.display = 'block';
    } else {
        document.getElementById('loginSection').style.display = 'block';
        document.getElementById('registerSection').style.display = 'none';
    }
}

async function handleLogin(e) {
    e.preventDefault();
    console.log("Login attempt started...");
    const emailEl = document.getElementById('loginEmail');
    const passwordEl = document.getElementById('loginPassword');

    if (!emailEl || !passwordEl) {
        console.error("Login fields not found!");
        return;
    }

    const email = emailEl.value;
    const password = passwordEl.value;
    const formData = new URLSearchParams();
    formData.append('username', email);
    formData.append('password', password);

    try {
        console.log("Fetching token from:", `${API_BASE_URL}/auth/token`);
        const response = await fetch(`${API_BASE_URL}/auth/token`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: formData
        });
        console.log("Response status:", response.status);

        if (response.ok) {
            const data = await response.json();
            localStorage.setItem('access_token', data.access_token); // Store for API calls

            // Decode token to get role
            try {
                const payload = JSON.parse(atob(data.access_token.split('.')[1]));
                const role = payload.role;
                localStorage.setItem('role', role);

                alert('Login Successful');

                if (role === 'admin' || role === 'super_admin') {
                    window.location.href = `${ADMIN_URL}/admin/dashboard.html`;
                } else {
                    // Check for redirect after login
                    const redirectUrl = sessionStorage.getItem('redirect_after_login');
                    if (redirectUrl) {
                        sessionStorage.removeItem('redirect_after_login');
                        window.location.href = redirectUrl;
                    } else {
                        window.location.href = 'index.html';
                    }
                }
            } catch (e) {
                console.error("Error parsing token", e);
                localStorage.removeItem('access_token');
                localStorage.removeItem('role');
                // location.reload(); // Prevent infinite loop
            }

        } else {
            console.warn('Invalid credentials/token during check');
            localStorage.removeItem('access_token');
            localStorage.removeItem('role');
        }
    } catch (err) {
        alert('Server error');
    }
}

async function handleRegister(e) {
    e.preventDefault();
    const email = document.getElementById('regEmail').value;
    const password = document.getElementById('regPassword').value;

    try {
        const response = await fetch(`${API_BASE_URL}/auth/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });

        if (response.ok) {
            alert('Registration Successful! Logging you in...');
            location.reload();
        } else {
            const data = await response.json();
            alert('Error: ' + data.detail);
        }
    } catch (err) {
        alert('Server error');
    }
}

async function checkAuth() {
    const token = localStorage.getItem('access_token');
    if (!token) {
        console.log("No token found");
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/auth/verify`, {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            }
        });

        if (response.ok) {
            const data = await response.json();
            localStorage.setItem('role', data.role);

            // Hide Login Button
            const authBtn = document.getElementById('authTrigger');
            if (authBtn) {
                const username = data.email.split('@')[0];
                authBtn.innerHTML = `<span style="margin-right:0.5rem;">👤 ${username}</span> <span style="font-weight:700;">Logout</span>`;
                // authBtn.removeEventListener('click', openAuthModal); // Removed as function doesn't exist
                authBtn.onclick = (e) => {
                    e.preventDefault(); // Prevent navigation to login.html
                    // Implement Logout
                    localStorage.removeItem('access_token');
                    localStorage.removeItem('role');
                    document.cookie = "access_token=; expires=Thu, 01 Jan 1970 00:00:00 UTC; path=/;";
                    alert('Logged out successfully');
                    window.location.href = 'index.html';
                };
            }

            if (data.role === 'admin' || data.role === 'super_admin') {
                document.querySelectorAll('.admin-only').forEach(el => {
                    el.style.display = 'block';
                });

                // Optional: Add link to dashboard if they are on public site
                if (!document.getElementById('dashboard-link') && authBtn) {
                    const dashLink = document.createElement('a');
                    dashLink.id = 'dashboard-link';
                    dashLink.href = `${ADMIN_URL}/admin/dashboard.html`;
                    dashLink.textContent = 'Dashboard';
                    dashLink.style.marginLeft = '1rem';
                    dashLink.style.color = 'var(--primary-color)';
                    authBtn.parentNode.insertBefore(dashLink, authBtn);
                }
            }
        } else {
            // Token invalid
            localStorage.removeItem('access_token');
        }
    } catch (error) {
        console.log("Not logged in");
    }
}

/* =====================================================
   CAREERS & JOB MANAGEMENT
   ===================================================== */

// Function to fetch and display jobs
async function fetchJobs() {
    const container = document.getElementById('jobs-container');
    const searchInput = document.getElementById('jobSearch');
    const locationFilter = document.getElementById('locationFilter');
    const typeFilter = document.getElementById('typeFilter');

    if (!container) return; // Not on the jobs page

    const isAdmin = !!localStorage.getItem('access_token');

    try {
        const response = await fetch(`${API_BASE_URL}/api/jobs`);
        if (response.ok) {
            const jobs = await response.json();

            if (jobs.length === 0) {
                container.innerHTML = '<p style="text-align: center; col-span:all;">No open positions at the moment.</p>';
                return;
            }

            // Populate filters if they exist
            if (locationFilter && typeFilter) {
                const locations = [...new Set(jobs.map(j => j.location))].sort();
                const types = [...new Set(jobs.map(j => j.type || j.employment_type))].sort();

                locations.forEach(loc => {
                    locationFilter.insertAdjacentHTML('beforeend', `<option value="${loc}">${loc}</option>`);
                });

                types.forEach(type => {
                    typeFilter.insertAdjacentHTML('beforeend', `<option value="${type}">${type}</option>`);
                });

                const updateJobFilters = () => {
                    const search = searchInput.value.toLowerCase();
                    const locVal = locationFilter.value;
                    const typeVal = typeFilter.value;

                    const filtered = jobs.filter(j => {
                        const matchesSearch = !search ||
                            j.title.toLowerCase().includes(search) ||
                            (j.description && j.description.toLowerCase().includes(search));
                        const matchesLoc = !locVal || j.location === locVal;
                        const matchesType = !typeVal || (j.type || j.employment_type) === typeVal;
                        return matchesSearch && matchesLoc && matchesType;
                    });
                    renderJobs(filtered, isAdmin);
                };

                searchInput.addEventListener('input', updateJobFilters);
                locationFilter.addEventListener('change', updateJobFilters);
                typeFilter.addEventListener('change', updateJobFilters);
            }

            // Initial Render
            renderJobs(jobs, isAdmin);
        } else {
            container.innerHTML = '<p>Failed to load jobs.</p>';
        }
    } catch (error) {
        console.error('Error fetching jobs:', error);
        container.innerHTML = '<p>Error loading jobs.</p>';
    }
}

function renderJobs(jobs, isAdmin) {
    const container = document.getElementById('jobs-container');
    if (!container) return;

    container.innerHTML = '';

    if (jobs.length === 0) {
        container.innerHTML = '<p style="text-align: center; grid-column: 1/-1;">No positions found matching your criteria.</p>';
        return;
    }

    jobs.forEach(job => {
        const card = document.createElement('div');
        card.className = 'job-card';
        card.style.position = 'relative';

        card.innerHTML = `
            <div class="job-info">
                <h3 class="job-title">${job.title}</h3>
                <div class="job-meta">
                    <span>📍 ${job.location}</span>
                    <span>💼 ${job.type || job.employment_type}</span>
                    <span>💰 ${job.salary_range}</span>
                </div>
            </div>
            <a href="job-details.html?job_id=${job.id}" class="btn btn-outline" style="align-self: flex-start; margin-top: 1rem;">Read More</a>
        `;
        container.appendChild(card);
    });
}

async function deleteJob(jobId) {
    if (!confirm('Are you sure you want to delete this job?')) return;

    const token = localStorage.getItem('access_token');
    try {
        const response = await fetch(`${API_BASE_URL}/api/jobs/${jobId}`, {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (response.ok) {
            alert('Job deleted.');
            fetchJobs();
        } else {
            alert('Failed to delete. Ensure you are an Admin.');
        }
    } catch (err) {
        alert('Error deleting job');
    }
}

let currentEditingJobId = null;

async function editJob(jobId) {
    const token = localStorage.getItem('access_token');

    // Fetch job details first
    try {
        const response = await fetch(`${API_BASE_URL}/api/jobs/${jobId}`);
        const job = await response.json();

        // Populate Modal
        document.getElementById('jobTitle').value = job.title;
        document.getElementById('jobLocation').value = job.location;
        document.getElementById('jobType').value = job.type || job.employment_type;
        document.getElementById('jobSalary').value = job.salary_range;
        document.getElementById('jobDescription').value = job.description || '';

        // Change Modal State to Edit
        currentEditingJobId = jobId;
        const modalTitle = document.querySelector('#addJobModal h2');
        if (modalTitle) modalTitle.textContent = "Edit Job";

        const formBtn = document.querySelector('#addJobForm button');
        if (formBtn) formBtn.textContent = "Update Job";

        openAddJobModal();

    } catch (err) {
        alert('Could not fetch job data for editing');
    }
}

// Check reset modal state on close
function closeAddJobModal() {
    document.getElementById('addJobModal').style.display = 'none';
    // Reset state
    currentEditingJobId = null;
    document.getElementById('addJobForm').reset();
    const modalTitle = document.querySelector('#addJobModal h2');
    if (modalTitle) modalTitle.textContent = "Post New Job";
    const formBtn = document.querySelector('#addJobForm button');
    if (formBtn) formBtn.textContent = "Post Job";
}

async function handlePostJob(e) {
    e.preventDefault();

    const title = document.getElementById('jobTitle').value;
    const location = document.getElementById('jobLocation').value;
    const employment_type = document.getElementById('jobType').value;
    const salary_range = document.getElementById('jobSalary').value;
    const description = document.getElementById('jobDescription').value;

    const token = localStorage.getItem('access_token');

    const payload = {
        title,
        location,
        type: employment_type,
        salary_range,
        description
    };

    try {
        let url = `${API_BASE_URL}/api/jobs`;
        let method = 'POST';

        if (currentEditingJobId) {
            url = `${API_BASE_URL}/api/jobs/${currentEditingJobId}`;
            method = 'PUT';
        }

        const response = await fetch(url, {
            method: method,
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify(payload)
        });

        if (response.ok) {
            alert(currentEditingJobId ? 'Job Updated!' : 'Job Posted!');
            closeAddJobModal();
            fetchJobs(); // Refresh list
        } else {
            alert('Operation failed. Ensure you are an Admin.');
        }
    } catch (err) {
        alert('Error processing request');
    }
}
async function fetchJobDetails() {
    const container = document.getElementById('jobContent');
    if (!container) return; // Not on details page

    const urlParams = new URLSearchParams(window.location.search);
    const jobId = urlParams.get('job_id');

    if (!jobId) {
        document.getElementById('loading').textContent = 'No job specified.';
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/api/jobs/${jobId}`);
        if (response.ok) {
            const job = await response.json();

            // Populate data
            document.getElementById('detailTitle').textContent = job.title;
            document.getElementById('detailLocation').textContent = `📍 ${job.location}`;
            document.getElementById('detailType').textContent = `💼 ${job.type || job.employment_type}`; // Handle both naming conventions if present
            document.getElementById('detailSalary').textContent = `💰 ${job.salary_range}`;
            document.getElementById('detailDescription').textContent = job.description || "No description provided.";

            // Update apply button
            document.getElementById('applyButton').href = `apply.html?job_id=${job.id}`;

            // Show content
            document.getElementById('loading').style.display = 'none';
            container.style.display = 'block';
        } else {
            document.getElementById('loading').textContent = 'Job not found.';
        }
    } catch (error) {
        document.getElementById('loading').textContent = 'Error loading job details.';
    }
}

document.addEventListener('DOMContentLoaded', () => {
    // Check if we are on apply page and have a job_id
    const urlParams = new URLSearchParams(window.location.search);
    const jobId = urlParams.get('job_id');
    const jobInput = document.getElementById('jobIdInput');
    if (jobId && jobInput) {
        jobInput.value = jobId;
        jobInput.readOnly = true;
    }

    // Auth Check & Restore Data for apply page
    if (window.location.pathname.includes('apply.html')) {
        // Restore pending data if any
        const pendingDataStr = sessionStorage.getItem('pendingApplicationData');
        if (pendingDataStr) {
            const pendingData = JSON.parse(pendingDataStr);
            const form = document.getElementById('applicationForm');
            if (form) {
                Object.keys(pendingData).forEach(key => {
                    const input = form.querySelector(`[name="${key}"]`);
                    if (input) {
                        input.value = pendingData[key];
                    }
                });
                // Clear the pending data so it doesn't persist forever
                sessionStorage.removeItem('pendingApplicationData');
                alert('Welcome back! Your application details have been restored. Please re-upload your resume and click Submit.');
            }
        }
    }

    fetchJobs();
    fetchJobDetails(); // Will run only if on job-details page
});

/* =====================================================
   APPLICATION SUBMISSION
   ===================================================== */

async function submitApplication(e) {
    e.preventDefault();

    const token = localStorage.getItem('access_token');
    if (!token) {
        // Save form data to restore after login
        const form = document.getElementById('applicationForm');
        const formData = new FormData(form);
        const dataToSave = {};
        formData.forEach((value, key) => {
            if (!(value instanceof File)) {
                dataToSave[key] = value;
            }
        });
        sessionStorage.setItem('pendingApplicationData', JSON.stringify(dataToSave));
        sessionStorage.setItem('redirect_after_login', window.location.href);

        alert('Please login to submit your application. Your details have been saved.');
        window.location.href = 'index.html?login=true';
        return;
    }

    const form = document.getElementById('applicationForm');
    const formData = new FormData(form);

    // File Validation
    const fileInput = form.querySelector('input[type="file"]');
    if (fileInput.files.length > 0) {
        const file = fileInput.files[0];
        if (file.type !== 'application/pdf') {
            alert('Please upload a PDF file only.');
            return;
        }
    }

    try {
        // Backend expects 'resume' field, name, email etc. 
        // We'll append them manually to be safe or rely on FormData names matching Schema.
        // /api/apply takes: full_name, email, phone, linkedin_url, job_id, resume

        const token = localStorage.getItem('access_token');
        const response = await fetch(`${API_BASE_URL}/api/apply`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${token}`
            },
            body: formData // Fetch sets Content-Type to multipart/form-data automatically
        });

        if (response.ok) {
            alert('Application Submitted Successfully!');
            form.reset();
        } else {
            const data = await response.json();
            const errorMsg = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail);
            alert('Submission failed: ' + (errorMsg || 'Unknown error'));
        }
    } catch (err) {
        alert('Server error during application.');
    }
}

/* =====================================================
   BLOG MANAGEMENT
   ===================================================== */

// Colors for placeholder images based on category (pseudo-random)
const BLOG_COLORS = [
    'linear-gradient(135deg, #1B5E20 0%, #2E7D32 100%)', // Deep Green
    'linear-gradient(135deg, #FFB300 0%, #FFD54F 100%)', // Gold
    'linear-gradient(135deg, #1565C0 0%, #1976D2 100%)', // Deep Blue
    'linear-gradient(135deg, #2E7D32 0%, #4facfe 100%)', // Green-Blue Mix
    'linear-gradient(135deg, #FFD54F 0%, #1B5E20 100%)'  // Gold-Green Mix
];

function getBlogColor(category) {
    if (!category) return BLOG_COLORS[0];
    const index = category.length % BLOG_COLORS.length;
    return BLOG_COLORS[index];
}

const DEV_CATEGORIES = ['Engineering', 'AI/ML', 'Data', 'Mobile', 'DevOps'];

async function fetchBlogs() {
    const container = document.getElementById('blogs-container');
    if (!container) return;

    const token = localStorage.getItem('access_token');
    let isAdmin = !!token;

    try {
        // Fetch all blogs and filter client-side for "Main:" prefix or fallback (no prefix and not dev category)
        // Note: Ideally backend should filter, but for now we filter here as we changed schema logic slightly
        const response = await fetch(`${API_BASE_URL}/api/blogs`);
        if (response.ok) {
            let allBlogs = await response.json();

            // Filter: Must start with "Main:" OR (not have ":" AND not be a dev/KS category)
            const DEV_CATS_OLD = ['Engineering', 'AI/ML', 'Data', 'Mobile', 'DevOps'];
            const blogs = allBlogs.filter(b => {
                if (!b.category) return false;
                if (b.category.startsWith('Main:')) return true;
                if (b.category.startsWith('Dev:')) return false;
                if (b.category.startsWith('KS:')) return false;
                // Fallback for old data
                return !DEV_CATS_OLD.includes(b.category);
            });

            container.innerHTML = '';

            if (blogs.length === 0) {
                container.innerHTML = '<p style="grid-column: 1/-1; text-align: center;">No blogs posted yet.</p>';
                return;
            }

            blogs.forEach(blog => {
                const card = document.createElement('div');
                card.className = 'blog-card';
                card.style.position = 'relative';

                const date = new Date(blog.created_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
                const bgGradient = getBlogColor(blog.category);
                const emoji = blog.image_emoji || '📰';

                // Clean Category Name
                let displayCategory = blog.category || 'General';
                if (displayCategory.startsWith('Main: ')) displayCategory = displayCategory.replace('Main: ', '');

                card.onclick = () => { window.location.href = `blog-details.html?blog_id=${blog.id}`; };
                card.style.cursor = 'pointer';

                // Image or Emoji
                let imageContent = `<div class="blog-card-image" style="background: ${bgGradient};"><span>${emoji}</span></div>`;
                if (blog.image_url) {
                    imageContent = `<div class="blog-card-image" style="background-image: url('${blog.image_url}'); background-size: cover; background-position: center;"></div>`;
                }

                card.innerHTML = `
                    ${imageContent}
                    <div class="blog-card-content">
                        <div class="blog-card-meta">
                            <span>${date}</span>
                            <span>${displayCategory}</span>
                        </div>
                        <h3 class="blog-card-title">${blog.title}</h3>
                        <p class="blog-card-excerpt">${blog.excerpt || ''}</p>
                    </div>
                `;
                container.appendChild(card);
            });
        }
    } catch (error) {
        console.error('Error fetching blogs:', error);
        container.innerHTML = `<p style="color:red; text-align:center;">Error: ${error.message} <br/> Stack: ${error.stack}</p>`;
    }
}

/* =====================================================
   DEVELOPER BLOG MANAGEMENT (Dynamic)
   ===================================================== */

async function fetchDeveloperBlogs() {
    const container = document.getElementById('dev-blog-grid');
    if (!container) return;

    const token = localStorage.getItem('access_token');
    let isAdmin = !!token;

    try {
        // Fetch all blogs, filter for "Dev:" prefix
        const response = await fetch(`${API_BASE_URL}/api/blogs`);

        if (response.ok) {
            let allBlogs = await response.json();

            // Filter: Must start with "Dev:" OR (not have ":" AND be a dev category)
            const DEV_CATS_OLD = ['Engineering', 'AI/ML', 'Data', 'Mobile', 'DevOps'];
            const blogs = allBlogs.filter(b => {
                if (!b.category) return false;
                if (b.category.startsWith('Dev:')) return true;
                if (b.category.startsWith('Main:')) return false;
                if (b.category.startsWith('KS:')) return false;
                // Fallback
                return DEV_CATS_OLD.includes(b.category);
            });

            container.innerHTML = '';

            if (!blogs || blogs.length === 0) {
                container.innerHTML = '<p style="grid-column: 1/-1; text-align: center;">No developer insights yet.</p>';
                return;
            }

            blogs.forEach(blog => {
                const card = document.createElement('article');
                card.className = 'blog-card';
                card.style.position = 'relative';

                // Date Formatting
                const date = new Date(blog.created_at).toLocaleDateString('en-US', {
                    month: 'short',
                    day: 'numeric',
                    year: 'numeric'
                });

                // Clean Category
                let displayCategory = blog.category;
                if (displayCategory.startsWith('Dev: ')) displayCategory = displayCategory.replace('Dev: ', '');

                // Gradient based on category
                let gradient = 'var(--gradient-primary)';
                if (displayCategory === 'Data') gradient = 'linear-gradient(135deg, var(--color-secondary) 0%, var(--color-secondary-light) 100%)';
                if (displayCategory === 'Mobile') gradient = 'var(--gradient-accent)';

                // Image or Emoji
                let imageContent = `<div class="blog-card-image" style="background: ${gradient};">${blog.image_emoji || '📝'}</div>`;
                if (blog.image_url) {
                    imageContent = `<div class="blog-card-image" style="background-image: url('${blog.image_url}'); background-size: cover; background-position: center;"></div>`;
                }

                card.innerHTML = `
                    ${imageContent}
                    <div class="blog-card-content">
                        <div class="blog-card-meta">
                            <span>${date}</span>
                            <span>${displayCategory}</span>
                        </div>
                        <h3 class="blog-card-title">${blog.title}</h3>
                        <p class="blog-card-excerpt">${blog.excerpt}</p>
                        <div class="blog-card-author">
                            <div class="author-avatar" style="background: var(--color-primary-light); color: white;">
                                ${blog.author ? blog.author.charAt(0) : 'S'}
                            </div>
                            <span class="author-name">${blog.author || 'Silo Team'}</span>
                        </div>
                    </div>
                `;

                // Make card clickable
                card.onclick = () => window.location.href = `blog-details.html?blog_id=${blog.id}`;

                container.appendChild(card);
            });

        } else {
            console.error('Failed to fetch developer blogs: Status', response.status);
            container.innerHTML = `<p style="grid-column: 1/-1; text-align: center; color: red;">Failed to load insights (Status: ${response.status})</p>`;
            return;
        }

    } catch (error) {
        console.error('Error fetching developer blogs:', error);
        container.innerHTML = '<p>Failed to load content.</p>';
    }
}

// ... rest of the file ...

async function deleteBlog(blogId) {
    if (!confirm('Are you sure you want to delete this blog?')) return;

    const token = localStorage.getItem('access_token');
    try {
        const response = await fetch(`${API_BASE_URL}/api/blogs/${blogId}`, {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (response.ok) {
            alert('Blog deleted.');
            if (window.location.href.includes('developers.html')) {
                fetchDeveloperBlogs();
            } else {
                fetchBlogs();
            }
        } else {
            alert('Failed to delete. Ensure you are an Admin.');
        }
    } catch (err) {
        alert('Error deleting blog');
    }
}

// Logic for blog-form.html 
async function initBlogForm() {
    const form = document.getElementById('blogForm');
    if (!form) return;

    const urlParams = new URLSearchParams(window.location.search);
    const blogId = urlParams.get('blog_id');
    const type = urlParams.get('type');
    const token = localStorage.getItem('access_token');

    // Handle Developer Type Context
    if (type === 'developer') {
        const categorySelect = document.getElementById('blogCategory');
        if (categorySelect) {
            categorySelect.innerHTML = `
                <option value="Engineering">Engineering</option>
                <option value="AI/ML">AI/ML</option>
                <option value="Data">Data</option>
                <option value="Mobile">Mobile</option>
                <option value="DevOps">DevOps</option>
            `;
        }

        // Update Cancel Link
        const cancelBtn = document.querySelector('button.btn-outline');
        if (cancelBtn) {
            cancelBtn.onclick = () => window.location.href = 'developers.html';
        }

        // Update Nav Link as well
        const navCancel = document.querySelector('.nav-link');
        if (navCancel && navCancel.textContent === 'Cancel') {
            navCancel.href = 'developers.html';
        }
    }

    if (blogId) {
        // Edit Mode
        const pageTitle = document.getElementById('pageTitle');
        if (pageTitle) pageTitle.textContent = 'Edit Blog Post';

        try {
            const response = await fetch(`${API_BASE_URL}/api/blogs/${blogId}`);
            const blog = await response.json();
            document.getElementById('blogTitle').value = blog.title;
            // Ensure category exists in dropdown, else add it
            const categorySelect = document.getElementById('blogCategory');
            if (categorySelect && ![...categorySelect.options].some(o => o.value === blog.category)) {
                const opt = document.createElement('option');
                opt.value = blog.category;
                opt.textContent = blog.category;
                categorySelect.appendChild(opt);
            }
            document.getElementById('blogCategory').value = blog.category;

            document.getElementById('blogEmoji').value = blog.image_emoji || blog.emoji;
            document.getElementById('blogExcerpt').value = blog.excerpt;
            document.getElementById('blogContent').value = blog.content;
            document.getElementById('blogId').value = blogId;
            // Store existing image URL in a custom property on the file input or a hidden field
            document.getElementById('blogImageFile').dataset.existingUrl = blog.image_url || '';
        } catch (err) {
            console.error(err);
        }
    }

    form.addEventListener('submit', async (e) => {
        e.preventDefault();

        const imageFile = document.getElementById('blogImageFile').files[0];
        let image_url = null;

        if (imageFile) {
            const formData = new FormData();
            formData.append('file', imageFile);
            try {
                const uploadRes = await fetch('${API_BASE_URL}/api/upload', {
                    method: 'POST',
                    headers: { 'Authorization': `Bearer ${token}` },
                    body: formData
                });
                if (uploadRes.ok) {
                    const data = await uploadRes.json();
                    image_url = data.url;
                } else {
                    alert('Image upload failed');
                    return;
                }
            } catch (err) {
                console.error(err);
                alert('Image upload error');
                return;
            }
        }

        if (!image_url && blogId) {
            image_url = document.getElementById('blogImageFile').dataset.existingUrl || null;
        }

        const payload = {
            title: document.getElementById('blogTitle').value,
            category: document.getElementById('blogCategory').value,
            image_emoji: document.getElementById('blogEmoji').value,
            excerpt: document.getElementById('blogExcerpt').value,
            content: document.getElementById('blogContent').value,
            image_url: image_url,
            author: type === 'developer' ? "Engineering Team" : "Silo Fortune Team"
        };

        let url = `${API_BASE_URL}/api/blogs`;
        let method = 'POST';

        if (blogId) {
            url = `${API_BASE_URL}/api/blogs/${blogId}`;
            method = 'PUT';
        }

        try {
            const res = await fetch(url, {
                method: method,
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify(payload)
            });

            if (res.ok) {
                alert('Blog saved!');
                window.location.href = type === 'developer' ? 'developers.html' : 'blogs.html';
            } else {
                alert('Error saving blog');
            }
        } catch (err) {
            alert('Server error');
        }
    });
}



// Logic for blog-details.html
async function fetchBlogDetails() {
    const container = document.getElementById('blogContent');
    if (!container) return; // Not on details page

    const urlParams = new URLSearchParams(window.location.search);
    const blogId = urlParams.get('blog_id');

    if (!blogId) {
        document.getElementById('loading').textContent = 'No blog specified.';
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/api/blogs/${blogId}`);
        if (response.ok) {
            const blog = await response.json();

            // Populate
            document.getElementById('detailTitle').textContent = blog.title;

            // Clean Category
            let displayCategory = blog.category || 'General';
            if (displayCategory.startsWith('Main: ')) displayCategory = displayCategory.replace('Main: ', '');
            if (displayCategory.startsWith('Dev: ')) displayCategory = displayCategory.replace('Dev: ', '');
            document.getElementById('detailCategory').textContent = displayCategory;

            // Image/Emoji
            const color = getBlogColor(blog.category);
            let imageHtml = `
                <div class="blog-placeholder" style="background: ${color}; width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; font-size: 5rem;">
                    ${blog.image_emoji || '📰'}
                </div>
            `;

            if (blog.image_url) {
                imageHtml = `<img src="${blog.image_url}" alt="${blog.title}" style="width: 100%; height: 100%; object-fit: cover;">`;
            }

            document.getElementById('detailImageContainer').innerHTML = imageHtml;

            const date = new Date(blog.created_at).toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' });
            document.getElementById('detailDate').textContent = `📅 ${date}`;

            // Calculate read time roughly if not present (avg 200 wpm)
            const wordCount = (blog.content || '').split(/\s+/).length;
            const readTime = Math.ceil(wordCount / 200);
            document.getElementById('detailReadTime').textContent = `⏱️ ${readTime} min read`;

            document.getElementById('detailContent').textContent = blog.content;

            // Show
            document.getElementById('loading').style.display = 'none';
            container.style.display = 'block';
        } else {
            document.getElementById('loading').innerHTML = `<p style="color:red">Blog not found (Status: ${response.status})</p>`;
        }
    } catch (error) {
        document.getElementById('loading').innerHTML = `<p style="color:red">Error loading blog: ${error.message}</p>`;
    }
}

async function fetchOutlets() {
    const previewContainer = document.getElementById('outlets-preview-container');
    const fullContainer = document.getElementById('outlets-full-grid');
    const regionFilter = document.getElementById('regionFilter');

    if (!previewContainer && !fullContainer) return;

    try {
        const response = await fetch(`${API_BASE_URL}/api/outlets`);
        if (response.ok) {
            const outlets = await response.json();
            const isAdmin = !!localStorage.getItem('access_token');


            // 2. Populate Filters (Region & Search)
            if (regionFilter) {
                // Derive regions from outlets
                const regions = [...new Set(outlets.map(o => o.region))].sort();

                regionFilter.innerHTML = '<option value="">All Regions</option>';
                regions.forEach(region => {
                    regionFilter.insertAdjacentHTML('beforeend', `<option value="${region}">${region}</option>`);
                });

                // Populate Summary Badges (Full Page only)
                const summaryContainer = document.getElementById('regions-summary');
                if (summaryContainer) {
                    const header = summaryContainer.querySelector('p');
                    summaryContainer.innerHTML = '';
                    if (header) summaryContainer.appendChild(header);
                    regions.forEach(region => {
                        const badge = `<span class="blog-card-badge" style="background: var(--color-gray-100); color: var(--color-primary); border: 1px solid var(--color-gray-200); cursor: pointer;" onclick="applyRegionFilter('${region}')">${region}</span>`;
                        summaryContainer.insertAdjacentHTML('beforeend', badge);
                    });
                }

                // Unified filter listener
                const updateFilters = () => {
                    const selectedRegion = regionFilter.value.toLowerCase();
                    const searchText = (document.getElementById('outletSearch')?.value || '').toLowerCase();

                    const filtered = outlets.filter(o => {
                        const matchRegion = !selectedRegion || o.region.toLowerCase() === selectedRegion;
                        const matchSearch = !searchText ||
                            o.name.toLowerCase().includes(searchText) ||
                            o.region.toLowerCase().includes(searchText) ||
                            o.pincode.includes(searchText);
                        return matchRegion && matchSearch;
                    });

                    if (previewContainer) {
                        previewContainer.innerHTML = '';
                        filtered.forEach(outlet => {
                            const row = `
                                <tr>
                                    <td data-label="Store Name">
                                        <div style="display: flex; align-items: center; gap: 1rem;">
                                            <div style="background: var(--color-primary-light); color: white; width: 28px; height: 28px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.8rem;">🏢</div>
                                            <strong>${outlet.name}</strong>
                                        </div>
                                    </td>
                                    <td data-label="Region">
                                        <span style="background: var(--color-gray-50); padding: 4px 10px; border-radius: 15px; color: var(--color-primary); font-weight: 600;">
                                            ${outlet.region}
                                        </span>
                                    </td>
                                    <td data-label="Pincode" style="color: var(--color-gray-600); font-family: monospace;">${outlet.pincode}</td>
                                    <td data-label="Contact Number">
                                        <a href="tel:${outlet.contact}" style="color: var(--color-secondary); text-decoration: none; font-weight: 700;">📞 ${outlet.contact}</a>
                                    </td>
                                </tr>
                            `;
                            previewContainer.insertAdjacentHTML('beforeend', row);
                        });
                    }

                    if (fullContainer) {
                        renderOutletGrid(filtered);
                    }
                };

                regionFilter.addEventListener('change', updateFilters);
                document.getElementById('outletSearch')?.addEventListener('input', updateFilters);

                // Initial call to apply filters and render
                updateFilters();
            }

            // 3. Initial Render for Grid (if present) - only if no regionFilter is present to avoid double render
            if (fullContainer && !regionFilter) {
                renderOutletGrid(outlets);
            }
        }
    } catch (error) {
        console.error('Error fetching outlets:', error);
    }
}


function renderOutletGrid(outlets) {
    const fullContainer = document.getElementById('outlets-full-grid');
    if (!fullContainer) return;

    fullContainer.innerHTML = '';
    const isAdmin = !!localStorage.getItem('access_token');

    // Check if the container is a table body or a grid div
    const isTableBody = fullContainer.tagName.toLowerCase() === 'tbody';

    outlets.forEach(outlet => {
        if (isTableBody) {
            // Render as Table Row (for outlets.html and marketing preview)
            const row = `
                <tr style="transition: background 0.3s ease;">
                    <td data-label="Store Name">
                        <div style="display: flex; align-items: center; gap: 1rem;">
                            <div style="background: var(--color-primary-light); color: white; width: 32px; height: 32px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.9rem;">🏢</div>
                            <strong>${outlet.name}</strong>
                        </div>
                    </td>
                    <td data-label="Region">
                        <span style="background: var(--color-gray-50); padding: 4px 10px; border-radius: 15px; color: var(--color-primary); font-weight: 600;">
                            ${outlet.region}
                        </span>
                    </td>
                    <td data-label="Pincode" style="color: var(--color-gray-600); font-family: monospace; font-weight: 600;">${outlet.pincode}</td>
                    <td data-label="Contact Number">
                        <a href="tel:${outlet.contact}" style="background: var(--color-gray-100); color: var(--color-primary); padding: 6px 14px; border-radius: 20px; text-decoration: none; font-weight: 600; font-size: 0.95rem; display: inline-flex; align-items: center; gap: 0.5rem; transition: all 0.2s;" onmouseover="this.style.background='var(--color-primary-light)'; this.style.color='white';" onmouseout="this.style.background='var(--color-gray-100)'; this.style.color='var(--color-primary)';">
                            <span style="font-size: 1.1rem;">📞</span> ${outlet.contact}
                        </a>
                    </td>
                </tr>
            `;
            fullContainer.insertAdjacentHTML('beforeend', row);
        }
    });
}

async function deleteOutlet(id) {
    const token = localStorage.getItem('access_token');
    if (!token) {
        alert('Unauthorized. Please login.');
        return;
    }
    if (!confirm('Delete this outlet?')) return;
    try {
        const response = await fetch(`${API_BASE_URL}/api/outlets/${id}`, {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${token}` }
        });
        if (response.ok) {
            alert('Outlet deleted');
            fetchOutlets();
        }
    } catch (e) { console.error(e); }
}

// Add fetchBlogs to initialization
document.addEventListener('DOMContentLoaded', () => {
    fetchBlogs();
    fetchDeveloperBlogs(); // Added missing call
    fetchOutlets();
    fetchBlogDetails(); // For blog-details.html
    initBlogForm(); // For blog-form.html

    // Contact Form Logic
    const contactForm = document.getElementById('contactForm');
    if (contactForm) {
        contactForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const name = document.getElementById('contactName').value;
            const email = document.getElementById('contactEmail').value;
            const subject = document.getElementById('contactSubject').value;
            const message = document.getElementById('contactMessage').value;

            try {
                const response = await fetch(`${API_BASE_URL}/api/contact`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name, email, subject, message })
                });

                if (response.ok) {
                    alert('Thank you for your message, ' + name + '! We have received it and will get back to you soon.');
                    contactForm.reset();
                } else {
                    const errorData = await response.json();
                    const errorMsg = typeof errorData.detail === 'string' ? errorData.detail : JSON.stringify(errorData.detail);
                    alert('Failed to send message: ' + (errorMsg || 'Unknown error'));
                }
            } catch (err) {
                console.error('Contact form error:', err);
                alert('Network error. Please try again later.');
            }
        });
    }
    // Handle login form submission
    const loginForm = document.getElementById('loginForm');
    if (loginForm) {
        console.log("Attaching handleLogin to loginForm");
        loginForm.addEventListener('submit', handleLogin);
    }

});


// --- Public Jobs & Applications ---
async function loadPublicJobs() {
    const container = document.getElementById("public-jobs-container");
    if (!container) return;

    try {
        const response = await fetch(`${API_BASE_URL}/api/jobs`);
        if (!response.ok) {
            container.innerHTML = `<div style="grid-column: 1/-1; text-align: center; color: red;">Failed to load open positions. Please try again later.</div>`;
            return;
        }

        let jobs = await response.json();

        // Frontend Filtering
        const search = document.getElementById("publicJobSearch")?.value.toLowerCase() || "";
        const type = document.getElementById("publicJobType")?.value || "All";

        if (search) jobs = jobs.filter(j => j.title.toLowerCase().includes(search) || (j.location && j.location.toLowerCase().includes(search)));
        if (type !== "All") jobs = jobs.filter(j => j.type === type);

        if (jobs.length === 0) {
            container.innerHTML = `<div style="grid-column: 1/-1; text-align: center; padding: 3rem; color: var(--text-dim);">No open positions matching your search.</div>`;
            return;
        }

        container.innerHTML = jobs.map(job => `
            <div class="card" style="padding: 1.5rem; display: flex; flex-direction: column; height: 100%; transition: transform 0.2s, box-shadow 0.2s; cursor: default;" onmouseover="this.style.transform='translateY(-5px)'; this.style.boxShadow='var(--shadow-lg)'" onmouseout="this.style.transform='none'; this.style.boxShadow='var(--shadow-md)'">
                <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 1rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: var(--color-primary-dark);">${job.title}</h3>
                    <span style="background: rgba(16, 185, 129, 0.1); color: var(--accent-green); padding: 0.25rem 0.75rem; border-radius: 999px; font-size: 0.8rem; font-weight: 600;">${job.type}</span>
                </div>
                
                <div style="color: var(--text-dim); font-size: 0.9rem; margin-bottom: 1rem; flex: 1;">
                    <div style="margin-bottom: 0.5rem; display: flex; align-items: center; gap: 0.5rem;"><span></span> ${job.location || "Remote"}</div>
                    <div style="margin-bottom: 0.5rem; display: flex; align-items: center; gap: 0.5rem;"><span></span> ${job.salary_range || "Competitive"}</div>
                    <div style="margin-bottom: 0.5rem; display: flex; align-items: center; gap: 0.5rem;"><span></span> ${job.experience || "Any"} experience</div>
                    
                    <p style="margin-top: 1rem; line-height: 1.5; color: var(--color-gray-600); display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden;">
                        ${job.description || "Join our team and help revolutionize agriculture."}
                    </p>
                </div>
                
                <div style="margin-top: auto; padding-top: 1rem; border-top: 1px solid var(--glass-border);">
                    <a href="apply.html?job_id=${job.id}" class="btn btn-primary" style="display: block; text-align: center; text-decoration: none; padding: 0.8rem;">Apply Now &rarr;</a>
                </div>
            </div>
        `).join("");
    } catch (err) {
        console.error("Error loading public jobs:", err);
    }
}

async function submitApplication(e) {
    e.preventDefault();
    const form = e.target;
    const submitBtn = form.querySelector("button[type='submit']");

    if (submitBtn) { submitBtn.disabled = true; submitBtn.innerText = "Submitting..."; }

    const formData = new FormData(form);

    try {
        const response = await fetch(`${API_BASE_URL}/api/apply`, {
            method: "POST",
            body: formData, // Sending directly as multipart formData for the resume file
        });

        if (response.ok) {
            alert("Application submitted successfully! We will get back to you soon.");
            window.location.href = "https://careers.silofortune.com";
        } else {
            const errorText = await response.text();
            alert("Failed to submit application: " + errorText);
        }
    } catch (err) {
        console.error("Application submission error:", err);
        alert("An error occurred. Please try again later.");
    } finally {
        if (submitBtn) { submitBtn.disabled = false; submitBtn.innerText = "Submit Application"; }
    }
}

