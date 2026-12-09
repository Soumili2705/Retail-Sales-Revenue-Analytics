"""Optional one-command runner. SQL is the core of the project."""
import argparse
import csv
import html
import json
import re
import sqlite3
from datetime import date
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HEADER = ['Transaction ID', 'Date', 'Customer ID', 'Gender', 'Age',
          'Product Category', 'Quantity', 'Price per Unit', 'Total Amount']
COLUMNS = ['transaction_id', 'sale_date', 'customer_id', 'gender', 'age',
           'product_category', 'quantity', 'unit_price', 'total_amount']
POWERBI_COLUMNS = COLUMNS + ['sales_month', 'age_group', 'transaction_tier']
POWERBI_SELECT = """
    SELECT transaction_id, sale_date, customer_id, gender, age,
           product_category, quantity, unit_price, total_amount,
           SUBSTR(CAST(sale_date AS VARCHAR(10)), 1, 7) AS sales_month,
           CASE WHEN age < 25 THEN 'Under 25'
                WHEN age < 40 THEN '25-39'
                WHEN age < 55 THEN '40-54'
                ELSE '55+' END AS age_group,
           CASE WHEN total_amount >= 1000 THEN 'Large (>= 1000)'
                ELSE 'Standard (< 1000)' END AS transaction_tier
    FROM retail_sales
    ORDER BY transaction_id
"""


def load_rows(path):
    """Load and validate transaction rows from the source CSV."""
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != HEADER:
            raise ValueError('CSV columns do not match the Kaggle dataset.')
        rows = []
        for line, r in enumerate(reader, 2):
            try:
                if any(r[k] is None or not r[k].strip() for k in HEADER):
                    raise ValueError('Missing field')
                price, amount = Decimal(r[HEADER[7]]), Decimal(r[HEADER[8]])
                if not price.is_finite() or not amount.is_finite():
                    raise ValueError('Invalid money value')
                rows.append((int(r[HEADER[0]]), date.fromisoformat(r[HEADER[1]]).isoformat(),
                             r[HEADER[2]].strip(), r[HEADER[3]].strip(), int(r[HEADER[4]]),
                             r[HEADER[5]].strip(), int(r[HEADER[6]]), float(price), float(amount)))
            except (ValueError, ArithmeticError) as e:
                raise ValueError(f'CSV line {line}: {e}') from e
        if not rows:
            raise ValueError('CSV is empty.')
        return rows


def export_csv(path, headers, rows):
    """Write query or clean dataset rows to a UTF-8 CSV file."""
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def _safe_json(obj):
    """Serialize JSON safely for embedding inside an HTML script tag."""
    return (
        json.dumps(obj, separators=(',', ':'))
        .replace('<', '\\u003c')
        .replace('>', '\\u003e')
        .replace('&', '\\u0026')
    )


def _build_query_tables(reports):
    """Render collapsible HTML details blocks for all 12 SQL query results."""
    esc = html.escape
    tables = []
    for title, sql, columns, rows in reports:
        heads = ''.join(f'<th>{esc(c)}</th>' for c in columns)
        body = ''.join(
            '<tr>' + ''.join(f'<td>{esc(str(v))}</td>' for v in r) + '</tr>'
            for r in rows
        )
        tables.append(
            f'<details><summary>{esc(title)} — {len(rows)} result rows</summary>'
            f'<pre>{esc(sql)}</pre>'
            f'<div class="scroll"><table><thead><tr>{heads}</tr></thead>'
            f'<tbody>{body}</tbody></table></div></details>'
        )
    return ''.join(tables)


def make_dashboard(path, reports, mode, powerbi_rows):
    """Generate an interactive HTML dashboard backed by the SQLite dataset."""
    esc = html.escape
    # Compact row tuple: [month, category, gender, age_group, quantity, total_amount, customer_id, tier]
    compact_rows = [
        [r[9], r[5], r[3], r[10], r[6], r[8], r[2], r[11]]
        for r in powerbi_rows
    ]
    tables_html = _build_query_tables(reports)
    data_json = _safe_json(compact_rows)
    dashboard_html = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Retail Sales &amp; Revenue Analytics</title>
