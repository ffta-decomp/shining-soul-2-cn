const en = document.documentElement.lang === "en";
const t = (zh, english) => (en ? english : zh);
const $ = (s) => document.querySelector(s);
const tiers = [1, 2, 3, 4, 5, 6, 7];
const load = async (file) => {
  const res = await fetch(file);
  if (!res.ok) throw Error(file);
  return res.json();
};
const [data, catalog] = await Promise.all(
  ["charge-data.json", "calculator-data.json"].map(load),
).catch((err) => {
  $("#results").textContent = t(
    "数据读取失败，请刷新重试。",
    "Could not load the tables. Reload to retry.",
  );
  throw err;
});
const jobs = en
  ? [
      "Warrior",
      "Wizard",
      "Archer",
      "Dragonute",
      "Priestess",
      "Fighter",
      "Dark Wizard",
      "Ninja",
    ]
  : catalog.classes.map((c) => c.name);
const names = en
  ? [
      [
        "Sword",
        "Axe",
        "Spear",
        "Shield",
        "Armor",
        "Item boost",
        "Counter",
        "Tactics",
      ],
      [
        "Staff",
        "Fire",
        "Ice",
        "Lightning",
        "Cyclone",
        "Flame",
        "Magic shield",
        "Meditation",
      ],
      [
        "Bow",
        "Spear",
        "Range",
        "Charm",
        "Anti-air",
        "Summon",
        "Critical",
        "Recovery",
      ],
      [
        "Axe",
        "Flail",
        "Shield",
        "Armor",
        "Break armor",
        "Breath",
        "Weaken",
        "Magic resistance",
      ],
      [
        "Staff",
        "Flail",
        "Heal",
        "Protection",
        "Resistance",
        "Blessing",
        "Light shield",
        "Meditation",
      ],
      [
        "Claw",
        "Knife",
        "Dodge",
        "Critical",
        "Counter",
        "Fighting spirit",
        "Stun",
        "Recovery",
      ],
      [
        "Staff",
        "Dark breath",
        "Poison burst",
        "Dark ring",
        "Transform",
        "Sword dance",
        "Drain",
        "Meditation",
      ],
      [
        "Sword",
        "Knife",
        "Critical",
        "Falling objects",
        "Shadow bind",
        "Speed",
        "Decoy",
        "Assassination",
      ],
    ]
  : catalog.skill_names;
const codes = jobs.flatMap((_, i) => names[i].map((_, j) => String(i) + j));
const name = (k) => names[k[0]][k[1]];
const label = (k) => jobs[k[0]] + " · " + name(k);
const title = (k) => name(k) + "<small>" + jobs[k[0]] + "</small>";
const fmt = (n) => String(+n.toFixed(6));
const letters = (k) => String.fromCharCode(65 + Number(k[0])) + (+k[1] + 1);
const sum = (values) => values.reduce((a, b) => a + b, 0);
const opt = (k, s) => '<option value="' + k + '">' + s + "</option>";
const editions = {
  0: t("欧版原版", "Original EU"),
  10: "Plus 0.10A",
  11: t("Plus 0.11A · 中文网盘", "Plus 0.11A · Chinese cloud"),
};
const params = new URLSearchParams(location.search);
let q = tiers.includes(+params.get("q")) ? +params.get("q") : 7;
$("#filters").innerHTML =
  '<div class="filters"><label>' +
  t("职业", "Class") +
  '<select id="job">' +
  opt("all", t("全部职业", "All classes")) +
  jobs.map((s, i) => opt(i, s)).join("") +
  "</select></label><label>" +
  t("版本", "Edition") +
  '<select id="edition">' +
  Object.entries(editions)
    .map(([k, s]) => opt(k, s))
    .join("") +
  '</select></label><button id="csv">↓ CSV</button></div><div class="tabs">' +
  t("蓄力等级", "Charge tier") +
  tiers
    .map((v) => '<button data-tier="' + v + '">' + v + "</button>")
    .join("") +
  "</div>";
