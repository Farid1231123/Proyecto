// ===========================================
// APP.JS v2.5 - MEJORADO Y OPTIMIZADO
// ===========================================

// --- Selectores Globales ---
const API_BASE_URL = "/api/v1";
const loginPage = document.getElementById('login-page');
const dashboardContainer = document.getElementById('dashboard-container');
const dashboardTabs = document.getElementById('dashboard-tabs');
const dashboardContent = document.getElementById('dashboard-content');
const userName = document.getElementById('user-name');
const logoutButton = document.getElementById('logout-button');
const loader = document.getElementById('loader');
const loginForm = document.getElementById('login-form');
const loginDni = document.getElementById('login-dni');
const loginPassword = document.getElementById('login-password');

// --- Estados Globales ---
const appState = {
    currentUser: null,
    currentTab: null,
    ntState: { tramite: null },
    mdState: { deudas: [], deudaSeleccionada: null }
};

// ===========================================
// FUNCIONES DE UTILIDAD MEJORADAS
// ===========================================

function showLoader(show) {
    if (loader) {
        loader.classList.toggle('hidden', !show);
    }
}

function showAlert(title, text, icon = 'info', timer = 3000) {
    return Swal.fire({
        title,
        text,
        icon,
        timer,
        timerProgressBar: true,
        showConfirmButton: false,
        toast: true,
        position: 'top-end'
    });
}

function showConfirmAlert(title, text, icon = 'question') {
    return Swal.fire({
        title,
        text,
        icon,
        showCancelButton: true,
        confirmButtonText: 'Sí',
        cancelButtonText: 'No'
    });
}

async function apiFetch(endpoint, options = {}) {
    showLoader(true);
    const token = localStorage.getItem('token');
    const headers = {
        'Accept': 'application/json',
        ...options.headers
    };
    
    if (token) {
        headers['Authorization'] = `Bearer ${token}`;
    }
    
    if (!(options.body instanceof FormData) && !(options.body instanceof URLSearchParams)) {
        headers['Content-Type'] = 'application/json';
    }

    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, { 
            ...options, 
            headers,
            signal: AbortSignal.timeout(30000) // Timeout de 30 segundos
        });
        
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            const errorMsg = errorData.detail || errorData.error || `Error ${response.status}: ${response.statusText}`;
            throw new Error(errorMsg);
        }
        
        return await response.json();
    } catch (error) {
        console.error('Error en apiFetch:', error);
        
        if (error.name === 'AbortError') {
            showAlert('Error', 'La solicitud tardó demasiado tiempo. Intente nuevamente.', 'error');
        } else {
            showAlert('Error', error.message, 'error');
        }
        
        throw error;
    } finally {
        showLoader(false);
    }
}

async function apiFetchFile(endpoint, filename) {
    showLoader(true);
    const token = localStorage.getItem('token');
    
    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
            method: 'GET',
            headers: { 
                'Authorization': `Bearer ${token}`,
                'Cache-Control': 'no-cache'
            }
        });
        
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            const errorMsg = errorData.detail || 'Error al descargar el archivo.';
            throw new Error(errorMsg);
        }
        
        const blob = await response.blob();
        
        // Verificar que el blob no esté vacío
        if (blob.size === 0) {
            throw new Error('El archivo está vacío');
        }
        
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.style.display = 'none';
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        
        // Limpiar después de la descarga
        setTimeout(() => {
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
        }, 100);
        
        showAlert('¡Descarga exitosa!', `Archivo ${filename} descargado`, 'success');
    } catch (error) {
        console.error('Error en apiFetchFile:', error);
        showAlert('Error', error.message, 'error');
        throw error;
    } finally {
        showLoader(false);
    }
}

