
const water = document.getElementById("water");
const waterLevel = document.getElementById("waterLevel");
const tankStatus = document.getElementById("tankStatus");
const pumpStatus = document.getElementById("pumpStatus");
const alertMessage = document.getElementById("alertMessage");
const autoMode = document.getElementById("autoMode");
const levelSlider = document.getElementById("levelSlider");
const pumpOn = document.getElementById("pumpOn");
const pumpOff = document.getElementById("pumpOff");

let level = 35;
let pumpRunning = false;
let autoFilling = false;

function updateDisplay() {
    water.style.height = level + "%";
    waterLevel.textContent = level + "%";
    levelSlider.value = level;
    pumpStatus.textContent = pumpRunning ? "ON" : "OFF";

    pumpOn.disabled = autoMode.checked || level >= 90;
    pumpOff.disabled = autoMode.checked || !pumpRunning;

    if (level >= 90) {
        tankStatus.textContent = "Water Level: Full";
        alertMessage.textContent = "Tank full - Pump stopped";
    } else if (level <= 20) {
        tankStatus.textContent = "Water Level: Low";
        alertMessage.textContent = "Warning: Low water level!";
    } else {
        tankStatus.textContent = "Water Level: Normal";
        alertMessage.textContent = "No active alerts";
    }
}

function applyAutomation() {
    if (level >= 90) {
        pumpRunning = false;
        autoFilling = false;
    }

    if (autoMode.checked) {
        if (level <= 20) {
            autoFilling = true;
            pumpRunning = true;
        } else if (autoFilling) {
            pumpRunning = true;
        }
    }
}

pumpOn.addEventListener("click", () => {
    if (!autoMode.checked && level < 90) {
        pumpRunning = true;
        updateDisplay();
    }
});

pumpOff.addEventListener("click", () => {
    if (!autoMode.checked) {
        pumpRunning = false;
        updateDisplay();
    }
});

autoMode.addEventListener("change", () => {
    pumpRunning = false;
    autoFilling = false;
    applyAutomation();
    updateDisplay();
});

levelSlider.addEventListener("input", () => {
    level = Number(levelSlider.value);
    applyAutomation();
    updateDisplay();
});

setInterval(() => {
    if (pumpRunning && level < 90) {
        level = Math.min(90, level + 1);
    }

    applyAutomation();
    updateDisplay();
}, 1000);

updateDisplay();
