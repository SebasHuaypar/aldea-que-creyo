const pptxgen = require('pptxgenjs');
const path = require('path');
const { applyTheme } = require(process.argv[2] + '/scripts/apply_theme.js');
const IMG = n => path.join(__dirname, 'img', n);
const THEME = { name: 'Aldea', headFontFace: 'Calibri', bodyFontFace: 'Calibri',
  colors: { dk1: '0E1016', lt1: 'FFFFFF', dk2: '1A1E28', lt2: 'C9CCD6', accent1: 'F2C14E', accent2: 'FF6B5B',
            accent3: '73D9FF', accent4: '6FE39A', accent5: '8A6BFF', accent6: 'B07A3C', hlink: 'F2C14E', folHlink: 'C9CCD6' } };
const pres = new pptxgen();
pres.layout = 'LAYOUT_16x9';
pres.theme = { headFontFace: 'Calibri', bodyFontFace: 'Calibri' };
const C = pres.SchemeColor;
pres.defineSlideMaster({ title: 'TITULO_SOLO', background: { color: '0E1016' },
  objects: [{ placeholder: { options: { name: 'title', type: 'title', x: 0.5, y: 0.3, w: 9, h: 0.7, fontSize: 32, bold: true, color: C.background1, margin: 0 }, text: '' } }],
  slideNumber: { x: 9.3, y: 5.2, w: 0.4, h: 0.25, fontSize: 10, color: C.background2 } });
pres.defineSlideMaster({ title: 'PORTADA', background: { color: '0E1016' } });
const card = (s, x, y, w, h, extra = {}) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12,
  fill: { color: '1A1E28' }, line: { type: 'none' }, shadow: { type: 'outer', color: '000000', opacity: 0.45, blur: 8, offset: 3, angle: 90 }, ...extra });
const foto = (s, n, x, y, w, h, alt) => { card(s, x - 0.04, y - 0.04, w + 0.08, h + 0.08, { fill: { color: '2A2F3C' } });
  s.addImage({ path: IMG(n), x, y, w, h, altText: alt, sizing: { type: 'cover', w, h } }); };
const chip = (s, t, x, y, w, col) => { s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 0.32, rectRadius: 0.16, fill: { color: col, transparency: 78 }, line: { type: 'none' } });
  s.addText(t, { x, y, w, h: 0.32, fontSize: 11, bold: true, color: col, align: 'center', valign: 'middle', margin: 0, charSpacing: 1, isTextBox: true }); };
const T = (s, text, o) => s.addText(text, { isTextBox: true, margin: 0, color: 'FFFFFF', fontSize: 15, valign: 'top', ...o });

// 1 Portada
pres.addSection({ title: 'Sebastián' });
let s = pres.addSlide({ masterName: 'PORTADA', sectionTitle: 'Sebastián' });
s.addImage({ path: IMG('fondo.png'), x: 0, y: 0, w: 10, h: 5.625, altText: 'La aldea de noche, dentro del juego' });
s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 5.625, fill: { color: '0E1016', transparency: 45 }, line: { type: 'none' } });
card(s, 0.6, 1.0, 5.6, 3.6, { fill: { color: '0E1016', transparency: 12 } });
chip(s, 'VIDEOJUEGO 3D · PYGAME + PYOPENGL', 0.95, 1.3, 3.4, 'F2C14E');
T(s, 'La Aldea Que Creyó', { x: 0.95, y: 1.8, w: 5, h: 0.8, fontSize: 40, bold: true, color: 'F2C14E' });
T(s, 'El precio de una mentira', { x: 0.95, y: 2.6, w: 5, h: 0.4, fontSize: 20, italic: true });
T(s, 'Sebastián Enrique Huaypar Acurio\nDarcy Ortega Sullcaccori', { x: 0.95, y: 3.35, w: 5, h: 0.6, fontSize: 14, color: 'C9CCD6' });
T(s, 'COMPUTACIÓN GRÁFICA · PC5', { x: 0.95, y: 4.1, w: 5, h: 0.3, fontSize: 11, bold: true, color: 'C9CCD6', charSpacing: 2 });
card(s, 6.95, 1.35, 2.45, 2.95, { fill: { color: '0E1016', transparency: 12 } });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.25, y: 1.6, w: 1.85, h: 1.85, rectRadius: 0.1, fill: { color: 'FFFFFF' }, line: { type: 'none' } });
s.addImage({ path: IMG('qr.png'), x: 7.32, y: 1.67, w: 1.71, h: 1.71, altText: 'Código QR a la página del juego' });
T(s, 'Pruébalo ahora', { x: 6.95, y: 3.6, w: 2.45, h: 0.3, fontSize: 14, bold: true, color: 'F2C14E', align: 'center' });
T(s, 'sebashuaypar.github.io/aldea-que-creyo', { x: 6.95, y: 3.9, w: 2.45, h: 0.25, fontSize: 9, color: 'C9CCD6', align: 'center' });
s.addNotes('Buenas tardes. Somos Sebastián Huaypar y Darcy Ortega, y les presentamos La Aldea Que Creyó: un videojuego en 3D hecho con PyGame y PyOpenGL.');

