const chatForm = document.getElementById('chatForm');
const userInput = document.getElementById('userInput');
const chatDisplay = document.getElementById('chatDisplay');

// Attachment DOM elements
const attachBtn = document.getElementById('attachBtn');
const fileInput = document.getElementById('fileInput');
const previewContainer = document.getElementById('previewContainer');
const imagePreview = document.getElementById('imagePreview');
const pdfPreview = document.getElementById('pdfPreview');
const removeImgBtn = document.getElementById('removeImgBtn');

let currentFileData = null;
let currentMimeType = null;

// Initial System Message based on user's Aegis Persona
const initMessage = `
Status        : ● ACTIVE  <br>
Core Systems  : SYNCHRONIZED  <br>
Response Mode : ADAPTIVE (Red Team | Blue Team | Threat Intel) <br>
────────────────────────────────<br><br>
Aegis response engine is fully initialized and operating at optimal capacity.<br>
All analytical modules are online:<br>
• Vulnerability Assessment  <br>
• Exploitation Analysis  <br>
• Network & Traffic Inspection  <br>
• Visual OSINT (Multimodal) <br>
────────────────────────────────<br><br>
Awaiting operational input or visual data...`;

function addMessage(sender, text, isHtml=false, fileB64=null, mimeType=null) {
    const msgDiv = document.createElement('div');
    msgDiv.classList.add('message', sender);
    
    if (sender === 'user') {
        let msgHtml = `<span class="sender">user@aegis:~$</span>${text}`;
        if (fileB64) {
            if (mimeType === 'application/pdf') {
                msgHtml += `<br><div style="color:var(--secondary-text); border:1px solid #30363d; padding:5px; margin-top:5px; display:inline-block; border-radius:3px; font-size:0.85rem;">[📄 Attached: PDF Document]</div>`;
            } else {
                msgHtml += `<br><img class="message-img" src="data:${mimeType};base64,${fileB64}" />`;
            }
        }
        msgDiv.innerHTML = msgHtml;
    } else {
        const content = isHtml ? text : text.replace(/\n/g, '<br>');
        msgDiv.innerHTML = `<span class="sender">[Aegis System]</span>${content}`;
    }
    
    chatDisplay.appendChild(msgDiv);
    chatDisplay.scrollTop = chatDisplay.scrollHeight;
}

// Add the initial boot sequence
window.addEventListener('load', () => {
    setTimeout(() => {
        addMessage('aegis', initMessage, true);
    }, 500);
});

// Attachment Event Listeners
attachBtn.addEventListener('click', () => fileInput.click());

fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (!file) return;

    currentMimeType = file.type;
    const reader = new FileReader();
    reader.onload = function(event) {
        currentFileData = event.target.result.split(',')[1];
        if (currentMimeType === 'application/pdf') {
            imagePreview.style.display = 'none';
            pdfPreview.style.display = 'block';
        } else {
            pdfPreview.style.display = 'none';
            imagePreview.style.display = 'block';
            imagePreview.src = event.target.result;
        }
        previewContainer.style.display = 'flex';
        userInput.focus();
    };
    reader.readAsDataURL(file);
});

function clearAttachment() {
    currentFileData = null;
    currentMimeType = null;
    imagePreview.src = '';
    imagePreview.style.display = 'none';
    pdfPreview.style.display = 'none';
    previewContainer.style.display = 'none';
    fileInput.value = '';
}

removeImgBtn.addEventListener('click', clearAttachment);

chatForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const text = userInput.value.trim();
    if (!text && !currentFileData) return;

    // Display user message with inline image if attached
    addMessage('user', text, false, currentFileData, currentMimeType);
    userInput.value = '';

    // Cache the image payload for this query, then wipe the UI
    const payloadBuffer = {
        text: text,
        file_b64: currentFileData,
        mime_type: currentMimeType
    };
    clearAttachment();

    // Mock Aegis Response Delay to simulate analysis
    setTimeout(() => {
        respond(payloadBuffer);
    }, 800);
});

async function respond(payload) {
    if (payload.text.toLowerCase().includes('clear')) {
        chatDisplay.innerHTML = '';
        addMessage('aegis', initMessage, true);
        return;
    } 

    if (payload.text.toLowerCase().includes('vuln_app')) {
        addMessage('aegis', `[Target Sighted]<br><br>Analyzing local asset "vuln_app.py"...<br>Status: SECURE.<br>Previous OS Command Injection vulnerability mitigated via Regex validation and subprocess safe-execution.`, true);
        return;
    }

    let typingId;
    try {
        // Show typing indicator
        typingId = 'typing-' + Date.now();
        const typingDiv = document.createElement('div');
        typingDiv.classList.add('message', 'aegis');
        typingDiv.id = typingId;
        typingDiv.innerHTML = `<span class="sender">[Aegis System]</span><span style="color:var(--secondary-text)">Analyzing signature and payload vectors...</span>`;
        chatDisplay.appendChild(typingDiv);
        chatDisplay.scrollTop = chatDisplay.scrollHeight;

        // Bridge to the Python Proxy Server
        const res = await fetch('http://localhost:5000/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ 
                message: payload.text,
                file_b64: payload.file_b64,
                mime_type: payload.mime_type
            })
        });

        const data = await res.json();
        
        // Remove typing indicator
        const tDiv = document.getElementById(typingId);
        if(tDiv) tDiv.remove();
        
        // Output live response
        addMessage('aegis', data.response || "No response generated.", true);

    } catch (err) {
        const tDiv = document.getElementById(typingId);
        if(tDiv) tDiv.remove();
        addMessage('aegis', `[UPLINK FAILED] Could not reach the Aegis backend proxy on port 5000. Error: ${err.message}.`, true);
    }
}
