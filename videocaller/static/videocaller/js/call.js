// ---------- Global State ----------
let localStream;
let myClientId = null;
let peerConnections = {};
let remoteStreams = {};

const roomName = window.roomName;

// Use wss:// if on HTTPS
const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws';
const signalingUrl = `${protocol}://${window.location.host}/ws/signal/${roomName}/`;

// DOM Elements
const localVideo = document.getElementById('localVideo');
const videoGrid = document.getElementById('videoGrid');
const startBtn = document.getElementById('startCall');
const hangupBtn = document.getElementById('hangup');
const copyLinkBtn = document.getElementById('copyLinkBtn');
const shareLinkBtn = document.getElementById('shareLinkBtn');
const roomLinkInput = document.getElementById('roomLink');

// Create a div to show logs on the page (for mobile debugging)
const logDiv = document.createElement('div');
logDiv.id = 'mobileLog';
logDiv.style.cssText = 'position:fixed; bottom:10px; left:10px; background:rgba(0,0,0,0.8); color:lime; padding:10px; font-size:12px; z-index:9999; max-width:90%; max-height:150px; overflow-y:auto; border-radius:5px;';
document.body.appendChild(logDiv);

function logToPage(msg) {
    console.log(msg);
    const entry = document.createElement('div');
    entry.textContent = msg;
    logDiv.appendChild(entry);
    logDiv.scrollTop = logDiv.scrollHeight;
    // Keep last 20 messages
    while (logDiv.children.length > 20) logDiv.removeChild(logDiv.firstChild);
}

logToPage('🔄 Page loaded');

// ---------- Mobile-friendly media constraints ----------
function getMediaConstraints() {
    return {
        video: { facingMode: { ideal: 'user' }, width: { ideal: 1280 }, height: { ideal: 720 } },
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true }
    };
}

// ---------- Update Grid Layout ----------
function updateGridLayout() {
    const tiles = document.querySelectorAll('.video-tile');
    const total = tiles.length;
    if (total === 0) return;
    videoGrid.style.gridTemplateColumns = '';
    videoGrid.style.gridTemplateRows = '';

    if (total === 1) {
        videoGrid.style.gridTemplateColumns = '1fr';
        videoGrid.style.gridTemplateRows = '1fr';
    } else if (total === 2) {
        videoGrid.style.gridTemplateColumns = 'repeat(2, 1fr)';
        videoGrid.style.gridTemplateRows = '1fr';
    } else if (total <= 4) {
        videoGrid.style.gridTemplateColumns = 'repeat(2, 1fr)';
        videoGrid.style.gridTemplateRows = 'repeat(2, 1fr)';
    } else if (total <= 9) {
        videoGrid.style.gridTemplateColumns = 'repeat(3, 1fr)';
        videoGrid.style.gridTemplateRows = 'repeat(3, 1fr)';
    } else {
        const cols = 4;
        const rows = Math.ceil(total / cols);
        videoGrid.style.gridTemplateColumns = `repeat(${cols}, 1fr)`;
        videoGrid.style.gridTemplateRows = `repeat(${rows}, 1fr)`;
    }
}


// ---------- Copy buttons for PC and Mobile ----------
function setupCopyButton() {
    const pcBtn = document.getElementById('copyPcBtn');
    const mobileBtn = document.getElementById('copyMobileBtn');
    const linkInput = document.getElementById('roomLink');

    function copyLink(buttonType) {
        const url = window.location.href;
        try {
            navigator.clipboard.writeText(url).then(() => {
                const msg = buttonType === 'mobile' ? '✅ Mobile link copied!' : '✅ PC link copied!';
                alert(msg);
            }).catch(() => {
                // Fallback
                if (linkInput) {
                    linkInput.select();
                    document.execCommand('copy');
                    alert('✅ Link copied (fallback).');
                }
            });
        } catch (err) {
            if (linkInput) {
                linkInput.select();
                document.execCommand('copy');
                alert('✅ Link copied (fallback).');
            }
        }
    }

    if (pcBtn) pcBtn.addEventListener('click', () => copyLink('pc'));
    if (mobileBtn) mobileBtn.addEventListener('click', () => copyLink('mobile'));
}

function setupShareButton() {
    if (!shareLinkBtn) return;
    if (navigator.share) {
        shareLinkBtn.style.display = 'inline-block';
        shareLinkBtn.addEventListener('click', async () => {
            try {
                await navigator.share({ title: 'Video Meeting', text: 'Join my meeting', url: window.location.href });
                logToPage('✅ Shared');
            } catch (err) {
                if (err.name !== 'AbortError') logToPage('⚠️ Share failed: ' + err.message);
            }
        });
    } else {
        shareLinkBtn.style.display = 'none';
    }
}