// 2 Tigre
s = pres.addSlide({ masterName: 'TITULO_SOLO', sectionTitle: 'Sebastián' });
s.addText('Tres personas hacen un tigre', { placeholder: 'title' });
T(s, 'La Bestia no existe.\nPero si tres lo dicen, todos la ven.', { x: 0.5, y: 1.25, w: 4.3, h: 0.9, fontSize: 20, bold: true, color: 'F2C14E' });
T(s, 'Un comerciante endeudado la inventa: deja pistas falsas por la aldea y deja que el rumor haga el resto.', { x: 0.5, y: 2.25, w: 4.3, h: 0.9, color: 'C9CCD6' });
card(s, 0.5, 3.35, 4.3, 1.6);
T(s, 'LA REGLA DE TRES', { x: 0.75, y: 3.55, w: 3.8, h: 0.3, fontSize: 11, bold: true, color: 'FF6B5B', charSpacing: 2 });
T(s, '3 aldeanos creen  o  3 tipos de pista', { x: 0.75, y: 3.9, w: 3.9, h: 0.35, fontSize: 16, bold: true });
T(s, '→ toda la aldea cree en la Bestia', { x: 0.75, y: 4.35, w: 3.9, h: 0.35, fontSize: 15, color: 'F2C14E' });
foto(s, 'bestia.png', 5.2, 1.25, 4.3, 2.42, 'El comerciante en uno de los finales');
T(s, 'Uno de los finales: hasta el comerciante duda.', { x: 5.2, y: 3.8, w: 4.3, h: 0.3, fontSize: 11, italic: true, color: 'C9CCD6' });
s.addNotes('Nuestra frase es «Tres personas hacen un tigre», y es la regla central del juego. Un comerciante endeudado inventa una criatura que no existe: la Bestia. (Señalar la regla) Si tres aldeanos creen en ella, o se ven tres tipos de pista distintos, toda la aldea cree.');

// 3 Roles
s = pres.addSlide({ masterName: 'TITULO_SOLO', sectionTitle: 'Sebastián' });
s.addText('Dos roles, una misma mentira', { placeholder: 'title' });
[['COMERCIANTE', 'Crea la mentira', 'De noche deja pistas falsas; de día cuenta el chisme y vende amuletos para pagar su deuda.', 'noche.png', 'FF6B5B', 0.5],
 ['DETECTIVE', 'Destapa la mentira', 'Encuentra las pistas, interroga a los aldeanos y desmiente las falsas respondiendo un análisis.', 'quiz.png', '73D9FF', 5.1]]
