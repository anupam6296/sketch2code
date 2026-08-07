/**
 * Interactive HTML5 Drawing Canvas Module for Sketch2Code
 */
(function() {
    const canvas = document.getElementById('sketchCanvas');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    
    // Tools State
    let isDrawing = false;
    let currentTool = 'pencil'; // 'pencil', 'eraser', 'rect'
    let brushSize = 4;
    let brushColor = '#000000';
    let startX = 0, startY = 0;
    let snapshot = null;

    // Undo Stack
    const historyStack = [];
    const MAX_HISTORY = 20;

    // Initialize Canvas Surface
    function initCanvas() {
        ctx.fillStyle = '#ffffff';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        saveState();
    }

    function saveState() {
        if (historyStack.length >= MAX_HISTORY) {
            historyStack.shift();
        }
        historyStack.push(ctx.getImageData(0, 0, canvas.width, canvas.height));
    }

    function undo() {
        if (historyStack.length > 1) {
            historyStack.pop(); // Remove current state
            const previousState = historyStack[historyStack.length - 1];
            ctx.putImageData(previousState, 0, 0);
        }
    }

    function clearCanvas() {
        ctx.fillStyle = '#ffffff';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        saveState();
    }

    // Get Mouse / Touch Coordinates relative to canvas
    function getCoords(e) {
        const rect = canvas.getBoundingClientRect();
        const scaleX = canvas.width / rect.width;
        const scaleY = canvas.height / rect.height;

        let clientX = e.clientX;
        let clientY = e.clientY;

        if (e.touches && e.touches.length > 0) {
            clientX = e.touches[0].clientX;
            clientY = e.touches[0].clientY;
        }

        return {
            x: (clientX - rect.left) * scaleX,
            y: (clientY - rect.top) * scaleY
        };
    }

    // Mouse / Touch Event Handlers
    function startDraw(e) {
        isDrawing = true;
        const coords = getCoords(e);
        startX = coords.x;
        startY = coords.y;

        ctx.beginPath();
        ctx.moveTo(startX, startY);
        
        // Take canvas snapshot for shape preview
        snapshot = ctx.getImageData(0, 0, canvas.width, canvas.height);
    }

    function draw(e) {
        if (!isDrawing) return;
        e.preventDefault();
        
        const coords = getCoords(e);

        if (currentTool === 'pencil' || currentTool === 'eraser') {
            ctx.lineWidth = brushSize;
            ctx.lineCap = 'round';
            ctx.lineJoin = 'round';
            ctx.strokeStyle = currentTool === 'eraser' ? '#ffffff' : brushColor;
            
            ctx.lineTo(coords.x, coords.y);
            ctx.stroke();
        } else if (currentTool === 'rect') {
            // Restore snapshot to redraw rect dynamically
            ctx.putImageData(snapshot, 0, 0);
            ctx.lineWidth = brushSize;
            ctx.strokeStyle = brushColor;
            ctx.strokeRect(startX, startY, coords.x - startX, coords.y - startY);
        }
    }

    function stopDraw() {
        if (isDrawing) {
            isDrawing = false;
            ctx.closePath();
            saveState();
        }
    }

    // Bind Event Listeners
    canvas.addEventListener('mousedown', startDraw);
    canvas.addEventListener('mousemove', draw);
    canvas.addEventListener('mouseup', stopDraw);
    canvas.addEventListener('mouseleave', stopDraw);

    canvas.addEventListener('touchstart', startDraw);
    canvas.addEventListener('touchmove', draw);
    canvas.addEventListener('touchend', stopDraw);

    // Controls Binding
    const sizeInput = document.getElementById('brushSize');
    const sizeVal = document.getElementById('brushSizeVal');
    const colorInput = document.getElementById('brushColor');

    if (sizeInput) {
        sizeInput.addEventListener('input', (e) => {
            brushSize = e.target.value;
            if (sizeVal) sizeVal.textContent = brushSize + 'px';
        });
    }

    if (colorInput) {
        colorInput.addEventListener('input', (e) => {
            brushColor = e.target.value;
        });
    }

    // Tool Buttons
    const btnPencil = document.getElementById('toolPencil');
    const btnEraser = document.getElementById('toolEraser');
    const btnRect = document.getElementById('toolRect');

    function setTool(toolName, activeBtn) {
        currentTool = toolName;
        [btnPencil, btnEraser, btnRect].forEach(btn => btn && btn.classList.remove('active'));
        if (activeBtn) activeBtn.classList.add('active');
    }

    if (btnPencil) btnPencil.addEventListener('click', () => setTool('pencil', btnPencil));
    if (btnEraser) btnEraser.addEventListener('click', () => setTool('eraser', btnEraser));
    if (btnRect) btnRect.addEventListener('click', () => setTool('rect', btnRect));

    const btnUndo = document.getElementById('canvasUndo');
    const btnClear = document.getElementById('canvasClear');

    if (btnUndo) btnUndo.addEventListener('click', undo);
    if (btnClear) btnClear.addEventListener('click', clearCanvas);

    // Export Canvas Image Data URL
    window.getCanvasBase64 = function() {
        return canvas.toDataURL('image/png');
    };

    // Initialize canvas on load
    initCanvas();
})();