<style>
  :root {{
    --bg: #f1f5f9;
    --card: #ffffff;
    --ink: #0f172a;
    --muted: #475569;
    --border: #cbd5e1;
    --accent: #0f766e;
    --accent-soft: #ccfbf1;
    --accent-2: #1d4ed8;
    --track: #e2e8f0;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font: 14px/1.5 system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
    color: var(--ink);
    background: var(--bg);
    margin: 0;
  }}
  main {{ max-width: 1140px; margin: 0 auto; padding: 24px 20px 40px; }}
  header {{
    display: flex; flex-wrap: wrap; justify-content: space-between;
    align-items: flex-start; gap: 12px; margin-bottom: 14px;
  }}
  h1 {{ margin: 0 0 4px; font-size: 24px; letter-spacing: -0.02em; }}
  h2 {{ margin: 0 0 12px; font-size: 16px; color: var(--ink); }}
  .subtitle {{ margin: 0; color: var(--muted); font-size: 13px; }}
  .badge {{
    display: inline-flex; align-items: center; gap: 6px;
    background: #e0f2fe; color: #0369a1; border: 1px solid #bae6fd;
    border-radius: 999px; padding: 5px 12px; font-size: 12px; font-weight: 600;
  }}
  .note {{
    background: #fef3c7; border: 1px solid #fde68a; color: #78350f;
    padding: 11px 14px; border-radius: 8px; margin: 0 0 16px; font-size: 13px;
  }}
  .filters {{
    background: var(--card); border: 1px solid var(--border); border-radius: 10px;
    padding: 14px 16px; margin-bottom: 16px;
    display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
    gap: 12px; align-items: end;
  }}
  .field label {{
    display: block; font-size: 11px; font-weight: 700; text-transform: uppercase;
    letter-spacing: 0.04em; color: var(--muted); margin-bottom: 4px;
  }}
  .field select {{
    width: 100%; padding: 7px 10px; border: 1px solid var(--border);
    border-radius: 7px; background: #fff; color: var(--ink); font: inherit;
  }}
  .filter-actions {{ display: flex; gap: 8px; align-items: center; justify-content: flex-end; }}
  button.reset {{
    padding: 8px 14px; border-radius: 7px; border: 1px solid var(--border);
    background: #f8fafc; color: var(--ink); font: inherit; font-weight: 600;
    cursor: pointer;
  }}
  button.reset:hover {{ background: #e2e8f0; }}
  .status-bar {{
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    gap: 8px; margin-bottom: 14px; font-size: 13px; color: var(--muted);
  }}
  .cards {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
    gap: 12px; margin-bottom: 16px;
  }}
  .kpi, .panel, details {{
    background: var(--card); border: 1px solid var(--border);
    border-radius: 10px; padding: 16px;
  }}
  .kpi small {{ display: block; color: var(--muted); font-weight: 600; font-size: 12px; }}
  .kpi strong {{ display: block; font-size: 25px; margin-top: 6px; letter-spacing: -0.02em; }}
  .kpi span.sub {{ display: block; margin-top: 4px; font-size: 12px; color: var(--muted); }}
  .grid-2 {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
    gap: 14px; margin-bottom: 14px;
  }}
  .hint {{ font-size: 12px; color: var(--muted); font-weight: 400; margin-left: 6px; }}
  .barrow {{
    display: grid; grid-template-columns: 110px 1fr 120px; gap: 10px;
    align-items: center; margin: 8px 0; padding: 4px 6px; border-radius: 6px;
    cursor: pointer; transition: background 0.15s;
  }}
  .barrow:hover {{ background: #f8fafc; }}
  .barrow.active {{ background: var(--accent-soft); outline: 1px solid var(--accent); }}
  .barrow .lbl {{ font-weight: 600; font-size: 13px; }}
  .barrow .val {{ text-align: right; font-variant-numeric: tabular-nums; font-size: 13px; }}
  .barrow .val small {{ display: block; color: var(--muted); font-size: 11px; }}
  .track {{ background: var(--track); border-radius: 6px; overflow: hidden; height: 16px; }}
  .bar {{
    background: linear-gradient(90deg, #0f766e, #14b8a6);
    height: 100%; border-radius: 6px; transition: width 0.2s ease;
  }}
  .bar.blue {{ background: linear-gradient(90deg, #1d4ed8, #3b82f6); }}
  .month-scroll {{ overflow-x: auto; padding-bottom: 4px; }}
  .month-chart {{
    display: grid; grid-auto-flow: column; grid-auto-columns: minmax(52px, 1fr);
    gap: 8px; align-items: end; min-height: 175px; padding-top: 10px;
  }}
  .mcol {{
    display: flex; flex-direction: column; align-items: center; justify-content: flex-end;
    cursor: pointer; padding: 4px 3px; border-radius: 6px;
  }}
  .panel-full {{ margin-bottom: 14px; }}
  .mcol:hover {{ background: #f8fafc; }}
  .mcol.active {{ background: var(--accent-soft); outline: 1px solid var(--accent); }}
  .mval {{ font-size: 10px; color: var(--muted); margin-bottom: 4px; font-variant-numeric: tabular-nums; }}
  .mtrack {{
    width: 100%; max-width: 34px; height: 120px; background: var(--track);
    border-radius: 5px; display: flex; align-items: flex-end; overflow: hidden;
  }}
  .mbar {{ width: 100%; background: linear-gradient(180deg, #0d9488, #0f766e); border-radius: 5px; transition: height 0.2s ease; }}
  .mlbl {{ font-size: 11px; color: var(--ink); margin-top: 6px; font-weight: 600; }}
  details {{ margin-bottom: 10px; padding: 12px 16px; }}
  summary {{ cursor: pointer; font-weight: 600; }}
  pre {{
    white-space: pre-wrap; background: #f8fafc; border: 1px solid #e2e8f0;
    border-radius: 6px; padding: 10px 12px; font-size: 12px; overflow: auto;
  }}
  table {{ border-collapse: collapse; width: 100%; font-size: 13px; }}
  th, td {{ text-align: left; padding: 7px 10px; border-bottom: 1px solid #e2e8f0; }}
  th {{ font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.03em; }}
  .scroll {{ overflow: auto; }}
  .section-title {{ margin: 22px 0 10px; font-size: 18px; }}
  footer {{ color: var(--muted); margin-top: 22px; font-size: 12px; }}
</style>
</head>
<body>
<main>
  <header>
    <div>
      <h1>Retail Sales &amp; Revenue Analytics</h1>
      <p class="subtitle">SQLite execution report | {esc(mode)} | All {len(reports)} SQL queries passed</p>
    </div>
    <span class="badge" id="filter-badge">Showing all rows</span>
  </header>
  <p class="note">Fictional retail data. Currency is unspecified in the source. Interactive HTML dashboard powered by validated SQLite data (export CSVs for BI tools are in <code>output/retail_sales_powerbi.csv</code>).</p>

  <section class="filters" aria-label="Dashboard filters">
    <div class="field">
      <label for="f-cat">Product Category</label>
      <select id="f-cat"><option value="">All Categories</option></select>
    </div>
    <div class="field">
      <label for="f-gender">Gender</label>
      <select id="f-gender"><option value="">All Genders</option></select>
    </div>
    <div class="field">
      <label for="f-age">Age Group</label>
      <select id="f-age"><option value="">All Age Groups</option></select>
    </div>
    <div class="field">
      <label for="f-month">Sales Month</label>
      <select id="f-month"><option value="">All Months</option></select>
    </div>
    <div class="field">
      <label for="f-tier">Transaction Size</label>
      <select id="f-tier"><option value="">All Transactions</option></select>
    </div>
    <div class="filter-actions">
      <button type="button" class="reset" id="btn-reset">Reset Filters</button>
    </div>
  </section>

  <div class="status-bar">
    <span id="active-summary">No active filters. Click any dropdown or chart bar to cross-filter.</span>
  </div>

  <div class="cards" id="kpi-cards"></div>

  <div class="grid-2">
    <section class="panel">
      <h2>Sales by Category <span class="hint">(click bar to filter)</span></h2>
      <div id="chart-cat"></div>
    </section>
    <section class="panel">
      <h2>Sales by Age Group <span class="hint">(click bar to filter)</span></h2>
      <div id="chart-age"></div>
    </section>
  </div>

  <section class="panel panel-full">
    <h2>Monthly Sales Trend <span class="hint">(click month to filter)</span></h2>
    <div class="month-scroll">
      <div class="month-chart" id="chart-month"></div>
    </div>
  </section>

  <section class="panel panel-full">
    <h2>Category &amp; Gender Breakdown</h2>
    <div class="scroll">
      <table>
        <thead><tr><th>Category</th><th>Gender</th><th>Transactions</th><th>Total Sales</th></tr></thead>
        <tbody id="tbl-cat-gender"></tbody>
      </table>
    </div>
  </section>

  <h2 class="section-title">Verified SQL Queries &amp; Outputs (Full Unfiltered SQLite Results)</h2>
  {tables_html}

  <footer>Dataset: Mohammad Talib, Kaggle Retail Sales Dataset (CC0 reported). Executed locally via 01_schema.sql, 02_quality_checks.sql, and 03_sales_analysis.sql.</footer>
</main>
<script>
const ROWS = {data_json};
const AGE_ORDER = ['Under 25', '25-39', '40-54', '55+'];
const state = {{ cat: '', gender: '', age: '', month: '', tier: '' }};

const uniqueSorted = (idx, fixedOrder) => {{
  const vals = Array.from(new Set(ROWS.map(r => r[idx])));
  if (fixedOrder) return fixedOrder.filter(v => vals.includes(v));
  return vals.sort();
}};

const allCats = uniqueSorted(1);
const allGenders = uniqueSorted(2);
const allAges = uniqueSorted(3, AGE_ORDER);
const allMonths = uniqueSorted(0);
const allTiers = uniqueSorted(7);
const totalBaselineSales = ROWS.reduce((s, r) => s + r[5], 0);

const fmtInt = n => new Intl.NumberFormat('en-US').format(n);
const fmtMoney = (n, forceDec = true) => new Intl.NumberFormat('en-US', {{
  minimumFractionDigits: forceDec || !Number.isInteger(n) ? 2 : 0,
  maximumFractionDigits: 2
}}).format(n);
const fmtCompact = n => n >= 1000 ? (n / 1000).toFixed(1) + 'k' : String(Math.round(n));
const esc = s => String(s).replace(/[&<>"']/g, ch => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[ch]));

function populateSelect(id, items) {{
  const sel = document.getElementById(id);
  items.forEach(v => {{
    const opt = document.createElement('option');
    opt.value = v;
    opt.textContent = v;
    sel.appendChild(opt);
  }});
}}

populateSelect('f-cat', allCats);
populateSelect('f-gender', allGenders);
populateSelect('f-age', allAges);
populateSelect('f-month', allMonths);
populateSelect('f-tier', allTiers);

function syncControls() {{
  document.getElementById('f-cat').value = state.cat;
  document.getElementById('f-gender').value = state.gender;
  document.getElementById('f-age').value = state.age;
  document.getElementById('f-month').value = state.month;
  document.getElementById('f-tier').value = state.tier;
}}

function toggleFilter(key, val) {{
  state[key] = state[key] === val ? '' : val;
  syncControls();
  render();
}}

function renderBars(containerId, groups, activeVal, filterKey, barClass) {{
  const maxVal = Math.max(...groups.map(g => g.sales), 1);
  const el = document.getElementById(containerId);
  el.innerHTML = groups.map(g => {{
    const pct = (100 * g.sales / maxVal).toFixed(2);
    const share = totalBaselineSales ? (100 * g.sales / totalBaselineSales).toFixed(1) : '0.0';
    const cls = activeVal === g.key ? 'barrow active' : 'barrow';
    return `<div class="${{cls}}" data-key="${{esc(g.key)}}">
      <span class="lbl">${{esc(g.key)}}</span>
      <div class="track"><div class="bar ${{barClass || ''}}" style="width:${{pct}}%"></div></div>
      <span class="val">${{fmtMoney(g.sales)}}<small>${{fmtInt(g.tx)}} tx (${{share}}%)</small></span>
    </div>`;
  }}).join('');
  el.querySelectorAll('.barrow').forEach(row => {{
    row.addEventListener('click', () => toggleFilter(filterKey, row.dataset.key));
  }});
}}

function render() {{
  const filtered = ROWS.filter(r =>
    (!state.month || r[0] === state.month) &&
    (!state.cat || r[1] === state.cat) &&
    (!state.gender || r[2] === state.gender) &&
    (!state.age || r[3] === state.age) &&
    (!state.tier || r[7] === state.tier)
  );

  const tx = filtered.length;
  const customers = new Set(filtered.map(r => r[6])).size;
  const units = filtered.reduce((s, r) => s + r[4], 0);
  const sales = filtered.reduce((s, r) => s + r[5], 0);
  const avg = tx ? sales / tx : 0;
  const shareOfAll = totalBaselineSales ? (100 * sales / totalBaselineSales).toFixed(1) : '0.0';

  document.getElementById('filter-badge').textContent = `Showing ${{fmtInt(tx)}} of ${{fmtInt(ROWS.length)}} transactions`;
  const activeLabels = [
    state.cat && `Category: ${{state.cat}}`,
    state.gender && `Gender: ${{state.gender}}`,
    state.age && `Age: ${{state.age}}`,
    state.month && `Month: ${{state.month}}`,
    state.tier && `Size: ${{state.tier}}`
  ].filter(Boolean);
  document.getElementById('active-summary').textContent = activeLabels.length
    ? `Active filters — ${{activeLabels.join(' | ')}} (${{shareOfAll}}% of total sales)`
    : 'No active filters. Click any dropdown or chart bar to cross-filter.';

  document.getElementById('kpi-cards').innerHTML = [
    ['Transactions', fmtInt(tx), `${{shareOfAll}}% of total revenue`],
    ['Customers', fmtInt(customers), 'Distinct customer IDs'],
    ['Units Sold', fmtInt(units), tx ? `${{(units / tx).toFixed(2)}} avg units/tx` : '0.00 avg units/tx'],
    ['Total Sales', fmtMoney(sales, false), 'Unspecified currency'],
    ['Average Transaction Value', fmtMoney(avg, true), 'Total sales / transactions']
  ].map(([k, v, s]) => `<div class="kpi"><small>${{k}}</small><strong>${{v}}</strong><span class="sub">${{s}}</span></div>`).join('');

  const groupSum = (keys, idx) => keys.map(k => {{
    const sub = filtered.filter(r => r[idx] === k);
    return {{ key: k, tx: sub.length, sales: sub.reduce((s, r) => s + r[5], 0) }};
  }}).sort((a, b) => b.sales - a.sales || a.key.localeCompare(b.key));

  renderBars('chart-cat', groupSum(allCats, 1), state.cat, 'cat', '');
  renderBars('chart-age', groupSum(allAges, 3), state.age, 'age', 'blue');

  const monthData = allMonths.map(m => {{
    const sub = filtered.filter(r => r[0] === m);
    return {{ key: m, tx: sub.length, sales: sub.reduce((s, r) => s + r[5], 0) }};
  }});
  const maxMonth = Math.max(...monthData.map(m => m.sales), 1);
  const mEl = document.getElementById('chart-month');
  mEl.innerHTML = monthData.map(m => {{
    const h = (100 * m.sales / maxMonth).toFixed(2);
    const cls = state.month === m.key ? 'mcol active' : 'mcol';
    const shortLbl = m.key.slice(2);
    return `<div class="${{cls}}" data-key="${{esc(m.key)}}" title="${{esc(m.key)}}: ${{fmtMoney(m.sales)}} (${{m.tx}} tx)">
      <span class="mval">${{fmtCompact(m.sales)}}</span>
      <div class="mtrack"><div class="mbar" style="height:${{h}}%"></div></div>
      <span class="mlbl">${{esc(shortLbl)}}</span>
    </div>`;
  }}).join('');
  mEl.querySelectorAll('.mcol').forEach(col => {{
    col.addEventListener('click', () => toggleFilter('month', col.dataset.key));
  }});

  const cgRows = [];
  allCats.forEach(c => allGenders.forEach(g => {{
    const sub = filtered.filter(r => r[1] === c && r[2] === g);
    cgRows.push({{ c, g, tx: sub.length, sales: sub.reduce((s, r) => s + r[5], 0) }});
  }}));
  document.getElementById('tbl-cat-gender').innerHTML = cgRows.map(r =>
    `<tr><td>${{esc(r.c)}}</td><td>${{esc(r.g)}}</td><td>${{fmtInt(r.tx)}}</td><td>${{fmtMoney(r.sales)}}</td></tr>`
  ).join('');
}}

['f-cat', 'f-gender', 'f-age', 'f-month', 'f-tier'].forEach((id, i) => {{
  const keys = ['cat', 'gender', 'age', 'month', 'tier'];
  document.getElementById(id).addEventListener('change', e => {{
    state[keys[i]] = e.target.value;
    render();
  }});
}});

document.getElementById('btn-reset').addEventListener('click', () => {{
  Object.keys(state).forEach(k => {{ state[k] = ''; }});
  syncControls();
  render();
}});

render();
</script>
</body>
</html>'''
    path.write_text(dashboard_html, encoding='utf-8')


def make_summary_svg(path, reports):
    """Generate a clean aggregated SVG visual summary for GitHub README display."""
    esc = html.escape
    date_cov = reports[0][3][0]
    kpi = reports[4][3][0]
    cats = reports[5][3]
    months = reports[6][3]
    ages = reports[7][3]

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="620" viewBox="0 0 960 620">',
        '<rect width="960" height="620" fill="#f8fafc" rx="12"/>',
        '<rect x="16" y="16" width="928" height="72" rx="10" fill="#0f172a"/>',
        '<text x="36" y="46" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="22" font-weight="700" fill="#ffffff">Retail Sales &amp; Revenue Analytics (SQLite Summary)</text>',
        f'<text x="36" y="70" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="13" fill="#cbd5e1">Dataset coverage: {esc(str(date_cov[1]))} to {esc(str(date_cov[2]))} | 12/12 SQL queries passed | 0 quality issues</text>',
    ]

    kpi_items = [
        ('TRANSACTIONS', f'{kpi[0]:,}'),
        ('CUSTOMERS', f'{kpi[1]:,}'),
        ('UNITS SOLD', f'{kpi[2]:,}'),
        ('TOTAL SALES', f'{kpi[3]:,.0f}'),
        ('AVG ORDER VALUE', f'{kpi[4]:,.2f}'),
    ]
    for idx, (label, val) in enumerate(kpi_items):
        x = 16 + idx * 188
        parts.append(f'<rect x="{x}" y="104" width="176" height="76" rx="8" fill="#ffffff" stroke="#cbd5e1"/>')
        parts.append(f'<text x="{x + 14}" y="128" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="11" font-weight="700" fill="#475569">{esc(label)}</text>')
        parts.append(f'<text x="{x + 14}" y="162" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="24" font-weight="700" fill="#0f172a">{esc(val)}</text>')

    def hbar_panel(x0, y0, width, height, title, rows, color):
        parts.append(f'<rect x="{x0}" y="{y0}" width="{width}" height="{height}" rx="10" fill="#ffffff" stroke="#cbd5e1"/>')
        parts.append(f'<text x="{x0 + 18}" y="{y0 + 30}" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="15" font-weight="700" fill="#0f172a">{esc(title)}</text>')
        max_v = max((r[-1] for r in rows), default=1) or 1
        bar_max_w = width - 220
        for i, row in enumerate(rows):
            ry = y0 + 54 + i * 38
            bw = max(4.0, bar_max_w * (row[-1] / max_v))
            parts.append(f'<text x="{x0 + 18}" y="{ry + 14}" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="13" font-weight="600" fill="#1e293b">{esc(str(row[0]))}</text>')
            parts.append(f'<rect x="{x0 + 115}" y="{ry}" width="{bar_max_w}" height="18" rx="4" fill="#e2e8f0"/>')
            parts.append(f'<rect x="{x0 + 115}" y="{ry}" width="{bw:.1f}" height="18" rx="4" fill="{color}"/>')
            parts.append(f'<text x="{x0 + width - 16}" y="{ry + 14}" text-anchor="end" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="13" font-weight="600" fill="#0f172a">{row[-1]:,.0f}</text>')

    hbar_panel(16, 196, 456, 200, 'Sales by Product Category (Q06)', cats, '#0f766e')
    hbar_panel(488, 196, 456, 200, 'Sales by Customer Age Group (Q08)', ages, '#1d4ed8')

    # Monthly trend panel
    parts.append('<rect x="16" y="412" width="928" height="176" rx="10" fill="#ffffff" stroke="#cbd5e1"/>')
    parts.append('<text x="34" y="440" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="15" font-weight="700" fill="#0f172a">Monthly Sales Trend (Q07)</text>')
    max_m = max((m[2] for m in months), default=1) or 1
    n_m = max(len(months), 1)
    chart_x, chart_w, base_y, max_h = 36, 888, 548, 86
    step = chart_w / n_m
    bar_w = min(44.0, step * 0.62)
    for i, (m_lbl, _tx, m_val) in enumerate(months):
        bh = max(3.0, max_h * (m_val / max_m))
        bx = chart_x + i * step + (step - bar_w) / 2
        by = base_y - bh
        fill = '#0f766e' if m_val == max_m else '#0d9488'
        parts.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="4" fill="{fill}"/>')
        parts.append(f'<text x="{bx + bar_w / 2:.1f}" y="{by - 5:.1f}" text-anchor="middle" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="10" fill="#475569">{m_val / 1000:.1f}k</text>')
        parts.append(f'<text x="{bx + bar_w / 2:.1f}" y="{base_y + 16}" text-anchor="middle" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="11" font-weight="600" fill="#334155">{esc(m_lbl[2:])}</text>')

    parts.append('<text x="16" y="606" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="11" fill="#64748b">Fictional Kaggle Retail Sales Dataset (currency unspecified). Generated directly from verified SQLite query aggregates.</text>')
    parts.append('</svg>')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('\n'.join(parts), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sample', action='store_true', help='Use the included 13-row excerpt, not the complete dataset.')
    parser.add_argument('--csv', type=Path, help='Path to the full Kaggle CSV (optional).')
    args = parser.parse_args()
    if args.sample and args.csv:
        parser.error('Choose --sample or --csv, not both.')
    path = ROOT / 'data' / 'sample_retail_sales.csv' if args.sample else (args.csv or ROOT / 'data' / 'retail_sales_dataset.csv')
    if not path.is_file():
        parser.error(f'File not found: {path}. Download the Kaggle CSV or run with --sample.')
    rows = load_rows(path)
    mode = f'SAMPLE ONLY ({len(rows)} rows)' if args.sample else f'Provided CSV ({len(rows)} rows)'
    out = ROOT / 'output'
    out.mkdir(exist_ok=True)
    db = sqlite3.connect(':memory:')
    try:
        db.executescript((ROOT / '01_schema.sql').read_text())
        db.executemany('INSERT INTO retail_sales VALUES (?,?,?,?,?,?,?,?,?)', rows)
        reports = []
        for filename in ['02_quality_checks.sql', '03_sales_analysis.sql']:
            sql_file = (ROOT / filename).read_text()
            for match in re.finditer(r'^-- (Q\d+: [^\n]+)\n(.*?);', sql_file, re.M | re.S):
                title, sql = match.group(1), match.group(2).strip()
                cur = db.execute(sql)
                columns = [c[0] for c in cur.description]
                result = cur.fetchall()
                reports.append((title, sql, columns, result))
                export_csv(out / f'{title[:3].lower()}.csv', columns, result)
                print(f'PASS (execution): {title} | {len(result)} result rows')
        if len(reports) != 12:
            raise RuntimeError('Expected 12 queries.')
        quality_ok = not reports[1][3] and reports[2][3][0][0] == 0 and reports[3][3][0][0] == 0
        if not quality_ok:
            raise ValueError('Data quality checks failed. See Q02–Q04 output CSVs.')
        # Reconcile aggregate outputs with the imported source rows.
        kpi = reports[4][3][0]
        assert kpi[0] == len(rows)
        assert kpi[1] == len({r[2] for r in rows})
        assert kpi[2] == sum(r[6] for r in rows)
        assert abs(kpi[3] - sum(r[8] for r in rows)) < 0.01
        for report in (reports[5], reports[6], reports[7], reports[10]):
            assert abs(sum(r[-1] for r in report[3]) - kpi[3]) < 0.01
        export_csv(out / 'retail_sales_clean.csv', COLUMNS, db.execute('SELECT * FROM retail_sales ORDER BY transaction_id'))
        powerbi_rows = db.execute(POWERBI_SELECT).fetchall()
        export_csv(out / 'retail_sales_powerbi.csv', POWERBI_COLUMNS, powerbi_rows)
        make_dashboard(out / 'dashboard.html', reports, mode, powerbi_rows)
        if not args.sample and not args.csv:
            make_summary_svg(ROOT / 'assets' / 'dashboard_summary.svg', reports)
        print(
            f'Quality checks and aggregate reconciliation: PASS\n{mode}\n'
            f'Power BI / BI CSV: {out / "retail_sales_powerbi.csv"}\n'
            f'Dashboard: {out / "dashboard.html"}'
        )
    finally:
        db.close()


if __name__ == '__main__':
    main()
