/**
 * VOILA - Vocal Processing Suite
 * Frontend JavaScript Application
 */

// Global state
const state = {
    mode: 'realtime',
    isRunning: false,
    effects: [],
    selectedEffect: null,
    effectTypes: [],
    presets: [],
    uploadedFile: null,
    processedFileId: null
};

// DOM Elements
const elements = {};

// Socket.IO connection
let socket;

// Initialize application
document.addEventListener('DOMContentLoaded', () => {
    initElements();
    initSocket();
    initEventListeners();
    loadDevices();
    loadEffectTypes();
    loadPresets();
});

function initElements() {
    // Tabs
    elements.tabs = document.querySelectorAll('.tab');

    // I/O Panel
    elements.ioPanel = document.getElementById('io-panel');
    elements.batchPanel = document.getElementById('batch-panel');
    elements.inputDevice = document.getElementById('input-device');
    elements.outputDevice = document.getElementById('output-device');
    elements.inputLevel = document.getElementById('input-level');
    elements.outputLevel = document.getElementById('output-level');
    elements.startBtn = document.getElementById('start-btn');
    elements.stopBtn = document.getElementById('stop-btn');

    // Batch Panel
    elements.uploadArea = document.getElementById('upload-area');
    elements.fileInput = document.getElementById('file-input');
    elements.fileName = document.getElementById('file-name');
    elements.progressContainer = document.getElementById('progress-container');
    elements.progressFill = document.getElementById('progress-fill');
    elements.progressText = document.getElementById('progress-text');
    elements.processBtn = document.getElementById('process-btn');
    elements.downloadBtn = document.getElementById('download-btn');

    // Effects
    elements.effectsChain = document.getElementById('effects-chain');
    elements.addEffectBtn = document.getElementById('add-effect-btn');
    elements.addEffectModal = document.getElementById('add-effect-modal');
    elements.effectTypes = document.getElementById('effect-types');
    elements.closeModalBtn = document.getElementById('close-modal-btn');
    elements.paramsContent = document.getElementById('params-content');

    // Presets
    elements.presetList = document.getElementById('preset-list');
    elements.presetName = document.getElementById('preset-name');
    elements.savePresetBtn = document.getElementById('save-preset-btn');

    // Status
    elements.status = document.getElementById('status');
    elements.statusDot = elements.status.querySelector('.status-dot');
    elements.statusText = elements.status.querySelector('.status-text');
}

function initSocket() {
    socket = io();

    socket.on('connect', () => {
        console.log('Connected to server');
    });

    socket.on('status', (data) => {
        state.isRunning = data.running;
        updateUI();
    });

    socket.on('levels', (data) => {
        elements.inputLevel.style.width = `${data.input}%`;
        elements.outputLevel.style.width = `${data.output}%`;
    });

    socket.on('effects_updated', (data) => {
        state.effects = data.effects;
        renderEffects();
    });
}

function initEventListeners() {
    // Tab switching
    elements.tabs.forEach(tab => {
        tab.addEventListener('click', () => switchMode(tab.dataset.mode));
    });

    // Start/Stop buttons
    elements.startBtn.addEventListener('click', startRealtime);
    elements.stopBtn.addEventListener('click', stopRealtime);

    // File upload
    elements.uploadArea.addEventListener('click', () => elements.fileInput.click());
    elements.fileInput.addEventListener('change', handleFileSelect);
    elements.uploadArea.addEventListener('dragover', handleDragOver);
    elements.uploadArea.addEventListener('dragleave', handleDragLeave);
    elements.uploadArea.addEventListener('drop', handleDrop);

    // Batch processing
    elements.processBtn.addEventListener('click', processFile);
    elements.downloadBtn.addEventListener('click', downloadFile);

    // Effects
    elements.addEffectBtn.addEventListener('click', showAddEffectModal);
    elements.closeModalBtn.addEventListener('click', hideAddEffectModal);
    elements.addEffectModal.addEventListener('click', (e) => {
        if (e.target === elements.addEffectModal) hideAddEffectModal();
    });

    // Presets
    elements.savePresetBtn.addEventListener('click', savePreset);
}

// ============== Mode Switching ==============

function switchMode(mode) {
    state.mode = mode;

    elements.tabs.forEach(tab => {
        tab.classList.toggle('active', tab.dataset.mode === mode);
    });

    elements.ioPanel.classList.toggle('hidden', mode !== 'realtime');
    elements.batchPanel.classList.toggle('hidden', mode !== 'batch');
}

// ============== Devices ==============

async function loadDevices() {
    try {
        const response = await fetch('/api/devices');
        const data = await response.json();

        if (data.success) {
            populateDeviceSelect(elements.inputDevice, data.devices.input);
            populateDeviceSelect(elements.outputDevice, data.devices.output);
        }
    } catch (error) {
        console.error('Failed to load devices:', error);
    }
}

