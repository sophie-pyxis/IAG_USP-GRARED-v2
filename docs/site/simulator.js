// The simulator: hides an anomaly under a station, reduces the survey, and shows what a mistake does.
// Called once by docs/index.html; tests/test_simulator.py calls solve() through Node and compares it with Python.
//   controls -> solve(): dial of a perfect meter -> tripod + tide - drift -> anomaly -> bars and verdict
//                          true place and clock        place and clock as the reader wrote them

// A strict block keeps names out of the global space, where page.js lives.
(() => {
  // mGal per metre of height, as in corrections.py.
  const FREE_AIR = 0.308596;
  // mGal per metre and per g/cm3, as in corrections.py.
  const BOUGUER = 0.04192;
  // Degrees to radians, because the formulas use radians.
  const RAD = Math.PI / 180;
  // The base of the example survey, near the sea in Rio de Janeiro.
  const BASE = { lat: -22.8956, lon: -43.2233, alt: 25, tripod: 0.25, gravity: 978789.852 };
  // The station shares its longitude with the example and has a taller tripod.
  const STATION = { lon: -44.7, tripod: 0.4 };
  // What the rock hides; the reduction must find it.
  const HIDDEN = -100;
  // The density of the invented rock.
  const ROCK = 2.67;
  // Local hours of the first and the last base reading.
  const LEAVE = 6;
  // Fourteen hours later the loop is closed.
  const RETURN = 20;
  // Days from noon of 31 December 1899 to local midnight of 12 September 2017 read as UTC.
  const DAY = Date.UTC(2017, 8, 12) / 864e5 - Date.UTC(1899, 11, 31, 12) / 864e5;

  // Longman (1959), line by line as in src/grared/tide.py, where each term is explained.
  const tide = (lat, lon, alt, days) => {
    // Short names keep the long sums readable.
    const { sin, cos } = Math;
    // Centuries and hour of the day in universal time.
    const t = days / 36525, hour = (((days + 0.5) % 1) + 1) % 1 * 24;
    // Eccentricity of the lunar orbit and ratio of the two motions.
    const e = 0.0549, m = 0.074804;
    // Tilt of the equator and of the lunar orbit.
    const w = 23.452 * RAD, i = 0.08979719;
    // Mean longitude of the Moon.
    const s = 4.72000889397 + 8399.70927456 * t + 3.45575191895e-5 * t ** 2 + 3.49065850399e-8 * t ** 3;
    // Point where the Moon is nearest.
    const p = 5.83515162814 + 71.0180412089 * t + 0.000180108282532 * t ** 2 + 1.74532925199e-7 * t ** 3;
    // Mean longitude of the Sun.
    const h = 4.88162798259 + 628.331950894 * t + 5.23598775598e-6 * t ** 2;
    // Crossing of the lunar orbit with the path of the Sun.
    const n = 4.52360161181 - 33.757146295 * t + 3.6264063347e-5 * t ** 2 + 3.39369576777e-8 * t ** 3;
    // Tilt of the lunar orbit against the equator.
    const tilt = Math.acos(cos(w) * cos(i) - sin(w) * sin(i) * cos(n));
    // Its crossing with the equator.
    const nu = Math.asin(sin(i) * sin(n) / sin(tilt));
    // The turning Earth.
    const turn = (15 * (hour - 12) + lon) * RAD;
    // Cosine of the arc between the two crossings.
    const cosA = cos(n) * cos(nu) + sin(n) * sin(nu) * cos(w);
    // Sine of the same arc.
    const sinA = sin(w) * sin(n) / sin(tilt);
    // The crossing measured along the lunar orbit.
    const xi = n - 2 * Math.atan(sinA / (1 + cosA));
    // The ellipse makes the Moon run faster when it is near.
    const ellipse = 2 * e * sin(s - p) + 1.25 * e ** 2 * sin(2 * (s - p));
    // True place of the Moon, with the pull of the Sun.
    const moon = s - xi + ellipse + 3.75 * m * e * sin(s - 2 * h + p) + 1.375 * m ** 2 * sin(2 * (s - h));
    // Point where the Sun is nearest.
    const p1 = 4.90822941839 + 0.0300025492114 * t + 7.85398163397e-6 * t ** 2 + 5.3329504922e-8 * t ** 3;
    // Eccentricity of the orbit of the Earth.
    const e1 = 0.01675104 - 0.0000418 * t - 0.000000126 * t ** 2;
    // True place of the Sun.
    const sun = h + 2 * e1 * sin(h - p1);
    // Cosine of the angle between a body and the point overhead.
    const zenith = (body, angle, slope) => {
      // The part that turns with the Earth.
      const turning = cos(slope / 2) ** 2 * cos(body - angle) + sin(slope / 2) ** 2 * cos(body + angle);
      // Plus the part along the axis.
      return sin(lat * RAD) * sin(slope) * sin(body) + cos(lat * RAD) * turning;
    };
    // Both bodies seen from the station.
    const cosMoon = zenith(moon, turn + h - nu, tilt), cosSun = zenith(sun, turn + h, w);
    // Distance to the centre of the flattened Earth, in centimetres.
    const r = Math.sqrt(1 / (1 + 0.006738 * sin(lat * RAD) ** 2)) * 6.37827e8 + alt * 100;
    // Scales of the two distance formulas.
    const a = 1 / (3.84402e10 * (1 - e ** 2)), a1 = 1 / (1.495e13 * (1 - e1 ** 2));
    // Inverse distance of the Moon on its ellipse.
    const near = 1 / 3.84402e10 + a * e * cos(s - p) + a * e ** 2 * cos(2 * (s - p));
    // The Sun changes that distance.
    const d = 1 / (near + 1.875 * a * m * e * cos(s - 2 * h + p) + a * m ** 2 * cos(2 * (s - h)));
    // Distance of the Sun.
    const d1 = 1 / (1 / 1.495e13 + a1 * e1 * cos(h - p1));
    // Gravitation times mass, in cgs units.
    const moonPull = 6.673e-8 * 7.3537e25, sunPull = 6.673e-8 * 1.993e33;
    // The two terms of the Moon.
    const lunar = moonPull * r / d ** 3 * (3 * cosMoon ** 2 - 1) + 1.5 * (moonPull * r ** 2 / d ** 4) * (5 * cosMoon ** 3 - 3 * cosMoon);
    // The one term of the Sun.
    const solar = sunPull * r / d1 ** 3 * (3 * cosSun ** 2 - 1);
    // mGal with the response of the solid Earth, and the height of the Moon for the small sky.
    return { mgal: (lunar + solar) * 1e3 * (1 + 0.612 - 1.5 * 0.303), cosMoon };
  };

  // Gravity of the smooth WGS 84 Earth, as in corrections.py.
  const normal = (lat) => {
    // Square of the sine, used twice.
    const s = Math.sin(lat * RAD) ** 2;
    // The closed formula.
    return 978032.67714 * (1 + 0.00193185138639 * s) / Math.sqrt(1 - 0.00669437999013 * s);
  };

  // The whole experiment: nature first, then the reduction with the reader's mistakes.
  const solve = (input) => {
    // Three moments of the loop: base, station, base.
    const hours = [LEAVE, input.hour, RETURN];
    // Where the meter really is at each moment.
    const spots = [BASE, { ...STATION, lat: input.lat, alt: input.alt }, BASE];
    // Universal time is three hours ahead of the local clock.
    const truth = spots.map((spot, k) => tide(spot.lat, spot.lon, spot.alt, DAY + (hours[k] + 3) / 24));
    // Gravity on the ground at the station: smooth Earth, climb, rock and the hidden anomaly.
    const ground = normal(input.lat) - FREE_AIR * input.alt + BOUGUER * ROCK * input.alt + HIDDEN;
    // What the dial shows, against the base value: tripod and tide lower it, drift changes it with time.
    const dial = [BASE.gravity, ground, BASE.gravity].map(
      // One reading per moment.
      (value, k) => value - BASE.gravity - FREE_AIR * spots[k].tripod - truth[k].mgal + input.drift * (hours[k] - LEAVE),
    );

    // From here on only what the reader wrote down is used.
    const written = [BASE.alt, input.alt + input.error, BASE.alt];
    // UTC+3 in place of UTC-3 puts the Moon six hours back.
    const shift = input.clock === "sign" ? -3 : 3;
    // The tide that the reader takes from the formulas, or none.
    const used = spots.map((spot, k) => (input.clock === "none" ? 0 : tide(spot.lat, spot.lon, written[k], DAY + (hours[k] + shift) / 24).mgal));
    // Readings on the ground without Moon and Sun, as the reader believes.
    const corrected = dial.map((value, k) => value + FREE_AIR * spots[k].tripod + used[k]);
    // The closing error is shared along a straight line.
    const drift = (corrected[2] - corrected[0]) * (input.hour - LEAVE) / (RETURN - LEAVE);
    // Tied to the known base.
    const observed = BASE.gravity + corrected[1] - drift - corrected[0];
    // Height and rock are removed with the written height and the assumed density.
    const freeAir = FREE_AIR * written[1], slab = BOUGUER * input.density * written[1];
    // The answer of the reader.
    const anomaly = observed + freeAir - normal(input.lat) - slab;
    // The base after the drift line, which is zero whatever happened before.
    const closing = corrected[2] - (corrected[2] - corrected[0]) - corrected[0];
    // Everything that the page or the test wants to see.
    return { tripod: FREE_AIR * STATION.tripod, tide: used[1], drift, latitude: normal(input.lat) - normal(BASE.lat), freeAir, slab, anomaly, closing, cosMoon: truth[1].cosMoon };
  };

  // Node has a module object and no page; the test stops here.
  if (typeof document === "undefined") {
    // Hand the function to the test.
    module.exports = { solve, tide, normal };
    // Nothing below works without a page.
    return;
  }

  // The page exists in two languages, and this script serves both.
  const language = document.documentElement.lang;
  // Both sentences stand side by side, so that nobody changes only one.
  const say = (english, portuguese) => (language === "pt-BR" ? portuguese : english);
  // Decimal commas in Portuguese, decimal points in English.
  const nice = (value, digits) => value.toLocaleString(language, { minimumFractionDigits: digits, maximumFractionDigits: digits });
  // Short name for the many look-ups below.
  const find = (id) => document.getElementById(id);
  // The sliders and how each value is written.
  const sliders = {
    // North and south in words, because signs are easy to miss.
    lat: (v) => `${nice(Math.abs(v), 1)}° ${v < 0 ? say("south", "sul") : v > 0 ? say("north", "norte") : say("(equator)", "(equador)")}`,
    // Metres above sea level.
    alt: (v) => `${nice(v, 0)} m`,
    // Decimal hours become a clock.
    hour: (v) => `${String(Math.floor(v)).padStart(2, "0")}:${String(Math.round((v % 1) * 60)).padStart(2, "0")}`,
    // The sign is always shown.
    drift: (v) => `${v > 0 ? "+" : ""}${nice(v, 3)} ${say("mGal per hour", "mGal por hora")}`,
    // Zero is the right value.
    error: (v) => (v === 0 ? say("none", "nenhum") : `${v > 0 ? "+" : ""}${nice(v, 1)} m`),
    // Two decimals, as geologists write it.
    density: (v) => `${nice(v, 2)} g/cm³`,
  };
  // Name in the list, name in the result and colour of each bar.
  const rows = [
    // The smallest one of most surveys.
    [say("Tripod", "Tripé"), "tripod", "#38bdf8"],
    // The one with the Moon.
    [say("Tide", "Maré"), "tide", "#facc15"],
    // The one of the instrument.
    [say("Drift", "Deriva"), "drift", "#f87171"],
    // Smooth Earth, against the base.
    [say("Latitude", "Latitude"), "latitude", "#c084fc"],
    // The largest one on a mountain.
    [say("Free air", "Ar livre"), "freeAir", "#6ee7b7"],
    // The one with a choice in it.
    [say("Rock slab", "Placa de rocha"), "slab", "#fb923c"],
  ];
  // Minus sign and fixed decimals, so that numbers do not jump.
  const write = (value, digits = 3) => `${value < -0.5 * 10 ** -digits ? "−" : "+"}${nice(Math.abs(value), digits)}`;

  // The list is built once; later only widths and numbers change.
  find("sizes").innerHTML = rows
    // All text here is fixed, so there is nothing to escape.
    .map(([label, key, tone]) => `<li><span>${label}</span><i aria-hidden="true"><b id="b-${key}" style="--tone:${tone}"></b></i><output id="v-${key}"></output></li>`)
    // One text for the browser.
    .join("");

  // Moon and hill in one small drawing.
  const drawSky = (input, result) => {
    // Height of the Moon over the horizon, in degrees.
    const height = 90 - Math.acos(result.cosMoon) / RAD;
    // The horizon lies at 120; the Moon goes up to 20 and down to 165.
    const moonY = 120 - height * (height > 0 ? 1.1 : 0.5);
    // Morning on the left, evening on the right.
    const moonX = 30 + ((input.hour - LEAVE) / (RETURN - LEAVE)) * 300;
    // The hill grows with the height of the station.
    const top = 118 - (input.alt / 5000) * 70;
    // Below the horizon the Moon is pale, but it still pulls.
    const glow = height > 0 ? 1 : 0.35;
    // The words say what the picture shows.
    const words = height > 0
      // Above the horizon people can see it.
      ? say(`Moon ${nice(height, 0)}° above the horizon`, `Lua ${nice(height, 0)}° acima do horizonte`)
      // Below the horizon they forget it.
      : say(`Moon ${nice(-height, 0)}° below the horizon`, `Lua ${nice(-height, 0)}° abaixo do horizonte`);
    // The drawing in layers, from back to front.
    find("sky").innerHTML = [
      // Three beds of rock under everything.
      '<path d="M0 122H360V170H0z" fill="#33251c"/><path d="M0 142H360V170H0z" fill="#4a3226"/><path d="M0 157H360V170H0z" fill="#6b4430"/>',
      // The hill, whose top follows the height slider.
      `<path d="M60 122C130 122 145 ${top} 180 ${top}S230 122 300 122z" fill="#7a5238"/>`,
      // A wide pale ring makes the Moon glow.
      `<circle cx="${moonX}" cy="${moonY}" r="20" fill="#facc15" opacity="${glow * 0.18}"/>`,
      // The Moon itself, over or under the ground.
      `<circle cx="${moonX}" cy="${moonY}" r="11" fill="#fde68a" opacity="${glow}"/>`,
      // The meter stands on its tripod at the top.
      `<path d="M173 ${top}l7 -10 7 10M174 ${top - 20}h12v10h-12z" fill="#0b0a09" stroke="#6ee7b7" stroke-width="2"/>`,
      // The words repeat what the picture shows.
      `<text x="12" y="22" fill="#faf6f1" font-size="14">${words}</text>`,
      // One text for the browser, without commas between the parts.
    ].join("");
    // Screen readers get the same sentence.
    find("sky").setAttribute("aria-label", `${say("Station at", "Estação a")} ${nice(input.alt, 0)} m. ${words}.`);
  };

  // The sentence that teaches: what is wrong, and whether the loop shows it.
  const judge = (input, result) => {
    // Distance to the hidden value.
    const gap = result.anomaly - HIDDEN;
    // A thousandth of a mGal is far below the dial.
    const wrong = Math.abs(gap) >= 0.0005;
    // Which mistakes are switched on.
    const reasons = [];
    // The clock moves the Moon.
    if (input.clock === "sign") reasons.push(say("the clock has lost its minus sign", "o relógio perdeu o sinal de menos"));
    // Without tide the wave stays in the data.
    if (input.clock === "none") reasons.push(say("the tide was not corrected", "a maré não foi corrigida"));
    // Height acts through the gradient.
    const metres = nice(Math.abs(input.error), 1);
    // Too high first.
    if (input.error > 0) reasons.push(say(`the height is ${metres} m too high`, `a altitude está ${metres} m acima do certo`));
    // Too low is the same slope with the other sign.
    if (input.error < 0) reasons.push(say(`the height is ${metres} m too low`, `a altitude está ${metres} m abaixo do certo`));
    // Density acts through the slab.
    if (input.density !== ROCK) reasons.push(say("the assumed density is not the density of the rock", "a densidade adotada não é a da rocha"));
    // Red frame only when the answer is wrong.
    find("verdict").dataset.wrong = String(wrong);
    // A mistake can hide by chance, and the text must not call that right.
    const why = reasons.join(say(" and ", " e "));
    // No mistake: the reduction must always find the hidden value.
    const good = say("Right: the hidden −100 mGal is found, wherever you put the station.", "Certo: os −100 mGal escondidos são encontrados, onde quer que esteja a estação.");
    // A mistake with no effect at this hour or height.
    const chance = say(`By chance the answer is right to 0.001 mGal, although ${why}.`, `Por acaso a resposta está certa até 0,001 mGal, embora ${why}.`);
    // The base always agrees with itself, and that is the trap.
    const fault = say(
      // The size, the cause and the silence of the loop.
      `Wrong by ${write(gap)} mGal, because ${why}. The base still closes at 0.000: the loop cannot see this mistake.`,
      // The same three facts.
      `Erro de ${write(gap)} mGal, porque ${why}. A base ainda fecha em 0,000: o circuito não enxerga esse erro.`,
    );
    // One of the three sentences.
    find("verdict").textContent = wrong ? fault : reasons.length ? chance : good;
  };

  // Read the controls, solve, and write everything.
  const update = () => {
    // The select is the only control that is not a number.
    const input = { clock: find("s-clock").value };
    // Each slider gives one number.
    for (const [name, words] of Object.entries(sliders)) {
      // Text from the page becomes a number.
      input[name] = Number(find(`s-${name}`).value);
      // The value beside the label.
      find(`o-${name}`).textContent = words(input[name]);
      // Screen readers read the words and not the bare number.
      find(`s-${name}`).setAttribute("aria-valuetext", words(input[name]));
    }
    // The whole experiment.
    const result = solve(input);
    // One bar per correction.
    for (const [, key] of rows) {
      // From 0.001 to 1,000 there are six factors of ten; smaller values have no bar.
      const share = Math.max(0, Math.min(1, (Math.log10(Math.abs(result[key]) || 1e-9) + 3) / 6));
      // Width as a share of the track.
      find(`b-${key}`).style.width = `${share * 100}%`;
      // The exact number beside it.
      find(`v-${key}`).textContent = write(result[key]);
    }
    // The answer, with its unit.
    find("o-answer").textContent = `${write(result.anomaly)} mGal`;
    // Always zero, which is the point.
    find("o-close").textContent = `${nice(Math.abs(result.closing), 3)} mGal`;
    // The picture follows.
    drawSky(input, result);
    // The sentence comes last.
    judge(input, result);
  };

  // Every control reacts while it moves.
  for (const control of document.querySelectorAll("#simulator input, #simulator select")) {
    // "input" fires for mouse, touch and keyboard.
    control.addEventListener("input", update);
  }
  // Back to the values in the markup.
  find("s-reset").addEventListener("click", () => {
    // Sliders know their first value.
    for (const name of Object.keys(sliders)) find(`s-${name}`).value = find(`s-${name}`).defaultValue;
    // The first option is the right clock.
    find("s-clock").value = "right";
    // Show the result.
    update();
  });
  // The first picture, before anybody touches a control.
  update();
})();
