(() => {
    const CONFIG_MS = 3000;
    const BIER_MS = 1500;

    const elSchermen = document.getElementById('schermen');
    const elBier = document.getElementById('bier-overlay');
    const elBierNaam = document.getElementById('bier-naam-tekst');

    let laatsteSleutel = "";
    let laatsteHerlaad = null;

    function url(variant, cfg) {
        if (variant === 'uit') return 'about:blank';
        let u = '/static/vuur/vlam.html?v=' + encodeURIComponent(variant)
            + '&max=' + cfg.max_fps + '&h=' + cfg.helderheid;
        if (cfg.fps_meter) u += '&fps=1';
        return u;
    }

    function toon(cfg) {
        // Herlaadverzoek vanuit de admin (of na een update)
        if (laatsteHerlaad !== null && cfg.herlaad !== laatsteHerlaad) {
            location.reload();
            return;
        }
        laatsteHerlaad = cfg.herlaad;

        document.body.classList.toggle('gedraaid', !!cfg.gedraaid);

        let indeling = cfg.indeling;
        if (indeling === 'auto') {
            // Een breed venster (2 x 1080p naast elkaar) = twee schermen
            indeling = (window.innerWidth / window.innerHeight > 2.5) ? 'twee' : 'een';
        }
        const lijst = indeling === 'twee' ? [cfg.links, cfg.rechts] : [cfg.links];

        const sleutel = JSON.stringify([lijst.map(v => url(v, cfg))]);
        if (sleutel === laatsteSleutel) return;
        laatsteSleutel = sleutel;

        elSchermen.innerHTML = '';
        for (const v of lijst) {
            const f = document.createElement('iframe');
            f.src = url(v, cfg);
            f.setAttribute('scrolling', 'no');
            elSchermen.appendChild(f);
        }
    }

    async function haalConfig() {
        try {
            const r = await fetch('/api/config', { cache: 'no-store' });
            toon(await r.json());
        } catch (e) { }
    }

    async function bier() {
        try {
            const r = await fetch('/api/bier_status', { cache: 'no-store' });
            const d = await r.json();
            if (d && d.bier_modus === true) {
                elBier.style.display = 'flex';
                elBierNaam.textContent = (d.bier_haalder || '').trim() || 'IEMAND';
            } else {
                elBier.style.display = 'none';
            }
        } catch (e) { }
    }

    window.addEventListener('resize', () => { laatsteSleutel = ""; haalConfig(); });

    haalConfig();
    setInterval(haalConfig, CONFIG_MS);
    bier();
    setInterval(bier, BIER_MS);
})();
