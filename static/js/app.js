/**
 * Application Controller for Sketch2Code Web UI
 */
document.addEventListener('DOMContentLoaded', () => {
    // State
    let currentInputMode = 'upload'; // 'upload' or 'canvas'
    let currentFile = null;
    let currentSessionId = null;

    // Elements
    const tabBtns = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');
    const studioTabBtn = document.getElementById('studioTabBtn');

    const modeUploadBtn = document.getElementById('modeUploadBtn');
    const modeCanvasBtn = document.getElementById('modeCanvasBtn');
    const uploadSection = document.getElementById('uploadSection');
    const canvasSection = document.getElementById('canvasSection');

    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('fileInput');
    const uploadPreviewContainer = document.getElementById('uploadPreviewContainer');
    const uploadPreviewImg = document.getElementById('uploadPreviewImg');
    const removeUploadBtn = document.getElementById('removeUploadBtn');

    const generateBtn = document.getElementById('generateBtn');
    const loadingOverlay = document.getElementById('loadingOverlay');
    const loaderTitle = document.getElementById('loaderTitle');

    const ollamaStatusBadge = document.getElementById('ollamaStatusBadge');

    // Studio Elements
    const studioSketchImg = document.getElementById('studioSketchImg');
    const studioJsonBox = document.getElementById('studioJsonBox');
    const studioJsonCode = document.getElementById('studioJsonCode');
    const jsonRepairedBadge = document.getElementById('jsonRepairedBadge');
    const toggleJsonBtn = document.getElementById('toggleJsonBtn');

    const viewPreviewBtn = document.getElementById('viewPreviewBtn');
    const viewCodeBtn = document.getElementById('viewCodeBtn');
    const previewContainer = document.getElementById('previewContainer');
    const codeContainer = document.getElementById('codeContainer');
    const livePreviewFrame = document.getElementById('livePreviewFrame');
    const codeTextarea = document.getElementById('codeTextarea');

    const copyCodeBtn = document.getElementById('copyCodeBtn');
    const downloadHtmlBtn = document.getElementById('downloadHtmlBtn');

    const refineForm = document.getElementById('refineForm');
    const refineInstruction = document.getElementById('refineInstruction');
    const refineBtn = document.getElementById('refineBtn');
    const presetChips = document.querySelectorAll('.chip');

    const historyGrid = document.getElementById('historyGrid');
    const refreshHistoryBtn = document.getElementById('refreshHistoryBtn');

    // 1. Initialize & Check Backend Status
    checkOllamaStatus();

    async function checkOllamaStatus() {
        try {
            const res = await fetch('/api/status');
            const data = await res.json();
            
            if (data.ollama && data.ollama.status === 'online') {
                const modelCount = data.ollama.models ? data.ollama.models.length : 0;
                ollamaStatusBadge.className = 'status-badge online';
                ollamaStatusBadge.querySelector('.status-text').textContent = `Ollama Online (${modelCount} models)`;
            } else {
                ollamaStatusBadge.className = 'status-badge offline';
                ollamaStatusBadge.querySelector('.status-text').textContent = 'Ollama Server Offline';
            }
        } catch (e) {
            ollamaStatusBadge.className = 'status-badge offline';
            ollamaStatusBadge.querySelector('.status-text').textContent = 'Backend Disconnected';
        }
    }

    // 2. Tab Navigation
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            if (btn.disabled) return;
            const targetTab = btn.getAttribute('data-tab');
            
            tabBtns.forEach(b => b.classList.remove('active'));
            tabContents.forEach(c => c.classList.remove('active'));

            btn.classList.add('active');
            document.getElementById(targetTab).classList.add('active');

            if (targetTab === 'history-tab') {
                loadHistory();
            }
        });
    });

    // 3. Input Mode Switcher (Upload vs Canvas)
    modeUploadBtn.addEventListener('click', () => {
        currentInputMode = 'upload';
        modeUploadBtn.classList.add('active');
        modeCanvasBtn.classList.remove('active');
        uploadSection.classList.remove('hidden');
        canvasSection.classList.add('hidden');
    });

    modeCanvasBtn.addEventListener('click', () => {
        currentInputMode = 'canvas';
        modeCanvasBtn.classList.add('active');
        modeUploadBtn.classList.remove('active');
        canvasSection.classList.remove('hidden');
        uploadSection.classList.add('hidden');
    });

    // 4. File Dropzone & Input Handling
    dropzone.addEventListener('click', () => fileInput.click());

    ['dragenter', 'dragover'].forEach(eventName => {
        dropzone.addEventListener(eventName, (e) => {
            e.preventDefault();
            dropzone.classList.add('dragover');
        });
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropzone.addEventListener(eventName, (e) => {
            e.preventDefault();
            dropzone.classList.remove('dragover');
        });
    });

    dropzone.addEventListener('drop', (e) => {
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFileSelect(files[0]);
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileSelect(e.target.files[0]);
        }
    });

    function handleFileSelect(file) {
        if (!file.type.startsWith('image/')) {
            alert('Please select a valid image file (PNG, JPG, WEBP)');
            return;
        }

        currentFile = file;
        const reader = new FileReader();
        reader.onload = (e) => {
            uploadPreviewImg.src = e.target.result;
            dropzone.classList.add('hidden');
            uploadPreviewContainer.classList.remove('hidden');
        };
        reader.readAsDataURL(file);
    }

    removeUploadBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        currentFile = null;
        fileInput.value = '';
        uploadPreviewImg.src = '';
        uploadPreviewContainer.classList.add('hidden');
        dropzone.classList.remove('hidden');
    });

    // 5. Code Generation Request
    generateBtn.addEventListener('click', async () => {
        const formData = new FormData();
        
        if (currentInputMode === 'upload') {
            if (!currentFile) {
                alert('Please upload a sketch image first or draw on the canvas!');
                return;
            }
            formData.append('file', currentFile);
        } else {
            const canvasData = window.getCanvasBase64();
            formData.append('image_data', canvasData);
        }

        const vlmModel = document.getElementById('vlmModelSelect').value;
        const framework = document.getElementById('frameworkSelect').value;
        const enhanceContrast = document.getElementById('toggleContrast').checked;
        const sharpen = document.getElementById('toggleSharpen').checked;

        formData.append('vlm_model', vlmModel);
        formData.append('codegen_model', vlmModel);
        formData.append('framework', framework);
        formData.append('enhance_contrast', enhanceContrast);
        formData.append('sharpen', sharpen);

        showLoader('Extracting Sketch Layout...', `Running VLM vision extraction model (${vlmModel})`);

        try {
            const res = await fetch('/api/generate', {
                method: 'POST',
                body: formData
            });

            const data = await res.json();
            hideLoader();

            if (data.success) {
                renderStudioResults(data);
            } else {
                alert('Error generating code: ' + (data.detail || 'Unknown error'));
            }
        } catch (err) {
            hideLoader();
            alert('Failed to connect to backend server: ' + err.message);
        }
    });

    // Render Generation Output in Studio Workspace
    function renderStudioResults(data) {
        currentSessionId = data.session_id;

        // Display Sketch Image
        studioSketchImg.src = data.sketch_url;

        // Display JSON
        studioJsonCode.textContent = JSON.stringify(data.structured_json, null, 2);
        if (data.json_repaired) {
            jsonRepairedBadge.classList.remove('hidden');
        } else {
            jsonRepairedBadge.classList.add('hidden');
        }

        // Render HTML to Live Iframe & Textarea
        updatePreviewAndCode(data.generated_html);

        // Enable Studio Tab and Switch to it
        studioTabBtn.disabled = false;
        studioTabBtn.click();
    }

    function updatePreviewAndCode(htmlCode) {
        livePreviewFrame.srcdoc = htmlCode;
        codeTextarea.value = htmlCode;
    }

    // Toggle JSON View
    toggleJsonBtn.addEventListener('click', () => {
        studioJsonBox.classList.toggle('hidden');
    });

    // Toggle Preview / Code Views
    viewPreviewBtn.addEventListener('click', () => {
        viewPreviewBtn.classList.add('active');
        viewCodeBtn.classList.remove('active');
        previewContainer.classList.remove('hidden');
        codeContainer.classList.add('hidden');
    });

    viewCodeBtn.addEventListener('click', () => {
        viewCodeBtn.classList.add('active');
        viewPreviewBtn.classList.remove('active');
        codeContainer.classList.remove('hidden');
        previewContainer.classList.add('hidden');
    });

    // Copy Code & Export .HTML Actions
    copyCodeBtn.addEventListener('click', () => {
        const code = codeTextarea.value;
        navigator.clipboard.writeText(code).then(() => {
            const origText = copyCodeBtn.innerHTML;
            copyCodeBtn.innerHTML = '<i class="fa-solid fa-check"></i> Copied!';
            setTimeout(() => copyCodeBtn.innerHTML = origText, 2000);
        });
    });

    downloadHtmlBtn.addEventListener('click', () => {
        if (!currentSessionId) return;
        window.location.href = `/api/export/${currentSessionId}`;
    });

    // 6. Refinement Chat
    presetChips.forEach(chip => {
        chip.addEventListener('click', () => {
            const promptText = chip.getAttribute('data-prompt');
            refineInstruction.value = promptText;
        });
    });

    refineForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const instruction = refineInstruction.value.trim();
        if (!instruction || !currentSessionId) return;

        const vlmModel = document.getElementById('vlmModelSelect').value;

        showLoader('Refining UI Code...', `Applying prompt: "${instruction}"`);

        try {
            const res = await fetch('/api/refine', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: currentSessionId,
                    instruction: instruction,
                    model: vlmModel
                })
            });

            const data = await res.json();
            hideLoader();

            if (data.success) {
                updatePreviewAndCode(data.updated_html);
                refineInstruction.value = '';
            } else {
                alert('Refinement failed: ' + (data.detail || 'Unknown error'));
            }
        } catch (err) {
            hideLoader();
            alert('Refinement request failed: ' + err.message);
        }
    });

    // 7. Session History Loading
    refreshHistoryBtn.addEventListener('click', loadHistory);

    async function loadHistory() {
        historyGrid.innerHTML = '<p style="color: var(--text-muted);">Loading session history...</p>';
        try {
            const res = await fetch('/api/history');
            const data = await res.json();
            
            if (data.sessions && data.sessions.length > 0) {
                historyGrid.innerHTML = '';
                data.sessions.forEach(sess => {
                    const card = document.createElement('div');
                    card.className = 'history-card';
                    const dateStr = new Date(sess.created_at).toLocaleString();

                    card.innerHTML = `
                        <div class="history-thumb">
                            <img src="/storage/sketches/${sess.sketch_filename}" alt="Sketch">
                        </div>
                        <div class="history-info">
                            <span class="history-title">Session ${sess.id.substring(0, 8)}</span>
                            <span>Model: ${sess.vlm_model} (${sess.framework})</span>
                            <span>${dateStr}</span>
                        </div>
                    `;

                    card.addEventListener('click', () => loadSessionDetail(sess.id));
                    historyGrid.appendChild(card);
                });
            } else {
                historyGrid.innerHTML = '<p style="color: var(--text-muted);">No past sketch generations found.</p>';
            }
        } catch (e) {
            historyGrid.innerHTML = '<p style="color: var(--danger);">Failed to load history.</p>';
        }
    }

    async function loadSessionDetail(sessionId) {
        showLoader('Loading Saved Session...', `Retrieving session ${sessionId.substring(0, 8)}`);
        try {
            const res = await fetch(`/api/session/${sessionId}`);
            const data = await res.json();
            hideLoader();

            renderStudioResults({
                session_id: data.id,
                sketch_url: data.sketch_url,
                structured_json: JSON.parse(data.structured_json || '{}'),
                json_repaired: false,
                generated_html: data.generated_code,
                framework: data.framework
            });
        } catch (e) {
            hideLoader();
            alert('Failed to load session details');
        }
    }

    // Helper Loader Functions
    function showLoader(title, subtitle) {
        loaderTitle.textContent = title;
        if (subtitle) document.getElementById('loaderSubtitle').textContent = subtitle;
        loadingOverlay.classList.remove('hidden');
    }

    function hideLoader() {
        loadingOverlay.classList.add('hidden');
    }
});