function populateDeviceSelect(select, devices) {
    select.innerHTML = '';
    devices.forEach(device => {
        const option = document.createElement('option');
        option.value = device.index;
        option.textContent = device.name;
        select.appendChild(option);
    });
}

// ============== Real-time Processing ==============

async function startRealtime() {
    try {
        elements.startBtn.disabled = true;
        elements.statusText.textContent = 'Starting...';

        const response = await fetch('/api/realtime/start', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                input_device: parseInt(elements.inputDevice.value),
                output_device: parseInt(elements.outputDevice.value)
            })
        });

        const data = await response.json();
        if (data.success) {
            state.isRunning = true;
            updateUI();
        } else {
            elements.startBtn.disabled = false;
            elements.statusText.textContent = 'Error';
            showError(data.error || 'Failed to start audio processing');
        }
    } catch (error) {
        console.error('Failed to start:', error);
        elements.startBtn.disabled = false;
        elements.statusText.textContent = 'Error';
        showError('Failed to connect to audio server. Is the backend running?');
    }
}

async function stopRealtime() {
    try {
        const response = await fetch('/api/realtime/stop', { method: 'POST' });
        const data = await response.json();

        if (data.success) {
            state.isRunning = false;
            updateUI();
        }
    } catch (error) {
        console.error('Failed to stop:', error);
    }
}

// ============== File Processing ==============

function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) {
        state.uploadedFile = file;
        elements.fileName.textContent = file.name;
        elements.processBtn.disabled = false;
        elements.downloadBtn.classList.add('hidden');
    }
}

function handleDragOver(e) {
    e.preventDefault();
    elements.uploadArea.classList.add('dragover');
}

function handleDragLeave(e) {
    e.preventDefault();
    elements.uploadArea.classList.remove('dragover');
}

function handleDrop(e) {
    e.preventDefault();
    elements.uploadArea.classList.remove('dragover');

    const file = e.dataTransfer.files[0];
    if (file && file.type.startsWith('audio/')) {
        state.uploadedFile = file;
        elements.fileName.textContent = file.name;
        elements.processBtn.disabled = false;
        elements.downloadBtn.classList.add('hidden');
    }
}

async function processFile() {
    if (!state.uploadedFile) return;

    const formData = new FormData();
    formData.append('file', state.uploadedFile);

    elements.progressContainer.classList.remove('hidden');
    elements.progressFill.style.width = '0%';
    elements.progressText.textContent = 'Uploading...';
    elements.processBtn.disabled = true;

    try {
        // Simulate progress
        let progress = 0;
        const progressInterval = setInterval(() => {
            progress += 5;
            if (progress <= 90) {
                elements.progressFill.style.width = `${progress}%`;
            }
        }, 200);

        const response = await fetch('/api/batch/process', {
            method: 'POST',
            body: formData
        });

        clearInterval(progressInterval);
        const data = await response.json();

        if (data.success) {
            elements.progressFill.style.width = '100%';
            elements.progressText.textContent = 'Complete!';
            state.processedFileId = data.file_id;
            elements.downloadBtn.classList.remove('hidden');
        } else {
            elements.progressText.textContent = 'Error: ' + data.error;
        }
    } catch (error) {
        console.error('Processing failed:', error);
        elements.progressText.textContent = 'Processing failed';
    }

    elements.processBtn.disabled = false;
}

function downloadFile() {
    if (state.processedFileId) {
        window.location.href = `/api/batch/download/${state.processedFileId}`;
    }
}

// ============== Effects ==============

async function loadEffectTypes() {
    try {
        const response = await fetch('/api/effect-types');
        const data = await response.json();

        if (data.success) {
            state.effectTypes = data.types;
            renderEffectTypes();
        }
    } catch (error) {
        console.error('Failed to load effect types:', error);
    }
}

function renderEffectTypes() {
    elements.effectTypes.innerHTML = '';

    const descriptions = {
        volume: 'Adjust audio level',
        pitch: 'Shift pitch up or down',
        harmonizer: 'Add harmony voices',
        robot: 'Robotic voice effect',
        chorus: 'Thicken with copies',
        echo: 'Delay with feedback',
        distortion: 'Add saturation'
    };

    state.effectTypes.forEach(type => {
        const btn = document.createElement('button');
        btn.className = 'effect-type-btn';
        btn.innerHTML = `
            <span class="type-name">${type.name}</span>
            <span class="type-desc">${descriptions[type.type] || ''}</span>
        `;
        btn.addEventListener('click', () => addEffect(type.type));
        elements.effectTypes.appendChild(btn);
    });
}