function formatCurrency(amount) {
    if (typeof amount !== 'number') {
        amount = parseFloat(amount) || 0;
    }
    return amount.toLocaleString('es-PE', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
}

function validateDNI(dni) {
    return /^\d{8}$/.test(dni);
}

function validateEmail(email) {
    if (!email) return true; // Email opcional
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

// ===========================================
// AUTENTICACIÓN MEJORADA
// ===========================================

async function handleLogin(e) {
    e.preventDefault();
    
    const dni = loginDni.value.trim();
    const password = loginPassword.value.trim();
    
    // Validaciones del lado del cliente
    if (!dni || !password) {
        showAlert('Error', 'Por favor complete todos los campos.', 'warning');
        return;
    }
    
    if (!validateDNI(dni)) {
        showAlert('Error', 'El DNI debe tener 8 dígitos numéricos.', 'warning');
        return;
    }
    
    const formData = new URLSearchParams();
    formData.append('username', dni);
    formData.append('password', password);
    
    try {
        const data = await apiFetch('/auth/login', {
            method: 'POST',
            body: formData,
            headers: {'Content-Type': 'application/x-www-form-urlencoded'}
        });
        
        localStorage.setItem('token', data.access_token);
        localStorage.setItem('user', JSON.stringify(data.user));
        appState.currentUser = data.user;
        
        await showAlert(`¡Bienvenido, ${data.user.name.split(' ')[0]}!`, 'Has ingresado al portal municipal.', 'success', 2000);
        
        showDashboard(data.user);
    } catch (error) {
        // El error ya fue manejado en apiFetch
        console.log("Fallo de login:", error);
    }
}

function handleLogout() {
    showConfirmAlert('Cerrar Sesión', '¿Está seguro que desea cerrar sesión?', 'question')
        .then((result) => {
            if (result.isConfirmed) {
                localStorage.removeItem('token');
                localStorage.removeItem('user');
                appState.currentUser = null;
                loginPage.classList.remove('hidden');
                dashboardContainer.classList.add('hidden');
                dashboardTabs.innerHTML = '';
                dashboardContent.innerHTML = '';
                
                // Limpiar formularios
                if (loginForm) loginForm.reset();
            }
        });
}

function showDashboard(user) {
    if (!user) return;
    
    appState.currentUser = user;
    userName.textContent = user.name.split(' ')[0];
    loginPage.classList.add('hidden');
    dashboardContainer.classList.remove('hidden');
    generateTabs(user.role);
}

// ===========================================
// NAVEGACIÓN DEL DASHBOARD MEJORADA
// ===========================================

const TABS = {
    ciudadano: [
        { id: 'nuevo-tramite', icon: 'fa-file-alt', label: 'Nuevo Trámite' },
        { id: 'mis-tramites', icon: 'fa-folder-open', label: 'Mis Trámites' },
        { id: 'mis-deudas', icon: 'fa-search-dollar', label: 'Mis Deudas' },
        { id: 'asistente-ia', icon: 'fa-robot', label: 'Asistente IA' },
    ],
    admin: [
        { id: 'general', icon: 'fa-chart-line', label: 'Dashboard General' },
        { id: 'revision-tramites', icon: 'fa-check-double', label: 'Revisión de Trámites' },
        { id: 'gestion-usuarios', icon: 'fa-users', label: 'Gestión de Usuarios' },
        { id: 'metricas-ia', icon: 'fa-brain', label: 'Métricas IA' },
    ]
};

function generateTabs(role) {
    const tabsForRole = TABS[role] || TABS.ciudadano;
    dashboardTabs.innerHTML = '';
    
    tabsForRole.forEach((tab, index) => {
        const link = document.createElement('a');
        link.href = '#';
        link.id = `tab-link-${tab.id}`;
        link.className = 'dashboard-tab-link';
        link.dataset.tab = tab.id;
        link.innerHTML = `<i class="fas ${tab.icon}"></i> ${tab.label}`;
        link.addEventListener('click', (e) => {
            e.preventDefault();
            loadTabContent(tab.id, role);
        });
        dashboardTabs.appendChild(link);
        
        // Cargar la primera pestaña por defecto
        if (index === 0) {
            loadTabContent(tab.id, role);
        }
    });
}

function loadTabContent(tabId, role) {
    // Actualizar estado y UI
    appState.currentTab = tabId;
    
    document.querySelectorAll('.dashboard-tab-link').forEach(link => {
        link.classList.toggle('active', link.dataset.tab === tabId);
    });
    
    // Mostrar loading state
    dashboardContent.innerHTML = '<div class="card"><div class="flex justify-center items-center py-8"><div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div><span class="ml-3">Cargando...</span></div></div>';
    
    // Cargar contenido después de un pequeño delay para mejor UX
    setTimeout(() => {
        try {
            if (role === 'ciudadano') {
                loadCiudadanoTab(tabId);
            } else if (role === 'admin') {
                loadAdminTab(tabId);
            }
        } catch (error) {
            console.error('Error cargando pestaña:', error);
            dashboardContent.innerHTML = `
                <div class="card">
                    <div class="text-red-500 text-center py-8">
                        <i class="fas fa-exclamation-triangle text-4xl mb-4"></i>
                        <p>Error al cargar el contenido. Intente nuevamente.</p>
                    </div>
                </div>`;
        }
    }, 100);
}

function loadCiudadanoTab(tabId) {
    switch(tabId) {
        case 'nuevo-tramite':
            dashboardContent.innerHTML = RENDER.nuevoTramite();
            initNuevoTramiteListeners();
            break;
        case 'mis-tramites':
            dashboardContent.innerHTML = RENDER.misTramites();
            initMisTramitesListeners();
            break;
        case 'mis-deudas':
            dashboardContent.innerHTML = RENDER.misDeudas();
            initMisDeudasListeners();
            break;
        case 'asistente-ia':
            dashboardContent.innerHTML = RENDER.asistenteIA();
            initAsistenteIAListeners();
            break;
        default:
            dashboardContent.innerHTML = RENDER.errorTab('Pestaña no encontrada');
    }
}

function loadAdminTab(tabId) {
    switch(tabId) {
        case 'general':
            dashboardContent.innerHTML = RENDER.adminGeneral();
            initAdminGeneralListeners();
            break;
        case 'revision-tramites':
            dashboardContent.innerHTML = RENDER.adminRevisionTramitesLoading();
            loadAdminTramites();
            break;
        case 'gestion-usuarios':
            dashboardContent.innerHTML = RENDER.adminGestionUsuarios();
            initGestionUsuariosListeners();
            break;
        case 'metricas-ia':
            dashboardContent.innerHTML = RENDER.adminMetricasIA();
            initMetricasIAListeners();
            break;
        default:
            dashboardContent.innerHTML = RENDER.errorTab('Pestaña no encontrada');
    }
}

// ===========================================
// RENDERIZADO DE HTML MEJORADO
// ===========================================

const RENDER = {
    // --- Mensajes de error y estados ---
    errorTab: (message) => `
        <div class="card">
            <div class="text-red-500 text-center py-8">
                <i class="fas fa-exclamation-triangle text-4xl mb-4"></i>
                <p>${message}</p>
            </div>
        </div>`,

    loadingState: () => `
        <div class="flex justify-center items-center py-8">
            <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
            <span class="ml-3">Cargando...</span>
        </div>`,

    // --- Ciudadano ---
    nuevoTramite: () => `
        <div class="card">
            <h2 class="card-header">Iniciar Nuevo Trámite</h2>
            <div id="nt-step-1" class="mb-8">
                <h3 class="step-header">Paso 1: Seleccione el trámite</h3>
                <div class="form-group">
                    <label for="nt-tipo-tramite">Tipo de Trámite</label>
                    <select id="nt-tipo-tramite" class="form-select max-w-lg">
                        <option value="">Seleccione...</option>
                        <option value="LICENCIA_OBRA">Licencia de Obra - S/ 250.00</option>
                        <option value="LICENCIA_FUNCIONAMIENTO">Licencia de Funcionamiento - S/ 120.50</option>
                        <option value="PARTIDA_NACIMIENTO">Partida de Nacimiento - S/ 15.00</option>
                    </select>
                </div>
                <button id="nt-btn-step1" class="btn btn-primario">
                    Siguiente <i class="fas fa-arrow-right ml-2"></i>
                </button>
            </div>
            
            <div id="nt-step-2" class="mb-8 hidden">
                <h3 class="step-header">Paso 2: Adjuntar Documentos</h3>
                <form id="nt-form-upload" class="p-4 border-2 border-dashed border-gray-300 rounded-lg">
                    <label for="nt-file-upload" class="block text-sm font-medium text-gray-600 mb-2">
                        Subir archivos (PDF, JPG, PNG) - Máx. 10MB por archivo
                    </label>
                    <input type="file" id="nt-file-upload" name="files" multiple 
                           accept=".pdf,.jpg,.jpeg,.png"
                           class="w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"/>
                    <div id="nt-file-list" class="mt-3 text-sm text-gray-600"></div>
                    <div id="nt-file-errors" class="mt-2 text-sm text-red-600 hidden"></div>
                    <button type="submit" id="nt-btn-step2" class="btn btn-primario mt-4">
                        Confirmar y Ver Pago <i class="fas fa-arrow-right ml-2"></i>
                    </button>
                </form>
            </div>
            
            <div id="nt-step-3" class="mb-8 hidden">
                <h3 class="step-header">Paso 3: Realizar Pago</h3>
                <div class="bg-gray-50 p-4 rounded-lg shadow-sm max-w-lg">
                    <h4 class="text-lg font-medium text-gray-700">Resumen de Pago</h4>
                    <p class="mt-2">Trámite: <strong id="nt-resumen-tipo"></strong></p>
                    <p class="mt-1">Expediente: <strong id="nt-resumen-expediente"></strong></p>
                    <p class="mt-3 text-2xl font-bold text-gray-900">Total: S/ <span id="nt-resumen-costo">0.00</span></p>
                </div>
                <form id="nt-form-pago" class="mt-4 max-w-lg">
                    <div class="form-group">
                        <label for="nt-metodo-pago">Método de Pago</label>
                        <select id="nt-metodo-pago" class="form-select">
                            <option value="TARJETA">Tarjeta de Crédito/Débito</option>
                            <option value="YAPE">Yape</option>
                            <option value="PLIN">Plin</option>
                        </select>
                    </div>
                    <button type="submit" id="nt-btn-step3" class="btn btn-exito w-full text-lg">
                        Pagar Ahora <i class="fas fa-credit-card ml-2"></i>
                    </button>
                </form>
            </div>
        </div>`,

    misTramites: () => `
        <div class="card">
            <h2 class="card-header">Consulta de Trámites</h2>
            <form id="mt-form-consulta" class="flex flex-col sm:flex-row gap-4 mb-6">
                <input type="text" id="mt-input-expediente" placeholder="Ingrese Nro de Expediente" class="form-input flex-grow">
                <button type="submit" class="btn btn-primario">
                    <i class="fas fa-search"></i> Consultar
                </button>
            </form>
            <div id="mt-resultado"></div>
        </div>`,

    misDeudas: () => `
        <div class="card">
            <h2 class="card-header">Consulta y Pago de Deudas</h2>
            <div id="md-resultado-deudas">${RENDER.loadingState()}</div>
            <div id="md-form-pago-container" class="hidden">
                <hr class="my-6">
                <h3 class="text-xl font-semibold text-gray-800">Pagar Deuda</h3>
                <form id="md-form-pago">
                    <div class="bg-gray-50 p-4 rounded-lg shadow-sm max-w-lg mb-4">
                        <p>Deuda: <strong id="md-deuda-tipo"></strong></p>
                        <p>Periodo: <strong id="md-deuda-periodo"></strong></p>
                        <p class="mt-3 text-2xl font-bold text-gray-900">Monto: S/ <span id="md-deuda-monto">0.00</span></p>
                    </div>
                    <div class="form-group max-w-lg">
                        <label for="md-metodo-pago">Método de Pago</label>
                        <select id="md-metodo-pago" class="form-select">
                            <option value="TARJETA">Tarjeta de Crédito/Débito</option>
                            <option value="YAPE">Yape</option>
                            <option value="PLIN">Plin</option>
                        </select>
                    </div>
                    <button type="submit" id="md-btn-pagar" class="btn btn-exito text-lg">
                        Pagar Deuda <i class="fas fa-credit-card ml-2"></i>
                    </button>
                </form>
            </div>
        </div>`,

    asistenteIA: () => `
        <div class="card">
            <h2 class="card-header">Asistente Virtual (HU-028)</h2>
            <div class="chat-container">
                <div class="chat-log" id="ai-chat-log">
                    <div class="chat-message ai">
                        <div class="chat-bubble">¡Hola! Soy Muni-Asistente. ¿En qué puedo ayudarte hoy? Puedo responder preguntas sobre trámites municipales, requisitos, costos y más.</div>
                    </div>
                </div>
                <form class="chat-input-form" id="ai-chat-form">
                    <input type="text" id="ai-chat-input" placeholder="Escribe tu consulta aquí..." class="form-input" maxlength="500">
                    <button type="submit" class="btn btn-primario">
                        <i class="fas fa-paper-plane"></i>
                    </button>
                </form>
            </div>
        </div>`,

    // --- Admin ---
    adminGeneral: () => `
        <div class="card">
            <h2 class="card-header">Dashboard General</h2>
            <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div class="card">
                    <h3 class="text-lg font-semibold text-gray-700">Trámites Ingresados (Hoy)</h3>
                    <p class="text-4xl font-bold text-blue-600 mt-2" id="admin-tramites-hoy">--</p>
                </div>
                <div class="card">
                    <h3 class="text-lg font-semibold text-gray-700">Trámites Pendientes</h3>
                    <p class="text-4xl font-bold text-yellow-500 mt-2" id="admin-tramites-pendientes">--</p>
                </div>
                <div class="card">
                    <h3 class="text-lg font-semibold text-gray-700">Recaudación del Día</h3>
                    <p class="text-4xl font-bold text-green-600 mt-2" id="admin-recaudacion-hoy">--</p>
                </div>
            </div>
        </div>`,

    adminRevisionTramitesLoading: () => `
        <div class="card">
            <h2 class="card-header">Gestor de Trámites (HU-005)</h2>
            ${RENDER.loadingState()}
        </div>`,

    adminMetricasIA: () => `
        <div class="card">
            <h2 class="card-header">Métricas de IA</h2>
            <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div class="card">
                    <h3 class="text-lg font-semibold text-gray-700">Consultas del Día</h3>
                    <p class="text-4xl font-bold text-purple-600 mt-2" id="metricas-consultas-dia">--</p>
                </div>
                <div class="card">
                    <h3 class="text-lg font-semibold text-gray-700">Satisfacción Usuarios</h3>
                    <p class="text-4xl font-bold text-green-600 mt-2" id="metricas-satisfaccion">--%</p>
                </div>
            </div>
        </div>`,

    adminGestionUsuarios: () => `
        <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div class="lg:col-span-1">
                <div class="card">
                    <h2 class="card-header">Registrar Ciudadano</h2>
                    <form id="admin-create-user-form">
                        <div class="form-group">
                            <label for="admin-user-dni">DNI</label>
                            <input type="text" id="admin-user-dni" class="form-input" maxlength="8" required>
                            <div class="text-sm text-red-600 hidden" id="admin-dni-error"></div>
                        </div>
                        <div class="form-group">
                            <label for="admin-user-nombre">Nombre Completo</label>
                            <input type="text" id="admin-user-nombre" class="form-input" required>
                        </div>
                        <div class="form-group">
                            <label for="admin-user-email">Email (Opcional)</label>
                            <input type="email" id="admin-user-email" class="form-input">
                            <div class="text-sm text-red-600 hidden" id="admin-email-error"></div>
                        </div>
                        <div class="form-group">
                            <label for="admin-user-password">Contraseña Temporal</label>
                            <input type="password" id="admin-user-password" class="form-input" minlength="6" required>
                        </div>
                        <div class="form-group">
                            <label for="admin-user-role">Rol</label>
                            <select id="admin-user-role" class="form-select">
                                <option value="ciudadano">Ciudadano</option>
                                <option value="admin">Administrador</option>
                            </select>
                        </div>
                        <button type="submit" class="btn btn-primario w-full">
                            <i class="fas fa-plus-circle"></i> Registrar Usuario
                        </button>
                    </form>
                </div>
            </div>
            
            <div class="lg:col-span-2">
                <div class="card">
                    <div class="flex justify-between items-center mb-6">
                        <h2 class="card-header" style="margin-bottom: 0; border: none;">Lista de Usuarios</h2>
                        <button id="btn-export-sql" class="btn btn-exito">
                            <i class="fas fa-database"></i> Exportar a SQL
                        </button>
                    </div>
                    <div class="table-wrapper">
                        <table class="table">
                            <thead>
                                <tr>
                                    <th>DNI</th>
                                    <th>Nombre</th>
                                    <th>Email</th>
                                    <th>Rol</th>
                                    <th>Acciones</th>
                                </tr>
                            </thead>
                            <tbody id="admin-user-list-body">
                                <tr><td colspan="5">${RENDER.loadingState()}</td></tr>
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>`,

    adminRenderTablaTramites: (tramites) => {
        if (!tramites || tramites.length === 0) {
            return `
                <div class="card">
                    <h2 class="card-header">Gestor de Trámites (HU-005)</h2>
                    <p class="text-center py-8 text-gray-500">No hay trámites para revisar. ¡Buen trabajo!</p>
                </div>`;
        }
        
        const rows = tramites.map(tramite => `
            <tr>
                <td class="font-mono">${tramite.expediente}</td>
                <td>${tramite.ciudadano_nombre} (${tramite.ciudadano_dni})</td>
                <td>${tramite.tipo.replace(/_/g, ' ')}</td>
                <td>${new Date(tramite.fecha_creacion).toLocaleDateString()}</td>
                <td><span class="status-badge status-${tramite.estado}">${tramite.estado.replace(/_/g, ' ')}</span></td>
                <td>S/ ${formatCurrency(tramite.costo_total)}</td>
                <td>
                    <button class="btn btn-primario btn-revisar-tramite" data-tramite-id="${tramite.id}" style="padding: 5px 10px; font-size: 14px;">
                        <i class="fas fa-eye"></i> Revisar
                    </button>
                </td>
            </tr>`).join('');
        
        return `
            <div class="card">
                <h2 class="card-header">Gestor de Trámites (HU-005)</h2>
                <div class="mb-4 flex justify-between items-center">
                    <p class="text-gray-600">Total de trámites: <strong>${tramites.length}</strong></p>
                    <button id="btn-refresh-tramites" class="btn btn-secundario">
                        <i class="fas fa-sync-alt"></i> Actualizar
                    </button>
                </div>
                <div class="table-wrapper">
                    <table class="table">
                        <thead>
                            <tr>
                                <th>Expediente</th>
                                <th>Ciudadano (DNI)</th>
                                <th>Tipo</th>
                                <th>Fecha</th>
                                <th>Estado</th>
                                <th>Costo</th>
                                <th>Acciones</th>
                            </tr>
                        </thead>
                        <tbody>${rows}</tbody>
                    </table>
                </div>
            </div>`;
    }
};

// ===========================================
// LÓGICA: NUEVO TRÁMITE (MEJORADA)
// ===========================================

function initNuevoTramiteListeners() {
    // Paso 1: Selección de trámite
    document.getElementById('nt-btn-step1').addEventListener('click', handleStep1);
    
    // Validación de archivos
    document.getElementById('nt-file-upload').addEventListener('change', handleFileValidation);
    
    // Paso 2: Subida de documentos
    document.getElementById('nt-form-upload').addEventListener('submit', handleStep2);
    
    // Paso 3: Pago
    document.getElementById('nt-form-pago').addEventListener('submit', handleStep3);
}

async function handleStep1() {
    const tipoSelect = document.getElementById('nt-tipo-tramite');
    const tipo = tipoSelect.value;
    
    if (!tipo) {
        showAlert('Error', 'Debe seleccionar un tipo de trámite.', 'warning');
        tipoSelect.focus();
        return;
    }
    
    try {
        const user = JSON.parse(localStorage.getItem('user'));
        const tramite = await apiFetch('/tramites/', {
            method: 'POST',
            body: JSON.stringify({
                dni_ciudadano: user.dni,
                tipo: tipo
            })
        });
        
        appState.ntState.tramite = tramite;
        
        // Transición suave entre pasos
        document.getElementById('nt-step-1').classList.add('hidden');
        setTimeout(() => {
            document.getElementById('nt-step-2').classList.remove('hidden');
        }, 300);
    } catch (error) {
        console.error('Error al crear trámite:', error);
    }
}

function handleFileValidation() {
    const fileInput = document.getElementById('nt-file-upload');
    const fileListDiv = document.getElementById('nt-file-list');
    const errorDiv = document.getElementById('nt-file-errors');
    const maxSize = 10 * 1024 * 1024; // 10MB
    
    fileListDiv.innerHTML = '';
    errorDiv.classList.add('hidden');
    errorDiv.innerHTML = '';
    
    if (fileInput.files.length === 0) return;
    
    const validFiles = [];
    const invalidFiles = [];
    
    Array.from(fileInput.files).forEach(file => {
        if (file.size > maxSize) {
            invalidFiles.push(`${file.name} (tamaño excedido)`);
        } else if (!file.type.match(/(pdf|image\/(jpeg|png))/)) {
            invalidFiles.push(`${file.name} (formato no válido)`);
        } else {
            validFiles.push(file);
        }
    });
    
    if (validFiles.length > 0) {
        fileListDiv.innerHTML = `<strong>Archivos válidos (${validFiles.length}):</strong><br>${validFiles.map(f => f.name).join('<br>')}`;
    }
    
    if (invalidFiles.length > 0) {
        errorDiv.classList.remove('hidden');
        errorDiv.innerHTML = `<strong>Archivos rechazados:</strong><br>${invalidFiles.join('<br>')}`;
    }
}

async function handleStep2(e) {
    e.preventDefault();
    const fileInput = document.getElementById('nt-file-upload');
    const files = fileInput.files;
    
    if (files.length === 0) {
        showAlert('Error', 'Debe seleccionar al menos un archivo válido.', 'warning');
        return;
    }
    
    // Verificar si hay archivos inválidos
    const errorDiv = document.getElementById('nt-file-errors');
    if (!errorDiv.classList.contains('hidden')) {
        showAlert('Error', 'Corrija los archivos inválidos antes de continuar.', 'warning');
        return;
    }
    
    const formData = new FormData();
    Array.from(files).forEach(file => {
        formData.append('files', file);
    });
    
    try {
        const tramite_id = appState.ntState.tramite.id;
        const tramite = await apiFetch(`/tramites/${tramite_id}/upload-documentos`, {
            method: 'POST',
            body: formData
        });
        
        appState.ntState.tramite = tramite;
        
        // Actualizar resumen
        document.getElementById('nt-resumen-tipo').textContent = tramite.tipo.replace(/_/g, ' ');
        document.getElementById('nt-resumen-expediente').textContent = tramite.expediente;
        document.getElementById('nt-resumen-costo').textContent = formatCurrency(tramite.costo_total);
        
        // Transición al paso 3
        document.getElementById('nt-step-2').classList.add('hidden');
        setTimeout(() => {
            document.getElementById('nt-step-3').classList.remove('hidden');
        }, 300);
    } catch (error) {
        console.error('Error al subir documentos:', error);
    }
}

async function handleStep3(e) {
    e.preventDefault();
    const metodo = document.getElementById('nt-metodo-pago').value;
    const tramite_id = appState.ntState.tramite.id;
    const monto = parseFloat(appState.ntState.tramite.costo_total);
    
    try {
        const pago = await apiFetch(`/pagos/tramite/${tramite_id}`, {
            method: 'POST',
            body: JSON.stringify({
                monto: monto,
                metodo: metodo
            })
        });
        
        const swalResult = await Swal.fire({
            title: '¡Pago Exitoso!',
            html: `<p>${pago.mensaje}</p><p class="mt-2 font-bold">Nro de Expediente: ${pago.tramite_expediente}</p>`,
            icon: 'success',
            confirmButtonText: 'Cerrar',
            showDenyButton: true,
            denyButtonText: 'Descargar Comprobante (PDF)',
            showCancelButton: true,
            cancelButtonText: 'Ver Mis Trámites'
        });

        if (swalResult.isDenied) {
            await apiFetchFile(`/pagos/comprobante/${pago.id}`, `comprobante_tramite_${pago.id}.pdf`);
        } else if (swalResult.dismiss === Swal.DismissReason.cancel) {
            loadTabContent('mis-tramites', 'ciudadano');
        }

        // Resetear estado
        appState.ntState = { tramite: null };
    } catch (error) {
        console.error('Error al procesar pago:', error);
    }
}

// ===========================================
// LÓGICA: MIS TRÁMITES (MEJORADA)
// ===========================================

function initMisTramitesListeners() {
    document.getElementById('mt-form-consulta').addEventListener('submit', handleConsultaTramite);
    
    // Consultar trámites recientes al cargar
    setTimeout(() => {
        loadTramitesRecientes();
    }, 500);
}

async function handleConsultaTramite(e) {
    e.preventDefault();
    const expediente = document.getElementById('mt-input-expediente').value.trim();
    const resultadoDiv = document.getElementById('mt-resultado');
    
    if (!expediente) {
        showAlert('Error', 'Ingrese un número de expediente.', 'warning');
        return;
    }
    
    resultadoDiv.innerHTML = RENDER.loadingState();
    
    try {
        const tramite = await apiFetch(`/tramites/expediente/${expediente}`, {
            method: 'GET'
        });
        
        resultadoDiv.innerHTML = renderTramiteDetail(tramite);
    } catch (error) {
        resultadoDiv.innerHTML = `
            <div class="text-center py-8 text-red-500">
                <i class="fas fa-exclamation-circle text-4xl mb-4"></i>
                <p>No se encontró el trámite con expediente: ${expediente}</p>
            </div>`;
    }
}

function renderTramiteDetail(tramite) {
    const documentosHTML = tramite.documentos && tramite.documentos.length > 0
        ? tramite.documentos.map(doc => `
            <li class="flex items-center justify-between py-2 border-b">
                <span class="truncate flex-1">${doc.split('/').pop()}</span>
                <a href="${doc}" target="_blank" class="btn btn-secundario ml-2" style="padding: 2px 8px; font-size: 12px;">
                    <i class="fas fa-download"></i> Descargar
                </a>
            </li>
        `).join('')
        : '<li class="text-gray-500">No hay documentos adjuntos.</li>';
    
    return `
        <div class="bg-white rounded-lg border border-gray-200 overflow-hidden">
            <div class="bg-gray-50 px-4 py-3 border-b">
                <h3 class="text-lg font-semibold text-gray-800">Detalles del Trámite</h3>
            </div>
            <div class="p-4">
                <div class="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
                    <div>
                        <p><strong>Expediente:</strong> <span class="font-mono">${tramite.expediente}</span></p>
                        <p><strong>Tipo:</strong> ${tramite.tipo.replace(/_/g, ' ')}</p>
                        <p><strong>Fecha:</strong> ${new Date(tramite.fecha_creacion).toLocaleString()}</p>
                    </div>
                    <div>
                        <p><strong>Costo:</strong> S/ ${formatCurrency(tramite.costo_total)}</p>
                        <p><strong>Estado:</strong> <span class="status-badge status-${tramite.estado}">${tramite.estado.replace(/_/g, ' ')}</span></p>
                    </div>
                </div>
                
                <div class="mt-4">
                    <h4 class="font-semibold text-gray-700 mb-2">Documentos Adjuntos</h4>
                    <ul class="border rounded-lg divide-y">${documentosHTML}</ul>
                </div>
            </div>
        </div>`;
}

async function loadTramitesRecientes() {
    const user = JSON.parse(localStorage.getItem('user'));
    const resultadoDiv = document.getElementById('mt-resultado');
    
    try {
        // Esta sería una nueva endpoint para obtener trámites del usuario
        const tramites = await apiFetch(`/tramites/usuario/${user.dni}`, {
            method: 'GET'
        });
        
        if (tramites.length === 0) {
            resultadoDiv.innerHTML = `
                <div class="text-center py-8 text-gray-500">
                    <i class="fas fa-folder-open text-4xl mb-4"></i>
                    <p>No tiene trámites registrados</p>
                </div>`;
            return;
        }
        
        const tramitesHTML = tramites.slice(0, 5).map(tramite => `
            <div class="border rounded-lg p-4 mb-3 hover:bg-gray-50 cursor-pointer" onclick="document.getElementById('mt-input-expediente').value='${tramite.expediente}'; document.getElementById('mt-form-consulta').dispatchEvent(new Event('submit'));">
                <div class="flex justify-between items-start">
                    <div>
                        <p class="font-semibold">${tramite.tipo.replace(/_/g, ' ')}</p>
                        <p class="text-sm text-gray-600">Expediente: ${tramite.expediente}</p>
                    </div>
                    <span class="status-badge status-${tramite.estado}">${tramite.estado.replace(/_/g, ' ')}</span>
                </div>
                <p class="text-sm text-gray-500 mt-2">Creado: ${new Date(tramite.fecha_creacion).toLocaleDateString()}</p>
            </div>
        `).join('');
        
        resultadoDiv.innerHTML = `
            <div class="mb-6">
                <h3 class="text-lg font-semibold text-gray-700 mb-3">Trámites Recientes</h3>
                ${tramitesHTML}
            </div>`;
    } catch (error) {
        resultadoDiv.innerHTML = `
            <div class="text-center py-8 text-gray-500">
                <p>Ingrese un número de expediente para consultar</p>
            </div>`;
    }
}

// ===========================================
// LÓGICA: MIS DEUDAS (MEJORADA)
// ===========================================

function initMisDeudasListeners() {
    loadDeudas();
    
    document.getElementById('md-form-pago').addEventListener('submit', handlePagoDeuda);
}

async function loadDeudas() {
    const user = JSON.parse(localStorage.getItem('user'));
    const divResultado = document.getElementById('md-resultado-deudas');
    
    try {
        const resultado = await apiFetch('/deudas/consultar', {
            method: 'POST',
            body: JSON.stringify({ dni: user.dni })
        });
        
        appState.mdState.deudas = resultado.deudasMunicipales || [];
        
        let htmlDeudas = '<h4 class="text-lg font-semibold text-gray-700 mb-4">Deudas Municipales</h4>';
        
        if (appState.mdState.deudas.length > 0) {
            htmlDeudas += appState.mdState.deudas.map(deuda => `
                <div class="deuda-item ${deuda.esta_vencida ? 'vencida' : ''} ${deuda.estado === 'PENDIENTE' ? 'clickable' : ''}" 
                     data-deuda-id="${deuda.id}">
                    <div class="deuda-header">
                        <span class="deuda-tipo">${deuda.tipo.replace(/_/g, ' ')} (${deuda.periodo})</span>
                        <span class="deuda-total">S/ ${formatCurrency(deuda.monto_total)}</span>
                    </div>
                    <div class="deuda-detalle">
                        Monto Base: S/ ${formatCurrency(deuda.monto_base)}
                        ${deuda.esta_vencida ? `<br><span class="deuda-interes">Intereses: S/ ${formatCurrency(deuda.intereses_moratorios)}</span>` : ''}
                        <br>Vence: ${deuda.fecha_vencimiento} | Estado: ${deuda.estado}
                        ${deuda.estado === 'PENDIENTE' ? '<br><strong class="text-blue-600">(Click para Pagar)</strong>' : ''}
                    </div>
                </div>
            `).join('');
        } else {
            htmlDeudas += '<p class="text-gray-500">No se encontraron deudas municipales.</p>';
        }
        
        htmlDeudas += '<h4 class="mt-8 text-lg font-semibold text-gray-700 mb-4">Deudas Tributarias (SUNAT)</h4>';
        
        if (resultado.deudasTributarias && resultado.deudasTributarias.length > 0) {
            htmlDeudas += resultado.deudasTributarias.map(deuda => `
                <div class="sunat-item">
                    ${deuda.descripcion} (${deuda.periodo}) - <strong>S/ ${formatCurrency(deuda.monto)}</strong>
                </div>
            `).join('');
        } else {
            htmlDeudas += '<p class="text-gray-500">No se encontraron deudas tributarias.</p>';
        }
        
        htmlDeudas += `
            <hr class="my-6">
            <div class="total-general bg-blue-50 p-4 rounded-lg">
                <strong class="text-lg">Total General: S/ ${formatCurrency(resultado.totalGeneral || 0)}</strong>
            </div>`;
        
        divResultado.innerHTML = htmlDeudas;
        
        // Agregar listeners a las deudas clickeables
        divResultado.querySelectorAll('.deuda-item.clickable').forEach(item => {
            item.addEventListener('click', () => {
                const deudaId = parseInt(item.dataset.deudaId);
                const deuda = appState.mdState.deudas.find(d => d.id === deudaId);
                if (deuda) {
                    populatePagarDeudaForm(deuda);
                }
            });
        });
    } catch (error) {
        divResultado.innerHTML = `
            <div class="text-center py-8 text-red-500">
                <i class="fas fa-exclamation-circle text-4xl mb-4"></i>
                <p>No se pudieron cargar las deudas. Intente nuevamente.</p>
            </div>`;
    }
}

function populatePagarDeudaForm(deuda) {
    appState.mdState.deudaSeleccionada = deuda;
    
    document.getElementById('md-deuda-tipo').textContent = deuda.tipo.replace(/_/g, ' ');
    document.getElementById('md-deuda-periodo').textContent = deuda.periodo;
    document.getElementById('md-deuda-monto').textContent = formatCurrency(deuda.monto_total);
    
    const formContainer = document.getElementById('md-form-pago-container');
    formContainer.classList.remove('hidden');
    
    // Scroll suave hacia el formulario de pago
    formContainer.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

async function handlePagoDeuda(e) {
    e.preventDefault();
    const deuda = appState.mdState.deudaSeleccionada;
    
    if (!deuda) {
        showAlert('Error', 'No hay deuda seleccionada.', 'warning');
        return;
    }
    
    const metodo = document.getElementById('md-metodo-pago').value;
    const monto = parseFloat(deuda.monto_total);
    
    // Deshabilitar botón durante el proceso
    const btnPagar = document.getElementById('md-btn-pagar');
    btnPagar.disabled = true;
    btnPagar.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Procesando...';
    
    try {
        const pago = await apiFetch(`/pagos/deuda/${deuda.id}`, {
            method: 'POST',
            body: JSON.stringify({
                monto: monto,
                metodo: metodo
            })
        });
        
        const swalResult = await Swal.fire({
            title: '¡Pago Exitoso!',
            text: pago.mensaje,
            icon: 'success',
            confirmButtonText: 'Cerrar',
            showDenyButton: true,
            denyButtonText: 'Descargar Comprobante (PDF)'
        });

        if (swalResult.isDenied) {
            await apiFetchFile(`/pagos/comprobante/${pago.id}`, `comprobante_deuda_${pago.id}.pdf`);
        }
        
        // Resetear formulario y estado
        document.getElementById('md-form-pago-container').classList.add('hidden');
        appState.mdState.deudaSeleccionada = null;
        
        // Recargar deudas
        loadDeudas();
    } catch (error) {
        console.error('Error al procesar pago:', error);
    } finally {
        // Rehabilitar botón
        btnPagar.disabled = false;
        btnPagar.innerHTML = 'Pagar Deuda <i class="fas fa-credit-card ml-2"></i>';
    }
}

// ===========================================
// LÓGICA: ASISTENTE IA (CORREGIDA Y MEJORADA)
// ===========================================

function initAsistenteIAListeners() {
    const chatLog = document.getElementById('ai-chat-log');
    const chatForm = document.getElementById('ai-chat-form');
    const chatInput = document.getElementById('ai-chat-input');
    
    function addMessage(sender, text, isError = false) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `chat-message ${sender}`;
        
        const bubbleDiv = document.createElement('div');
        bubbleDiv.className = `chat-bubble ${isError ? 'error' : ''}`;
        bubbleDiv.innerHTML = text.replace(/\n/g, '<br>');
        
        messageDiv.appendChild(bubbleDiv);
        chatLog.appendChild(messageDiv);
        
        // Scroll automático al último mensaje
        chatLog.scrollTop = chatLog.scrollHeight;
    }

    chatForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const prompt = chatInput.value.trim();
        
        if (!prompt) return;

        // Agregar mensaje del usuario
        addMessage('user', prompt);
        chatInput.value = '';
        chatInput.disabled = true;
        
        // Mensaje de "pensando"
        const thinkingMessage = document.createElement('div');
        thinkingMessage.className = 'chat-message ai thinking';
        thinkingMessage.innerHTML = `
            <div class="chat-bubble">
                <div class="flex items-center">
                    <div class="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600 mr-2"></div>
                    Pensando...
                </div>
            </div>`;
        chatLog.appendChild(thinkingMessage);
        chatLog.scrollTop = chatLog.scrollHeight;

        try {
            const response = await apiFetch('/ai/chat', {
                method: 'POST',
                body: JSON.stringify({ prompt: prompt })
            });
            
            // Reemplazar mensaje de "pensando" con la respuesta real
            thinkingMessage.querySelector('.chat-bubble').innerHTML = response.response.replace(/\n/g, '<br>');
            thinkingMessage.classList.remove('thinking');
        } catch (error) {
            // Mostrar mensaje de error
            thinkingMessage.querySelector('.chat-bubble').innerHTML = 
                "Lo siento, no pude procesar tu solicitud en este momento. Por favor, intenta nuevamente.";
            thinkingMessage.querySelector('.chat-bubble').classList.add('error');
            thinkingMessage.classList.remove('thinking');
        } finally {
            chatInput.disabled = false;
            chatInput.focus();
        }
    });
    
    // Auto-focus en el input del chat
    chatInput.focus();
}