// ---------- TURN / ICE ----------
async function getTurnServers() {
    return [{ urls: "turn:openrelay.metered.ca:80", username: "openrelayproject", credential: "openrelayproject" }];
}
async function getIceServers() {
    return { iceServers: [{ urls: 'stun:stun.l.google.com:19302' }, ...await getTurnServers()] };
}

// ---------- Peer Connection ----------
async function createPeerConnection(remoteClientId) {
    const pc = new RTCPeerConnection(await getIceServers());
    if (localStream) localStream.getTracks().forEach(t => pc.addTrack(t, localStream));
    pc.onicecandidate = (e) => { if (e.candidate) sendSignalingMessage({ type: 'ice-candidate', candidate: e.candidate }, remoteClientId); };
    pc.ontrack = (e) => {
        remoteStreams[remoteClientId] = e.streams[0];
        displayRemoteVideo(remoteClientId);
    };
    pc.onconnectionstatechange = () => {
        if (pc.connectionState === 'failed' || pc.connectionState === 'disconnected') removeRemotePeer(remoteClientId);
    };
    peerConnections[remoteClientId] = pc;
    return pc;
}

// ---------- Display Remote Video ----------
function displayRemoteVideo(clientId) {
    let tile = document.getElementById(`remote-tile-${clientId}`);
    if (!tile) {
        tile = document.createElement('div');
        tile.id = `remote-tile-${clientId}`;
        tile.className = 'video-tile';
        const video = document.createElement('video');
        video.id = `remote-${clientId}`;
        video.autoplay = true;
        video.playsinline = true;
        const nameSpan = document.createElement('div');
        nameSpan.className = 'participant-name';
        nameSpan.textContent = `Guest ${clientId.slice(0,4)}`;
        tile.appendChild(video);
        tile.appendChild(nameSpan);
        videoGrid.appendChild(tile);
    }
    const videoElem = document.getElementById(`remote-${clientId}`);
    videoElem.srcObject = remoteStreams[clientId];
    updateGridLayout();
}

function removeRemotePeer(clientId) {
    if (peerConnections[clientId]) { peerConnections[clientId].close(); delete peerConnections[clientId]; }
    delete remoteStreams[clientId];
    const tile = document.getElementById(`remote-tile-${clientId}`);
    if (tile) tile.remove();
    updateGridLayout();
}

function sendSignalingMessage(message, recipientId) {
    if (signalingSocket.readyState === WebSocket.OPEN) {
        signalingSocket.send(JSON.stringify({ to: recipientId, ...message }));
        logToPage(`📤 Sent signal to ${recipientId}`);
    } else {
        logToPage(`⚠️ Socket not open, cannot send to ${recipientId}`);
    }
}

// ---------- WebSocket ----------
const signalingSocket = new WebSocket(signalingUrl);
signalingSocket.onopen = () => { logToPage('✅ Signaling connected'); setupCopyButton(); setupShareButton(); };
signalingSocket.onclose = (e) => logToPage('❌ Signaling closed: ' + e.reason);
signalingSocket.onerror = (e) => logToPage('⚠️ Signaling error: ' + e.message);

signalingSocket.onmessage = async (event) => {
    const data = JSON.parse(event.data);
    logToPage(`📩 Received: ${data.type}`);
    if (data.type === 'init') { myClientId = data.clientId; logToPage('🆔 My ID: ' + myClientId); return; }
    if (data.type === 'users-list') {
        if (localStream) await createOffersToAll(data.users);
        else window.pendingUsers = data.users;
        return;
    }
    if (data.type === 'user-joined') { if (data.clientId !== myClientId) logToPage('👤 User joined: ' + data.clientId); return; }
    if (data.type === 'user-left') { if (data.clientId !== myClientId) removeRemotePeer(data.clientId); return; }
    if (data.type === 'signal') {
        const msg = data.message;
        const senderId = data.sender;
        if (senderId === myClientId || (data.recipient && data.recipient !== myClientId)) return;
        switch (msg.type) {
            case 'offer': await handleOffer(senderId, msg); break;
            case 'answer': await handleAnswer(senderId, msg); break;
            case 'ice-candidate': await handleIceCandidate(senderId, msg.candidate); break;
        }
    }
};

