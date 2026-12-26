document.addEventListener("DOMContentLoaded", function () {
    const canvas = document.getElementById("snowCanvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");

    let width = (canvas.width = window.innerWidth);
    let height = (canvas.height = window.innerHeight);

    const flakeCount = 140;
    const flakes = [];

    function createFlake(initial = false) {
        return {
            x: Math.random() * width,
            y: initial ? Math.random() * height : -10,
            r: Math.random() * 3.2 + 1.0,
            speedY: Math.random() * 1.3 + 0.5,
            speedX: Math.random() * 0.6 - 0.3,
            opacity: Math.random() * 0.65 + 0.25,
            wobble: Math.random() * Math.PI * 2,
            wobbleSpeed: Math.random() * 0.02 + 0.008,
        };
    }

    for (let i = 0; i < flakeCount; i++) {
        flakes.push(createFlake(true));
    }

    window.addEventListener("resize", function () {
        width = canvas.width = window.innerWidth;
        height = canvas.height = window.innerHeight;
    });

    function animate() {
        ctx.clearRect(0, 0, width, height);

        for (let i = 0; i < flakes.length; i++) {
            const f = flakes[i];
            f.wobble += f.wobbleSpeed;
            f.x += f.speedX + Math.sin(f.wobble) * 0.35;
            f.y += f.speedY;

            if (f.y > height + 10) {
                flakes[i] = createFlake(false);
                continue;
            }
            if (f.x > width + 10) f.x = -10;
            if (f.x < -10) f.x = width + 10;

            ctx.beginPath();
            ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(255, 255, 255, ${f.opacity})`;
            ctx.fill();
        }

        requestAnimationFrame(animate);
    }

    animate();
});