// ===========================================
// LÓGICA: ADMIN - GENERAL
// ===========================================

function initAdminGeneralListeners() {
    loadAdminStats();
    
    // Actualizar estadísticas cada 30 segundos
    setInterval(loadAdminStats, 30000);
}

async function loadAdminStats() {
    try {
        const stats = await apiFetch('/admin/stats', { method: 'GET' });
        
        document.getElementById('admin-tramites-hoy').textContent = stats.tramitesHoy || '0';
        document.getElementById('admin-tramites-pendientes').textContent = stats.tramitesPendientes || '0';
        document.getElementById('admin-recaudacion-hoy').textContent = formatCurrency(stats.recaudacionHoy || 0);
    } catch (error) {
        console.error('Error cargando estadísticas:', error);
        // Valores por defecto en caso de error
        document.getElementById('admin-tramites-hoy').textContent = '0';
        document.getElementById('admin-tramites-pendientes').textContent = '0';
        document.getElementById('admin-recaudacion-hoy').textContent = '0.00';
    }
}

// ===========================================
// LÓGICA: ADMIN - TRÁMITES
// ===========================================

async function loadAdminTramites() {
    try {
        const tramites = await apiFetch('/tramites/admin/all', { method: 'GET' });
        dashboardContent.innerHTML = RENDER.adminRenderTablaTramites(tramites);
        
        // Agregar listeners a los botones de revisar
        document.querySelectorAll('.btn-revisar-tramite').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const tramiteId = e.target.closest('button').dataset.tramiteId;
                revisarTramite(tramiteId);
            });
        });
        
        // Listener para el botón de actualizar
        document.getElementById('btn-refresh-tramites').addEventListener('click', () => {
            loadAdminTramites();
        });
    } catch (error) {
        dashboardContent.innerHTML = RENDER.errorTab(`Error al cargar trámites: ${error.message}`);
    }
}