// ---------- Start Call (with audio-only fallback) ----------
async function startCall() {
    logToPage('🟢 Start Call clicked');
    try {
        const constraints = getMediaConstraints();
        logToPage('📷 Requesting media...');
        localStream = await navigator.mediaDevices.getUserMedia(constraints);
        logToPage('✅ Media obtained (video+audio)');
    } catch (err) {
        logToPage('❌ Media error: ' + err.name + ' - ' + err.message);
        if (err.name === 'NotFoundError' || err.name === 'OverconstrainedError') {
            logToPage('⚠️ No camera, trying audio only...');
            try {
                localStream = await navigator.mediaDevices.getUserMedia({ video: false, audio: true });
                logToPage('✅ Audio only');
            } catch (audioErr) {
                logToPage('❌ No microphone either: ' + audioErr.message);
                alert('❌ No microphone found. Cannot start call.');
                return;
            }
        } else {
            alert(`❌ Media error: ${err.message}`);
            return;
        }
    }

    localVideo.srcObject = localStream;
    localVideo.muted = true;
    try {
        await localVideo.play();
        logToPage('▶️ Video playing');
    } catch (e) {
        logToPage('⚠️ Play failed: ' + e.message);
    }

    if (!localStream.getVideoTracks().length) {
        localVideo.style.objectFit = 'contain';
        localVideo.style.backgroundColor = '#333';
        logToPage('ℹ️ No video track – audio only');
    }

    if (window.pendingUsers && window.pendingUsers.length) {
        logToPage('👥 Connecting to existing users...');
        await createOffersToAll(window.pendingUsers);
        window.pendingUsers = null;
    }
    updateGridLayout();
    logToPage('✅ Call started successfully');
}

async function createOffersToAll(userList) {
    for (let remoteId of userList) {
        if (remoteId === myClientId || peerConnections[remoteId]) continue;
        logToPage(`📞 Creating offer to ${remoteId}`);
        const pc = await createPeerConnection(remoteId);
        const offer = await pc.createOffer();
        await pc.setLocalDescription(offer);
        sendSignalingMessage({ type: 'offer', sdp: offer.sdp }, remoteId);
    }
}

async function handleOffer(senderId, offerMsg) {
    if (!offerMsg?.sdp) return;
    logToPage(`📩 Offer from ${senderId}`);
    if (!localStream) {
        try {
            localStream = await navigator.mediaDevices.getUserMedia(getMediaConstraints());
            localVideo.srcObject = localStream;
            await localVideo.play();
        } catch (err) { logToPage('❌ Cannot get media for offer: ' + err.message); return; }
    }
    let pc = peerConnections[senderId];
    if (!pc) pc = await createPeerConnection(senderId);
    await pc.setRemoteDescription(new RTCSessionDescription(offerMsg));
    const answer = await pc.createAnswer();
    await pc.setLocalDescription(answer);
    sendSignalingMessage({ type: 'answer', sdp: answer.sdp }, senderId);
}

async function handleAnswer(senderId, answerMsg) {
    const pc = peerConnections[senderId];
    if (pc) await pc.setRemoteDescription(new RTCSessionDescription(answerMsg));
}

async function handleIceCandidate(senderId, candidate) {
    if (!candidate || (candidate.sdpMid == null && candidate.sdpMLineIndex == null)) return;
    const pc = peerConnections[senderId];
    if (pc && pc.remoteDescription) await pc.addIceCandidate(new RTCIceCandidate(candidate));
}

// ---------- Hang Up ----------
hangupBtn.onclick = () => {
    logToPage('🔴 Hang up');
    Object.values(peerConnections).forEach(pc => pc.close());
    peerConnections = {};
    remoteStreams = {};
    document.querySelectorAll('.video-tile:not(#localTile)').forEach(tile => tile.remove());
    if (localStream) { localStream.getTracks().forEach(t => t.stop()); localStream = null; }
    localVideo.srcObject = null;
    signalingSocket.close();
    updateGridLayout();
    logDiv.innerHTML = ''; // Clear logs
};

startBtn.onclick = startCall;

window.addEventListener('resize', updateGridLayout);
document.addEventListener('DOMContentLoaded', () => {
    updateGridLayout();
    setupCopyButton();
    setupShareButton();
    logToPage('✅ DOM ready');
       const toggleBtn = document.getElementById('sidebarToggle');
    const sidebar = document.querySelector('.sidebar');
    
    if (toggleBtn && sidebar) {
        // Open/close on button click
        toggleBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            sidebar.classList.toggle('open');
        });

        // Close sidebar when clicking outside (on mobile)
        document.addEventListener('click', (e) => {
            if (window.innerWidth <= 768) {
                const isClickInside = sidebar.contains(e.target);
                const isClickOnToggle = toggleBtn.contains(e.target);
                if (!isClickInside && !isClickOnToggle) {
                    sidebar.classList.remove('open');
                }
            }
        });

        // Optional: close sidebar when a call starts
        startBtn.addEventListener('click', () => {
            if (window.innerWidth <= 768) {
                sidebar.classList.remove('open');
            }
        });
    }
});