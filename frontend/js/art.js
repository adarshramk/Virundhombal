// The four original bowls from the approved prototype.
function bowl(i) {
  let n = i % 4,
    s = 65,
    nxt = () => (s = (s * 16807) % 2147483647) / 2147483647,
    fill = ["#b84817", "#f6dc94", "#f6dfad", "#eef4df"][n];
  let a =
    '<svg viewBox="0 0 160 160" aria-hidden="true"><circle cx="80" cy="80" r="73" fill="#fff8e6"/><circle cx="80" cy="80" r="67" fill="#d2ae73" stroke="#bb9462"/><circle cx="80" cy="80" r="63" fill="' +
    fill +
    '"/>';
  for (let j = 0; j < 375; j++) {
    let r = Math.sqrt(nxt()) * 58,
      h = nxt() * 6.28,
      x = 80 + r * Math.cos(h),
      y = 80 + r * Math.sin(h);
    let col = [
      ["#db671e", "#f09331", "#953614"],
      ["#fffbe2", "#d6ab59", "#fff1b5"],
      ["#fff2c9", "#e6ba7d", "#ffefc5"],
      ["#fff", "#cee2c6", "#e4ecd4"],
    ][n][j % 3];
    a +=
      '<ellipse cx="' +
      x +
      '" cy="' +
      y +
      '" rx="' +
      (n == 1 ? 5 : 3) +
      '" ry="1.6" transform="rotate(' +
      nxt() * 180 +
      " " +
      x +
      " " +
      y +
      ')" fill="' +
      col +
      '" opacity=".75"/>';
  }
  for (let j = 0; j < 18; j++) {
    let t = j * 2.4,
      r = Math.sqrt(j) * 12,
      x = 80 + r * Math.cos(t),
      y = 80 + r * Math.sin(t);
    a +=
      '<g transform="translate(' +
      x +
      " " +
      y +
      ") rotate(" +
      j * 79 +
      ')">' +
      [
        '<rect x="-9" y="-8" width="20" height="19" rx="3" fill="#8c3212"/><rect x="-10" y="-10" width="18" height="17" rx="3" fill="#ffd78c" stroke="#efa23f" stroke-width="2"/>',
        '<ellipse rx="4" ry="1.4" fill="#694627"/>',
        '<path d="M-5 -4 Q-7 7 5 4" fill="none" stroke="#bf732c" stroke-width="5" stroke-linecap="round"/>',
        '<rect x="-6" y="-6" width="12" height="12" fill="#b2d78c" stroke="#658b4c"/>',
      ][n] +
      "</g>";
  }
  for (let j = 0; j < 13; j++)
    a +=
      '<ellipse cx="' +
      (55 + nxt() * 50) +
      '" cy="' +
      (56 + nxt() * 48) +
      '" rx="6" ry="2.6" fill="' +
      (n === 2 ? "#918139" : "#467032") +
      '" transform="rotate(' +
      j * 31 +
      ' 80 80)"/>';
  return a + "</svg>";
}

export const dishes = [
  "paneer-butter-masala",
  "jeera-rice",
  "paal-payasam",
  "cucumber-raita",
  "vegetable-biryani",
  "chapati",
  "vegetable-kurma",
  "gobi-manchurian",
  "vegetable-cutlet",
  "tomato-soup",
  "carrot-halwa",
  "eggless-christmas-cake",
];
export const hues = [
  "#b55931",
  "#488060",
  "#bb7922",
  "#548286",
  "#91374d",
  "#6b6499",
  "#9a8050",
  "#a84c73",
  "#358495",
  "#be583f",
  "#697d36",
  "#775344",
];
const tints = [
  "#f2d7bc",
  "#dce6cf",
  "#f4e2bc",
  "#d6e4df",
  "#f0d7a1",
  "#ead6bf",
  "#e1e6bc",
  "#f2cec1",
  "#e3dcb9",
  "#f2cfc0",
  "#ffddb7",
  "#decacc",
];
function variant(i) {
  if (i < 4) return bowl(i);
  let base = bowl([1, 1, 3, 0, 1, 0, 2, 0][i - 4]);
  let s = base.slice(0, base.indexOf('<circle cx="80" cy="80" r="63"'));
  const circle = (x, y, r, c) =>
    '<circle cx="' + x + '" cy="' + y + '" r="' + r + '" fill="' + c + '"/>';
  const dots = (n, r, c, size = 3) =>
    Array.from({ length: n }, (_, j) =>
      circle(
        80 + Math.cos(j * 7) * Math.sqrt(j / n) * r,
        80 + Math.sin(j * 7) * Math.sqrt(j / n) * r,
        size,
        c[j % c.length],
      ),
    ).join("");
  const leaves = dots(9, 26, ["#43823e", "#73a749"], 4);
  switch (i) {
    case 4:
      return base.replace(
        "</svg>",
        dots(46, 54, ["#d67726", "#f7aa21", "#6b923e", "#a64d24"], 3.8) +
          "</svg>",
      );
    case 5:
      for (let j = 0; j < 3; j++)
        s +=
          '<g transform="translate(' +
          (j - 1) * 6 +
          " " +
          (1 - j) * 6 +
          ')">' +
          circle(80, 80, 54, "#ad642c") +
          circle(80, 78, 52, "#edba69") +
          dots(65, 47, ["#d6903e", "#ad682e", "#f9d893"], 2 + j / 3) +
          "</g>";
      break;
    case 6:
      s +=
        circle(80, 80, 63, "#e2c565") +
        dots(74, 55, ["#da791e", "#809940", "#ffedb9", "#759041"], 6) +
        leaves;
      break;
    case 7:
      s +=
        circle(80, 80, 63, "#80341e") +
        dots(34, 52, ["#ae411b", "#d55826", "#932815"], 11) +
        dots(50, 54, ["#74a035", "#edaf52"], 2);
      break;
    case 8:
      s += circle(80, 80, 63, "#799345");
      for (let [x, y] of [
        [80, 48],
        [51, 96],
        [109, 96],
      ])
        s +=
          '<g transform="translate(' +
          (x - 80) +
          " " +
          (y - 80) +
          ')">' +
          circle(80, 80, 27, "#883c13") +
          circle(80, 78, 24, "#cf7524") +
          dots(46, 22, ["#f9af44", "#a84c13"], 2) +
          "</g>";
      break;
    case 9:
      s +=
        circle(80, 80, 63, "#c94724") +
        '<path d="M79 80q10 -13 17 1t-22 18T49 71T93 45T122 93" fill="none" stroke="#ffe2ad" stroke-width="5" stroke-linecap="round"/>' +
        leaves;
      break;
    case 10:
      return base
        .replaceAll("#f6dfad", "#d85314")
        .replaceAll("#fff2c9", "#fc7c15")
        .replaceAll("#e6ba7d", "#ee6713")
        .replaceAll("#bf732c", "#ffe4ac");
    case 11:
      s +=
        circle(80, 80, 61, "#673b27") +
        circle(80, 77, 57, "#874833") +
        dots(120, 52, ["#582b21", "#ae6743", "#ffcda2", "#c73529"], 2.8) +
        dots(8, 39, ["#c0231a"], 6) +
        '<path d="M80 80L137 57L142 97Z" fill="#f4d6aa"/>';
      break;
  }
  return s + "</svg>";
}
const drawings = dishes.map((_, i) => variant(i));
export function art(id) {
  const i = Math.max(0, dishes.indexOf(id));
  return (
    '<div class="art" style="--t:' + tints[i] + '">' + drawings[i] + "</div>"
  );
}