async function revisarTramite(tramiteId) {
    try {
        const tramite = await apiFetch(`/tramites/${tramiteId}`, { method: 'GET' });
        
        Swal.fire({
            title: `Revisar Trámite ${tramite.expediente}`,
            html: `
                <div class="text-left">
                    <p><strong>Ciudadano:</strong> ${tramite.ciudadano_nombre} (${tramite.ciudadano_dni})</p>
                    <p><strong>Tipo:</strong> ${tramite.tipo.replace(/_/g, ' ')}</p>
                    <p><strong>Estado:</strong> ${tramite.estado.replace(/_/g, ' ')}</p>
                    <p><strong>Costo:</strong> S/ ${formatCurrency(tramite.costo_total)}</p>
                    <p><strong>Fecha:</strong> ${new Date(tramite.fecha_creacion).toLocaleString()}</p>
                    
                    <div class="mt-4">
                        <label for="swal-estado" class="block text-sm font-medium text-gray-700 mb-2">Cambiar Estado:</label>
                        <select id="swal-estado" class="w-full p-2 border border-gray-300 rounded-md">
                            <option value="PENDIENTE" ${tramite.estado === 'PENDIENTE' ? 'selected' : ''}>Pendiente</option>
                            <option value="EN_REVISION" ${tramite.estado === 'EN_REVISION' ? 'selected' : ''}>En Revisión</option>
                            <option value="APROBADO" ${tramite.estado === 'APROBADO' ? 'selected' : ''}>Aprobado</option>
                            <option value="RECHAZADO" ${tramite.estado === 'RECHAZADO' ? 'selected' : ''}>Rechazado</option>
                            <option value="FINALIZADO" ${tramite.estado === 'FINALIZADO' ? 'selected' : ''}>Finalizado</option>
                        </select>
                    </div>
                    
                    <div class="mt-3">
                        <label for="swal-observaciones" class="block text-sm font-medium text-gray-700 mb-2">Observaciones:</label>
                        <textarea id="swal-observaciones" class="w-full p-2 border border-gray-300 rounded-md" rows="3" placeholder="Ingrese observaciones..."></textarea>
                    </div>
                </div>
            `,
            showCancelButton: true,
            confirmButtonText: 'Actualizar Estado',
            cancelButtonText: 'Cancelar',
            preConfirm: () => {
                const nuevoEstado = document.getElementById('swal-estado').value;
                const observaciones = document.getElementById('swal-observaciones').value;
                
                return apiFetch(`/tramites/${tramiteId}/estado`, {
                    method: 'PUT',
                    body: JSON.stringify({
                        estado: nuevoEstado,
                        observaciones: observaciones
                    })
                });
            }
        }).then((result) => {
            if (result.isConfirmed) {
                showAlert('¡Éxito!', 'Estado del trámite actualizado correctamente.', 'success');
                loadAdminTramites(); // Recargar la tabla
            }
        });
    } catch (error) {
        showAlert('Error', 'No se pudo cargar la información del trámite.', 'error');
    }
}

