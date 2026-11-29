/* One continuous camera path. Scrolling backward reverses the same path. */
(() => {
    const story = document.getElementById('story');
    const stage = document.getElementById('storyStage');
    const image = document.getElementById('sceneImage');
    const copies = [...stage.querySelectorAll('[data-scene]')];
    const annotation = document.getElementById('annotation');
    const line = document.getElementById('annotationPath');
    const dot = document.getElementById('annotationDot');
    const W = 553, H = 299;
    const clamp = n => Math.max(0, Math.min(1, n));
    const smooth = n => { n = clamp(n); return n * n * (3 - 2 * n); };
    const mix = (a, b, t) => a + (b - a) * t;
    const fade = (p, start, end) => smooth((p - start) / (end - start));
    let scheduled = false;

    function render() {
        scheduled = false;
        const w = stage.clientWidth, h = stage.clientHeight;
        if (!w || !h) return;
        const distance = Math.max(1, story.offsetHeight - h);
        const p = clamp((stage.getBoundingClientRect().top - story.getBoundingClientRect().top) / distance);
        const mobile = w <= 680;
        const base = mobile ? w * 1.73 / W : Math.max(w, h * 1.38) / W;
        const camera = (scale, sx, sy, tx, ty) => ({s: scale, x: tx * w - sx * scale, y: ty * h - sy * scale});
        const start = mobile ? camera(base, 355, H, .5, .98) : {s: base, x: (w - W * base) / 2, y: h - H * base};
        const tail = camera(base * (mobile ? 1.72 : 2.12), 294, 168, mobile ? .51 : .69, mobile ? .67 : .56);
        const head = camera(base * (mobile ? 2.0 : 2.55), 465, 161, mobile ? .54 : .73, mobile ? .67 : .56);
        const end = camera(base * (mobile ? .92 : .72), 355, H, .5, .99);
        const stops = [[0, start], [.10, start], [.32, tail], [.42, tail], [.64, head], [.72, head], [.91, end], [1, end]];
        let pose = end;
        for (let i = 1; i < stops.length; i++) {
            if (p <= stops[i][0]) {
                const [a, from] = stops[i - 1], [b, to] = stops[i];
                const t = smooth((p - a) / (b - a));
                pose = {s: mix(from.s, to.s, t), x: mix(from.x, to.x, t), y: mix(from.y, to.y, t)};
                break;
            }
        }
        image.style.transform = `translate3d(${pose.x}px,${pose.y}px,0) scale(${pose.s})`;
        const opacities = [1 - fade(p,.10,.21), fade(p,.20,.31) * (1-fade(p,.43,.54)), fade(p,.53,.64)*(1-fade(p,.73,.83)), fade(p,.82,.94)];
        copies.forEach((el,i) => {
            const alpha = opacities[i];
            el.style.opacity = alpha;
            el.style.transform = `translate3d(0,${(1-alpha)*14}px,0)`;
            // Do not expose visually hidden links to the keyboard or accessibility tree.
            const inactive = alpha < .05;
            el.inert = inactive;
            el.setAttribute('aria-hidden', inactive ? 'true' : 'false');
        });
        const which = opacities[1] >= opacities[2] ? 1 : 2;
        const alpha = opacities[which];
        const [sx,sy] = which === 1 ? [250,125] : [465,100];
        const x = pose.x + sx * pose.s, y = pose.y + sy * pose.s;
        const rect = copies[which].getBoundingClientRect(), stageRect = stage.getBoundingClientRect();
        const fromX = mobile ? rect.left - stageRect.left + 16 : Math.min(rect.right - stageRect.left + 16, x - 38);
        const fromY = mobile ? rect.bottom - stageRect.top + 14 : rect.top - stageRect.top + rect.height * .65;
        const elbowX = mobile ? fromX : fromX + Math.min(52, (x - fromX) * .35);
        const elbowY = mobile ? fromY + 20 : fromY;
        annotation.setAttribute('viewBox', `0 0 ${w} ${h}`);
        line.setAttribute('d', `M ${fromX} ${fromY} L ${elbowX} ${elbowY} L ${x} ${y}`);
        dot.setAttribute('cx', x); dot.setAttribute('cy', y);
        annotation.style.opacity = alpha * .9;
    }
    function requestRender() {
        if (!scheduled) { scheduled = true; requestAnimationFrame(render); }
    }
    document.documentElement.classList.add('has-scroll-story');
    render();
    window.addEventListener('scroll', requestRender, {passive:true});
    window.addEventListener('resize', requestRender);
    window.addEventListener('pageshow', requestRender);
    image.addEventListener('load', requestRender);
})();