async function addEffect(effectType) {
    try {
        const response = await fetch('/api/effects', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ type: effectType })
        });

        const data = await response.json();
        if (data.success) {
            await loadEffects();
            hideAddEffectModal();
        }
    } catch (error) {
        console.error('Failed to add effect:', error);
    }
}

async function loadEffects() {
    try {
        const response = await fetch('/api/effects');
        const data = await response.json();

        if (data.success) {
            state.effects = data.effects;
            renderEffects();
        }
    } catch (error) {
        console.error('Failed to load effects:', error);
    }
}

function renderEffects() {
    elements.effectsChain.innerHTML = '';

    if (state.effects.length === 0) {
        elements.effectsChain.innerHTML = `
            <div class="empty-chain">
                <p>No effects added. Click "+ Add Effect" to start.</p>
            </div>
        `;
        return;
    }

    state.effects.forEach((effect, index) => {
        if (index > 0) {
            const arrow = document.createElement('div');
            arrow.className = 'effect-arrow';
            arrow.textContent = '→';
            elements.effectsChain.appendChild(arrow);
        }

        const card = document.createElement('div');
        card.className = `effect-card ${effect.enabled ? '' : 'disabled'} ${state.selectedEffect === index ? 'selected' : ''}`;
        card.innerHTML = `
            <button class="toggle-btn">${effect.enabled ? '✓' : '○'}</button>
            <div class="effect-name">${effect.name}</div>
            <div class="effect-type">${effect.type}</div>
            <button class="remove-btn">✕</button>
        `;

        card.addEventListener('click', (e) => {
            if (!e.target.classList.contains('toggle-btn') && !e.target.classList.contains('remove-btn')) {
                selectEffect(index);
            }
        });

        card.querySelector('.toggle-btn').addEventListener('click', () => toggleEffect(index));
        card.querySelector('.remove-btn').addEventListener('click', () => removeEffect(index));

        elements.effectsChain.appendChild(card);
    });
}

function selectEffect(index) {
    state.selectedEffect = index;
    renderEffects();
    renderParams();
}

function renderParams() {
    if (state.selectedEffect === null || !state.effects[state.selectedEffect]) {
        elements.paramsContent.innerHTML = '<p class="no-selection">Select an effect to edit its parameters</p>';
        return;
    }

    const effect = state.effects[state.selectedEffect];
    elements.paramsContent.innerHTML = '';

    const paramConfigs = getParamConfig(effect.type);

    for (const [key, value] of Object.entries(effect.params)) {
        const config = paramConfigs[key] || { min: 0, max: 100, step: 1 };

        const group = document.createElement('div');
        group.className = 'param-group';
        group.innerHTML = `
            <label>${formatParamName(key)}</label>
            <div class="param-row">
                <input type="range"
                    min="${config.min}"
                    max="${config.max}"
                    step="${config.step}"
                    value="${value}"
                    data-param="${key}">
                <span class="param-value">${formatParamValue(key, value)}</span>
            </div>
        `;

        const input = group.querySelector('input');
        const valueDisplay = group.querySelector('.param-value');

        input.addEventListener('input', (e) => {
            const newValue = parseFloat(e.target.value);
            valueDisplay.textContent = formatParamValue(key, newValue);
            updateEffectParam(state.selectedEffect, key, newValue);
        });

        elements.paramsContent.appendChild(group);
    }
}

function getParamConfig(effectType) {
    const configs = {
        volume: { gain: { min: 0, max: 2, step: 0.1 } },
        pitch: {
            semitones: { min: -24, max: 24, step: 1 },
            fine: { min: -100, max: 100, step: 1 }
        },
        harmonizer: {
            voices: { min: 1, max: 4, step: 1 },
            mix: { min: 0, max: 1, step: 0.1 }
        },
        robot: {
            frequency: { min: 50, max: 500, step: 10 },
            mix: { min: 0, max: 1, step: 0.1 }
        },
        chorus: {
            rate: { min: 0.1, max: 10, step: 0.1 },
            depth: { min: 0, max: 1, step: 0.1 },
            voices: { min: 2, max: 8, step: 1 },
            mix: { min: 0, max: 1, step: 0.1 }
        },
        echo: {
            delay: { min: 10, max: 2000, step: 10 },
            feedback: { min: 0, max: 0.9, step: 0.1 },
            mix: { min: 0, max: 1, step: 0.1 }
        },
        distortion: {
            drive: { min: 0, max: 1, step: 0.1 },
            tone: { min: 0, max: 1, step: 0.1 },
            mix: { min: 0, max: 1, step: 0.1 }
        }
    };

    return configs[effectType] || {};
}

function formatParamName(name) {
    return name.charAt(0).toUpperCase() + name.slice(1).replace(/_/g, ' ');
}