// ===========================================
// LÓGICA: ADMIN - GESTIÓN DE USUARIOS (MEJORADA)
// ===========================================

function initGestionUsuariosListeners() {
    const userForm = document.getElementById('admin-create-user-form');
    const dniInput = document.getElementById('admin-user-dni');
    const emailInput = document.getElementById('admin-user-email');
    
    // Validación en tiempo real
    dniInput.addEventListener('blur', validateDNIRealTime);
    emailInput.addEventListener('blur', validateEmailRealTime);
    
    userForm.addEventListener('submit', handleCreateUser);
    
    document.getElementById('btn-export-sql').addEventListener('click', handleExportSQL);
    
    cargarListaUsuarios();
}

function validateDNIRealTime() {
    const dni = document.getElementById('admin-user-dni').value;
    const errorDiv = document.getElementById('admin-dni-error');
    
    if (!validateDNI(dni)) {
        errorDiv.textContent = 'El DNI debe tener exactamente 8 dígitos numéricos.';
        errorDiv.classList.remove('hidden');
        return false;
    } else {
        errorDiv.classList.add('hidden');
        return true;
    }
}

function validateEmailRealTime() {
    const email = document.getElementById('admin-user-email').value;
    const errorDiv = document.getElementById('admin-email-error');
    
    if (email && !validateEmail(email)) {
        errorDiv.textContent = 'Ingrese un email válido.';
        errorDiv.classList.remove('hidden');
        return false;
    } else {
        errorDiv.classList.add('hidden');
        return true;
    }
}

