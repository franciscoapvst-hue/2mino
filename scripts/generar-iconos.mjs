// ── Iconos de la PWA ────────────────────────────────────────────────────
// Genera public/icon-192.png, icon-512.png y icon-maskable-512.png a partir
// de la misma ficha del favicon, para no tener dos identidades visuales.
//
// No corre en el build: son artefactos estables commiteados en public/. Se
// ejecuta a mano solo si cambia la marca:
//
//   node scripts/generar-iconos.mjs
//
// Depende de `sharp`, igual que scripts/generar-og.mjs (ver la nota ahí sobre
// que hoy viene de forma transitiva).

import sharp from 'sharp';
import { writeFile } from 'node:fs/promises';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const raiz = join(dirname(fileURLToPath(import.meta.url)), '..');
const AMBAR = '#ef9f2e';
const CARA  = '#f1e8d6';

// La ficha 6-6 del favicon. `escala` la encoge alrededor del centro (32,32)
// para el icono maskable.
const ficha = (escala = 1) => `
  <g transform="translate(32 32) scale(${escala}) translate(-32 -32)">
    <rect x="9" y="19" width="46" height="26" rx="5" fill="${CARA}"
          stroke="rgba(0,0,0,0.15)" stroke-width="1.5"/>
    <line x1="32" y1="21" x2="32" y2="43" stroke="rgba(30,22,12,0.25)"
          stroke-width="2" stroke-linecap="round"/>
    <g fill="#20180f">
      ${[16, 25, 39, 48].flatMap(cx => [25, 32, 39].map(cy =>
        `<circle cx="${cx}" cy="${cy}" r="2.3"/>`)).join('')}
    </g>
  </g>`;

// Normal: esquinas redondeadas propias, como el favicon.
const normal = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect x="2" y="2" width="60" height="60" rx="14" fill="${AMBAR}"/>
  ${ficha()}
</svg>`;

// Maskable: fondo a sangre (sin esquinas propias) porque Android recorta con
// SU forma —círculo, squircle, cuadrado— según el launcher. Y la ficha va
// encogida al 78%: el contenido debe caber en el "safe zone", el círculo
// central del 80% del lienzo, o el recorte le come los bordes.
const maskable = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" fill="${AMBAR}"/>
  ${ficha(0.78)}
</svg>`;

const salidas = [
  ['icon-192.png',          normal,   192],
  ['icon-512.png',          normal,   512],
  ['icon-maskable-512.png', maskable, 512],
];

for (const [nombre, svg, tam] of salidas) {
  const png = await sharp(Buffer.from(svg))
    .resize(tam, tam)
    .png({ compressionLevel: 9 })
    .toBuffer();
  await writeFile(join(raiz, 'public', nombre), png);
  console.log(`✓ public/${nombre} — ${tam}x${tam}, ${(png.length / 1024).toFixed(1)} kB`);
}