const job = $("#job"),
  edition = $("#edition");
job.value = /^[0-7]$/.test(params.get("job")) ? params.get("job") : "all";
edition.value = ["0", "10", "11"].includes(params.get("edition"))
  ? params.get("edition")
  : "11";
const match = (k) => job.value === "all" || job.value === k[0];
const row = (k, n) =>
  (data.weapons[k][edition.value] || data.weapons[k][0])[n - 1];
const columns = t(
  ["等级", "SP", "段数", "合计", "逐段攻击参数"],
  ["Tier", "SP", "Hits", "Sum", "Power by hit"],
);
const mcols = t(
  ["等级", "SP", "威力因子", "扣血次数", "扣血合计"],
  ["Tier", "SP", "Factor", "HP ticks", "HP lost"],
);
const note = (s) => '<p class="note">' + s + "</p>";
const section = (h, s) => "<section><h2>" + h + "</h2>" + s + "</section>";
const table = (cols, rows, focus = false) =>
  '<div class="sheet" tabindex="0"><table><thead><tr>' +
  cols.map((s) => '<th scope="col">' + s + "</th>").join("") +
  "</tr></thead><tbody>" +
  rows
    .map(
      (r, i) =>
        "<tr" +
        (focus && i === q - 1 ? ' class="focus"' : "") +
        ">" +
        r
          .map(
            (v, j) =>
              "<td" +
              (cols[j] === columns[3]
                ? ' class="power" style="--power:' +
                  Math.min(100, (parseFloat(v) * 100) / 27) +
                  '%"'
                : "") +
              ">" +
              v +
              "</td>",
          )
          .join("") +
        "</tr>",
    )
    .join("") +
  "</tbody></table></div>";
const detail = (s, body) =>
  "<details><summary>" + s + "</summary>" + body + "</details>";
