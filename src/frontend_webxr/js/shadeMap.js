/**
 * ShadeMap.js - Renders the Pancha Rathas 2D Compound Layout using OpenStreetMap (ODbL)
 * monument centroids (straight-line order, no interior OSM footways) plus an
 * ILLUSTRATIVE NOAA sun-position indicator (elevation & azimuth only).
 */
class ShadeMapRenderer {
    constructor(svgElement, badgeElement) {
        this.svg = svgElement;
        this.badge = badgeElement;
        this.nodes = [];
        this.edges = [];
        this.telemetry = null;
        this.visitedSteps = new Set([1]);
        this.currentStep = 1;
        this.playerPos = { x: 14.20, y: 6.07 };
        this.bounds = { minX: -16, maxX: 22, minY: -36, maxY: 14 };
        this.onNodeClick = null;
    }

    setSiteGeometry(nodes, edges) {
        this.nodes = Array.isArray(nodes) ? nodes : [];
        this.edges = Array.isArray(edges) ? edges : [];
        if (this.nodes.length > 0) {
            let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
            for (const n of this.nodes) {
                if (n.x < minX) minX = n.x;
                if (n.x > maxX) maxX = n.x;
                if (n.y < minY) minY = n.y;
                if (n.y > maxY) maxY = n.y;
            }
            const padX = Math.max(6, (maxX - minX) * 0.24);
            const padY = Math.max(6, (maxY - minY) * 0.20);
            this.bounds = { minX: minX - padX, maxX: maxX + padX, minY: minY - padY, maxY: maxY + padY };
        }
        this.render();
    }

    setTelemetry(telemetry) {
        this.telemetry = telemetry;
        if (this.badge && telemetry) {
            const sunDeg = telemetry.solar_elevation_deg ?? 0;
            const azDeg = telemetry.solar_azimuth_deg ?? 0;
            const dateStr = telemetry.date || "2027-01-11";
            const intensity = telemetry.sun_intensity || "ILLUSTRATIVE";
            this.badge.innerHTML =
                `<span style="color:#f4c430;">Illustrative NOAA Sun Indicator</span> ` +
                `(${intensity}): <strong>${dateStr} | Elev ${sunDeg}° | Az ${azDeg}°</strong> ` +
                `— indicator only`;
        }
        this.render();
    }

    setProgress({ currentStep, visitedSteps, playerPos }) {
        if (currentStep) this.currentStep = currentStep;
        if (Array.isArray(visitedSteps)) this.visitedSteps = new Set(visitedSteps);
        if (playerPos && Number.isFinite(playerPos.x) && Number.isFinite(playerPos.y)) {
            this.playerPos = playerPos;
        }
        this.render();
    }

    _project(x, y) {
        const b = this.bounds;
        const spanX = Math.max(1, b.maxX - b.minX);
        const spanY = Math.max(1, b.maxY - b.minY);
        const px = 34 + ((x - b.minX) / spanX) * 252;
        const py = 212 - ((y - b.minY) / spanY) * 180;
        return { px, py };
    }