async function handleCreateUser(e) {
    e.preventDefault();
    
    const dni = document.getElementById('admin-user-dni').value;
    const nombre = document.getElementById('admin-user-nombre').value;
    const email = document.getElementById('admin-user-email').value;
    const password = document.getElementById('admin-user-password').value;
    const role = document.getElementById('admin-user-role').value;
    
    // Validaciones
    if (!validateDNIRealTime()) return;
    if (!validateEmailRealTime()) return;
    
    if (!dni || !nombre || !password) {
        showAlert('Error', 'DNI, Nombre y Contraseña son obligatorios.', 'warning');
        return;
    }
    
    if (password.length < 6) {
        showAlert('Error', 'La contraseña debe tener al menos 6 caracteres.', 'warning');
        return;
    }
    
    try {
        const nuevoUsuario = await apiFetch('/admin/ciudadanos', {
            method: 'POST',
            body: JSON.stringify({
                dni: dni,
                nombre: nombre,
                email: email || null,
                password: password,
                role: role
            })
        });
        
        showAlert('¡Éxito!', `Usuario ${nuevoUsuario.nombre} creado correctamente.`, 'success');
        document.getElementById('admin-create-user-form').reset();
        cargarListaUsuarios();
    } catch (error) {
        console.error('Error al crear usuario:', error);
    }
}