function formatParamValue(name, value) {
    if (name === 'delay') return `${value}ms`;
    if (name === 'frequency') return `${value}Hz`;
    if (name === 'semitones') return value > 0 ? `+${value}` : value;
    if (name === 'fine') return `${value}¢`;
    if (['mix', 'feedback', 'depth', 'drive', 'tone', 'gain'].includes(name)) {
        return `${Math.round(value * 100)}%`;
    }
    return value;
}

async function updateEffectParam(index, param, value) {
    try {
        // Use WebSocket for real-time updates
        socket.emit('update_effect', {
            index: index,
            params: { [param]: value }
        });
    } catch (error) {
        console.error('Failed to update effect:', error);
    }
}

async function toggleEffect(index) {
    const effect = state.effects[index];
    try {
        const response = await fetch(`/api/effects/${index}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ enabled: !effect.enabled })
        });

        const data = await response.json();
        if (data.success) {
            state.effects = data.effects;
            renderEffects();
        }
    } catch (error) {
        console.error('Failed to toggle effect:', error);
    }
}

async function removeEffect(index) {
    try {
        const response = await fetch(`/api/effects/${index}`, { method: 'DELETE' });
        const data = await response.json();

        if (data.success) {
            state.effects = data.effects;
            if (state.selectedEffect === index) {
                state.selectedEffect = null;
            } else if (state.selectedEffect > index) {
                state.selectedEffect--;
            }
            renderEffects();
            renderParams();
        }
    } catch (error) {
        console.error('Failed to remove effect:', error);
    }
}

function showAddEffectModal() {
    elements.addEffectModal.classList.remove('hidden');
}

function hideAddEffectModal() {
    elements.addEffectModal.classList.add('hidden');
}

// ============== Presets ==============

async function loadPresets() {
    try {
        const response = await fetch('/api/presets');
        const data = await response.json();

        if (data.success) {
            state.presets = data.presets;
            renderPresets();
        }
    } catch (error) {
        console.error('Failed to load presets:', error);
    }
}

function renderPresets() {
    elements.presetList.innerHTML = '';

    state.presets.forEach(preset => {
        const item = document.createElement('div');
        item.className = 'preset-item';
        item.innerHTML = `
            <span class="name">${preset.name}</span>
            <button class="delete-btn">✕</button>
        `;

        item.addEventListener('click', (e) => {
            if (!e.target.classList.contains('delete-btn')) {
                loadPreset(preset.id);
            }
        });

        item.querySelector('.delete-btn').addEventListener('click', () => deletePreset(preset.id));

        elements.presetList.appendChild(item);
    });
}

async function loadPreset(presetId) {
    try {
        const response = await fetch(`/api/presets/${presetId}`, { method: 'POST' });
        const data = await response.json();

        if (data.success) {
            state.effects = data.effects;
            state.selectedEffect = null;
            renderEffects();
            renderParams();
        }
    } catch (error) {
        console.error('Failed to load preset:', error);
    }
}

async function savePreset() {
    const name = elements.presetName.value.trim();
    if (!name) {
        alert('Please enter a preset name');
        return;
    }

    try {
        const response = await fetch('/api/presets', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name: name })
        });

        const data = await response.json();
        if (data.success) {
            elements.presetName.value = '';
            loadPresets();
        }
    } catch (error) {
        console.error('Failed to save preset:', error);
    }
}

async function deletePreset(presetId) {
    try {
        const response = await fetch(`/api/presets/${presetId}`, { method: 'DELETE' });
        const data = await response.json();

        if (data.success) {
            loadPresets();
        }
    } catch (error) {
        console.error('Failed to delete preset:', error);
    }
}

// ============== UI Updates ==============

function updateUI() {
    elements.startBtn.disabled = state.isRunning;
    elements.stopBtn.disabled = !state.isRunning;

    elements.statusDot.classList.toggle('running', state.isRunning);
    elements.statusText.textContent = state.isRunning ? 'Running' : 'Ready';
}

// ============== Error Notifications ==============

function showError(message) {
    // Remove any existing error notification
    const existing = document.querySelector('.error-notification');
    if (existing) existing.remove();

    const notification = document.createElement('div');
    notification.className = 'error-notification';
    notification.innerHTML = `
        <div class="error-icon">⚠</div>
        <div class="error-message">${message}</div>
        <button class="error-close">✕</button>
    `;

    notification.querySelector('.error-close').addEventListener('click', () => {
        notification.classList.add('hiding');
        setTimeout(() => notification.remove(), 300);
    });

    document.body.appendChild(notification);

    // Auto-hide after 10 seconds
    setTimeout(() => {
        if (notification.parentNode) {
            notification.classList.add('hiding');
            setTimeout(() => notification.remove(), 300);
        }
    }, 10000);
}
