const backendUrl = (window.BACKEND_URL || "").replace(/\/$/, "");

function endpoint(path) {
    return backendUrl + path;
}

document.getElementById("videoFeed").src = endpoint("/video_feed");

async function updateDashboard() {
    try {
        const response = await fetch(endpoint("/status"));
        const data = await response.json();
        document.getElementById("prediction").textContent = data.prediction;
        document.getElementById("confidence").textContent = data.confidence;
        document.getElementById("binStatus").textContent = data.bin_status;
        document.getElementById("espStatus").textContent = data.esp32_status;
        document.getElementById("mode").textContent = data.mode;
        document.getElementById("currentMode").textContent = data.mode;
    } catch (error) {
        document.getElementById("espStatus").textContent = "BACKEND OFFLINE";
        console.log("Dashboard update failed:", error);
    }
}

async function sendCommand(command) {
    const message = document.getElementById("commandMessage");
    message.textContent = "Sending command...";
    try {
        const response = await fetch(endpoint("/api/" + command), { method: "POST" });
        const data = await response.json();
        message.textContent = data.message;
        if (data.success) updateDashboard();
    } catch (error) {
        message.textContent = "Command failed. Check connection.";
    }
}

async function changeMode(mode) {
    const message = document.getElementById("commandMessage");
    try {
        const response = await fetch(endpoint("/api/mode"), {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ mode })
        });
        const data = await response.json();
        message.textContent = data.message;
        updateDashboard();
    } catch (error) {
        message.textContent = "Mode change failed.";
    }
}

document.getElementById("autoButton").onclick = () => changeMode("AUTO");
document.getElementById("manualButton").onclick = () => changeMode("MANUAL");
document.getElementById("openButton").onclick = () => sendCommand("open");
document.getElementById("closeButton").onclick = () => sendCommand("close");
setInterval(updateDashboard, 1000);
updateDashboard();