.forEach(([rol, sub, txt, img, col, x]) => {
  card(s, x, 1.2, 4.4, 3.85);
  s.addImage({ path: IMG(img), x: x + 0.2, y: 1.4, w: 4.0, h: 2.25, altText: rol, sizing: { type: 'cover', w: 4.0, h: 2.25 } });
  T(s, rol, { x: x + 0.2, y: 3.8, w: 2, h: 0.3, fontSize: 12, bold: true, color: col, charSpacing: 2 });
  T(s, sub, { x: x + 2.2, y: 3.8, w: 2, h: 0.3, fontSize: 12, bold: true, align: 'right' });
  T(s, txt, { x: x + 0.2, y: 4.15, w: 4.0, h: 0.8, fontSize: 14, color: 'C9CCD6' });
});
T(s, 'Se elige un rol en el menú; el otro lo juega la computadora.', { x: 0.5, y: 5.15, w: 8, h: 0.3, fontSize: 11, italic: true, color: 'C9CCD6' });
s.addNotes('Se juega con dos roles. El comerciante crea la mentira: de noche deja pistas falsas, y de día cuenta el chisme y vende amuletos para pagar su deuda. El detective la destapa: encuentra las pistas, interroga a los aldeanos y desmiente las falsas. El otro rol lo juega la computadora.');

// 4 Ronda
pres.addSection({ title: 'Darcy' });
s = pres.addSlide({ masterName: 'TITULO_SOLO', sectionTitle: 'Darcy' });
s.addText('Una ronda: noche, mañana y tarde', { placeholder: 'title' });
[['NOCHE', 'Juntas materiales y pones trampas. Si un chismoso te ve, te pones la máscara.', 'noche.png', '8A6BFF'],
 ['MAÑANA', 'Los aldeanos salen a trabajar, encuentran las pistas y el chisme corre.', 'cree.png', 'F2C14E'],
 ['TARDE', 'Quien cree compra un amuleto. El detective analiza las pistas.', 'quiz.png', 'FF6B5B']]
.forEach(([f, txt, img, col], i) => {
  const x = 0.5 + i * 3.05;
  card(s, x, 1.2, 2.85, 3.45);
  s.addImage({ path: IMG(img), x: x + 0.15, y: 1.35, w: 2.55, h: 1.43, altText: f, sizing: { type: 'cover', w: 2.55, h: 1.43 } });
  s.addShape(pres.shapes.OVAL, { x: x + 0.15, y: 2.98, w: 0.42, h: 0.42, fill: { color: col }, line: { type: 'none' } });
  T(s, String(i + 1), { x: x + 0.15, y: 2.98, w: 0.42, h: 0.42, fontSize: 16, bold: true, color: '0E1016', align: 'center', valign: 'middle' });
  T(s, f, { x: x + 0.7, y: 3.03, w: 2, h: 0.35, fontSize: 16, bold: true, color: col, valign: 'middle' });
  T(s, txt, { x: x + 0.15, y: 3.55, w: 2.55, h: 1.3, fontSize: 14, color: 'C9CCD6' });
});
T(s, 'Toda la partida dura unos 5 minutos, con la intro y el final.', { x: 0.5, y: 4.8, w: 8, h: 0.3, fontSize: 11, italic: true, color: 'C9CCD6' });
s.addNotes('Cada ronda tiene tres momentos. De noche el comerciante junta materiales y pone trampas; si un chismoso lo ve, se pone la máscara. En la mañana los aldeanos salen a trabajar, encuentran las pistas y el chisme corre. En la tarde quien cree compra un amuleto, y el detective analiza las pistas. Toda la partida dura unos cinco minutos.');

// 5 Victoria y derrota
s = pres.addSlide({ masterName: 'TITULO_SOLO', sectionTitle: 'Darcy' });
s.addText('Victoria y derrota', { placeholder: 'title' });
const filas = [['', 'COMERCIANTE', 'DETECTIVE'], ['GANA', 'Paga su deuda de $280 antes de la noche final', 'Desmiente 3 pistas falsas antes de la noche final'],
  ['PIERDE', 'Se acaba el tiempo o se queda sin credibilidad', 'Se acaba el tiempo o falla 3 análisis']];
