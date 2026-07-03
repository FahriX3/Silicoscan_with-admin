/* admin.js — Admin Dashboard Logic */

let currentToken = sessionStorage.getItem('admin_token');
let galleryPage = 1;
const ITEMS_PER_PAGE = 12;

// DOM Elements
const loginSection = document.getElementById('login-section');
const dashboardSection = document.getElementById('dashboard-section');
const loginForm = document.getElementById('login-form');
const loginError = document.getElementById('login-error');
const navRight = document.getElementById('nav-right');

// Init
document.addEventListener('DOMContentLoaded', () => {
    if (currentToken) {
        showDashboard();
        loadDashboardData();
    }
});

// Login Flow
loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const password = document.getElementById('password-input').value;
    const btn = document.getElementById('btn-login');
    
    btn.disabled = true;
    btn.innerHTML = 'Memproses...';
    loginError.style.display = 'none';

    try {
        const response = await fetch('/api/admin/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ password })
        });

        if (response.ok) {
            const data = await response.json();
            currentToken = data.access_token;
            sessionStorage.setItem('admin_token', currentToken);
            showDashboard();
            loadDashboardData();
        } else {
            loginError.style.display = 'block';
        }
    } catch (err) {
        loginError.textContent = 'Terjadi kesalahan jaringan.';
        loginError.style.display = 'block';
    } finally {
        btn.disabled = false;
        btn.innerHTML = 'Login <i class="fas fa-arrow-right" style="margin-left: 8px;"></i>';
    }
});

function logout() {
    sessionStorage.removeItem('admin_token');
    currentToken = null;
    document.getElementById('password-input').value = '';
    
    dashboardSection.classList.remove('active');
    loginSection.classList.add('active');
    navRight.style.display = 'none';
}

function showDashboard() {
    loginSection.classList.remove('active');
    dashboardSection.classList.add('active');
    navRight.style.display = 'block';
}

async function loadDashboardData() {
    await fetchStats();
    await fetchGallery(1);
}

// Stats
async function fetchStats() {
    try {
        const response = await fetch('/api/admin/stats', {
            headers: { 'Authorization': `Bearer ${currentToken}` }
        });
        
        if (response.status === 401) { logout(); return; }
        if (!response.ok) throw new Error('Failed to load stats');
        
        const data = await response.json();
        renderStats(data);
    } catch (err) {
        console.error(err);
    }
}

function renderStats(data) {
    // Top Cards
    document.getElementById('stat-total').textContent = data.analyses_stats.total;
    document.getElementById('stat-visits-today').textContent = data.visits_stats.today;
    
    document.getElementById('stat-alpha').childNodes[0].nodeValue = data.model_usage.alpha.count + ' ';
    document.getElementById('stat-alpha-pct').textContent = `(${data.model_usage.alpha.pct}%)`;
    
    document.getElementById('stat-beta').childNodes[0].nodeValue = data.model_usage.beta.count + ' ';
    document.getElementById('stat-beta-pct').textContent = `(${data.model_usage.beta.pct}%)`;

    // Time-based Stats (Visits)
    document.getElementById('visits-today').textContent = data.visits_stats.today;
    document.getElementById('visits-month').textContent = data.visits_stats.month;
    document.getElementById('visits-year').textContent = data.visits_stats.year;
    
    // Time-based Stats (Analyses)
    document.getElementById('analyses-today').textContent = data.analyses_stats.today;
    document.getElementById('analyses-month').textContent = data.analyses_stats.month;
    document.getElementById('analyses-year').textContent = data.analyses_stats.year;

    // Render Chart
    if (data.chart_data) {
        renderChart(data.chart_data);
    }

    // Alpha Stats
    const alpha = data.model_stats.biasa;
    if (alpha) {
        document.getElementById('alpha-total-badge').textContent = `Total: ${alpha.total}`;
        document.getElementById('alpha-normal-count').textContent = alpha.normal_count;
        document.getElementById('alpha-normal-pct').textContent = `${alpha.normal_pct}%`;
        document.getElementById('alpha-abnormal-count').textContent = alpha.total - alpha.normal_count;
        document.getElementById('alpha-abnormal-pct').textContent = `${alpha.total > 0 ? (100 - alpha.normal_pct).toFixed(1) : 0}%`;
        
        renderClassList('alpha-classes-list', alpha.classes);
    }

    // Beta Stats
    const beta = data.model_stats.full;
    if (beta) {
        document.getElementById('beta-total-badge').textContent = `Total: ${beta.total}`;
        document.getElementById('beta-normal-count').textContent = beta.normal_count;
        document.getElementById('beta-normal-pct').textContent = `${beta.normal_pct}%`;
        document.getElementById('beta-abnormal-count').textContent = beta.total - beta.normal_count;
        document.getElementById('beta-abnormal-pct').textContent = `${beta.total > 0 ? (100 - beta.normal_pct).toFixed(1) : 0}%`;
        
        renderClassList('beta-classes-list', beta.classes);
    }
}