    render() {
        if (!this.svg || this.nodes.length === 0) return;

        const nodeById = {};
        for (const n of this.nodes) nodeById[n.id] = n;

        const ns = "http://www.w3.org/2000/svg";
        this.svg.setAttribute("viewBox", "0 0 320 240");
        this.svg.innerHTML = "";

        // Background compound canvas
        const bg = document.createElementNS(ns, "rect");
        bg.setAttribute("x", "0");
        bg.setAttribute("y", "0");
        bg.setAttribute("width", "320");
        bg.setAttribute("height", "240");
        bg.setAttribute("rx", "14");
        bg.setAttribute("fill", "rgba(7, 12, 22, 0.92)");
        this.svg.appendChild(bg);

        // Straight-line monument visit sequence edges (no interior OSM footways mapped)
        for (const e of this.edges) {
            const a = nodeById[e.source_id];
            const b = nodeById[e.target_id];
            if (!a || !b) continue;
            const p1 = this._project(a.x, a.y);
            const p2 = this._project(b.x, b.y);
            const line = document.createElementNS(ns, "line");
            line.setAttribute("x1", p1.px);
            line.setAttribute("y1", p1.py);
            line.setAttribute("x2", p2.px);
            line.setAttribute("y2", p2.py);
            line.setAttribute("stroke", "rgba(139, 162, 189, 0.45)");
            line.setAttribute("stroke-width", "2.2");
            line.setAttribute("stroke-dasharray", "4,3");
            this.svg.appendChild(line);
        }

        // Illustrative NOAA Sun Direction Compass Indicator (top-left of SVG)
        if (this.telemetry && Number.isFinite(Number(this.telemetry.solar_azimuth_deg))) {
            const azRad = (Number(this.telemetry.solar_azimuth_deg) * Math.PI) / 180.0;
            const cx = 36, cy = 34, r = 16;
            const ring = document.createElementNS(ns, "circle");
            ring.setAttribute("cx", String(cx));
            ring.setAttribute("cy", String(cy));
            ring.setAttribute("r", String(r));
            ring.setAttribute("fill", "rgba(244, 196, 48, 0.08)");
            ring.setAttribute("stroke", "rgba(244, 196, 48, 0.55)");
            ring.setAttribute("stroke-width", "1.2");
            this.svg.appendChild(ring);

            const sx = cx + Math.sin(azRad) * (r - 2);
            const sy = cy - Math.cos(azRad) * (r - 2);
            const ray = document.createElementNS(ns, "line");
            ray.setAttribute("x1", String(cx));
            ray.setAttribute("y1", String(cy));
            ray.setAttribute("x2", sx.toFixed(1));
            ray.setAttribute("y2", sy.toFixed(1));
            ray.setAttribute("stroke", "#f4c430");
            ray.setAttribute("stroke-width", "2");
            this.svg.appendChild(ray);

            const sunDot = document.createElementNS(ns, "circle");
            sunDot.setAttribute("cx", sx.toFixed(1));
            sunDot.setAttribute("cy", sy.toFixed(1));
            sunDot.setAttribute("r", "3.2");
            sunDot.setAttribute("fill", "#f4c430");
            this.svg.appendChild(sunDot);

            const sunLbl = document.createElementNS(ns, "text");
            sunLbl.setAttribute("x", String(cx));
            sunLbl.setAttribute("y", String(cy + r + 10));
            sunLbl.setAttribute("text-anchor", "middle");
            sunLbl.setAttribute("font-size", "6.2");
            sunLbl.setAttribute("fill", "#f4c430");
            sunLbl.textContent = "Sun (Illust.)";
            this.svg.appendChild(sunLbl);
        }

        // Draw Stop Nodes + Active Visitor Counts
        const crowd = (this.telemetry && this.telemetry.active_visitor_nodes) || {};
        for (const n of this.nodes) {
            const p = this._project(n.x, n.y);
            const g = document.createElementNS(ns, "g");
            g.style.cursor = "pointer";
            g.addEventListener("click", () => {
                if (typeof this.onNodeClick === "function") this.onNodeClick(n);
            });

            const isCurrent = n.id === this.currentStep;
            const isVisited = this.visitedSteps.has(n.id);

            if (isCurrent) {
                const halo = document.createElementNS(ns, "circle");
                halo.setAttribute("cx", p.px);
                halo.setAttribute("cy", p.py);
                halo.setAttribute("r", "12");
                halo.setAttribute("fill", "rgba(0, 229, 255, 0.22)");
                halo.setAttribute("stroke", "#00e5ff");
                halo.setAttribute("stroke-width", "1.5");
                g.appendChild(halo);
            }

            const dot = document.createElementNS(ns, "circle");
            dot.setAttribute("cx", p.px);
            dot.setAttribute("cy", p.py);
            dot.setAttribute("r", isCurrent ? "7.5" : "6.2");
            dot.setAttribute("fill", isCurrent ? "#00e5ff" : (isVisited ? "#f4c430" : "#3a4b63"));
            dot.setAttribute("stroke", "#08101c");
            dot.setAttribute("stroke-width", "1.8");
            g.appendChild(dot);

            const num = document.createElementNS(ns, "text");
            num.setAttribute("x", p.px);
            num.setAttribute("y", p.py + 3.2);
            num.setAttribute("text-anchor", "middle");
            num.setAttribute("font-size", "8.5");
            num.setAttribute("font-weight", "700");
            num.setAttribute("fill", "#050911");
            num.textContent = String(n.id);
            g.appendChild(num);

            const label = document.createElementNS(ns, "text");
            label.setAttribute("x", p.px);
            label.setAttribute("y", p.py + 16);
            label.setAttribute("text-anchor", "middle");
            label.setAttribute("font-size", "7.2");
            label.setAttribute("fill", isCurrent ? "#ffffff" : "#9db4cc");
            const cleanName = (n.name || '').replace(' Ratha', '');
            label.textContent = cleanName;
            g.appendChild(label);

            const crowdCount = crowd[String(n.id)] || 0;
            if (crowdCount > 0) {
                const pill = document.createElementNS(ns, "circle");
                pill.setAttribute("cx", p.px + 9);
                pill.setAttribute("cy", p.py - 8);
                pill.setAttribute("r", "5");
                pill.setAttribute("fill", "#f4c430");
                g.appendChild(pill);

                const ct = document.createElementNS(ns, "text");
                ct.setAttribute("x", p.px + 9);
                ct.setAttribute("y", p.py - 5.5);
                ct.setAttribute("text-anchor", "middle");
                ct.setAttribute("font-size", "6.5");
                ct.setAttribute("font-weight", "800");
                ct.setAttribute("fill", "#050911");
                ct.textContent = String(crowdCount);
                g.appendChild(ct);
            }

            this.svg.appendChild(g);
        }

        // Player live beacon
        const player = this._project(this.playerPos.x, this.playerPos.y);
        const beacon = document.createElementNS(ns, "circle");
        beacon.setAttribute("cx", player.px);
        beacon.setAttribute("cy", player.py);
        beacon.setAttribute("r", "4.5");
        beacon.setAttribute("fill", "#ffea00");
        beacon.setAttribute("stroke", "#ffffff");
        beacon.setAttribute("stroke-width", "1.5");
        this.svg.appendChild(beacon);
    }
}

window.ShadeMapRenderer = ShadeMapRenderer;