const cx = [0.5, 1.45, 3.25], cw = [0.9, 1.75, 1.75];
filas.forEach((f, r) => f.forEach((t, c) => {
  if (!t) return;
  const y = r === 0 ? 1.25 : 1.65 + (r - 1) * 1.3;
  if (r === 0) { T(s, t, { x: cx[c], y, w: cw[c], h: 0.3, fontSize: 11, bold: true, color: c === 1 ? 'FF6B5B' : '73D9FF', charSpacing: 2 }); return; }
  if (c === 0) { chip(s, t, cx[0], y + 0.41, 0.85, r === 1 ? '6FE39A' : 'FF6B5B'); return; }
  card(s, cx[c], y, cw[c], 1.15);
  T(s, t, { x: cx[c] + 0.12, y: y + 0.1, w: cw[c] - 0.24, h: 0.95, fontSize: 14, valign: 'middle' });
}));
T(s, 'Al comerciante le baja la credibilidad si un chismoso lo reconoce de noche o si le desmienten una pista.', { x: 0.5, y: 4.4, w: 4.5, h: 0.6, fontSize: 12, italic: true, color: 'C9CCD6' });
foto(s, 'final3.png', 5.3, 1.2, 4.2, 2.36, 'Final: caso resuelto');
T(s, 'Cada rol tiene finales animados y narrados.', { x: 5.3, y: 3.7, w: 4.2, h: 0.3, fontSize: 11, italic: true, color: 'C9CCD6' });
s.addNotes('El comerciante gana si paga su deuda de 280 dólares antes de la noche final; pierde si se acaba el tiempo o se queda sin credibilidad. El detective gana si desmiente tres pistas falsas antes de la noche final; pierde si se acaba el tiempo o si falla tres análisis. La credibilidad del comerciante baja si un chismoso lo reconoce de noche o si le desmienten una pista.');

// 6 Pensado para todos
s = pres.addSlide({ masterName: 'TITULO_SOLO', sectionTitle: 'Darcy' });
s.addText('Pensado para que cualquiera lo entienda', { placeholder: 'title' });
foto(s, 'como.png', 0.5, 1.25, 5.0, 2.81, 'Tarjeta Cómo se juega del comerciante');
T(s, 'Al empezar, una tarjeta explica el rol en 3 pasos.', { x: 0.5, y: 4.2, w: 5, h: 0.3, fontSize: 11, italic: true, color: 'C9CCD6' });
[['Un objetivo en una línea', 'con flecha y distancia', 'F2C14E'], ['El análisis se responde con clic', 'o con las teclas 1, 2, 3', '73D9FF'],
 ['Avisos visibles', '¡CREE!  ¡FALSA!  ¡VENDIDO!', 'FF6B5B'], ['Intro narrada por rol', 'y dificultad fácil, normal o difícil', '6FE39A']]
.forEach(([a, b, col], i) => {
  const y = 1.25 + i * 0.92;
  card(s, 5.9, y, 3.6, 0.78);
  s.addShape(pres.shapes.OVAL, { x: 6.05, y: y + 0.24, w: 0.3, h: 0.3, fill: { color: col }, line: { type: 'none' } });
  T(s, a, { x: 6.5, y: y + 0.1, w: 2.9, h: 0.3, fontSize: 14, bold: true });
  T(s, b, { x: 6.5, y: y + 0.42, w: 2.9, h: 0.28, fontSize: 12, color: 'C9CCD6' });
});
s.addNotes('Lo pensamos para que cualquiera lo entienda. Al empezar, una tarjeta explica el rol en tres pasos. Siempre hay un objetivo en una línea, con flecha y distancia. El análisis del detective se responde con clic. Los momentos clave se notan: ¡CREE!, ¡FALSA!, ¡VENDIDO!. Y cada rol tiene su intro narrada y tres niveles de dificultad.');

pres.writeFile({ fileName: path.join(__dirname, 'La_Aldea_Que_Creyo.pptx') }).then(f => applyTheme(f, THEME)).then(() => console.log('ok'));