const dr = t(
  "B 为原生基础攻击字段，A = B + (bonus >> 2)，bonus 按有符号数读取。龙人链球前两段各取 B/4，末段才使用 A。",
  "B is the base attack field. A = B + (signed bonus >> 2). Dragonute flails use B/4 on each of the first two hits and A on the last.",
);
function physical(k, n) {
  const a = row(k, n),
    mixed = k === "31";
  const values = a.map((v, i) => fmt(v) + (mixed && i < 2 ? "B" : "A"));
  return [
    n,
    data.sp[n - 1],
    a.length,
    mixed ? fmt(a[2]) + "A + 0.5B" : fmt(sum(a)) + "A",
    values.join(" · "),
  ];
}
const formula = {
  "02": "(q + 18) / 20",
  10: "(q + 8) / 8",
  20: t(
    "每箭按剩余箭数 r 算 (r + 18) / 20，r 从 q+2 降至 1。",
    "Use (r + 18) / 20 per arrow, counting down from q+2 to 1.",
  ),
  31: dr,
  41: "(q + 8) / 7",
  50: "(q + 8) / 8",
  70: "(q + 18) / 20",
  71: t(
    "固定发射五次，每枚按剩余枚数 r 算 (r + 8) / 10，r 从 5 降至 1。",
    "Five shots per charge. Each uses (r + 8) / 10 with r counting down from 5 to 1.",
  ),
};
const knife = {
  0: "(q + 5) / 4",
  10: "(q + 8 − max(0, i − 1)) / 8",
  11: "(q + 8) / 8 × 0.5",
};
function rule(k) {
  if (k === "51" && edition.value === "11") return knife[11] + t("。每转与起手相同。"," · Every spin matches the opener.");
  if (k === "51")
    return (
      knife[edition.value] +
      t(
        "。i 从起手 0 算到第 q+1 圈，空转也推进。",
        " · i runs from 0 for the opener to q+1. Empty spins count.",
      )
    );
  return formula[k] || "(q + 5) / 4";
}
const effects = {
  6: t("防护", "Shield"),
  8: t("基础治疗", "Base heal"),
  9: t("防护", "Protection"),
  10: t("抗性", "Resistance"),
  11: t("祝福", "Buff"),
  16: t("变身", "Transform"),
  20: t("移速", "Speed"),
  21: t("束缚", "Bind"),
};
function spell(k, n) {
  const a = data.magic[k],
    sample = a.samples?.[n - 1];
  const value = a.heal
    ? effects[8] + " " + a.heal[n - 1]
    : a.coef
      ? a.coef * (n + 1)
      : effects[a.id];
  return [n, a.sp[n - 1], value, sample?.[0] ?? "—", sample?.[1] ?? "—"];
}
const all = t("技能", "Skill");
function render() {
  const selected = codes.filter(match);
  const weapons = selected.filter((k) => data.weapons[k]);
  const spells = selected.filter((k) => data.magic[k]);
  const other = selected.filter((k) => !data.magic[k] && !data.weapons[k]);
  const page = new URL(location.href);
  for (const [k, v] of Object.entries({
    job: job.value,
    q,
    edition: edition.value,
  }))
    page.searchParams.set(k, v);
  history.replaceState(null, "", page);
  document
    .querySelectorAll("[data-tier]")
    .forEach((b) =>
      b.setAttribute("aria-pressed", Number(b.dataset.tier) === q),
    );
  const heading = t(q + " 级蓄力", "Tier " + q);
  const list = (keys, cols, fn) =>
    table(
      [all, ...cols.slice(1)],
      keys.map((k) => [title(k), ...fn(k, q).slice(1)]),
    );
  let html = note(
    t(
      "版本切换仅影响格斗家匕首。中文版网盘为 0.11A，GitHub 补丁为 0.10A。",
      "Only Fighter knives change between editions. Chinese cloud release 0.11A. GitHub patches 0.10A.",
    ),
  );
  html += section(
    heading + t(" · 武器", " · Weapons"),
    list(weapons, columns, physical),
  );
  html += note(
    t(
      "段数按完整动作的攻击窗口或发射数统计。合计为逐段攻击参数之和，未计防御、暴击、属性、取整、匕首后置修正和落空。左右滑动可查看每一段。",
      "Hits count attack windows or shots. Sums exclude defense, criticals, elements, rounding, knife post-scaling and misses. Scroll horizontally for the sequence.",
    ),
  );
  html += note(dr);
  html +=
    '<div class="panel"><h2>' +
    t("逐级对照 · 武器", "All weapon tiers") +
    "</h2>" +
    note(
      t(
        "展开技能查看 1～7 级。q 为本次蓄力等级。同一动作可击中多个敌人。",
        "Expand a skill for tiers 1–7. q is the charge tier. One action can hit several targets.",
      ),
    ) +
    weapons
      .map((k) =>
        detail(
          letters(k) + "　" + label(k),
          note(rule(k)) +
            table(
              columns,
              tiers.map((n) => physical(k, n)),
              true,
            ),
        ),
      )
      .join("") +
    "</div>";
  if (spells.length) {
    html += section(
      heading + t(" · 法术与忍术", " · Spells and ninja arts"),
      list(spells, mcols, spell),
    );
    html += note(
      t(
        "威力因子是法术公式中的一项，不能与武器 A 相加。扣血次数与合计为一次训练场样本，包含持续伤害。破折号表示该技能没有独立的直接伤害样本。",
        "Factor is one term in spell damage, not weapon power. HP ticks and loss show one training sample including damage over time. A dash means no separate direct damage sample.",
      ),
    );
    html +=
      '<div class="panel"><h2>' +
      t("逐级对照 · 法术与忍术", "All spell and ninja tiers") +
      "</h2>" +
      spells
        .map((k) =>
          detail(
            letters(k) + "　" + label(k),
            note(
              data.magic[k].id === 4
                ? t(
                    "旋风各级命中上限为 2、3、4、5、6、6、6。",
                    "Cyclone hit limits are 2, 3, 4, 5, 6, 6, 6.",
                  )
                : data.magic[k].coef
                  ? data.magic[k].coef + " × (q + 1)"
                  : effects[data.magic[k].id],
            ) +
              table(
                mcols,
                tiers.map((n) => spell(k, n)),
                true,
              ),
          ),
        )
        .join("") +
      "</div>";
  }
  html += section(
    t("无独立蓄力档位", "No separate charge tiers"),
    note(
      t(
        "下列技能通过被动、触发或其他动作生效，没有可单独选择的七档蓄力。",
        "These skills are passive, triggered or tied to other actions. They have no separate seven-tier release.",
      ),
    ) +
      jobs
        .map((job, i) =>
          other.some((k) => +k[0] === i)
            ? '<div class="skills"><b>' +
              job +
              "</b>" +
              other
                .filter((k) => +k[0] === i)
                .map((k) => "<span>" + letters(k) + " " + name(k) + "</span>")
                .join("") +
              "</div>"
            : "",
        )
        .join(""),
  );
  html += section(
    t("数据怎么读", "Reading the tables"),
    [
      t(
        "武器在松开攻击键时按等级扣 SP。装备修正另算。匕首命中后的伤害还要乘 (快照等级 + 5) / 10，快照与蓄力等级可能不同。",
        "Weapon SP is charged on release. Gear can modify costs. Knife damage also scales by (snapshot tier + 5) / 10. The snapshot can differ from q.",
      ),
      t(
        "法术基础伤害按 (术具威力 + 20) × 威力因子 × ⌊√(智力 + 15)⌋ × 随机数 (100～119) ÷ 27000 取整，再计算抗性。落物术按样本的落物分支列示。治疗列出基础回复量。",
        "Base spell damage uses floor((power + 20) × factor × floor(√(INT + 15)) × roll / 27000), with roll 100–119, before resistance. Falling objects uses the sampled variant. Healing shows base recovery.",
      ),
      t(
        "样本取自 Plus 0.11A 中文候选版。满装备存档，训练场单只困难巨人，测试时切换七级术具、固定目标位置并提高目标 HP。每档释放一次，观察 180 帧内 HP 下降的帧数和总量。同帧伤害会合并，持续效果可能超出窗口。样本不随版本切换。",
        "Samples use the Chinese Plus 0.11A candidate, full gear and one Hard giant. Testing selects tier-seven books, holds target position and raises target HP. One cast per tier, counting frames with HP loss over 180 frames. Same-frame events merge and long effects may continue. Samples stay fixed across editions.",
      ),
    ]
      .map(note)
      .join(""),
  );
  $("#results").innerHTML = html;
}
job.onchange = edition.onchange = render;
document.querySelectorAll("[data-tier]").forEach(
  (b) =>
    (b.onclick = () => {
      q = +b.dataset.tier;
      render();
    }),
);
$("#csv").onclick = () => {
  const lines = [
    [t("版本", "Edition"), all, ...columns],
    ...codes
      .filter((k) => match(k) && data.weapons[k])
      .flatMap((k) =>
        tiers.map((n) => [
          editions[edition.value],
          label(k),
          ...physical(k, n),
        ]),
      ),
    [],
    [t("样本", "Sample"), all, ...mcols],
    ...codes
      .filter((k) => match(k) && data.magic[k])
      .flatMap((k) => tiers.map((n) => ["0.11A", label(k), ...spell(k, n)])),
    [],
    [t("无独立蓄力", "No charge"), all],
    ...codes
      .filter((k) => match(k) && !data.weapons[k] && !data.magic[k])
      .map((k) => [letters(k), label(k)]),
  ];
  const blob = new Blob(
    [
      "\uFEFF" +
        lines
          .map((r) =>
            r.map((s) => '"' + String(s).replaceAll('"', '""') + '"').join(","),
          )
          .join("\r\n"),
    ],
    { type: "text/csv;charset=utf-8" },
  );
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "AU2P-charge-" + edition.value + "-" + job.value + ".csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
render();
