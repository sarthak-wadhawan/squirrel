// Connects the user's existing Seer form to the same-origin Python/Devin API.
// Does not change layout, CSS, logo, or model data.
const form = document.getElementById("predictionForm");
const stockInput = document.getElementById("stockSymbol");
const selectedStock = document.getElementById("selectedStock");
const directionField = document.getElementById("predictionDirection");
const probabilityField = document.getElementById("predictionConfidence");
const submitButton = form.querySelector('button[type="submit"]');

// A small status message appears only when submitting or when something fails.
const status = document.createElement("p");
status.id = "predictionStatus";
status.setAttribute("role", "status");
status.setAttribute("aria-live", "polite");
form.insertAdjacentElement("afterend", status);

form.addEventListener("submit", async function (event) {
    event.preventDefault();
    const symbol = stockInput.value.trim().toUpperCase();
    if (submitButton.disabled) return;
    if (!/^[A-Z][A-Z0-9.-]{0,9}$/.test(symbol)) {
        status.textContent = "Enter a valid stock symbol.";
        return;
    }
    selectedStock.textContent = symbol;
    directionField.textContent = "—";
    probabilityField.textContent = "—";
    status.textContent = "Running prediction…";
    submitButton.disabled = true;

    try {
        const response = await fetch("/api/predict", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ symbol }),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Prediction unavailable.");
        if (!["UP", "DOWN"].includes(data.direction) ||
            !Number.isFinite(data.confidence) || data.confidence < 0 || data.confidence > 1) {
            throw new Error("Devin returned an invalid prediction.");
        }
        directionField.textContent = data.direction;
        probabilityField.textContent = `${(data.confidence * 100).toFixed(1)}%`;
        status.textContent = data.as_of ? `Market data as of ${new Date(data.as_of).toLocaleString()}.` : "";
    } catch (error) {
        status.textContent = error.message;
        console.error("Seer prediction error:", error);
    } finally {
        submitButton.disabled = false;
    }
});