let trendChartInstance = null;

function renderChart(chartData) {
    const ctx = document.getElementById('trendChart').getContext('2d');
    
    // Destroy previous instance if exists
    if (trendChartInstance) {
        trendChartInstance.destroy();
    }
    
    // Custom Chart Defaults for Dark Theme
    Chart.defaults.color = '#94a3b8';
    Chart.defaults.font.family = "'Inter', 'Segoe UI', Roboto, sans-serif";
    
    trendChartInstance = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: chartData.labels,
            datasets: [
                {
                    label: 'Pengunjung Web',
                    data: chartData.visits,
                    backgroundColor: 'rgba(56, 189, 248, 0.7)',
                    borderColor: 'rgb(56, 189, 248)',
                    borderWidth: 1,
                    borderRadius: 4,
                    barPercentage: 0.6,
                    categoryPercentage: 0.8
                },
                {
                    label: 'Analisis AI',
                    data: chartData.analyses,
                    backgroundColor: 'rgba(167, 139, 250, 0.7)',
                    borderColor: 'rgb(167, 139, 250)',
                    borderWidth: 1,
                    borderRadius: 4,
                    barPercentage: 0.6,
                    categoryPercentage: 0.8
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false,
            },
            plugins: {
                legend: {
                    position: 'top',
                    labels: {
                        color: '#f8fafc',
                        font: { size: 13, weight: 500 },
                        usePointStyle: true,
                        padding: 20
                    }
                },
                tooltip: {
                    backgroundColor: 'rgba(15, 23, 42, 0.9)',
                    titleColor: '#fff',
                    bodyColor: '#cbd5e1',
                    borderColor: 'rgba(255, 255, 255, 0.1)',
                    borderWidth: 1,
                    padding: 12,
                    cornerRadius: 8,
                    displayColors: true
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    grid: {
                        color: 'rgba(255, 255, 255, 0.05)',
                        drawBorder: false
                    },
                    ticks: {
                        precision: 0 // Only whole numbers
                    }
                },
                x: {
                    grid: {
                        display: false,
                        drawBorder: false
                    }
                }
            }
        }
    });
}

function renderClassList(containerId, classes) {
    const container = document.getElementById(containerId);
    container.innerHTML = '';
    
    if (!classes || classes.length === 0) {
        container.innerHTML = '<div style="color: var(--dark-muted); font-size: 14px; text-align: center; padding: 10px;">Belum ada data deteksi.</div>';
        return;
    }
    
    // Sort by count descending
    classes.sort((a, b) => b.count - a.count);
    
    classes.forEach(c => {
        const html = `
            <div class="class-stat-item">
                <div class="class-stat-header">
                    <span class="class-name">${c.label}</span>
                    <span class="class-count">${c.count} (${c.pct}%)</span>
                </div>
                <div class="progress-bar-bg">
                    <div class="progress-bar-fill" style="width: ${c.pct}%; background: var(--brand-blue);"></div>
                </div>
            </div>
        `;
        container.insertAdjacentHTML('beforeend', html);
    });
}

// Gallery
async function fetchGallery(page) {
    try {
        const response = await fetch(`/api/admin/gallery?page=${page}&limit=${ITEMS_PER_PAGE}`, {
            headers: { 'Authorization': `Bearer ${currentToken}` }
        });
        
        if (response.status === 401) { logout(); return; }
        if (!response.ok) throw new Error('Failed to load gallery');
        
        const data = await response.json();
        galleryPage = data.page;
        renderGallery(data);
    } catch (err) {
        console.error(err);
    }
}

