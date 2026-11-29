const landing = document.querySelector('.landing');
const motionToggle = document.getElementById('motionToggle');

motionToggle.hidden = false;
motionToggle.addEventListener('click', () => {
    const paused = landing.dataset.animation === 'paused';
    landing.dataset.animation = paused ? 'playing' : 'paused';
    motionToggle.textContent = paused ? 'Pause animation' : 'Play animation';
});