async function cargarListaUsuarios() {
    const userListBody = document.getElementById('admin-user-list-body');
    
    try {
        const usuarios = await apiFetch('/admin/ciudadanos', { method: 'GET' });
        
        if (usuarios.length === 0) {
            userListBody.innerHTML = '<tr><td colspan="5" class="text-center py-8 text-gray-500">No hay usuarios registrados.</td></tr>';
            return;
        }
        
        userListBody.innerHTML = usuarios.map(user => `
            <tr>
                <td class="font-mono">${user.dni}</td>
                <td>${user.nombre}</td>
                <td>${user.email || '<span class="text-gray-500">N/A</span>'}</td>
                <td>
                    <span class="status-badge status-${user.role === 'admin' ? 'admin' : 'ciudadano'}">
                        ${user.role}
                    </span>
                </td>
                <td>
                    <button class="btn btn-secundario btn-sm" onclick="resetUserPassword('${user.dni}')" title="Resetear Contraseña">
                        <i class="fas fa-key"></i>
                    </button>
                </td>
            </tr>
        `).join('');
    } catch (error) {
        userListBody.innerHTML = '<tr><td colspan="5" class="text-center py-8 text-red-500">Error al cargar usuarios.</td></tr>';
    }
}

async function resetUserPassword(dni) {
    const result = await showConfirmAlert(
        'Resetear Contraseña',
        `¿Está seguro que desea resetear la contraseña del usuario con DNI ${dni}?`,
        'warning'
    );
    
    if (result.isConfirmed) {
        try {
            const nuevaPassword = await apiFetch(`/admin/usuarios/${dni}/reset-password`, {
                method: 'POST'
            });
            
            Swal.fire({
                title: 'Contraseña Reseteada',
                html: `La nueva contraseña temporal es: <strong>${nuevaPassword.password}</strong><br><br>Comparta esta contraseña con el usuario.`,
                icon: 'success',
                confirmButtonText: 'Copiar Contraseña',
                showCancelButton: true,
                cancelButtonText: 'Cerrar'
            }).then((result) => {
                if (result.isConfirmed) {
                    navigator.clipboard.writeText(nuevaPassword.password);
                    showAlert('¡Copiado!', 'Contraseña copiada al portapapeles.', 'success');
                }
            });
        } catch (error) {
            showAlert('Error', 'No se pudo resetear la contraseña.', 'error');
        }
    }
}