function renderGallery(data) {
    const grid = document.getElementById('gallery-grid');
    grid.innerHTML = '';
    
    if (data.items.length === 0) {
        grid.innerHTML = '<div style="grid-column: 1/-1; text-align: center; color: var(--dark-muted); padding: 40px;">Belum ada data gambar.</div>';
    } else {
        data.items.forEach(item => {
            const date = new Date(item.timestamp).toLocaleString('id-ID', {
                year: 'numeric', month: 'short', day: 'numeric',
                hour: '2-digit', minute: '2-digit'
            });
            
            const statusClass = item.is_normal ? 'normal' : 'abnormal';
            const statusText = item.is_normal ? 'Sehat' : 'Terdeteksi Masalah';
            
            const html = `
                <div class="gallery-item" onclick="openDetail('${item.id}')">
                    <div class="gallery-img-wrap">
                        <img src="${item.thumbnail}" alt="Thumbnail" loading="lazy" onerror="this.src='/static/img/logo.png'">
                    </div>
                    <div class="gallery-info">
                        <div class="gallery-time">${date}</div>
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <span style="color: var(--white);">${item.model_type}</span>
                            <span class="gallery-status ${statusClass}">${statusText}</span>
                        </div>
                    </div>
                </div>
            `;
            grid.insertAdjacentHTML('beforeend', html);
        });
    }
    
    // Pagination
    document.getElementById('page-info').textContent = `Halaman ${data.page} dari ${data.total_pages || 1}`;
    document.getElementById('btn-prev').disabled = data.page <= 1;
    document.getElementById('btn-next').disabled = data.page >= data.total_pages;
}

document.getElementById('btn-prev').addEventListener('click', () => {
    if (galleryPage > 1) fetchGallery(galleryPage - 1);
});

document.getElementById('btn-next').addEventListener('click', () => {
    fetchGallery(galleryPage + 1);
});

// Detail Modal
async function openDetail(id) {
    try {
        const response = await fetch(`/api/admin/gallery/${id}`, {
            headers: { 'Authorization': `Bearer ${currentToken}` }
        });
        
        if (response.status === 401) { logout(); return; }
        if (!response.ok) throw new Error('Failed to load detail');
        
        const data = await response.json();
        
        // Populate modal
        const date = new Date(data.timestamp).toLocaleString('id-ID');
        document.getElementById('modal-time').textContent = date;
        document.getElementById('modal-model').textContent = data.model_type;
        
        const statusEl = document.getElementById('modal-status');
        if (data.is_normal) {
            statusEl.className = 'info-tag normal';
            statusEl.innerHTML = '<i class="fas fa-check-circle"></i> Paru Sehat';
        } else {
            statusEl.className = 'info-tag abnormal';
            statusEl.innerHTML = `<i class="fas fa-exclamation-triangle"></i> Terdeteksi Masalah (${data.num_detections} area)`;
        }
        
        document.getElementById('modal-img-raw').src = data.image_raw;
        document.getElementById('modal-img-annotated').src = data.image_annotated;
        
        const detContainer = document.getElementById('modal-detections');
        if (data.detections && data.detections.length > 0) {
            detContainer.style.display = 'block';
            detContainer.innerHTML = '<h4>Detail Deteksi:</h4>';
            data.detections.forEach(d => {
                detContainer.insertAdjacentHTML('beforeend', `
                    <div class="modal-det-item">
                        <div class="modal-det-name">${d.class_label}</div>
                        <div class="modal-det-conf">${(d.confidence * 100).toFixed(1)}%</div>
                    </div>
                `);
            });
        } else {
            detContainer.style.display = 'none';
        }
        
        document.getElementById('detail-modal').classList.add('active');
        document.body.style.overflow = 'hidden';
    } catch (err) {
        console.error(err);
        alert('Gagal memuat detail.');
    }
}

function closeModal() {
    document.getElementById('detail-modal').classList.remove('active');
    document.body.style.overflow = '';
}

// Close modal on click outside
document.getElementById('detail-modal').addEventListener('click', (e) => {
    if (e.target === document.getElementById('detail-modal')) {
        closeModal();
    }
});
