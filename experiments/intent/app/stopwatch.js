"use strict";

const stopwatch = document.querySelector(".stopwatch");
const dial = document.querySelector(".dial");
const status = document.querySelector("#status");
const minutes = document.querySelector("#minutes");
const seconds = document.querySelector("#seconds");
const hundredths = document.querySelector("#hundredths");
const spokenTime = document.querySelector("#spoken-time");
const toggle = document.querySelector("#toggle");
const reset = document.querySelector("#reset");

const millisecondsPerHundredth = 10;
const hundredthsPerSecond = 100;
const hundredthsPerMinute = 60 * hundredthsPerSecond;

let state = "ready";
let accumulatedMilliseconds = 0;
let startTime = 0;
let frameId = 0;
let displayedHundredths = 0;

function render(elapsedMilliseconds) {
  const elapsedHundredths = Math.floor(elapsedMilliseconds / millisecondsPerHundredth);
  if (elapsedHundredths === displayedHundredths) {
    return;
  }

  displayedHundredths = elapsedHundredths;
  const elapsedMinutes = Math.floor(elapsedHundredths / hundredthsPerMinute);
  const currentMinute = elapsedHundredths % hundredthsPerMinute;
  const elapsedSeconds = Math.floor(currentMinute / hundredthsPerSecond);
  const elapsedFraction = currentMinute % hundredthsPerSecond;

  minutes.textContent = String(elapsedMinutes).padStart(2, "0");
  seconds.textContent = String(elapsedSeconds).padStart(2, "0");
  hundredths.textContent = String(elapsedFraction).padStart(2, "0");
  spokenTime.textContent =
    elapsedMinutes + " minutes, " + elapsedSeconds + " seconds, " +
    elapsedFraction + " hundredths";
  dial.style.setProperty("--progress", currentMinute / hundredthsPerMinute + "turn");
}

function tick() {
  render(accumulatedMilliseconds + (performance.now() - startTime));
  frameId = requestAnimationFrame(tick);
}

function setState(nextState, statusText, buttonText) {
  state = nextState;
  stopwatch.dataset.state = nextState;
  status.textContent = statusText;
  toggle.textContent = buttonText;
  reset.disabled = nextState === "ready";
}

toggle.addEventListener("click", () => {
  const now = performance.now();

  if (state === "running") {
    accumulatedMilliseconds += now - startTime;
    cancelAnimationFrame(frameId);
    render(accumulatedMilliseconds);
    setState("stopped", "Stopped", "Resume");
    return;
  }

  startTime = now;
  setState("running", "Running", "Stop");
  frameId = requestAnimationFrame(tick);
});

reset.addEventListener("click", () => {
  cancelAnimationFrame(frameId);
  accumulatedMilliseconds = 0;
  render(0);
  toggle.focus();
  setState("ready", "Ready", "Start");
});
