document.addEventListener("DOMContentLoaded", function () {
    // 1. 3D Mouse Tilt Effect on every .card-3d element
    document.querySelectorAll(".card-3d").forEach(function (card) {
        card.addEventListener("mousemove", function (e) {
            const rect = card.getBoundingClientRect();
            const x = e.clientX - rect.left;
            const y = e.clientY - rect.top;
            const centerX = rect.width / 2;
            const centerY = rect.height / 2;

            const rotateX = ((y - centerY) / centerY) * -6;
            const rotateY = ((x - centerX) / centerX) * 6;

            card.style.transform =
                "perspective(900px) rotateX(" + rotateX.toFixed(2) + "deg) rotateY(" + rotateY.toFixed(2) + "deg) translateY(-4px)";
        });

        card.addEventListener("mouseleave", function () {
            card.style.transform = "perspective(900px) rotateX(0deg) rotateY(0deg) translateY(0px)";
        });
    });

    // 2. Animate Progress Bars from 0% to data-percent
    setTimeout(function () {
        document.querySelectorAll(".progress-bar[data-percent]").forEach(function (bar) {
            const percent = Number(bar.dataset.percent) || 0;
            bar.style.width = percent + "%";
        });
    }, 150);

    // 3. Animated Number Counters
    document.querySelectorAll(".counter-num[data-target]").forEach(function (el) {
        const target = parseFloat(el.dataset.target) || 0;
        const suffix = el.dataset.suffix || "";
        const isFloat = String(el.dataset.target).includes(".");
        const duration = 900;
        const startTime = performance.now();

        function update(now) {
            const elapsed = now - startTime;
            const progress = Math.min(elapsed / duration, 1);
            const eased = 1 - Math.pow(1 - progress, 3);
            const current = target * eased;

            el.textContent = (isFloat ? current.toFixed(1) : Math.round(current)) + suffix;
            if (progress < 1) {
                requestAnimationFrame(update);
            }
        }
        requestAnimationFrame(update);
    });
});