async function handleExportSQL() {
    try {
        await apiFetchFile('/admin/export/ciudadanos.sql', `backup_ciudadanos_${new Date().toISOString().split('T')[0]}.sql`);
    } catch (error) {
        // El error ya fue manejado en apiFetchFile
    }
}

// ===========================================
// LÓGICA: ADMIN - MÉTRICAS IA
// ===========================================

function initMetricasIAListeners() {
    loadMetricasIA();
    
    // Actualizar métricas cada 60 segundos
    setInterval(loadMetricasIA, 60000);
}

async function loadMetricasIA() {
    try {
        const metricas = await apiFetch('/ai/metricas', { method: 'GET' });
        
        document.getElementById('metricas-consultas-dia').textContent = metricas.consultasDia || '0';
        document.getElementById('metricas-satisfaccion').textContent = `${metricas.satisfaccion || '0'}%`;
    } catch (error) {
        console.error('Error cargando métricas IA:', error);
        // Valores por defecto
        document.getElementById('metricas-consultas-dia').textContent = '0';
        document.getElementById('metricas-satisfaccion').textContent = '0%';
    }
}

// ===========================================
// INICIALIZACIÓN MEJORADA
// ===========================================

document.addEventListener('DOMContentLoaded', () => {
    console.log('🚀 Aplicación Municipal iniciada');
    
    // Verificar dependencias
    if (typeof Swal === 'undefined') {
        console.error('SweetAlert2 no está cargado');
        alert('Error: SweetAlert2 no está cargado. La aplicación puede no funcionar correctamente.');
    }
    
    // Configurar listeners del login
    if (loginForm) {
        loginForm.addEventListener('submit', handleLogin);
        
        // Auto-focus en el DNI al cargar la página
        setTimeout(() => {
            if (loginDni && !localStorage.getItem('token')) {
                loginDni.focus();
            }
        }, 100);
    }
    
    if (logoutButton) {
        logoutButton.addEventListener('click', handleLogout);
    }

    // Comprobar sesión existente
    const savedUser = localStorage.getItem('user');
    const token = localStorage.getItem('token');
    
    if (savedUser && token) {
        try {
            const user = JSON.parse(savedUser);
            console.log('Sesión activa encontrada:', user.name);
            appState.currentUser = user;
            showDashboard(user);
        } catch (e) {
            console.error('Error al parsear usuario guardado:', e);
            handleLogout();
        }
    } else {
        // Asegurarse de que solo se vea el login
        loginPage.classList.remove('hidden');
        dashboardContainer.classList.add('hidden');
    }
    
    // Manejar errores no capturados
    window.addEventListener('error', (e) => {
        console.error('Error no capturado:', e.error);
    });
    
    window.addEventListener('unhandledrejection', (e) => {
        console.error('Promesa rechazada no manejada:', e.reason);
    });
});

// ===========================================
// FUNCIONES GLOBALES PARA DESARROLLO
// ===========================================

// Solo disponible en desarrollo
if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
    window.debugApp = {
        getState: () => ({ ...appState }),
        clearStorage: () => {
            localStorage.clear();
            location.reload();
        },
        simulateError: () => {
            throw new Error('Error de prueba desde la consola');
        }
    };
    
    console.log('🔧 Herramientas de desarrollo disponibles: window.debugApp');
}